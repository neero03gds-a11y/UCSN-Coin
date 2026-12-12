#!/usr/bin/env python3
"""Integration I1: locally certified batch -> canonical wallet execution.
Reuses actual L2 batch and wallet replicas, RefVerifier and original transition.
One ordering phase followed by autonomous per-replica execution, not full M1.
Research crash/retained-message transport; no packet loss retry or production.
"""
import argparse,collections,heapq,json,random,tempfile
from pathlib import Path
import run_h3_l2_batch_agreement as batch
import run_h3_l2_wallet as old
from h3_l2_batch_agreement import verify_cert,batch_ids,batch_root,GENESIS
from h3_l2_canonical import Store,RefVerifier,request_ref,decision_ref
from h3_l2_replica import Replica,verify_certificate,signed,valid_wire
from h3_wallet_replica import encode,decode,digest,transition
from h3_message_adapter import fragment

DOMAIN="L2-I1-wallet-cert"
def command(state,r,kind,proof):
    return dict(wallet=state["wallet"],tx=r["tx"],kind=kind,amount=r["amount"],
                fee=0 if kind=="credit" else r["fee"],ops=0 if kind=="credit" else r["ops"],
                prev=state["root"],proof=proof)
def fee_policy(r):return batch.REQUESTS.get(r["tx"])==r

class Local:
    def __init__(self,node,path,batch_state):
        self.node=node;self.path=path
        self.store=Store(path/f"store{node}.sqlite")
        self.v=RefVerifier(old.ROSTER,old.KEYS,old.OWNERS,fee_policy,self.store)
        self.wallets={w:Replica(node,path/f"w{w}n{node}.sqlite",w,b,old.MEMBERS,old.KEYS,self.v) for w,b in old.INITIAL.items()}
        self.order=[];prev=GENESIS
        for e in range(1,batch_state["epoch"]+1):
            cert=batch_state["certs"][str(e)]
            assert cert["prev"]==prev and verify_cert(cert,old.MEMBERS,old.KEYS,batch.verify)
            ids=batch_ids(cert["value"],batch.verify)
            for ref,body in zip(ids,decode(cert["value"])):
                assert self.v.insert_request(body)==ref
                self.order.append(ref)
            prev=batch_root(prev,e,cert["value"],batch.verify)
        assert prev==batch_state["root"] and self.order==batch_state["done"]
        self.root=prev
        self.inbox=[];self.announced=set();self.stats=collections.Counter()
    def close(self):
        for r in self.wallets.values():r.close()
        self.store.close()
    def find_cert(self,w,tx,kind):
        r=self.wallets[w]
        for s in range(1,r.state()["height"]+1):
            c=r.certificate(s)
            if c["command"]["tx"]==tx and c["command"]["kind"]==kind:return c
        return None
    def planned(self):
        # Reconstruct progress from local durable wallet state and proofs.
        # No global sequence cursor or mutable remote wallet reads.
        for ref in self.order:
            r=self.v.request(ref);assert r is not None
            j=r["tx"];k=str(j);src,dst=r["source"],r["destination"]
            ss=self.wallets[src].state();ds=self.wallets[dst].state()
            terminal=ss["terminal"].get(k)
            if terminal=="reject":continue
            if terminal=="debit":
                if k in ds["credits"]:continue
                c=self.find_cert(src,j,"debit");assert c is not None
                dep=self.v.insert_decision(c);assert dep
                return dst,command(ds,r,"credit",dep)
            if k in ss["holds"]:
                c=self.find_cert(src,j,"hold");assert c is not None
                dep=self.v.insert_decision(c);assert dep
                return src,command(ss,r,"debit",dep)
            hold=command(ss,r,"hold",ref)
            if transition(ss,ss["height"]+1,hold,self.v) is not None:return src,hold
            reject=command(ss,r,"reject",ref)
            assert transition(ss,ss["height"]+1,reject,self.v) is not None
            return src,reject
        return None
    def announce(self):
        out=[]
        for w,r in self.wallets.items():
            for s in range(1,r.state()["height"]+1):
                c=r.certificate(s);assert c is not None
                ref=self.v.insert_decision(c);assert ref
                if ref in self.announced:continue
                self.announced.add(ref)
                out.extend(signed(old.KEYS,self.node,dict(protocol=DOMAIN,src=self.node,dst=d,kind="wallet_cert",cert=c))
                           for d in old.MEMBERS if d!=self.node)
                self.stats["announced"]+=1
        return out
    def ready(self,m):
        if m.get("kind")=="wallet_cert":
            c=m["cert"];r=self.wallets[c["wallet"]];s=c["slot"]
            if s<=r.state()["height"]:return True
            p=self.planned()
            return s==r.state()["height"]+1 and p is not None and p==(c["wallet"],c["command"])
        r=self.wallets[m["wallet"]];s=m["slot"];x=r.load()
        return str(s) in x["rounds"] or s<=x["state"]["height"]
    def process(self,m):
        if m.get("kind")=="wallet_cert":
            c=m["cert"];r=self.wallets[c["wallet"]]
            assert self.v.insert_decision(c)
            if r.catch_up(c):self.stats["network_catchup"]+=1
            else:self.stats["cert_replay"]+=1
            return []
        return self.wallets[m["wallet"]].receive(m)
    def receive(self,m):
        if m["dst"]!=self.node or not valid_wire(old.KEYS,old.MEMBERS,m):return []
        if m.get("kind")=="wallet_cert":
            if m.get("protocol")!=DOMAIN or not verify_certificate(m["cert"],old.MEMBERS,old.KEYS):return []
        elif m.get("wallet") not in self.wallets:return []
        if not self.ready(m):
            if m not in self.inbox:self.inbox.append(m)
            return []
        return self.process(m)
    def tick(self):
        out=self.announce();p=self.planned()
        if p:
            w,c=p;r=self.wallets[w];s=r.state()["height"]+1
            if str(s) not in r.load()["rounds"]:
                assert transition(r.state(),s,c,self.v) is not None
                out+=r.start(c);self.stats["starts"]+=1
        while True:
            ready=[m for m in self.inbox if self.ready(m)]
            if not ready:break
            self.inbox=[m for m in self.inbox if not self.ready(m)]
            for m in ready:out+=self.process(m)
        out+=self.announce()
        return out
    def states(self):return {w:r.state() for w,r in self.wallets.items()}

def oracle(order):
    balances=dict(old.INITIAL);fees=collections.Counter();ops=collections.Counter();ok=[];reject=[]
    for j in order:
        r=batch.REQUESTS[j];s,d=r["source"],r["destination"];total=r["amount"]+r["fee"]+r["ops"]
        if balances[s]<total:reject.append(j);continue
        balances[s]-=total;balances[d]+=r["amount"];fees[s]+=r["fee"];ops[s]+=r["ops"];ok.append(j)
    return balances,fees,ops,ok,reject

def run(path,scenario,seed):
    # Ordering runs with its original validated fixture. Read each node's
    # own committed certified batch chain, never inject a common order.
    b=batch.Fixture(path,seed,scenario)
    try:
        br=b.run();local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally:b.close()
    nodes={n:Local(n,path,x) for n,x in local_batch.items()}
    rng=random.Random(seed+1000);q=[];seq=0;stats=collections.Counter();t=0
    def send(msgs):
        nonlocal seq
        for m in msgs:
            s,d=m["src"],m["dst"]
            delay=0 if s==d else rng.randint(1,30 if scenario=="reorder" else 5)
            if s!=d and scenario=="isolated" and t<80:delay=max(delay,80-t+rng.randint(1,5))
            copies=2 if s!=d and scenario=="reorder" and rng.random()<.2 else 1
            for i in range(copies):
                seq+=1;heapq.heappush(q,(t+delay+3*i,seq,m))
                if s!=d:
                    stats["messages"]+=1;stats["fragment_bytes"]+=sum(map(len,fragment(m)))
                    if m.get("kind")=="wallet_cert":stats["proof_messages"]+=1
    try:
        for t in range(4000):
            for n,l in nodes.items():send(l.tick())
            while q and q[0][0]<=t:
                _,_,m=heapq.heappop(q);d=m["dst"];stats["events"]+=1
                assert stats["events"]<150000
                if d not in nodes:stats["dropped_dead"]+=1;continue
                send(nodes[d].receive(m))
            if all(l.planned() is None for l in nodes.values()) and not q and not any(l.inbox for l in nodes.values()):
                # Allow final certificates to be announced and drained.
                out=[]
                for l in nodes.values():out+=l.announce()
                if not out:break
                send(out)
        else:raise AssertionError(("finance timeout",scenario,seed))
        states=[l.states() for l in nodes.values()];assert all(x==states[0] for x in states)
        s=states[0];order=br["order"];bal,fee,ops,ok,reject=oracle(order)
        for w,x in s.items():
            assert x["balance"]==bal[w] and x["fee"]==fee[w] and x["ops"]==ops[w] and not x["holds"]
            assert x["terminal"]=={str(j):("debit" if j in ok else "reject") for j in order if batch.REQUESTS[j]["source"]==w}
            assert x["credits"]=={str(j):batch.REQUESTS[j]["amount"] for j in ok if batch.REQUESTS[j]["destination"]==w}
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==sum(old.INITIAL.values())
        slots=sum(x["height"] for x in s.values());assert slots==3*len(ok)+len(reject)
        for n,l in nodes.items():
            # Reopen actual durable databases; progress is reconstructed.
            saved=l.states()
            stats.update(l.stats);l.close();nodes[n]=Local(n,path,local_batch[n])
            assert nodes[n].states()==saved and nodes[n].planned() is None
            stats["final_reopens"]+=1
        return dict(scenario=scenario,seed=seed,order=order,batch_root=br["root"],
            input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),
            batch_ticks=br["drain"],finance_ticks=t,batch_bytes=br["fragment_bytes"],
            live=len(nodes),**stats)
    finally:
        for l in nodes.values():l.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in batch.SCENARIOS:
        for seed in range(4):
            with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed)
            rows.append(r);print("I1_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==28
    groups=collections.defaultdict(set)
    for r in rows:groups[tuple(r["order"])].add(r["state_hash"])
    assert all(len(v)==1 for v in groups.values())
    print("I1_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified wallet slots",sum(r["success"]+r["reject"] for r in rows),"terminal requests",flush=True)
if __name__=="__main__":main()
