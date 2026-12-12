#!/usr/bin/env python3
"""Premium transport resource budget research; no actual currency or ledger
priority. Shared endpoint ports/CPU, optional existing faster corridors.
All tariff units and latencies are synthetic; no production fee choice.
"""
import argparse,collections,heapq,json,math,random
from pathlib import Path
import run_h3_gps_traffic as old

MODES=("neutral","queue_priority","budget_shared","budget_protected")
SCENARIOS=("steady","congestion","pause","fast_congestion")
SHARES=(10,30,60)
SEEDS=range(6)
SOURCES=(0,1,2,3);NORMAL=(4,5,6);FAST=(9,10);DEST=(7,8)
GATES=NORMAL+FAST
HORIZON=240;CPU=24;DATA=1024;ACK=128
TARIFF={4:0,5:0,6:0,9:1,10:2} # each actual hop; four hops total
LATENCY={4:3,5:3,6:3,9:1,10:0}
BASEPORT={**{s:4096 for s in SOURCES},**{g:4096 for g in NORMAL},9:2048,10:3072,7:6144,8:6144}
EDGE=4096
def workload(seed,share):
    rng=random.Random(seed+8000);rows=[]
    for j,t,s,d in old.workload(seed):
        if t>=HORIZON:break
        cap=rng.choice((2,4,8)) if rng.randrange(100)<share else 0
        rows.append((j,t,s,d,cap))
    return rows

class Model:
    def __init__(self,mode,scenario,rows):
        self.mode=mode;self.scenario=scenario;self.rows=rows
        self.t=0;self.seq=0;self.events=[];self.cpu=collections.defaultdict(list)
        self.q=collections.defaultdict(collections.deque)
        self.stats=collections.Counter();self.own={};self.recent={}
        self.delivered={};self.acked=set();self.spent=collections.Counter()
        self.reserved={};self.routes={}
        self.byid={r[0]:r for r in rows}
    def port(self,n):
        cap=BASEPORT[n]
        if self.scenario=="congestion" and n==5 and 55<=self.t<165:return cap//4
        if self.scenario=="pause" and n==5 and 55<=self.t<145:return 0
        if self.scenario=="fast_congestion" and n in FAST and 55<=self.t<165:return cap//4
        return cap
    def serial(self):
        self.seq+=1;return self.seq
    def priority(self,j):
        premium=self.byid[j][4]>0
        if self.mode=="queue_priority":return int(not premium)
        if self.mode=="budget_protected":return int(premium)
        return 0
    def submit(self,n,p):
        # Shared per-node CPU, including extra route search on budget arms.
        j,stage,g=p
        cost=1+(stage==0)+(stage==0 and self.mode.startswith("budget") and self.byid[j][4]>0)
        heapq.heappush(self.cpu[n],(self.priority(j),self.serial(),cost,p))
    def choose(self,j):
        _,_,s,d,cap=self.byid[j]
        candidates=list(NORMAL)
        if self.mode.startswith("budget"):
            candidates += [g for g in FAST if 4*TARIFF[g]<=cap]
        scores={}
        for g in candidates:
            own=self.own.get((s,d,g))
            recent=own[1] if own and self.t-own[0]<32 else 4+2*LATENCY[g]
            q=sum(len(self.q[s,g,k]) for k in (0,1))*DATA/BASEPORT[g]
            last,count=self.recent.get((s,d,g),(self.t,0.))
            freq=count*.90**(self.t-last)
            tie=((j*2654435761+g*2246822519)&65535)/65536
            scores[g]=q+recent*.35+tie*.65+min(1.,freq*.12)
        best_normal=min(NORMAL,key=lambda g:(scores[g],g))
        best=min(candidates,key=lambda g:(scores[g]+.15*4*TARIFF[g],g))
        # Optional premium only when estimated gain justifies extra service;
        # never spend just because a maximum budget was authorized.
        if best in FAST and scores[best]+.15*4*TARIFF[best]+.5>=scores[best_normal]:
            best=best_normal
        last,count=self.recent.get((s,d,best),(self.t,0.))
        self.recent[s,d,best]=(self.t,count*.90**(self.t-last)+1)
        self.routes[j]=best;self.reserved[j]=4*TARIFF[best]
        assert self.reserved[j]<=cap
        self.stats["route_"+str(best)]+=1
        return best
    def wire(self,a,b,p):
        j,stage,g=p;size=DATA if stage in (1,2) else ACK
        self.q[a,b,self.priority(j)].append((self.serial(),p,size))
    def apply(self,n,p):
        j,stage,g=p;_,born,s,d,cap=self.byid[j]
        if stage==0:
            assert n==s;g=self.choose(j);self.wire(s,g,(j,1,g))
        elif stage==1:
            assert n==g;self.wire(g,d,(j,2,g))
        elif stage==2:
            assert n==d and j not in self.delivered
            self.delivered[j]=self.t;self.wire(d,g,(j,3,g))
        elif stage==3:
            assert n==g;self.wire(g,s,(j,4,g))
        else:
            assert n==s and j in self.delivered and j not in self.acked
            self.acked.add(j);k=s,d,g;prev=self.own.get(k)
            self.own[k]=(self.t,old.ewma(prev[1] if prev else None,self.delivered[j]-born))
    def tick(self):
        while self.events and self.events[0][0]<=self.t:
            _,_,n,p=heapq.heappop(self.events);self.submit(n,p)
        for n in sorted(self.cpu):
            if self.port(n)==0:continue
            budget=CPU;q=self.cpu[n]
            while q and budget:
                rank,seq,cost,p=heapq.heappop(q)
                used=min(budget,cost);budget-=used;self.stats["cpu"]+=used
                if used<cost:
                    heapq.heappush(q,(rank,seq,cost-used,p));break
                self.apply(n,p)
        incoming=collections.Counter();outgoing=collections.Counter();edge_used=collections.Counter()
        # Globally iterate FIFO heads, but each actual resource is limited.
        # This is a deterministic scheduler fixture, not a routing oracle.
        # Priority ordering is local-resource class scheduling, not consensus.
        eligible=[]
        for (a,b,rank),q in self.q.items():
            if q:heapq.heappush(eligible,(rank,q[0][0],a,b))
        while eligible:
            rank,seq,a,b=heapq.heappop(eligible);q=self.q[a,b,rank]
            if not q:continue
            _,p,size=q[0];j,stage,g=p
            if min(EDGE-edge_used[a,b],self.port(a)-outgoing[a],self.port(b)-incoming[b])<size:continue
            q.popleft();outgoing[a]+=size;incoming[b]+=size;edge_used[a,b]+=size
            self.stats["hop_bytes"]+=size;self.stats["hops"]+=1
            if g in FAST:
                self.spent[j]+=TARIFF[g];self.stats["premium_hop_bytes"]+=size
                assert self.spent[j]<=self.reserved[j]<=self.byid[j][4]
            heapq.heappush(self.events,(self.t+1+LATENCY[g],self.serial(),b,p))
            if q:heapq.heappush(eligible,(rank,q[0][0],a,b))
        assert all(v<=self.port(n) for n,v in incoming.items())
        assert all(v<=self.port(n) for n,v in outgoing.items())
        assert all(v<=EDGE for v in edge_used.values())
    def run(self):
        by=collections.defaultdict(list)
        for j,t,s,d,cap in self.rows:by[t].append((s,(j,0,-1)))
        for t in range(HORIZON+10000):
            self.t=t
            for n,p in by[t]:self.submit(n,p)
            self.tick()
            if t>=HORIZON and len(self.acked)==len(self.rows) and not self.events and not any(self.cpu.values()) and not any(self.q.values()):break
        else:raise AssertionError(("drain timeout",self.mode,self.scenario))
        assert set(self.byid)==self.acked==set(self.delivered)
        assert self.stats["hops"]==len(self.rows)*4
        assert self.stats["hop_bytes"]==len(self.rows)*2*(DATA+ACK)
        normal=[];premium=[];groups=collections.defaultdict(list)
        unused=0;budget_total=0;fast=0
        for j,born,s,d,cap in self.rows:
            delay=self.delivered[j]-born
            assert self.spent[j]==self.reserved[j]<=cap
            assert (cap>0 or self.routes[j] in NORMAL)
            (premium if cap else normal).append(delay)
            groups[cap].append(delay)
            if cap:
                budget_total+=cap;unused+=cap-self.spent[j]
                fast+=int(self.routes[j] in FAST)
        assert normal and premium
        assert sum(self.spent.values())+unused==budget_total
        if not self.mode.startswith("budget"):assert sum(self.spent.values())==fast==0
        return dict(mode=self.mode,scenario=self.scenario,input_hash=old.hashobj(self.rows),delivery_hash=old.hashobj(sorted(self.acked)),
                    offered=len(self.rows),delivered=len(self.delivered),normal_n=len(normal),premium_n=len(premium),
                    normal_p95=old.p95(normal),premium_p95=old.p95(premium),normal_mean=sum(normal)/len(normal),premium_mean=sum(premium)/len(premium),
                    normal_max=max(normal),premium_max=max(premium),drain=t,fast=fast,budget=budget_total,spent=sum(self.spent.values()),unused=unused,
                    caps={str(k):dict(n=len(v),p95=old.p95(v),mean=sum(v)/len(v),spent=sum(self.spent[j] for j,b,s,d,c in self.rows if c==k)) for k,v in groups.items()},**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in SCENARIOS:
        for share in SHARES:
            for seed in SEEDS:
                work=workload(seed,share);group=[]
                for mode in MODES:
                    r=Model(mode,scenario,work).run();r.update(share=share,seed=seed);group.append(r);rows.append(r)
                    print("PREMIUM_ROW",json.dumps(r,sort_keys=True),flush=True)
                    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
                assert len({r["input_hash"] for r in group})==len({r["delivery_hash"] for r in group})==1
    assert len(rows)==288
    assert all(r["offered"]==r["delivered"] for r in rows)
    assert sum(r["fast"] for r in rows if r["mode"]=="budget_protected")>0
    for scenario in (*SCENARIOS,"ALL"):
        for share in (*SHARES,0):
            for mode in MODES:
                rs=[r for r in rows if r["mode"]==mode and (scenario=="ALL" or r["scenario"]==scenario) and (share==0 or r["share"]==share)]
                if not rs:continue
                print("PREMIUM_SUMMARY",json.dumps(dict(scenario=scenario,share=share,mode=mode,cases=len(rs),
                      normal_p95=sum(r["normal_p95"] for r in rs)/len(rs),premium_p95=sum(r["premium_p95"] for r in rs)/len(rs),
                      normal_mean=sum(r["normal_mean"] for r in rs)/len(rs),premium_mean=sum(r["premium_mean"] for r in rs)/len(rs),
                      cpu=sum(r["cpu"] for r in rs),hop_bytes=sum(r["hop_bytes"] for r in rs),
                      spent=sum(r["spent"] for r in rs),budget=sum(r["budget"] for r in rs),fast=sum(r["fast"] for r in rs),
                      premium_n=sum(r["premium_n"] for r in rs),normal_n=sum(r["normal_n"] for r in rs),
                      premium_hop_bytes=sum(r.get("premium_hop_bytes",0) for r in rs))),flush=True)
    print("PREMIUM_PASS",len(rows),"configurations",sum(r["delivered"] for r in rows),"unique deliveries",flush=True)
if __name__=="__main__":main()
