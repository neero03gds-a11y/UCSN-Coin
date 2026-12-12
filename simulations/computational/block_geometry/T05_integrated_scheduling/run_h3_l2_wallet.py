"""Targeted L2 gate: actual H3 state transition and request/proof chain.
Event transport retains queued messages; no M1, no autonomous client recovery.
Each replica persists protocol snapshots and money in its own SQLite file.
"""
import argparse,collections,copy,heapq,json,random,tempfile,time
from pathlib import Path
from h3_wallet_replica import encode,decode,digest,initial_state,transition
from h3_transfer_proofs import request_proof,ProofVerifier
from h3_l2_replica import Replica,L2Verifier,verify_certificate,signed
from h3_message_adapter import fragment

MEMBERS=(0,1,2)
KEYS={n:f"l2-test-replica-{n}".encode() for n in MEMBERS}
OWNERS={w:f"l2-test-owner-{w}".encode() for w in (0,1,2)}
INITIAL={0:1000,1:0,2:0}
REQUESTS={0:dict(tx=0,source=0,destination=1,amount=800,fee=4,ops=1),
          1:dict(tx=1,source=0,destination=2,amount=600,fee=3,ops=1)}
ROSTER={w:MEMBERS for w in INITIAL}
def fee_policy(r):return REQUESTS.get(r["tx"])==r
def verifier():return L2Verifier(ROSTER,KEYS,OWNERS,fee_policy)
def cmd(state,j,kind,proof):
    r=REQUESTS[j]
    return dict(wallet=state["wallet"],tx=j,kind=kind,amount=r["amount"],
                fee=0 if kind=="credit" else r["fee"],ops=0 if kind=="credit" else r["ops"],
                prev=state["root"],proof=proof)
def proof_request(j):return request_proof(OWNERS[0],REQUESTS[j])
def p95(xs):return sorted(xs)[(95*len(xs)+99)//100-1]

class Fixture:
    def __init__(self,path,seed,scenario):
        self.path=path;self.rng=random.Random(seed);self.scenario=scenario
        self.nodes={};self.stats=collections.Counter();self.steps=[];self.reopened=False
        for w in INITIAL:
            for n in MEMBERS:self.nodes[w,n]=self.open(w,n)
    def open(self,w,n):return Replica(n,self.path/f"w{w}n{n}.sqlite",w,INITIAL[w],MEMBERS,KEYS,verifier())
    def close(self):
        for r in self.nodes.values():r.close()
    def unavailable(self,n,t):
        if self.scenario.startswith("crash"):return n==int(self.scenario[-1]) and t>=3
        return False
    def send(self,m):
        s,d=m["src"],m["dst"]
        delay=0 if s==d else self.rng.randint(1,5)
        if self.scenario=="reorder" and s!=d and self.t<80:delay=self.rng.randint(1,35)
        if s!=d and self.t<80 and (self.scenario=="isolated" or
            (self.scenario=="partition" and ((s==0)!=(d==0))) or
            (self.scenario.startswith("pause") and int(self.scenario[-1]) in (s,d))):
            delay=max(delay,80-self.t+self.rng.randint(1,5))
        self.enqueue(self.t+delay,m)
        if self.scenario=="reorder" and s!=d and self.rng.random()<.2:
            self.stats["duplicate_wire"]+=1
            self.enqueue(self.t+delay+self.rng.randint(1,9),m)
    def enqueue(self,t,m):
        self.seq+=1;heapq.heappush(self.q,(t,self.seq,m))
        if m["src"]!=m["dst"]:
            self.stats["messages"]+=1;self.stats["bytes"]+=len(encode(m))
            frames=fragment(m)
            self.stats["fragments"]+=len(frames);self.stats["fragment_bytes"]+=sum(map(len,frames))
    def slot(self,w,proposals):
        self.q=[];self.seq=0;self.t=0
        nodes={n:self.nodes[w,n] for n in MEMBERS};pre=nodes[0].state()
        assert all(r.state()==pre for r in nodes.values())
        s=pre["height"]+1
        for n in MEMBERS:
            for m in nodes[n].start(proposals[n]):self.send(m)
        decisions={};events=0
        while self.q:
            self.t,_,m=heapq.heappop(self.q);events+=1
            assert events<100000,"nontermination"
            d=m["dst"]
            if self.unavailable(d,self.t):
                self.stats["dropped"]+=1;continue
            if self.scenario=="restart" and not self.reopened and self.t>=4:
                nodes[1].close();nodes[1]=self.nodes[w,1]=self.open(w,1)
                self.reopened=True;self.stats["midround_reopen"]+=1
            self.stats["handled"]+=1
            for reply in nodes[d].receive(m):self.send(reply)
            if d not in decisions:
                cert=nodes[d].certificate(s)
                if cert is not None:
                    assert verify_certificate(cert,MEMBERS,KEYS)
                    decisions[d]=(self.t,cert)
                    assert len({encode(c["command"]) for _,c in decisions.values()})==1
        expected={n for n in MEMBERS if not self.unavailable(n,100000)}
        assert expected<=decisions.keys(),("live replica did not decide",w,s,self.scenario)
        first=min(t for t,c in decisions.values())
        if self.scenario=="isolated":assert first>=80
        if self.scenario.startswith(("pause","crash")):assert first<80
        _,cert=min(decisions.values(),key=lambda z:(z[0],z[1]["collector"]))
        assert transition(pre,s,cert["command"],verifier()) is not None
        # Certificate-based catch-up after the modeled failure ends. This
        # is explicitly driven by fixture, not an implemented recovery network.
        for n in MEMBERS:
            if n not in decisions:
                nodes[n].close();nodes[n]=self.nodes[w,n]=self.open(w,n)
                self.stats["fixture_catchup_bytes"]+=len(encode(cert))
                assert nodes[n].catch_up(cert)
            assert not nodes[n].catch_up(cert)
            # Duplicate previous decision cannot apply a second time.
        states=[r.state() for r in nodes.values()]
        assert states[0]==states[1]==states[2]
        assert states[0]==transition(pre,s,cert["command"],verifier())
        # Scoped proof, tampered signatures, duplicate signer, wrong phase,
        # changed slot/root/command and legacy-proof isolation.
        bads=[]
        for field,value in (("slot",s+1),("prev","bad"),("wallet",(w+1)%3),("rank",cert["rank"]+1),("collector",(cert["collector"]+1)%3)):
            b=copy.deepcopy(cert);b[field]=value;bads.append(b)
        b=copy.deepcopy(cert);b["responses"][1]=copy.deepcopy(b["responses"][0]);bads.append(b)
        b=copy.deepcopy(cert);b["responses"][0]["sig"]="0"*64;bads.append(b)
        b=copy.deepcopy(cert);b["command"]["amount"]+=1;bads.append(b)
        b=copy.deepcopy(cert);b["responses"][0]["phase"]="A";bads.append(b)
        for b in bads:
            assert not verify_certificate(b,MEMBERS,KEYS)
            assert not nodes[0].catch_up(b)
        legacy=ProofVerifier(ROSTER,KEYS,OWNERS,fee_policy)
        # Existing verifier rejects the new certificate domain rather than
        # pretending it has Paxos accept votes.
        assert legacy.certified(encode(cert).decode(),cert["command"]["kind"]) is None
        self.stats["invalid_proof_checks"]+=len(bads)
        self.steps.append(dict(wallet=w,slot=s,kind=cert["command"]["kind"],tx=cert["command"]["tx"],
                               first=first,last=max(decisions[n][0] for n in expected),deciders=len(decisions),
                               rank=max(c["rank"] for t,c in decisions.values()),root=states[0]["root"]))
        # Reopen every replica at slot boundary and verify durable state.
        for n in MEMBERS:
            nodes[n].close();nodes[n]=self.nodes[w,n]=self.open(w,n)
            assert nodes[n].state()==states[0]
            assert nodes[n].certificate(s)["command"]==cert["command"]
            self.stats["boundary_reopen"]+=1
        return cert
    def run(self):
        pre=self.nodes[0,0].state()
        a=cmd(pre,0,"hold",proof_request(0));b=cmd(pre,1,"hold",proof_request(1))
        cert=self.slot(0,(a,b,a))
        winner=cert["command"]["tx"];loser=1-winner
        state=self.nodes[0,0].state()
        assert transition(state,2,cmd(state,loser,"hold",proof_request(loser)),verifier()) is None
        assert transition(state,2,cmd(state,winner,"hold",proof_request(winner)),verifier()) is None
        reject=cmd(state,loser,"reject",proof_request(loser))
        debit=cmd(state,winner,"debit",encode(cert).decode())
        # Second slot also has valid competing commands: either debit or reject.
        second=self.slot(0,(reject,debit,reject))
        state=self.nodes[0,0].state()
        if second["command"]["kind"]=="debit":
            debit_cert=second
            c=cmd(state,loser,"reject",proof_request(loser));self.slot(0,(c,c,c))
        else:
            c=cmd(state,winner,"debit",encode(cert).decode());debit_cert=self.slot(0,(c,c,c))
        dest=REQUESTS[winner]["destination"]
        state=self.nodes[dest,0].state()
        c=cmd(state,winner,"credit",encode(debit_cert).decode())
        # Wrong destination/amount/tampered proof must not authorize credit.
        v=verifier()
        bad=dict(c,amount=c["amount"]+1);assert transition(state,1,bad,v) is None
        bad=dict(c,proof=encode(cert).decode());assert transition(state,1,bad,v) is None
        self.slot(dest,(c,c,c))
        states={w:self.nodes[w,0].state() for w in INITIAL}
        assert all(self.nodes[w,n].state()==states[w] for w in INITIAL for n in MEMBERS)
        src=states[0];r=REQUESTS[winner]
        assert src["terminal"]=={str(winner):"debit",str(loser):"reject"}
        assert not src["holds"] and src["balance"]==INITIAL[0]-r["amount"]-r["fee"]-r["ops"]
        assert states[dest]["credits"]=={str(winner):r["amount"]}
        assert src["fee"]==r["fee"] and src["ops"]==r["ops"]
        assert sum(s["balance"]+s["fee"]+s["ops"] for s in states.values())==sum(INITIAL.values())
        assert len(self.steps)==4
        if self.scenario=="restart":assert self.reopened
        return dict(winner=winner,state_hash=digest(states),balance=src["balance"],fee=src["fee"],ops=src["ops"],
                    steps=self.steps,**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    scenarios=["normal","crash0","crash1","crash2","pause0","pause1","pause2","reorder","partition","isolated","restart"]
    rows=[];start=time.process_time()
    for scenario in scenarios:
        for seed in range(8):
            with tempfile.TemporaryDirectory() as tmp:
                f=Fixture(Path(tmp),seed,scenario)
                try:r=f.run()
                finally:f.close()
            r.update(scenario=scenario,seed=seed,input_hash=digest([INITIAL,REQUESTS]))
            rows.append(r);print("L2_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==88 and len({r["input_hash"] for r in rows})==1
    # Conflict ordering may choose either legitimate winner; require equal
    # roots for identical ordered command/proof input only, not across schedules.
    summary={}
    for s in scenarios:
        rs=[r for r in rows if r["scenario"]==s]
        summary[s]=dict(cases=len(rs),slots=sum(len(r["steps"]) for r in rs),
                        p95_first_tick=p95([x["first"] for r in rs for x in r["steps"]]),
                        messages=sum(r.get("messages",0) for r in rs),
                        fragment_bytes=sum(r.get("fragment_bytes",0) for r in rs),
                        proof_negative_checks=sum(r["invalid_proof_checks"] for r in rs),
                        winners=dict(collections.Counter(r["winner"] for r in rs)))
    print("L2_SUMMARY",json.dumps(summary,sort_keys=True),flush=True)
    print("L2_PASS",len(rows),"financial scenarios",sum(len(r["steps"]) for r in rows),"certified slots",round(time.process_time()-start,3),"host CPU seconds",flush=True)
if __name__=="__main__":main()
