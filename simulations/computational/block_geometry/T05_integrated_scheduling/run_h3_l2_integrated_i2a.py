#!/usr/bin/env python3
"""I2a: durable signed delivery around the actual I1 financial execution.
Crash/heal at completed event boundaries only; no atomic wallet/transport DB
commit, proof-fetch cache, relay/neighbor policy, M1, or production claim.
"""
import argparse, collections, heapq, json, random, sqlite3, tempfile
from pathlib import Path
import run_h3_l2_integrated_i1 as i1
from h3_wallet_replica import encode, decode, digest
from h3_l2_replica import signed, valid_wire
from h3_message_adapter import fragment

old=i1.old
DOMAIN="UCSN-L2-I2a-delivery-v1"
RETRY=30

class Delivery:
    def __init__(self,node,path):
        self.node=node
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS outgoing(id TEXT PRIMARY KEY, body BLOB NOT NULL,
            due INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, ack INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS incoming(id TEXT PRIMARY KEY, body BLOB NOT NULL,
            done INTEGER NOT NULL DEFAULT 0);
        """)
        self.stats=collections.Counter()
    def close(self): self.db.close()
    def _wrap(self,dst,kind,mid,**kw):
        return signed(old.KEYS,self.node,dict(protocol=DOMAIN,src=self.node,dst=dst,kind=kind,mid=mid,**kw))
    def _enqueue(self,messages,t):
        for m in messages:
            assert m["src"]==self.node and valid_wire(old.KEYS,old.MEMBERS,m)
            mid=digest(m)
            body=self._wrap(m["dst"],"data",mid,body=m)
            self.db.execute("INSERT OR IGNORE INTO outgoing(id,body,due) VALUES(?,?,?)",(mid,encode(body),t))
    def enqueue(self,messages,t):
        with self.db: self._enqueue(messages,t)
    def due(self,t):
        out=[]
        with self.db:
            rows=self.db.execute("SELECT id,body,attempts FROM outgoing WHERE ack=0 AND due<=? ORDER BY id",(t,)).fetchall()
            for mid,body,a in rows:
                self.db.execute("UPDATE outgoing SET due=?,attempts=attempts+1 WHERE id=?",(t+RETRY,mid))
                if a: self.stats["retries"]+=1
                out.append(decode(body))
        return out
    def receive(self,m):
        if m.get("dst")!=self.node or m.get("protocol")!=DOMAIN or not valid_wire(old.KEYS,old.MEMBERS,m): return []
        mid=m.get("mid")
        if not isinstance(mid,str): return []
        if m.get("kind")=="ack":
            if set(m)!={"protocol","src","dst","kind","mid","sig"}: return []
            row=self.db.execute("SELECT body,ack FROM outgoing WHERE id=?",(mid,)).fetchone()
            if row and decode(row[0])["dst"]==m["src"]:
                with self.db: self.db.execute("UPDATE outgoing SET ack=1 WHERE id=?",(mid,))
                if not row[1]: self.stats["acked"]+=1
            return []
        if m.get("kind")!="data" or set(m)!={"protocol","src","dst","kind","mid","body","sig"}: return []
        b=m["body"]
        if not isinstance(b,dict) or b.get("src")!=m["src"] or b.get("dst")!=self.node or not valid_wire(old.KEYS,old.MEMBERS,b) or digest(b)!=mid: return []
        with self.db:
            n=self.db.execute("INSERT OR IGNORE INTO incoming(id,body) VALUES(?,?)",(mid,encode(b))).rowcount
        self.stats["admitted" if n else "duplicates"]+=1
        # ACK only after persistent ingress; not a financial commit ACK.
        return [self._wrap(m["src"],"ack",mid)]
    def pending(self):
        return self.db.execute("SELECT COUNT(*) FROM incoming WHERE done=0").fetchone()[0]+self.db.execute("SELECT COUNT(*) FROM outgoing WHERE ack=0").fetchone()[0]
    def drain(self,local,t):
        rows=self.db.execute("SELECT id,body FROM incoming WHERE done=0 ORDER BY rowid").fetchall()
        for mid,body in rows:
            m=decode(body)
            if not local.ready(m): continue
            out=local.receive(m)
            # Wallet writes happen in separate DBs. This is intentionally NOT
            # crash-atomic with those writes. Test crashes only between events.
            with self.db:
                self._enqueue(out,t)
                self.db.execute("UPDATE incoming SET done=1 WHERE id=?",(mid,))
            self.stats["processed"]+=1

def run(path,scenario,seed):
    b=i1.batch.Fixture(path,seed,"normal")
    try:
        br=b.run()
        local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally: b.close()
    nodes={n:i1.Local(n,path,x) for n,x in local_batch.items()}
    transports={n:Delivery(n,path/f"delivery{n}.sqlite") for n in nodes}
    rng=random.Random(seed+2000);q=[];seq=0;stats=collections.Counter();t=0
    paused=set()
    def send(msgs):
        nonlocal seq
        for m in msgs:
            s,d=m["src"],m["dst"]
            remote=s!=d
            if remote:
                stats["wire_messages"]+=1
                stats["wire_bytes"]+=sum(map(len,fragment(m)))
                if m["kind"]=="ack":stats["ack_messages"]+=1
            if remote and scenario in ("loss","heal") and rng.random()<.12:
                stats["lost"]+=1;continue
            copies=2 if remote and scenario in ("loss","heal") and rng.random()<.15 else 1
            delay=0 if not remote else rng.randint(1,12)
            for k in range(copies):
                seq+=1;heapq.heappush(q,(t+delay+3*k,seq,m))
                if k and remote:
                    stats["wire_messages"]+=1
                    stats["wire_bytes"]+=sum(map(len,fragment(m)))
                    if m["kind"]=="ack":stats["ack_messages"]+=1
    def close_node(n):
        stats.update(transports[n].stats)
        stats.update(nodes[n].stats)
        transports[n].close();nodes[n].close()
    def reopen(n):
        nodes[n]=i1.Local(n,path,local_batch[n])
        transports[n]=Delivery(n,path/f"delivery{n}.sqlite")
        stats["reopens"]+=1
    try:
        for t in range(6000):
            if scenario=="reopen" and t in (40,120,220):
                n=old.MEMBERS[(t//40)%3];close_node(n);reopen(n)
            if scenario=="heal" and t==35:
                n=old.MEMBERS[0];close_node(n);paused.add(n)
            if scenario=="heal" and t==170:
                n=old.MEMBERS[0];reopen(n);paused.remove(n)
            for n,l in nodes.items():
                if n in paused:continue
                d=transports[n];d.enqueue(l.tick(),t);d.drain(l,t);send(d.due(t))
            while q and q[0][0]<=t:
                _,_,m=heapq.heappop(q);n=m["dst"]
                stats["events"]+=1
                assert stats["events"]<300000
                if n in paused:stats["paused_drops"]+=1;continue
                send(transports[n].receive(m))
            if not paused and all(l.planned() is None for l in nodes.values()) and not q and not any(d.pending() for d in transports.values()):
                break
        else:raise AssertionError(("I2a timeout",scenario,seed))
        states=[l.states() for l in nodes.values()]
        assert all(x==states[0] for x in states)
        s=states[0];order=br["order"];bal,fee,ops,ok,reject=i1.oracle(order)
        for w,x in s.items():
            assert x["balance"]==bal[w] and x["fee"]==fee[w] and x["ops"]==ops[w] and not x["holds"]
            assert x["terminal"]=={str(j):("debit" if j in ok else "reject") for j in order if i1.batch.REQUESTS[j]["source"]==w}
            assert x["credits"]=={str(j):i1.batch.REQUESTS[j]["amount"] for j in ok if i1.batch.REQUESTS[j]["destination"]==w}
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==sum(old.INITIAL.values())
        slots=sum(x["height"] for x in s.values());assert slots==3*len(ok)+len(reject)
        for n in nodes:
            d=transports[n]
            assert d.pending()==0
            assert not nodes[n].inbox
            saved=nodes[n].states()
            close_node(n);reopen(n)
            assert nodes[n].states()==saved and nodes[n].planned() is None and transports[n].pending()==0
        assert stats["admitted"]==stats["processed"]==stats["acked"]
        if scenario in ("loss","heal"):assert stats["lost"]>0 and stats["retries"]>0
        if scenario=="heal":assert stats["paused_drops"]>0 and stats["reopens"]>=4
        return dict(scenario=scenario,seed=seed,order=order,input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),finance_ticks=t,**stats)
    finally:
        for n in nodes:
            if n not in paused:transports[n].close();nodes[n].close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in ("normal","loss","reopen","heal"):
        for seed in range(2):
            with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed)
            rows.append(r);print("I2A_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    groups=collections.defaultdict(set)
    for r in rows:groups[tuple(r["order"])].add(r["state_hash"])
    assert len(rows)==8 and all(len(v)==1 for v in groups.values())
    print("I2A_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
