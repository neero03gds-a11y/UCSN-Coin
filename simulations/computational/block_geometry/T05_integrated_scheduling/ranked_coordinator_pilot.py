"""Focused performance-ranked coordinator selection, same persistent acceptors.
Scores are past synthetic service probes, not future load or voting weight.
No production election, M1 transport integration or physical benchmark.
"""
import argparse,heapq,json,random,tempfile
from collections import Counter
from pathlib import Path
from replicated_decision_pilot import Trial,Node,enc,digest,GENESIS,ROOT

class RankedTrial(Trial):
    def __init__(self,seed,policy,scenario):
        super().__init__(seed,3,"loss" if scenario=="loss" else "normal")
        self.policy=policy;self.profile=scenario
        self.busy=[0]*3
        self.score=[None]*3
        self.primary=None;self.rank_changes=0
        self.probe_count=0;self.latencies=[]
        self.offline_until={}
        self.primary_counts=Counter()
        self.owner_counts=Counter()
    def speed(self,n,t):
        # Synthetic service ticks per unit; load shift penalizes initially
        # fastest node after the first twelve certified commands.
        base=(5,3,1)[n]
        if self.profile=="shift" and self.s>12:
            base=(2,1,7)[n]
        return base
    def measure(self):
        # A local service benchmark of the coordinator's CPU/IO workload,
        # with small seed-dependent observation noise. Only observed now.
        # Probe cost is charged to the node's queue before selection.
        end=self.t
        samples=[]
        for n in range(3):
            start=max(self.t,self.busy[n])
            duration=3*self.speed(n,self.t)+(self.seed+n+self.s)%2
            finish=start+duration
            self.busy[n]=finish
            end=max(end,finish)
            samples.append(finish-self.t)
        self.t=end
        for n,x in enumerate(samples):
            self.score[n]=float(x) if self.score[n] is None else .6*x+.4*self.score[n]
        self.probe_count+=3
    def order(self):
        if self.policy=="fixed":return [0,1,2]
        return sorted(range(3),key=lambda n:(self.score[n],n))
    def send(self,src,dst,kind,*args,loss=True):
        self.stats["messages"]+=1
        self.stats["bytes"]+=len(enc([src,dst,kind,args]))
        # Common, message-keyed loss/delay across policies, independent of
        # the order in which the random generator is queried.
        key=enc([self.seed,src,dst,kind,args])
        import hashlib
        h=int.from_bytes(hashlib.sha256(key).digest()[:8],"big")
        if loss and self.profile=="loss" and h%100<12:
            self.stats["lost"]+=1;return
        self.seq+=1
        heapq.heappush(self.q,(self.t+1+h%3,self.seq,False,src,dst,kind,args))
    def events(self,until,stop_slot=None):
        while self.q and self.q[0][0]<=until:
            self.t,_,ready,src,dst,kind,args=heapq.heappop(self.q)
            if self.t<self.offline_until.get(dst,0):
                self.stats["offline_drops"]+=1;continue
            if not ready:
                # Coordination (collect promises/votes) and replica work
                # compete for the same per-node service queue.
                work=2 if kind in ("promise","vote") else 1
                finish=max(self.t,self.busy[dst])+work*self.speed(dst,self.t)
                self.busy[dst]=finish;self.seq+=1
                heapq.heappush(self.q,(finish,self.seq,True,src,dst,kind,args))
                continue
            self.dispatch(src,dst,kind,args)
            if stop_slot is not None and stop_slot in self.decisions:return True
        self.t=until
        return stop_slot in self.decisions if stop_slot is not None else False
    def drain(self):
        while self.q:self.events(self.q[0][0])
    def run(self,count=24):
        for ident in range(count):
            self.s=ident+1;self.props={}
            born=self.t
            # Re-evaluate only on every fourth slot; no leader switching
            # for minor instantaneous changes. Both arms pay probe cost.
            if ident%4==0:self.measure()
            ranking=self.order();leader=ranking[0]
            if self.primary is not None and leader!=self.primary:self.rank_changes+=1
            self.primary=leader;self.primary_counts[leader]+=1
            # Same exogenous actor outage in all arms, independent of leader.
            if self.profile=="outage" and ident%6==2:
                self.offline_until[2]=self.t+90
                self.stats["outages"]+=1
            v=self.command(ident,self.nodes[1].get("root"))
            self.propose(leader,v);self.owner_counts[leader]+=1
            for attempt in range(16):
                if self.events(self.t+60,stop_slot=self.s):break
                # A lower-ranked candidate coordinates only on timeout.
                candidate=ranking[(attempt+1)%3]
                if self.t<self.offline_until.get(candidate,0):
                    candidate=next(n for n in ranking if self.t>=self.offline_until.get(n,0))
                self.propose(candidate,v);self.owner_counts[candidate]+=1
                self.stats["takeovers"]+=1
            else:raise AssertionError("unresolved")
            self.latencies.append(self.t-born)
            b,chosen,cert=self.decisions[self.s];assert chosen==v
            self.drain()
            # Catch-up barrier mirrors the focused original pilot; if a
            # replica is unavailable, wait until it returns, then catch up.
            self.t=max(self.t,max(self.offline_until.values(),default=0))
            for n in range(3):
                if self.nodes[n].get("height")<self.s:
                    self.send(leader,n,"commit",self.s,b,chosen,cert,loss=False)
                    self.stats["catchup_messages"]+=1
            self.drain()
            assert self.nodes[0].state()==self.nodes[1].state()==self.nodes[2].state()
        end=self.nodes[1].state();assert end[0]==count and len(set(end[3]))==count
        expected=GENESIS[:]
        for ident in range(count):
            _,w,d,a,_=self.command(ident,ROOT);expected[w]-=a;expected[d]+=a
        assert end[2]==expected
        for n in self.nodes:n.close()
        self.tmp.cleanup()
        return dict(seed=self.seed,policy=self.policy,profile=self.profile,decided=count,ticks=self.t,
            p95=sorted(self.latencies)[(95*count+99)//100-1],mean=sum(self.latencies)/count,
            state_hash=digest(end),balance_hash=digest(end[2]),probes=self.probe_count,
            primary_counts=dict(sorted(self.primary_counts.items())),coordinator_attempts=dict(sorted(self.owner_counts.items())),
            rank_changes=self.rank_changes,**{k:self.stats[k] for k in ("messages","bytes","lost","offline_drops","takeovers","outages","catchup_messages","stale_or_invalid")})

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for seed in (401,402,403):
        for profile in ("stable","shift","outage","loss"):
            matched=None
            for policy in ("fixed","ranked"):
                r=RankedTrial(seed,policy,profile).run()
                assert r==RankedTrial(seed,policy,profile).run()
                if matched is None:matched=r["state_hash"]
                assert r["state_hash"]==matched
                if policy=="ranked" and profile=="stable":assert r["primary_counts"]=={2:24}
                if policy=="ranked" and profile=="shift":assert r["rank_changes"]>0
                rows.append(r);print(json.dumps(r),flush=True)
    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    print("PASS",len(rows),"performance-ranked coordinator cases with exact repeats",flush=True)
if __name__=="__main__":main()
