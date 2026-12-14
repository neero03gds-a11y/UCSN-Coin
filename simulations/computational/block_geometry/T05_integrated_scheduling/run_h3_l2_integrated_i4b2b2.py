#!/usr/bin/env python3
"""I4b2b2: actual certified wallet execution of the historical 720 requests.

Consume all three authentic batch witness chains from the verified I4b2b1
artifact, never oracle-selected commands. Reuse I1 Local planning/validity,
I2b node-local atomic SQLite and I2c reference fetch, durable delivery and
bounded fragment reassembly. Retained transport, no M1 or ledger claim.
"""
import argparse,collections,hashlib,heapq,json,random,tempfile
from pathlib import Path
from unittest.mock import patch
import run_h3_l2_integrated_i2c1 as i2c
import h3_l2_batch_agreement as batch
from h3_i4b2b_workload import generate,groups,oracle,manifest,verifier,wallet_order,INPUT,STATE
from h3_wallet_replica import encode,decode,digest,initial_state,transition
from h3_l2_canonical import Store,RefVerifier,decision_ref
from h3_l2_replica import Replica,verify_certificate
from h3_message_adapter import fragment

i1=i2c.i1
old=i2c.old
ROOT="9cce7dbb51a4ce0f252cf62c4b0c8471ac115417f3b3818734dd9d27a8d9d296"
ORDER="d85d731b6d7f2fd7222756b82ef6b3b4d4372fe53f947f402587dd18bb5b79a3"
MANIFEST="c7792c89ff41e95af81cfba7cefe8d595a006bdfb39f62a20266132049877492"
CERTS="d1bc12c5e811454662bea56b3b003ed87b85604f201f583e46db83c5dbe09e28"

def evidence(w,prior):
    m=(prior/"ucsn-i4b2b1-manifest.json").read_bytes()
    c=(prior/"ucsn-i4b2b1-certificates.jsonl").read_bytes()
    assert hashlib.sha256(m).hexdigest()==MANIFEST
    assert hashlib.sha256(c).hexdigest()==CERTS
    assert m==encode(manifest(w))+b"\n"
    rows=[decode(s) for s in c.splitlines()]
    assert len(rows)==len(groups(w))==245
    states={n:dict(epoch=0,root=batch.GENESIS,done=[],certs={}) for n in old.MEMBERS}
    v=verifier(w)
    def verify(body):return v.request(encode(body).decode())
    order=[]
    with patch.object(batch,"EPOCHS",len(rows)):
        for e,row in enumerate(rows,1):
            assert row["epoch"]==e and set(row["certs"])==set(map(str,old.MEMBERS))
            ids=[w["refs"][j] for j in row["ids"]]
            assert ids==sorted(set(ids)) and set(row["ids"])==set(groups(w)[e-1])
            for n,x in states.items():
                cert=row["certs"][str(n)]
                assert batch.verify_cert(cert,old.MEMBERS,old.KEYS,verify)
                assert cert["epoch"]==e and cert["prev"]==x["root"]
                assert batch.batch_ids(cert["value"],verify)==ids
                assert not set(ids)&set(x["done"])
                x["root"]=batch.batch_root(x["root"],e,cert["value"],verify)
                assert x["root"]==row["root"]
                x["epoch"]=e;x["done"].extend(ids);x["certs"][str(e)]=cert
            order.extend(row["ids"])
    assert sorted(order)==list(range(720)) and digest(order)==ORDER
    assert wallet_order(w,order)==wallet_order(w,list(range(720)))
    assert all(x["root"]==ROOT and x["done"]==[w["refs"][j] for j in order] for x in states.values())
    return states,order

class Local(i1.Local):
    def __init__(self,node,path,batch_state,w):
        self.node=node;self.path=path;self.w=w
        self.store=Store(path/f"store{node}.sqlite")
        self.v=RefVerifier(w["roster"],old.KEYS,w["owners"],lambda r:w["requests"].get(r["tx"])==r,self.store)
        touched=sorted({r[k] for r in w["requests"].values() for k in ("source","destination")})
        assert len(touched)==618
        self.wallets={j:Replica(node,path/f"w{j}n{node}.sqlite",j,w["initial"][j],
                                old.MEMBERS,old.KEYS,self.v) for j in touched}
        # Verify each node's own authentic chain, do not copy another node's order.
        self.order=[];prev=batch.GENESIS
        v=verifier(w)
        def verify(body):return v.request(encode(body).decode())
        with patch.object(batch,"EPOCHS",batch_state["epoch"]):
            for e in range(1,batch_state["epoch"]+1):
                cert=batch_state["certs"][str(e)]
                assert cert["epoch"]==e and cert["prev"]==prev
                assert batch.verify_cert(cert,old.MEMBERS,old.KEYS,verify)
                ids=batch.batch_ids(cert["value"],verify)
                for ref,body in zip(ids,decode(cert["value"])):
                    assert self.v.insert_request(body)==ref
                    self.order.append(ref)
                prev=batch.batch_root(prev,e,cert["value"],verify)
        assert prev==ROOT==batch_state["root"] and self.order==batch_state["done"]
        assert len(self.order)==len(set(self.order))==720
        self.root=prev;self.inbox=[];self.stats=collections.Counter()
        self.dirty=set(self.wallets)
        db=self.store.db
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS scaled_cursor(k INTEGER PRIMARY KEY,root TEXT NOT NULL,idx INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS scaled_announced(wallet INTEGER PRIMARY KEY,height INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO scaled_cursor VALUES(1,?,0)",(prev,))
        assert db.execute("SELECT root FROM scaled_cursor WHERE k=1").fetchone()[0]==prev
        assert 0<=self.cursor()<=len(self.order)
    def cursor(self):
        return self.store.db.execute("SELECT idx FROM scaled_cursor WHERE k=1").fetchone()[0]
    def planned(self):
        # Durable prefix cursor: advance only after an actual reject or
        # certified debit AND destination credit in this node's own state.
        db=self.store.db
        i=self.cursor()
        while i<len(self.order):
            ref=self.order[i];r=self.v.request(ref);assert r is not None
            j=r["tx"];k=str(j);src,dst=r["source"],r["destination"]
            ss=self.wallets[src].state();ds=self.wallets[dst].state()
            terminal=ss["terminal"].get(k)
            if terminal=="reject" or (terminal=="debit" and k in ds["credits"]):
                if terminal=="debit":assert ds["credits"][k]==r["amount"]
                i+=1;db.execute("UPDATE scaled_cursor SET idx=? WHERE k=1",(i,))
                continue
            if terminal=="debit":
                c=self.find_cert(src,j,"debit");assert c is not None
                dep=self.v.insert_decision(c);assert dep
                return dst,i1.command(ds,r,"credit",dep)
            if k in ss["holds"]:
                c=self.find_cert(src,j,"hold");assert c is not None
                dep=self.v.insert_decision(c);assert dep
                return src,i1.command(ss,r,"debit",dep)
            hold=i1.command(ss,r,"hold",ref)
            if transition(ss,ss["height"]+1,hold,self.v) is not None:return src,hold
            reject=i1.command(ss,r,"reject",ref)
            assert transition(ss,ss["height"]+1,reject,self.v) is not None
            return src,reject
        return None
    def process(self,m):
        w=m["cert"]["wallet"] if m.get("kind")=="wallet_cert" else m["wallet"]
        out=super().process(m)
        self.dirty.add(w)
        return out
    def states(self):
        # Untouched wallets are exact immutable genesis, never opened for writing.
        return {j:self.wallets[j].state() if j in self.wallets else initial_state(j,b)
                for j,b in enumerate(self.w["initial"])}

class Node(i2c.Node):
    def __init__(self,n,path,batch_state,stats,w):
        with patch.object(i1,"Local",lambda n,p,x:Local(n,p,x,w)):
            super().__init__(n,path,batch_state,stats)
        # Index only; same durable delivery semantics, same exact queues.
        self.db.execute(f"CREATE INDEX IF NOT EXISTS idx_delivery_in ON delivery{n}_incoming(done)")
        self.db.execute(f"CREATE INDEX IF NOT EXISTS idx_delivery_out ON delivery{n}_outgoing(ack,due)")
    def announce(self):
        out=[];l=self.local;db=l.store.db
        # Incremental scan of changed wallets; on reopen all touched wallets
        # are scanned against durable per-wallet announcement heights.
        for w in sorted(l.dirty):
            r=l.wallets[w]
            row=db.execute("SELECT height FROM scaled_announced WHERE wallet=?",(w,)).fetchone()
            prior=row[0] if row else 0
            h=r.state()["height"];assert prior<=h
            for s in range(prior+1,h+1):
                c=r.certificate(s);assert c is not None
                ref=l.v.insert_decision(c);assert ref
                out.extend(self.packet(d,"inv",ref) for d in old.MEMBERS if d!=self.n)
                self.stats["inv_created"]+=len(old.MEMBERS)-1
                db.execute("INSERT OR REPLACE INTO scaled_announced VALUES(?,?)",(w,s))
        l.dirty.clear()
        return out

def run(w,local_batch,order,path,witnesses):
    stats=collections.Counter();rng=random.Random(4402);q=[];serial=0;t=0
    frames=i2c.Frames(stats)
    nodes={n:Node(n,path,x,stats,w) for n,x in local_batch.items()}
    restarted=False
    def send(msgs):
        nonlocal serial
        for m in msgs:
            s,d=m["src"],m["dst"]
            fs=fragment(m);assert 0<len(fs)<=64
            stats["messages"]+=1
            stats["max_fragments"]=max(stats["max_fragments"],len(fs))
            for z in fs:
                assert len(z)<=1000
                serial+=1;stats["frames"]+=1;stats["wire_bytes"]+=len(z)
                stats["max_frame"]=max(stats["max_frame"],len(z))
                heapq.heappush(q,(t+(0 if s==d else rng.randint(1,5)),serial,s,d,z))
        stats["peak_wire_queue"]=max(stats["peak_wire_queue"],len(q))
        assert len(q)<=65536
    def reopen(n):
        node=nodes[n]
        before=(digest(node.local.states()),node.local.cursor(),node.counts(),
                node.db.execute("SELECT COUNT(*) FROM store"+str(n)+"_objects").fetchone()[0])
        stats.update(node.delivery.stats);node.close()
        nodes[n]=Node(n,path,local_batch[n],stats,w)
        node=nodes[n]
        after=(digest(node.local.states()),node.local.cursor(),node.counts(),
               node.db.execute("SELECT COUNT(*) FROM store"+str(n)+"_objects").fetchone()[0])
        assert before==after
        stats["reopens"]+=1
    try:
        last=-1
        for t in range(400000):
            frames.expire(t)
            progress=min(node.local.cursor() for node in nodes.values())
            if not restarted and progress>=360:
                reopen(1);restarted=True
                print("I4B2B2_REOPEN",progress,t,flush=True)
            for n,node in list(nodes.items()):
                send(node.event(lambda:node.work(t)))
            while q and q[0][0]<=t:
                _,_,s,d,z=heapq.heappop(q)
                stats["delivered_frames"]+=1
                assert stats["delivered_frames"]<=10000000
                m=frames.receive(s,d,z,t)
                if m is not None:
                    node=nodes[d]
                    send(node.event(lambda:node.delivery.receive(m)))
            if progress//60!=last:
                last=progress//60
                print("I4B2B2_PROGRESS",json.dumps(dict(cursor=progress,tick=t,frames=stats["frames"])),flush=True)
            if progress==720 and not q and not frames.buffers and not any(node.delivery.pending() for node in nodes.values()):
                break
        else:raise AssertionError(("scaled wallet timeout",progress,dict(stats)))
        assert restarted and stats["frames"]==stats["delivered_frames"] and stats["messages"]==stats["assembled"]
        assert stats["frame_invalid"]==stats["proof_invalid"]==stats["expired_partial"]==stats["buffer_capacity_drop"]==0
        assert stats["get_processed"]>0 and stats["object_verified"]>0 and stats["inv_resolved"]>0
        states=[node.local.states() for node in nodes.values()]
        assert all(x==states[0] for x in states)
        s=states[0];o=oracle(w,order)
        outcomes=[None]*720
        for j,r in w["requests"].items():
            terminal=s[r["source"]]["terminal"][str(j)]
            assert terminal in ("debit","reject");outcomes[j]=terminal=="debit"
        for j,x in s.items():
            assert x["balance"]==o["balances"][j] and x["fee"]==o["fees"].get(j,0) and x["ops"]==o["ops"].get(j,0)
            assert x["terminal"]==o["terminals"][j] and x["credits"]==o["credits"][j] and not x["holds"]
        assert outcomes==o["outcomes"]
        projection=([x["balance"] for x in s.values()],outcomes,sum(x["fee"] for x in s.values()),
                    sum(x["ops"] for x in s.values()),sum(sum(x["credits"].values()) for x in s.values()))
        assert projection==w["reference"] and hashlib.sha256(repr(projection).encode()).hexdigest()==STATE
        assert sum(projection[0])+projection[2]+projection[3]==sum(w["initial"])==1483760000
        slots=sum(x["height"] for x in s.values());assert slots==2018
        refs=[];phases=collections.Counter()
        with witnesses.open("w") as out:
            for j,x in s.items():
                for h in range(1,x["height"]+1):
                    cs={n:node.local.wallets[j].certificate(h) for n,node in nodes.items()}
                    ds=[]
                    for n,c in cs.items():
                        l=nodes[n].local;r=l.wallets[j];pre=r.state()
                        assert c is not None and c["slot"]==h and c["wallet"]==j
                        assert verify_certificate(c,old.MEMBERS,old.KEYS) and l.v.valid_decision(c)
                        ds.append(decision_ref(c))
                        assert not r.catch_up(c)
                        bad=dict(c,responses=[c["responses"][0]]*2)
                        assert not verify_certificate(bad,old.MEMBERS,old.KEYS) and not r.catch_up(bad)
                        assert r.state()==pre
                        stats["certificate_witnesses"]+=1;stats["replay_checks"]+=1;stats["negative_certificate"]+=1
                    assert len(set(ds))==1
                    refs.append(ds[0]);phases[cs[0]["command"]["kind"]]+=1
                    out.write(json.dumps(dict(wallet=j,slot=h,ref=ds[0],certs=cs),sort_keys=True)+"\n")
        assert len(refs)==len(set(refs))==slots and phases==dict(hold=649,debit=649,credit=649,reject=71)
        assert stats["certificate_witnesses"]==stats["replay_checks"]==stats["negative_certificate"]==6054
        counts=[sum(v) for v in zip(*(node.counts() for node in nodes.values()))]
        assert len(set(counts))==1,counts
        for n in nodes:
            reopen(n)
            assert nodes[n].local.cursor()==720 and nodes[n].local.states()==s and not nodes[n].delivery.pending()
        assert stats["reopens"]==4
        return dict(input_hash=INPUT,oracle_state_hash=STATE,actual_state_hash=digest(s),batch_root=ROOT,order_hash=ORDER,
                    certificate_refs_hash=digest(refs),requests=720,slots=slots,success=sum(outcomes),reject=720-sum(outcomes),
                    balance=sum(projection[0]),fee=projection[2],ops=projection[3],volume=projection[4],
                    wallets=len(s),touched_wallets=len(nodes[0].local.wallets),finance_ticks=t,phases=dict(phases),
                    unique_messages=counts[0],**stats)
    finally:
        for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--witnesses",type=Path,required=True)
    a=p.parse_args();w=generate()
    states,order=evidence(w,a.prior)
    with tempfile.TemporaryDirectory() as tmp:
        row=run(w,states,order,Path(tmp),a.witnesses)
    a.out.write_text(json.dumps(row,sort_keys=True)+"\n")
    print("I4B2B2_ROW",json.dumps(row,sort_keys=True),flush=True)
    print("I4B2B2_PASS",row["requests"],"requests",row["slots"],"actual certified wallet slots; M1 and independent blocks pending",flush=True)
if __name__=="__main__":main()
