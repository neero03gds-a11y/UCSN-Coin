#!/usr/bin/env python3
"""Autonomous ordering fixture: real signed client objects, local timers,
R/A/B agreement, certificate gossip and persistent multi-epoch node crash.
No fee-priority choice, financial execution, network retry or M1 evidence.
"""
import argparse,collections,copy,heapq,json,random,tempfile
from pathlib import Path
from h3_wallet_replica import encode,decode,digest
from h3_transfer_proofs import ProofVerifier,request_proof
from h3_l2_canonical import request_ref
from h3_l2_batch_agreement import Node,verify_cert,batch_ids,batch_root,GENESIS,EPOCHS
from h3_message_adapter import fragment
import run_h3_l2_wallet as old

REQUESTS=dict(old.REQUESTS)
for j in range(2,6):
    REQUESTS[j]=dict(tx=j,source=j%3,destination=(j+1)%3,amount=1+j,fee=0,ops=0)
PROOFS={j:decode(request_proof(old.OWNERS[r["source"]],r)) for j,r in REQUESTS.items()}
REFS={j:request_ref(r) for j,r in REQUESTS.items()}
REV={v:k for k,v in REFS.items()}
V=ProofVerifier(old.ROSTER,old.KEYS,old.OWNERS,lambda r:REQUESTS.get(r["tx"])==r)
def verify(body):
    try:return V.request(encode(body).decode())
    except (KeyError,ValueError,TypeError,AttributeError):return None
ARRIVALS=((0,0,(0,1)),(1,1,(1,2)),(125,2,(0,2)),(127,3,(1,2)),(130,4,(0,1)),(175,5,(0,2)))
SCENARIOS=("normal","crash0","crash1","crash2","isolated","reorder","restart")
class Fixture:
    def __init__(self,path,seed,scenario):
        self.path=path;self.rng=random.Random(seed);self.scenario=scenario
        self.nodes={n:self.open(n) for n in old.MEMBERS};self.stats=collections.Counter()
        self.q=[];self.seq=0;self.t=0;self.reopened=False;self.first={}
    def open(self,n):return Node(n,self.path/f"batch{n}.sqlite",old.MEMBERS,old.KEYS,verify)
    def close(self):
        for n in self.nodes.values():n.close()
    def active(self,n):
        return not (self.scenario.startswith("crash") and n==int(self.scenario[-1]))
    def send(self,m):
        a,b=m["src"],m["dst"]
        delay=0 if a==b else self.rng.randint(1,5)
        if a!=b and self.scenario=="reorder":delay=self.rng.randint(1,30)
        if a!=b and self.scenario=="isolated" and self.t<80:delay=max(delay,80-self.t+self.rng.randint(1,5))
        self.enqueue(self.t+delay,m)
        if a!=b and self.scenario=="reorder" and self.rng.random()<.20:
            self.stats["duplicate_wire"]+=1;self.enqueue(self.t+delay+self.rng.randint(1,8),m)
    def enqueue(self,t,m):
        self.seq+=1;heapq.heappush(self.q,(t,self.seq,m))
        if m["src"]!=m["dst"]:
            self.stats["messages"]+=1;self.stats["bytes"]+=len(encode(m))
            self.stats["fragment_bytes"]+=sum(map(len,fragment(m)))
            self.stats[m["kind"]+"_messages"]+=1
    def output(self,msgs):
        for m in msgs:self.send(m)
    def run(self):
        live=[n for n in old.MEMBERS if self.active(n)]
        for t in range(2000):
            self.t=t
            for born,j,targets in ARRIVALS:
                if born==t:
                    for n in targets:
                        if self.active(n):self.output(self.nodes[n].ingest(PROOFS[j]))
                        else:self.stats["client_unavailable"]+=1
            if self.scenario=="restart" and t==24:
                before=self.nodes[1].load();self.nodes[1].close();self.nodes[1]=self.open(1)
                assert self.nodes[1].load()==before;self.reopened=True
            for n in live:self.output(self.nodes[n].tick(t))
            while self.q and self.q[0][0]<=t:
                _,_,m=heapq.heappop(self.q);n=m["dst"]
                self.stats["events"]+=1;assert self.stats["events"]<150000
                if not self.active(n):self.stats["dropped"]+=1;continue
                self.output(self.nodes[n].receive(m))
            for n in live:
                x=self.nodes[n].load()
                for e in range(1,x["epoch"]+1):self.first.setdefault(e,t)
            if t>=175 and all(self.nodes[n].load()["epoch"]==EPOCHS for n in live) and not self.q:break
        else:raise AssertionError(("ordering timeout",self.scenario))
        states={n:self.nodes[n].load() for n in live}
        exemplar=states[live[0]];steps=[];prev=GENESIS
        assert set(exemplar["done"])==set(REFS.values()) and len(exemplar["done"])==len(REFS)
        for n,x in states.items():
            assert x["epoch"]==EPOCHS and x["root"]==exemplar["root"] and x["done"]==exemplar["done"]
            assert not x["pending"] and not x["deferred"]
        for e in range(1,EPOCHS+1):
            c=exemplar["certs"][str(e)]
            ids=batch_ids(c["value"],verify);assert ids is not None
            assert c["prev"]==prev;prev=batch_root(prev,e,c["value"],verify)
            assert all(x["certs"][str(e)]["value"]==c["value"] for x in states.values())
            assert all(verify_cert(x["certs"][str(e)],old.MEMBERS,old.KEYS,verify) for x in states.values())
            for field,value in (("epoch",EPOCHS+1),("prev","bad"),("rank",c["rank"]+1),("collector",(c["collector"]+1)%3)):
                bad=dict(c,**{field:value});assert not verify_cert(bad,old.MEMBERS,old.KEYS,verify)
            bad=copy.deepcopy(c);bad["responses"][1]=copy.deepcopy(bad["responses"][0]);assert not verify_cert(bad,old.MEMBERS,old.KEYS,verify)
            bad=copy.deepcopy(c);bad["responses"][0]["sig"]="0"*64;assert not verify_cert(bad,old.MEMBERS,old.KEYS,verify)
            self.stats["negative_cert"]+=6
            # Replayed certificate through authenticated peer envelope:
            # no second admission or additional state transition.
            for n in live:
                before=self.nodes[n].load()
                p=self.nodes[live[0]].packet(n,"cert",cert=c)
                assert self.nodes[n].receive(p)==[] and self.nodes[n].load()==before
                self.stats["cert_replays"]+=1
            steps.append(dict(epoch=e,txs=[REV[i] for i in ids],root=prev,tick=self.first[e],rank=c["rank"]))
        assert prev==exemplar["root"]
        assert set(steps[0]["txs"])<= {0,1}
        assert set(j for st in steps[1:] for j in st["txs"])>={2,3,4,5}
        if self.scenario=="isolated":assert self.first[1]>=80
        if self.scenario=="restart":assert self.reopened
        if len(live)==2:
            dead=next(n for n in old.MEMBERS if n not in live)
            assert self.nodes[dead].load()["epoch"]==0
        # Original client signature checks and durable final reopen.
        for n in live:
            before=self.nodes[n].load()
            bad=copy.deepcopy(PROOFS[0]);bad["request"]["amount"]+=1
            assert self.nodes[n].ingest(bad)==[] and self.nodes[n].load()==before
            self.nodes[n].close();self.nodes[n]=self.open(n)
            assert self.nodes[n].load()==before;self.stats["final_reopens"]+=1
        return dict(scenario=self.scenario,live=len(live),root=prev,steps=steps,order=[REV[i] for i in exemplar["done"]],
            input_hash=digest([REQUESTS,ARRIVALS]),drain=t,**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in SCENARIOS:
        for seed in range(8):
            with tempfile.TemporaryDirectory() as tmp:
                f=Fixture(Path(tmp),seed,scenario)
                try:r=f.run()
                finally:f.close()
            r["seed"]=seed;rows.append(r);print("L2_BATCH_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==56 and len({r["input_hash"] for r in rows})==1
    for scenario in SCENARIOS:
        rs=[r for r in rows if r["scenario"]==scenario]
        print("L2_BATCH_SUMMARY",json.dumps(dict(scenario=scenario,cases=len(rs),
            roots=len({r["root"] for r in rs}),orders=len({tuple(r["order"]) for r in rs}),
            first_p95=old.p95([r["steps"][0]["tick"] for r in rs]),
            drain_p95=old.p95([r["drain"] for r in rs]),
            bytes=sum(r["fragment_bytes"] for r in rs))),flush=True)
    print("L2_BATCH_PASS",len(rows),"cases",sum(len(r["steps"]) for r in rows),"certified batches",sum(len(r["order"]) for r in rows),"unique request admissions",flush=True)
if __name__=="__main__":main()
