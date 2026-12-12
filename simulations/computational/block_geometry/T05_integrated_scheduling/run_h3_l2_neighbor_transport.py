#!/usr/bin/env python3
"""H3-L2.2b: passive local branch control, identity transport fixture.
Reuse L2.2a corpus, signatures, proofs, dedup, capacities and fault trace.
Reuse H3 direct-neighbor observations; queue/service sampling is local.
No global outage oracle in policy; no ping, no money or M1 integration.
"""
import argparse, collections, math, json
from pathlib import Path
import run_h3_l2_id_transport as old
from h3_wallet_replica import digest
from h3_local_neighbor_policy import Neighbors
from h3_neighbor_passive import TTL, SAMPLE

# Research values in this fixture's ticks, not finalized protocol parameters.
STALL=12
QUEUE=2
SOFT_STALL=2
COOLDOWN=40

class BranchMonitor:
    def __init__(self,node,peers):
        self.obs=Neighbors(node,peers,ttl=TTL)
        self.seq=collections.Counter()
        self.stall=collections.Counter()
        self.good_since={}
        self.last_service={}
    def hear(self,peer,t):
        self.seq[peer]+=1
        assert self.obs.hear(peer,self.seq[peer],t,0,0,0,authenticated=True)
    def service(self,peer,t,queued,used):
        if queued and not used:self.stall[peer]+=1
        else:self.stall[peer]=0
        if used:self.last_service[peer]=t
    def score(self,peer,t,depth):
        heard=self.obs.last.get(peer)
        # Unknown is not failed. Actual queue/service evidence determines
        # pressure; silence alone does not trigger a retry.
        stale=heard is None or t-heard.heard>=TTL
        return (self.stall[peer]>=STALL,depth>=QUEUE or self.stall[peer]>=SOFT_STALL,
                self.stall[peer],depth,int(stale))

class Observed(old.Sim):
    def __init__(self,mode,scenario,work):
        super().__init__(mode,scenario,work)
        graph=collections.defaultdict(set)
        for s in (0,1,2):
            for d in (7,8):
                for r in (0,1):
                    p=old.path(s,d,r)
                    for a,b in zip(p,p[1:]):graph[a].add(b);graph[b].add(a)
        self.mon={n:BranchMonitor(n,ns) for n,ns in graph.items()}
        self.birth={}
        self.audit=collections.Counter()
        self.last_pressure={}
        self.switch_until={}
        self.branch_preferred={}
        self.sent_routes=collections.defaultdict(set)
        self.monitor_cpu=0
        self.last_snapshot={}
        self.failed_id="6fe82b8592978f42984837551aab835b7d92c707aca856646af73928c5873b83"
        self.failed_pid=self.expected.get(self.failed_id,(None,{},None))[1].get("proof_id")
    def packet(self,kind,s,d,r,**data):
        # Trace exact old failing envelope and associated object legs.
        e=data.get("e",{})
        if (e and old.mid(e)==self.failed_id) or data.get("id")==self.failed_id or data.get("pid")==self.failed_pid:
            self.audit["send_"+kind]+=1
        super().packet(kind,s,d,r,**data)
    def receive(self,p,r):
        e=p.get("e",{})
        if (e and old.mid(e)==self.failed_id) or p.get("id")==self.failed_id or p.get("pid")==self.failed_pid:
            self.audit["receive_"+p["kind"]]+=1
        super().receive(p,r)
    def choose(self,p,route,h,r):
        n=route[h];d=p["dst"]
        if self.mode!="neighbor" or not ((n in (0,1,2) and h==0) or (n==5 and p["src"] in (7,8))):
            return [(route,r)]
        def depth(peer):
            return math.ceil(sum(item[0] for item in self.queues[n,peer])/old.EDGE)
        scores={i:self.mon[n].score(3+i,self.t,depth(3+i)) for i in (0,1)}
        # Use local pressure only; if the preferred path is not pressured
        # keep it. A retry already starts with a different trial preference.
        pressure=lambda i:scores[i][0] or scores[i][1]
        original=r
        previous=self.branch_preferred.get((n,d),r)
        if self.t<self.switch_until.get((n,d),-1) and not pressure(previous) and not pressure(r):
            r=previous;self.stats["hysteresis_uses"]+=1
        best=min((0,1),key=lambda i:(scores[i],i!=r,i))
        if not pressure(r):best=r
        if pressure(r) and best!=r:
            self.stats["local_switches"]+=1
            self.switch_until[n,d]=self.t+COOLDOWN
            self.branch_preferred[n,d]=best
        # Hedge only small INV on soft local pressure, and only if a
        # less pressured alternative exists. Hard stall means avoid.
        routes=[best]
        if p["kind"]=="INV" and pressure(r) and best!=r and not scores[r][0] and not pressure(best):
            routes.append(r);self.stats["local_hedges"]+=1
        if best!=original:self.stats["changed_route"]+=1
        out=[]
        for i in dict.fromkeys(routes):
            new=old.path(p["src"],d,i)
            assert new[:h+1]==route[:h+1]
            assert len(set(new))==len(new)
            out.append((new,i))
        return out
    def emit(self,e,obj,attempt):
        if self.mode!="neighbor":return super().emit(e,obj,attempt)
        s,d=e["src"],e["dst"];i=old.mid(e)
        pref=self.preferred.get((s,d),0)
        r=pref if not attempt else (pref+attempt)%2
        # Always inventory for this comparison; identical content IDs.
        self.packet("INV",s,d,r,e=e)
        if attempt:self.stats["message_retries"]+=1
        self.pending[i]=(self.t,attempt)
    def get(self,d,pid):
        if self.mode!="neighbor":return super().get(d,pid)
        options=sorted(self.wait[d][pid].values(),key=lambda z:(z[0]["src"],old.mid(z[0])))
        # Rotate actual distinct advertised providers before repeating.
        providers={}
        for e,r in options:providers.setdefault(e["src"],(e,r))
        options=list(providers.values())
        prior=self.fetch[d].get(pid)
        attempt=0 if prior is None else prior[1]+1
        e,r=options[attempt%len(options)]
        if attempt:r=(r+attempt)%2
        self.packet("GET",d,e["src"],r,pid=pid)
        self.fetch[d][pid]=(self.t,attempt)
        if attempt:self.stats["fetch_retries"]+=1
    def tick(self):
        for p,route,h,size,r in self.next:
            n=route[h]
            if self.mode=="neighbor":
                self.mon[n].hear(route[h-1],self.t)
                self.stats["observations"]+=1
            # Charge observation with the same CPU job, not a separate
            # physical resource; no extra packet.
            charge=1+math.ceil(size/4096)+(self.mode=="neighbor")
            self.cpu[n].append([charge,(p,route,h,size,r)])
        self.next=[]
        for n in sorted(self.cpu):
            if not self.available(n):continue
            budget=old.CPU;q=self.cpu[n]
            while q and budget:
                job=q[0];used=min(budget,job[0]);job[0]-=used;budget-=used
                self.stats["cpu_units"]+=used
                if job[0]:break
                _,(p,route,h,size,r)=q.popleft()
                if self.mode=="neighbor" and h:
                    self.monitor_cpu+=1
                if h==len(route)-1:
                    if self.mode=="neighbor" and p["kind"]=="ACK" and old.valid(p):
                        # Only use a received signed ACK, not remote status.
                        self.preferred[n,p["src"]]=r
                    self.receive(p,r)
                else:
                    # Branch decision charged explicitly in same FIFO via a
                    # bounded per-job extra unit (counted below). Only
                    # schedule when budget exists, otherwise retain job.
                    branch=self.mode=="neighbor" and ((n in (0,1,2) and h==0) or (n==5 and p["src"] in (7,8)))
                    if branch and not budget:
                        # Keep a paid job; do not pay observation twice.
                        q.appendleft([0,(p,route,h,size,r)])
                        if h:self.monitor_cpu-=1
                        break
                    if branch:
                        budget-=1;self.stats["cpu_units"]+=1;self.monitor_cpu+=1
                    paths=self.choose(p,route,h,r)
                    for idx,(new,nr) in enumerate(paths):
                        if idx:
                            self.stats["hedge_origin_bytes"]+=size
                        self.queues[new[h],new[h+1]].append([size,(p,new,h+1,size,nr)])
        port_in=collections.Counter();port_out=collections.Counter()
        for edge in sorted(self.queues):
            a,b=edge;q=self.queues[edge];queued=bool(q);spent=0
            if self.available(a) and self.available(b):
                cap=old.EDGE
                if self.scenario=="congestion" and 3 in edge and self.t<160:cap=old.EDGE//8
                budget=min(cap,old.PORT-port_out[a],old.PORT-port_in[b])
                while q and budget:
                    item=q[0];used=min(item[0],budget);item[0]-=used;budget-=used
                    spent+=used;port_out[a]+=used;port_in[b]+=used;self.stats["hop_bytes"]+=used
                    if item[0]:break
                    _,data=q.popleft();self.stats["hops"]+=1
                    p=data[0]
                    if self.scenario=="loss" and 3 in edge and self.t%7 in (0,1):
                        self.stats["lost_hops"]+=1
                        e=p.get("e",{})
                        if (e and old.mid(e)==self.failed_id) or p.get("id")==self.failed_id or p.get("pid")==self.failed_pid:
                            self.audit["lost_"+p["kind"]]+=1
                    else:self.next.append(data)
            # Raw local port counters (hardware-counter proxy); policy
            # reads them only during a charged branch decision. No remote
            # availability query is passed to the monitor.
            if self.mode=="neighbor":self.mon[a].service(b,self.t,queued,spent)
        assert all(v<=old.PORT for v in port_in.values()) and all(v<=old.PORT for v in port_out.values())
    def run(self):
        if self.mode!="neighbor":return super().run()
        born=collections.defaultdict(list)
        for t,e,obj in self.work:born[t].append((e,obj))
        for t in range(12000):
            self.t=t
            for e,obj in born[t]:self.emit(e,obj,0)
            for i,(last,attempt) in list(self.pending.items()):
                # Deterministic local dephasing, same 40-retry bound.
                if t-last>=old.TIMEOUT+int(i[:4],16)%17+attempt%7:
                    assert attempt<40,("retry bound",self.mode,self.scenario,i)
                    _,e,obj=self.expected[i];self.emit(e,obj,attempt+1)
            for d,groups in self.fetch.items():
                for pid,(last,attempt) in list(groups.items()):
                    if t-last>=old.TIMEOUT+int(pid[:4],16)%17+attempt%7:
                        assert attempt<40;self.get(d,pid)
            self.tick()
            if (t>=max(born) and len(self.acked)==len(self.work) and not self.next
                    and not any(self.queues.values()) and not any(self.cpu.values())):break
        else:raise AssertionError(("drain timeout",self.mode,self.scenario))
        assert not self.pending and not any(self.wait.values()) and not any(self.fetch.values())
        assert len(self.acked)==len(self.arrivals)==self.stats["admitted"]==48
        assert {i:e for d in self.seen.values() for i,e in d.items()}=={i:e for i,(_,e,_) in self.expected.items()}
        assert self.stats["invalid"]==0 and all(len(v)==24 for v in self.seen.values())
        assert self.monitor_cpu<=self.stats["cpu_units"]
        return dict(mode=self.mode,scenario=self.scenario,input_hash=digest(self.work),
                    delivery_hash=digest(sorted(self.arrivals)),p95=old.p95([t-self.expected[i][0] for i,t in self.arrivals.items()]),
                    drain_tick=self.t,monitor_cpu=self.monitor_cpu,**self.stats)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    work=old.corpus();old.negative_controls(work)
    # Authorized diagnostic only of the previously blocked loss case.
    # Same original behavior; do not count as a new passing control.
    diag=Observed("inventory","loss",work)
    try:diag.run()
    except AssertionError as e:
        print("LOSS_DIAG",json.dumps(dict(error=str(e),trace=dict(diag.audit),admitted=len(diag.arrivals),acked=len(diag.acked),pending=len(diag.pending)),sort_keys=True),flush=True)
    else:raise AssertionError("old blocked loss not reproduced")
    rows=[]
    # Targeted loss first, then the remaining fixed scenarios sequentially.
    for scenario in ("loss","normal","primary_pause","both_pause","congestion"):
        r=Observed("neighbor",scenario,work).run();rows.append(r)
        print("L2_NEIGHBOR_ROW",json.dumps(r,sort_keys=True),flush=True)
        a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==5 and len({r["input_hash"] for r in rows})==len({r["delivery_hash"] for r in rows})==1
    assert sum(r.get("local_switches",0) for r in rows)>0
    assert sum(r.get("local_hedges",0) for r in rows)>0
    assert rows[0].get("message_retries",0)+rows[0].get("fetch_retries",0)>0
    print("L2_NEIGHBOR_PASS",len(rows),"configurations",sum(r["admitted"] for r in rows),"unique admissions",flush=True)
if __name__=="__main__":main()
