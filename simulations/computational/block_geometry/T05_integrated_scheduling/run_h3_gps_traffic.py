#!/usr/bin/env python3
"""GPS-inspired focused network model, not an M1 or consensus benchmark.
Compare local ACK/queue feedback, piggybacked community reports and causal
phase history; no routing policy can read the exogenous capacity schedule.
All modes use identical offered requests, physical resources and faults.
"""
import argparse, collections, hashlib, json, math, random
from pathlib import Path

MODES=("static","local","shared","history")
SCENARIOS=("steady","surprise","periodic","moving","pause")
SOURCES=(0,1,2,3);GATES=(4,5,6);DESTS=(7,8)
HORIZON=480;PERIOD=120;BUCKET=20;TTL=32
DATA=1024;ACK=128;REPORT=24;EDGE=4096;PORT=4096;CPU=32
SEEDS=range(8)

def hashobj(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def p95(xs):return sorted(xs)[math.ceil(.95*len(xs))-1]
def ewma(old,v):return v if old is None else .75*old+.25*v

def workload(seed):
    rng=random.Random(seed)
    rows=[]
    for t in range(HORIZON):
        for s in SOURCES:
            for _ in range(2+(rng.random()<.30)):
                if rng.random()<.84:
                    rows.append((len(rows),t,s,rng.choice(DESTS)))
    return rows

class Model:
    def __init__(self,mode,scenario,rows):
        self.mode=mode;self.scenario=scenario;self.rows=rows
        self.t=0;self.queues=collections.defaultdict(collections.deque)
        self.cpu=collections.defaultdict(collections.deque)
        self.next=[];self.stats=collections.Counter();self.delivered={};self.acked=set()
        self.own={};self.community={};self.dest_cache={}
        self.history={};self.chosen=collections.Counter();self.born={j:t for j,t,s,d in rows}
        self.local_seen={};self.report_seen=set()
    def physical_port(self,n):
        if n not in GATES:return PORT
        p=self.t%PERIOD
        if self.scenario=="surprise" and n==5 and 155<=self.t<235:return PORT//4
        if self.scenario=="periodic" and n==4 and 35<=p<85:return PORT//4
        if self.scenario=="moving" and 30<=p<95 and n==GATES[(self.t//PERIOD)%3]:return PORT//4
        if self.scenario=="pause" and n==5 and 170<=self.t<240:return 0
        return PORT
    def choose(self,j,s,d):
        # Only the source's own queues, completed ACKs and received reports.
        # Neither the scenario nor physical capacity is accessible here.
        if self.mode=="static":return GATES[(j+s)%3]
        def score(g):
            q=sum(item[0] for item in self.queues[s,g])/EDGE
            own=self.own.get((s,d,g))
            recent=own[1] if own and self.t-own[0]<TTL else 4
            base=q+recent*.35
            if self.mode in ("shared","history"):
                sample=self.community.get((s,d,g))
                if sample and 0<=self.t-sample[0]<TTL:
                    base=q+recent*.12+sample[1]*.70
            if self.mode=="history":
                phase=(self.t%PERIOD)//BUCKET
                hist=self.history.get((s,d,g,phase))
                if hist and hist[0]<self.t//PERIOD:
                    base=.55*base+.45*(q+hist[1]*.70+recent*.12)
            # Fixed deterministic tie dispersion; no random global state.
            tie=((j*2654435761+g*2246822519)&65535)/65536
            return base+tie*.65
        return min(GATES,key=score)
    def queue(self,a,b,p,size):
        self.queues[a,b].append([size,p,self.t,size])
    def submit(self,n,p):
        # Processing, routing and parsing costs all share the node FIFO.
        cost=1
        if p["kind"]=="new" and self.mode!="static":cost+=1
        if p["kind"]=="data" and n in GATES and self.mode in ("shared","history"):cost+=1
        if p["kind"]=="ack" and self.mode in ("shared","history"):cost+=len(p.get("reports",[]))
        self.cpu[n].append([cost,p])
    def apply(self,n,p):
        kind=p["kind"];j=p["id"];s=p["s"];d=p["d"]
        if kind=="new":
            g=self.choose(j,s,d);self.chosen[g]+=1
            q=dict(p,kind="data",g=g,stage=0)
            self.queue(s,g,q,DATA)
        elif kind=="data" and n in GATES:
            assert n==p["g"]
            q=dict(p,stage=1)
            shared=self.mode in ("shared","history")
            self.queue(n,d,q,DATA+(REPORT if shared else 0))
        elif kind=="data":
            assert n==d and j not in self.delivered
            self.delivered[j]=self.t
            reports=[]
            if self.mode in ("shared","history"):
                sample=p["report"];g,t,wait,depth=sample
                assert g==p["g"] and t<=self.t
                old=self.dest_cache.get((d,g))
                if old is None or t>=old[1]:self.dest_cache[d,g]=sample
                # Receiver has only local cache from actual arrivals.
                # Piggyback on normal ACK to other sources, no standalone reports.
                reports=[v for (dd,gg),v in sorted(self.dest_cache.items()) if dd==d and self.t-v[1]<TTL]
            q=dict(kind="ack",id=j,s=s,d=d,g=p["g"],stage=0,
                   delivered=self.t,reports=reports)
            self.queue(d,p["g"],q,ACK+REPORT*len(reports))
        elif kind=="ack" and n in GATES:
            self.queue(n,s,dict(p,stage=1),ACK+REPORT*len(p["reports"]))
        else:
            assert kind=="ack" and n==s and j in self.delivered and j not in self.acked
            self.acked.add(j)
            g=p["g"];key=s,d,g
            prev=self.own.get(key)
            self.own[key]=(self.t,ewma(prev[1] if prev else None,p["delivered"]-self.born[j]))
            for report in p["reports"]:
                gg,t,wait,depth=report
                assert gg in GATES and 0<=t<=self.t
                if self.t-t>=TTL:self.stats["stale_reports"]+=1;continue
                k=s,d,gg;old=self.community.get(k)
                if old and t<=old[0]:self.stats["repeat_reports"]+=1;continue
                val=wait+depth
                self.community[k]=(t,ewma(old[1] if old else None,val))
                self.stats["accepted_reports"]+=1
                if gg!=g:self.stats["other_route_reports"]+=1
                if self.mode=="history":
                    # Retain earlier-cycle bucket evidence; never train on
                    # future observations or use same-cycle history as forecast.
                    phase=(t%PERIOD)//BUCKET;cy=t//PERIOD
                    hkey=s,d,gg,phase;h=self.history.get(hkey)
                    if h is None or cy>=h[0]:
                        self.history[hkey]=(cy,ewma(h[1] if h else None,val))
    def tick(self):
        for n,p in self.next:self.submit(n,p)
        self.next=[]
        for n in sorted(self.cpu):
            if self.physical_port(n)==0:continue
            budget=CPU;q=self.cpu[n]
            while q and budget:
                job=q[0];used=min(budget,job[0]);job[0]-=used;budget-=used
                self.stats["cpu"]+=used
                if job[0]:break
                _,p=q.popleft();self.apply(n,p)
        incoming=collections.Counter();outgoing=collections.Counter()
        edges=sorted(self.queues)
        if edges:
            offset=self.t%len(edges);edges=edges[offset:]+edges[:offset]
        for a,b in edges:
            cap=min(EDGE,self.physical_port(a)-outgoing[a],self.physical_port(b)-incoming[b])
            q=self.queues[a,b]
            while cap>0 and q:
                item=q[0];left,p,enqueued,size=item
                # Report generated from actual local wait and queue depth at
                # first byte service. It never uses downstream truth.
                if (p["kind"]=="data" and a in GATES and self.mode in ("shared","history")
                        and left==size):
                    depth=max(0,(sum(z[0] for z in q)-left)//DATA)
                    p["report"]=(a,self.t,self.t-enqueued,depth)
                used=min(cap,left);item[0]-=used;cap-=used
                outgoing[a]+=used;incoming[b]+=used;self.stats["hop_bytes"]+=used
                # Account metadata bytes even for partial service (suffix).
                meta=(size-(DATA if p["kind"]=="data" else ACK))
                self.stats["report_hop_bytes"]+=max(0,min(used,meta-item[0]))
                if item[0]:break
                q.popleft();self.next.append((b,p));self.stats["hops"]+=1
        assert all(v<=self.physical_port(n) for n,v in incoming.items())
        assert all(v<=self.physical_port(n) for n,v in outgoing.items())
    def run(self):
        by=collections.defaultdict(list)
        for j,t,s,d in self.rows:by[t].append(dict(kind="new",id=j,s=s,d=d))
        for t in range(HORIZON+10000):
            self.t=t
            for p in by[t]:self.submit(p["s"],p)
            self.tick()
            if t>=HORIZON and len(self.acked)==len(self.rows) and not self.next and not any(self.cpu.values()) and not any(self.queues.values()):break
        else:raise AssertionError("drain timeout")
        assert set(self.delivered)==self.acked==set(self.born)
        assert self.stats["hops"]==len(self.rows)*4
        assert self.stats["hop_bytes"]==len(self.rows)*2*(DATA+ACK)+self.stats["report_hop_bytes"]
        if self.mode in ("static","local"):assert self.stats["report_hop_bytes"]==0
        delays=[self.delivered[j]-t for j,t in self.born.items()]
        return dict(mode=self.mode,scenario=self.scenario,offered=len(self.rows),delivered=len(self.delivered),
            input_hash=hashobj(self.rows),delivery_hash=hashobj(sorted(self.acked)),
            p95=p95(delays),mean=sum(delays)/len(delays),max_delay=max(delays),drain=self.t,
            chosen=dict(self.chosen),**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in SCENARIOS:
        for seed in SEEDS:
            work=workload(seed)
            group=[]
            for mode in MODES:
                r=Model(mode,scenario,work).run();r["seed"]=seed;group.append(r);rows.append(r)
                print("GPS_ROW",json.dumps(r,sort_keys=True),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
            assert len({r["input_hash"] for r in group})==len({r["delivery_hash"] for r in group})==1
    assert len(rows)==160
    for scenario in SCENARIOS:
        for mode in MODES:
            rs=[r for r in rows if r["scenario"]==scenario and r["mode"]==mode]
            print("GPS_SUMMARY",json.dumps(dict(scenario=scenario,mode=mode,cases=len(rs),
                mean_p95=sum(r["p95"] for r in rs)/len(rs),
                max_p95=max(r["p95"] for r in rs),
                mean_delay=sum(r["mean"] for r in rs)/len(rs),
                total_messages=sum(r["delivered"] for r in rs),
                hop_bytes=sum(r["hop_bytes"] for r in rs),report_hop_bytes=sum(r["report_hop_bytes"] for r in rs),
                cpu=sum(r["cpu"] for r in rs),other_route_reports=sum(r.get("other_route_reports",0) for r in rs))),flush=True)
    print("GPS_PASS",len(rows),"configurations",sum(r["delivered"] for r in rows),"unique deliveries",flush=True)
if __name__=="__main__":main()
