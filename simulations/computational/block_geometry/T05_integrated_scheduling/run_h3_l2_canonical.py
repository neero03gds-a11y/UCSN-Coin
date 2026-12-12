#!/usr/bin/env python3
"""Canonical L2 reference gate; actual R/A/B and H3 financial transition.
A sealed ordered batch is an explicit trusted fixture input. Object delivery
and slot start are fixture-driven. No claim of autonomous common ordering.
"""
import argparse,copy,heapq,itertools,json,random,tempfile
from pathlib import Path
from h3_wallet_replica import encode,decode,digest,transition
from h3_transfer_proofs import request_proof
from h3_l2_replica import Replica,verify_certificate
from h3_l2_canonical import Store,RefVerifier,SealedOrder,request_ref,decision_ref
import run_h3_l2_wallet as old

# Same economic rules and signed original competing requests, plus a valid
# independent late request used solely for batch admission controls.
REQUESTS=dict(old.REQUESTS)
REQUESTS[2]=dict(tx=2,source=1,destination=2,amount=1,fee=0,ops=0)
def fee_policy(r):return REQUESTS.get(r["tx"])==r
def obj(j):return decode(request_proof(old.OWNERS[REQUESTS[j]["source"]],REQUESTS[j]))

class Harness(old.Fixture):
    def __init__(self,path,seed,scenario,order):
        self.stores={};self.order=order
        super().__init__(path,seed,scenario)
    def open(self,w,n):
        if (w,n) not in self.stores:self.stores[w,n]=Store(self.path/f"ref{w}-{n}.sqlite")
        v=RefVerifier(old.ROSTER,old.KEYS,old.OWNERS,fee_policy,self.stores[w,n])
        return Replica(n,self.path/f"w{w}n{n}.sqlite",w,old.INITIAL[w],old.MEMBERS,old.KEYS,v)
    def close(self):
        super().close()
        for store in self.stores.values():store.close()
    def prepare_batch(self):
        ordered=tuple(request_ref(REQUESTS[j]) for j in self.order)
        for (w,n),r in self.nodes.items():
            v=r.authorize
            b=SealedOrder(ordered)
            order=(0,1) if n%2==0 else (1,0)
            first,second=order
            ref=request_ref(REQUESTS[first])
            assert v.request(ref) is None and not b.receive(ref,v.request)
            assert v.insert_request(obj(first))==ref and b.receive(ref,v.request)
            assert b.ready() is None
            self.stats["missing_batch_blocks"]+=1
            late=v.insert_request(obj(2))
            assert late and not b.receive(late,v.request) and late in b.late
            assert b.ready() is None
            self.stats["late_deferred"]+=1
            ref2=request_ref(REQUESTS[second])
            assert v.insert_request(obj(second))==ref2 and b.receive(ref2,v.request)
            assert b.receive(ref,v.request) # repeated delivery
            assert b.ready()==ordered
            bad=obj(first);bad["request"]["amount"]+=1
            assert v.insert_request(bad) is None
        return ordered
    def slot_ref(self,w,c):
        self.q=[];self.seq=0;self.t=0
        nodes={n:self.nodes[w,n] for n in old.MEMBERS};pre=nodes[0].state()
        assert all(r.state()==pre for r in nodes.values())
        s=pre["height"]+1
        for n,r in nodes.items():
            assert transition(pre,s,c,r.authorize) is not None
            for m in r.start(c):self.send(m)
        decisions={};events=0
        while self.q:
            self.t,_,m=heapq.heappop(self.q);events+=1
            assert events<100000
            d=m["dst"]
            if self.unavailable(d,self.t):
                self.stats["dropped"]+=1;continue
            if self.scenario=="restart" and not self.reopened and self.t>=4:
                nodes[1].close();self.stores[w,1].close();del self.stores[w,1]
                nodes[1]=self.nodes[w,1]=self.open(w,1)
                self.reopened=True;self.stats["midround_reopen"]+=1
            self.stats["handled"]+=1
            for reply in nodes[d].receive(m):self.send(reply)
            if d not in decisions:
                cert=nodes[d].certificate(s)
                if cert is not None:
                    assert cert["command"]==c and verify_certificate(cert,old.MEMBERS,old.KEYS)
                    decisions[d]=(self.t,cert)
        expected={n for n in old.MEMBERS if not self.unavailable(n,100000)}
        assert expected<=decisions.keys()
        first=min(t for t,_ in decisions.values())
        if self.scenario=="isolated":assert first>=80
        if self.scenario.startswith(("pause","crash")):assert first<80
        witnesses=[cert for t,cert in decisions.values()]
        refs={decision_ref(cert) for cert in witnesses}
        assert len(refs)==1
        ref=refs.pop()
        assert len({digest(cert) for cert in witnesses})>=2
        # Each local wallet store receives a different genuine certificate
        # where available. No copied remote database or synthesized signatures.
        for n,r in nodes.items():
            cert=decisions[n][1] if n in decisions else witnesses[n%len(witnesses)]
            if n not in decisions:
                self.stats["fixture_catchup_bytes"]+=len(encode(cert))
                assert r.catch_up(cert)
            assert not r.catch_up(cert)
            assert r.state()==transition(pre,s,c,r.authorize)
        for (ww,n),r in self.nodes.items():
            v=r.authorize;cert=witnesses[n%len(witnesses)]
            assert v.insert_decision(cert)==ref
            # Explicit fixture object supply: count bytes but no physical
            # hop service, not a proof dissemination implementation.
            self.stats["fixture_object_bytes"]+=len(encode(cert))
            assert v.certified(ref,c["kind"])==c
            assert v.certified(ref,"credit" if c["kind"]!="credit" else "debit") is None
            tampered=copy.deepcopy(cert);tampered["responses"][0]["sig"]="0"*64
            assert v.insert_decision(tampered) is None
            assert v.certified("l2ref:v1:"+"0"*64,c["kind"]) is None
            self.stats["proof_negative_checks"]+=3
        # Independently check alternate valid witnesses share identity but
        # cannot introduce a second operation.
        a=nodes[0].authorize
        for cert in witnesses:assert a.insert_decision(cert)==ref
        assert a.store.count(ref)>=2
        states=[r.state() for r in nodes.values()];assert states[0]==states[1]==states[2]
        self.steps.append(dict(wallet=w,slot=s,kind=c["kind"],tx=c["tx"],first=first,
            deciders=len(decisions),witnesses=len(witnesses),ref=ref,root=states[0]["root"]))
        for n,r in nodes.items():
            r.close();self.stores[w,n].close();del self.stores[w,n]
            nodes[n]=self.nodes[w,n]=self.open(w,n)
            assert nodes[n].state()==states[0]
            assert nodes[n].authorize.certified(ref,c["kind"])==c
            self.stats["boundary_reopen"]+=1
        return ref
    def run(self):
        ordered=self.prepare_batch()
        winner,loser=self.order
        state=self.nodes[0,0].state()
        c=old.cmd(state,winner,"hold",ordered[0]);hold=self.slot_ref(0,c)
        state=self.nodes[0,0].state();v=self.nodes[0,0].authorize
        assert transition(state,2,old.cmd(state,loser,"hold",ordered[1]),v) is None
        assert transition(state,2,old.cmd(state,winner,"hold",ordered[0]),v) is None
        # Fixed causal order in this fixture; not a new economic priority.
        debit=self.slot_ref(0,old.cmd(state,winner,"debit",hold))
        state=self.nodes[0,0].state()
        self.slot_ref(0,old.cmd(state,loser,"reject",ordered[1]))
        dest=REQUESTS[winner]["destination"];state=self.nodes[dest,0].state()
        c=old.cmd(state,winner,"credit",debit);v=self.nodes[dest,0].authorize
        assert transition(state,1,dict(c,proof=hold),v) is None
        assert transition(state,1,dict(c,amount=c["amount"]+1),v) is None
        self.slot_ref(dest,c)
        states={w:self.nodes[w,0].state() for w in old.INITIAL}
        assert all(self.nodes[w,n].state()==states[w] for w in old.INITIAL for n in old.MEMBERS)
        src=states[0];r=REQUESTS[winner]
        assert src["terminal"]=={str(winner):"debit",str(loser):"reject"} and not src["holds"]
        assert src["balance"]==old.INITIAL[0]-r["amount"]-r["fee"]-r["ops"]
        assert states[dest]["credits"]=={str(winner):r["amount"]}
        assert src["fee"]==r["fee"] and src["ops"]==r["ops"]
        assert sum(s["balance"]+s["fee"]+s["ops"] for s in states.values())==sum(old.INITIAL.values())
        if self.scenario=="restart":assert self.reopened
        return dict(order=list(self.order),winner=winner,state_hash=digest(states),
                    balance=src["balance"],fee=src["fee"],ops=src["ops"],steps=self.steps,**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    scenarios=["normal","crash0","crash1","crash2","pause0","pause1","pause2","reorder","partition","isolated","restart"]
    rows=[]
    for order in ((0,1),(1,0)):
        for scenario in scenarios:
            for seed in range(8):
                with tempfile.TemporaryDirectory() as tmp:
                    f=Harness(Path(tmp),seed,scenario,order)
                    try:r=f.run()
                    finally:f.close()
                r.update(scenario=scenario,seed=seed,input_hash=digest([old.INITIAL,REQUESTS,order]))
                rows.append(r);print("L2_REF_ROW",json.dumps(r,sort_keys=True),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        group=[r for r in rows if r["order"]==list(order)]
        assert len(group)==88 and len({r["input_hash"] for r in group})==1
        assert len({r["state_hash"] for r in group})==1
        assert len({tuple(x["ref"] for x in r["steps"]) for r in group})==1
    assert len(rows)==176 and len({r["state_hash"] for r in rows})==2
    for order in ((0,1),(1,0)):
        for scenario in scenarios:
            rs=[r for r in rows if r["order"]==list(order) and r["scenario"]==scenario]
            print("L2_REF_SUMMARY",json.dumps(dict(order=order,scenario=scenario,cases=len(rs),
                state_hash=rs[0]["state_hash"],p95=old.p95([x["first"] for r in rs for x in r["steps"]]),
                fragment_bytes=sum(r.get("fragment_bytes",0) for r in rs),
                fixture_object_bytes=sum(r["fixture_object_bytes"] for r in rs),
                messages=sum(r.get("messages",0) for r in rs))),flush=True)
    print("L2_REF_PASS",len(rows),"sealed-order cases",sum(len(r["steps"]) for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
