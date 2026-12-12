#!/usr/bin/env python3
"""I2c1: actual reference/fetch/cache and fragmented I2b wallet traffic.
A focused intermediate gate. I2c2 must integrate passive neighbor/relay
controls; physical M1 and independent block policies are still I3.
"""
import argparse,collections,heapq,json,random,tempfile
from pathlib import Path
import run_h3_l2_integrated_i2b as atomic
from h3_l2_canonical import decision_ref
from h3_l2_replica import signed,valid_wire,verify_certificate
from h3_message_adapter import fragment,reassemble
from h3_wallet_replica import encode,decode,digest

i1=atomic.i1
old=i1.old
DOMAIN="UCSN-L2-I2c-proof-v1"
SCENARIOS=("normal","fragment_loss","multi_slot_heal")

def valid_ref(ref):
    return isinstance(ref,str) and len(ref)==73 and ref.startswith("l2ref:v1:") and all(c in "0123456789abcdef" for c in ref[9:])

class Node(atomic.Node):
    def __init__(self,n,path,batch_state,stats):
        super().__init__(n,path,batch_state)
        self.stats=stats
        self.local.announce=self.announce
    def packet(self,d,kind,ref,**kw):
        return signed(old.KEYS,self.n,dict(protocol=DOMAIN,src=self.n,dst=d,kind=kind,ref=ref,**kw))
    def cached(self,ref):
        for cert in self.local.store.get(ref):
            if decision_ref(cert)==ref and self.local.v.valid_decision(cert):return cert
        return None
    def announce(self):
        out=[]
        for w,r in self.local.wallets.items():
            for s in range(1,r.state()["height"]+1):
                c=r.certificate(s);assert c is not None
                ref=self.local.v.insert_decision(c);assert ref
                if ref in self.local.announced:continue
                self.local.announced.add(ref)
                out.extend(self.packet(d,"inv",ref) for d in old.MEMBERS if d!=self.n)
                self.stats["inv_created"]+=len(old.MEMBERS)-1
        return out
    def proof_packet(self,m,t):
        """Return True only when the durable inbox item can be consumed.
        A pending advertisement waits for a verified local object; GET and
        OBJECT themselves travel through the signed durable delivery layer.
        """
        d=self.delivery
        kind=m.get("kind");ref=m.get("ref")
        fields={"protocol","src","dst","kind","ref","sig"}
        if kind=="object":fields.add("cert")
        if (set(m)!=fields or kind not in ("inv","get","object")
            or m.get("dst")!=self.n or not valid_ref(ref)
            or not valid_wire(old.KEYS,old.MEMBERS,m)):
            self.stats["proof_invalid"]+=1;return True
        if kind=="get":
            c=self.cached(ref)
            if c is None:return False
            d._enqueue([self.packet(m["src"],"object",ref,cert=c)],t)
            self.stats["get_processed"]+=1
            return True
        if kind=="object":
            c=m["cert"]
            try:
                if decision_ref(c)!=ref or not verify_certificate(c,old.MEMBERS,old.KEYS):
                    self.stats["proof_invalid"]+=1;return True
            except (TypeError,KeyError,ValueError):
                self.stats["proof_invalid"]+=1;return True
            # A valid signature alone cannot establish the transfer dependency.
            # Keep the durable object pending until the earlier proof arrives.
            existed=bool(self.local.store.get(ref))
            if self.local.v.insert_decision(c)!=ref:return False
            self.stats["object_verified"]+=1
            self.stats["new_cached"]+=int(not existed)
            return True
        c=self.cached(ref)
        if c is None:
            d._enqueue([self.packet(m["src"],"get",ref)],t)
            self.stats["cache_wait_checks"]+=1
            return False
        # The reference advert and the fetched certificate are independently
        # authenticated. No simulated access to another node's proof DB.
        wrapper=dict(kind="wallet_cert",cert=c)
        if not self.local.ready(wrapper):return False
        self.local.process(wrapper)
        self.stats["inv_resolved"]+=1
        return True
    def work(self,t,crash=None):
        d=self.delivery
        d._enqueue(self.local.tick(),t)
        for mid,body in d.db.execute("SELECT id,body FROM incoming WHERE done=0 ORDER BY rowid").fetchall():
            m=decode(body)
            if m.get("protocol")==DOMAIN:
                if not self.proof_packet(m,t):continue
            else:
                if not self.local.ready(m):continue
                d._enqueue(self.local.receive(m),t)
            d.db.execute("UPDATE incoming SET done=1 WHERE id=?",(mid,))
        return d.due(t)

class Frames:
    """Bounded volatile incremental reassembly; end-to-end envelope ACK
    is issued only after full hash/signature validation and durable ingress.
    Retry sends all fragments. A node restart loses incomplete reassembly.
    """
    def __init__(self,stats):
        self.stats=stats;self.buffers={}
    def expire(self,t):
        for k,(deadline,n,parts) in list(self.buffers.items()):
            if deadline<=t:
                del self.buffers[k];self.stats["expired_partial"]+=1
    def clear_node(self,d):
        for k in list(self.buffers):
            if k[1]==d:
                del self.buffers[k];self.stats["crash_partial"]+=1
    def receive(self,s,d,frame,t):
        try:
            if len(frame)>1000:raise ValueError("frame length")
            x=decode(frame)
            if set(x)!={"id","i","n","data"} or not isinstance(x["id"],str) or len(x["id"])!=64 or type(x["i"]) is not int or type(x["n"]) is not int or not 0<=x["i"]<x["n"]<=64:raise ValueError("frame schema")
            k=(s,d,x["id"])
            if k not in self.buffers:
                if len(self.buffers)>=1024:
                    self.stats["buffer_capacity_drop"]+=1;return None
                self.buffers[k]=(t+60,x["n"],{})
            deadline,n,parts=self.buffers[k]
            if n!=x["n"] or (x["i"] in parts and parts[x["i"]]!=frame):
                del self.buffers[k];raise ValueError("fragment conflict")
            if x["i"] in parts:self.stats["fragment_duplicate"]+=1
            parts[x["i"]]=frame
            self.stats["peak_partial"]=max(self.stats["peak_partial"],len(self.buffers))
            if len(parts)!=n:return None
            del self.buffers[k]
            m=reassemble(list(parts.values()))
            if not isinstance(m,dict) or m.get("src")!=s or m.get("dst")!=d or not valid_wire(old.KEYS,old.MEMBERS,m):
                raise ValueError("assembled identity")
            self.stats["assembled"]+=1
            return m
        except (ValueError,TypeError,KeyError,AttributeError):
            self.stats["frame_invalid"]+=1
            return None

def frame_controls():
    s,d=old.MEMBERS[:2]
    m=signed(old.KEYS,s,dict(src=s,dst=d,kind="control",payload="x"*1500))
    fs=fragment(m);assert len(fs)>1
    stats=collections.Counter();f=Frames(stats)
    assert f.receive(s,d,fs[0],0) is None
    assert f.receive(s,d,fs[0],1) is None
    for z in reversed(fs[1:-1]):assert f.receive(s,d,z,2) is None
    assert f.receive(s,d,fs[-1],3)==m
    for z in fs:assert f.receive(d,d,z,4) is None
    bad=dict(m,sig="0"*64)
    for z in fragment(bad):assert f.receive(s,d,z,5) is None
    x=decode(fs[0]);x["data"]="!"*8
    for z in [encode(x)]+fs[1:]:assert f.receive(s,d,z,6) is None
    assert stats["assembled"]==1 and stats["fragment_duplicate"]==1 and stats["frame_invalid"]==3
    print("I2C1_FRAME_CONTROLS",json.dumps(stats,sort_keys=True),flush=True)

def run(path,scenario,seed):
    b=i1.batch.Fixture(path,seed,"normal")
    try:
        br=b.run();local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally:b.close()
    stats=collections.Counter()
    nodes={n:Node(n,path,x,stats) for n,x in local_batch.items()}
    f=Frames(stats);rng=random.Random(seed+4000);q=[];seq=0;t=0
    paused=None;paused_once=False;pause_height=0
    def send(msgs):
        nonlocal seq
        for m in msgs:
            s,d=m["src"],m["dst"];remote=s!=d
            frames=fragment(m)
            if remote:
                stats["wire_messages"]+=1
                if m.get("kind")=="data" and m["body"].get("protocol")==DOMAIN:
                    stats["wire_"+m["body"]["kind"]]+=1
            for z in frames:
                if remote:
                    stats["wire_frames"]+=1;stats["wire_bytes"]+=len(z)
                if remote and scenario!="normal" and rng.random()<.03:
                    stats["lost_frames"]+=1;continue
                copies=2 if remote and scenario!="normal" and rng.random()<.10 else 1
                delay=rng.randint(1,12) if remote else 0
                for k in range(copies):
                    seq+=1;heapq.heappush(q,(t+delay+3*k,seq,s,d,z))
                    if k:
                        stats["wire_frames"]+=1;stats["wire_bytes"]+=len(z)
    def reopen(n):
        nodes[n]=Node(n,path,local_batch[n],stats);stats["reopens"]+=1
    def height(n):
        return sum(x["height"] for x in nodes[n].local.states().values())
    try:
        for t in range(12000):
            f.expire(t)
            if scenario=="multi_slot_heal" and t==20:
                paused=old.MEMBERS[0];paused_once=True;pause_height=height(paused)
                stats.update(nodes[paused].delivery.stats);nodes[paused].close()
                del nodes[paused];f.clear_node(paused)
            if paused is not None and t>=200 and min(height(n) for n in nodes)>=pause_height+3:
                stats["slots_while_paused"]=min(height(n) for n in nodes)-pause_height
                reopen(paused);paused=None
            for n,node in list(nodes.items()):
                send(node.event(lambda:node.work(t)))
            while q and q[0][0]<=t:
                _,_,s,d,z=heapq.heappop(q)
                stats["frame_events"]+=1;assert stats["frame_events"]<1000000
                if d==paused:stats["paused_drops"]+=1;continue
                m=f.receive(s,d,z,t)
                if m is None:continue
                node=nodes[d]
                send(node.event(lambda:node.delivery.receive(m)))
            if paused is None and all(x.local.planned() is None for x in nodes.values()) and not q and not f.buffers and not any(x.delivery.pending() for x in nodes.values()):break
        else:raise AssertionError(("I2c1 timeout",scenario,seed,dict(stats)))
        assert stats["frame_invalid"]==stats["proof_invalid"]==0
        assert stats["get_processed"]>0 and stats["object_verified"]>0 and stats["inv_resolved"]>0
        if scenario!="normal":assert stats["lost_frames"]>0
        if scenario=="multi_slot_heal":assert paused_once and stats["slots_while_paused"]>=3 and stats["paused_drops"]>0
        states=[x.local.states() for x in nodes.values()];assert all(x==states[0] for x in states)
        s=states[0];order=br["order"];bal,fee,ops,ok,reject=i1.oracle(order)
        for w,x in s.items():
            assert x["balance"]==bal[w] and x["fee"]==fee[w] and x["ops"]==ops[w] and not x["holds"]
            assert x["terminal"]=={str(j):("debit" if j in ok else "reject") for j in order if i1.batch.REQUESTS[j]["source"]==w}
            assert x["credits"]=={str(j):i1.batch.REQUESTS[j]["amount"] for j in ok if i1.batch.REQUESTS[j]["destination"]==w}
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==sum(old.INITIAL.values())
        slots=sum(x["height"] for x in s.values());assert slots==3*len(ok)+len(reject)
        counts=[sum(v) for v in zip(*(x.counts() for x in nodes.values()))]
        assert len(set(counts))==1,counts
        for n in list(nodes):
            saved=nodes[n].snapshot();stats.update(nodes[n].delivery.stats)
            nodes[n].close();reopen(n)
            assert nodes[n].snapshot()==saved and nodes[n].local.planned() is None and not nodes[n].delivery.pending()
        if scenario!="normal":assert stats["retries"]>0
        return dict(scenario=scenario,seed=seed,order=order,input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),finance_ticks=t,unique_messages=counts[0],**stats)
    finally:
        for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    frame_controls();rows=[]
    for scenario in SCENARIOS:
        for seed in range(2):
            with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed)
            rows.append(r);print("I2C1_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==6 and sum(r["new_cached"] for r in rows)>0
    assert all(r["input_hash"]=="fd049f0558c3fb1d414e7ce20ddf4a92f5525361ef720a02609e7973220dedd3" and r["state_hash"]=="bcc3b0b084206c1eb1a675a2493e9521dbd8b00b66f513e70f026af76e4a9afc" for r in rows)
    print("I2C1_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
