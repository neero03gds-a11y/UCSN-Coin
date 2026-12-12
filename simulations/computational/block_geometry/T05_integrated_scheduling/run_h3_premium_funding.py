#!/usr/bin/env python3
"""PREMIUM.2: sequential drained traffic epochs + a separate simulated
network-service cash ledger. Reuse PREMIUM.1 physical scheduler and tariffs.
No real money, financial consensus, live topology creation or M1 evidence.
"""
import argparse,collections,heapq,json,math
from pathlib import Path
import run_h3_premium_transport as old
import run_h3_gps_traffic as gps

MODES=("neutral","fixed","adaptive","guarded","zero_seed")
COSTS=("low","base","high")
PATTERNS={
 "steady":((30,)*8,("steady",)*8),
 "growth":((5,10,20,40,60,60,40,30),("steady","steady","congestion","congestion","pause","fast_congestion","steady","steady")),
 "shock":((50,50,5,2,2,5,30,50),("steady","congestion","fast_congestion","steady","pause","steady","fast_congestion","steady")),
}
SEEDS=range(4)
SCALE=4 # all accounting integer quarter-model-units
SEED=1200*SCALE
HORIZON=160
BASE_BUILD={9:180,10:300}
BASE_MAINT={9:35,10:55}
# Per served hop variable cost as integer quarter units. Tariffs are 4/8.
VARIABLE={"low":{9:1,10:2},"base":{9:2,10:4},"high":{9:3,10:6}}
MULT={"low":1,"base":2,"high":4}

def prices(level):
    # low 0.5x, base 1x, high 2x fixed costs
    return ({g:BASE_BUILD[g]*SCALE*MULT[level]//2 for g in old.FAST},
            {g:BASE_MAINT[g]*SCALE*MULT[level]//2 for g in old.FAST},
            VARIABLE[level])

def work(seed,epoch,share):
    return [r for r in old.workload(seed+100*epoch,share) if r[1]<HORIZON]

class Epoch(old.Model):
    def __init__(self,scenario,rows,active,guard):
        super().__init__("budget_shared" if active else "neutral",scenario,rows)
        self.active=set(active);self.guard=guard
        self.outstanding=collections.defaultdict(dict)
    def submit(self,n,p):
        if self.guard and p[1]==0 and self.byid[p[0]][4]>0:
            # One extra charged CPU unit for local admission pressure.
            cost=1+1+int(bool(self.active))+1
            heapq.heappush(self.cpu[n],(0,self.serial(),cost,p))
        else:super().submit(n,p)
    def choose(self,j):
        _,_,s,d,cap=self.byid[j]
        candidates=list(old.NORMAL)
        for g in sorted(self.active):
            if 4*old.TARIFF[g]>cap:continue
            if self.guard:
                pending=self.outstanding[s,g]
                age=max((self.t-t for t in pending.values()),default=0)
                # Source's own outstanding work and ACK age only.
                # No live remote queue or exogenous fault schedule.
                if len(pending)>=6 or age>=20:
                    self.stats["guard_exclusions"]+=1;continue
            candidates.append(g)
        scores={}
        for g in candidates:
            obs=self.own.get((s,d,g))
            recent=obs[1] if obs and self.t-obs[0]<32 else 4+2*old.LATENCY[g]
            q=sum(len(self.q[s,g,k]) for k in (0,1))*old.DATA/old.BASEPORT[g]
            last,count=self.recent.get((s,d,g),(self.t,0.))
            freq=count*.90**(self.t-last)
            tie=((j*2654435761+g*2246822519)&65535)/65536
            scores[g]=q+recent*.35+tie*.65+min(1.,freq*.12)
            if self.guard and g in old.FAST:
                pend=self.outstanding[s,g]
                scores[g]+=.22*len(pend)+.07*max((self.t-t for t in pend.values()),default=0)
        normal=min(old.NORMAL,key=lambda g:(scores[g],g))
        best=min(candidates,key=lambda g:(scores[g]+.15*4*old.TARIFF[g],g))
        if best in old.FAST and scores[best]+.15*4*old.TARIFF[best]+.5>=scores[normal]:
            best=normal
        last,count=self.recent.get((s,d,best),(self.t,0.))
        self.recent[s,d,best]=(self.t,count*.90**(self.t-last)+1)
        self.routes[j]=best;self.reserved[j]=4*old.TARIFF[best]
        assert self.reserved[j]<=cap and (best in old.NORMAL or best in self.active)
        self.stats["route_"+str(best)]+=1
        if best in old.FAST:self.outstanding[s,best][j]=self.t
        return best
    def apply(self,n,p):
        super().apply(n,p)
        j,stage,g=p
        if stage==4 and g in old.FAST:
            del self.outstanding[self.byid[j][2],g][j]
    def run(self):
        r=super().run()
        assert not any(self.outstanding.values())
        r["fast_by_gate"]={str(g):sum(v==g for v in self.routes.values()) for g in old.FAST}
        r["paid_ids"]=[j for j in sorted(self.byid) if self.spent[j]>0]
        r["delays"]={j:self.delivered[j]-self.byid[j][1] for j in self.byid}
        return r

class Fund:
    def __init__(self,mode,level):
        self.mode=mode;self.build,self.maint,self.var=prices(level)
        self.seed=0 if mode=="zero_seed" else SEED
        self.cash=self.seed;self.active=set();self.built=set();self.low=collections.Counter()
        self.tot=collections.Counter();self.history=[]
    def activate(self,g):
        assert g not in self.active
        # A retired corridor can be re-provisioned only by paying the
        # full setup cost again (conservative, no salvage assumed).
        cost=self.build[g]
        if self.cash<cost+2*(sum(self.maint[h] for h in self.active)+self.maint[g]):return False
        self.cash-=cost;self.tot["capex"]+=cost;self.tot["builds"]+=1
        self.active.add(g);self.built.add(g);self.low[g]=0;return True
    def retire(self,g,reason):
        assert g in self.active
        self.active.remove(g);self.tot["retirements"]+=1;self.tot[reason]+=1
    def check(self):
        assert self.cash>=0
        assert self.seed+self.tot["revenue"]==self.cash+self.tot["capex"]+self.tot["maintenance"]+self.tot["variable"]
    def begin(self,e):
        before=self.cash
        if e==0:
            if self.mode=="fixed":
                for g in old.FAST:self.activate(g)
            elif self.mode in ("adaptive","guarded","zero_seed"):self.activate(9)
        elif self.mode in ("adaptive","guarded","zero_seed"):
            prev=self.history[-1]
            for g in sorted(self.active):
                if prev["gate_margin"][str(g)]<self.maint[g]:self.low[g]+=1
                else:self.low[g]=0
                if self.low[g]>=2:self.retire(g,"low_demand_retirements")
            # Prior realized demand and paid usage only. At least one
            # affordable corridor may be restarted if savings remain.
            # No future demand/fault information, and no debt.
            if not self.active and prev["affordable"]>=35:self.activate(9)
            if 9 in self.active and 10 not in self.active and prev["high_cap"]>=35 and prev["unserved_affordable"]>=35 and prev["gate_margin"]["9"]>self.maint[9]:
                self.activate(10)
        # Operating cost prepaid, even when no customer uses the link.
        while sum(self.maint[g] for g in self.active)>self.cash:
            g=max(self.active,key=lambda h:(self.maint[h],h));self.retire(g,"unfunded_retirements")
        maintenance=sum(self.maint[g] for g in self.active)
        self.cash-=maintenance;self.tot["maintenance"]+=maintenance
        self.check()
        return before,maintenance
    def finish(self,e,r,rows,before,maintenance):
        revenue=r["spent"]*SCALE
        per={str(g):r["fast_by_gate"][str(g)]*4*self.var[g] for g in old.FAST}
        variable=sum(per.values())
        assert variable<=revenue
        self.cash+=revenue-variable;self.tot["revenue"]+=revenue;self.tot["variable"]+=variable
        margins={str(g):r["fast_by_gate"][str(g)]*4*old.TARIFF[g]*SCALE-per[str(g)] for g in old.FAST}
        self.check()
        affordable=sum(cap>=4 for j,t,s,d,cap in rows)
        high=sum(cap>=8 for j,t,s,d,cap in rows)
        h=dict(epoch=e,opening=before,closing=self.cash,active=sorted(self.active),
               maintenance=maintenance,revenue=revenue,variable=variable,gate_margin=margins,
               affordable=affordable,high_cap=high,unserved_affordable=affordable-r["fast"],
               fast=r["fast"],normal_p95=r["normal_p95"],premium_p95=r["premium_p95"],
               budget=r["budget"]*SCALE,unused=r["unused"]*SCALE,
               guard_exclusions=r.get("guard_exclusions",0),capex_cumulative=self.tot["capex"],
               builds_cumulative=self.tot["builds"],retirements_cumulative=self.tot["retirements"])
        self.history.append(h)

def simulate(mode,level,pattern,seed,controls=None):
    f=Fund(mode,level);epochs=[];delays_normal=[];delays_premium=[];paid=[];paid_control=[]
    totals=collections.Counter();input_hashes=[];delivery_hashes=[];control_delays=[]
    shares,scenarios=PATTERNS[pattern]
    for e,(share,scenario) in enumerate(zip(shares,scenarios)):
        rows=work(seed,e,share);before,maint=f.begin(e)
        m=Epoch(scenario,rows,f.active,mode in ("guarded","zero_seed"));r=m.run()
        assert r["offered"]==r["delivered"] and r["spent"]+r["unused"]==r["budget"]
        assert set(r["paid_ids"])<=set(j for j,t,s,d,c in rows if c>=4)
        f.finish(e,r,rows,before,maint)
        input_hashes.append(r["input_hash"]);delivery_hashes.append(r["delivery_hash"])
        control_delays.append(r["delays"])
        for j,t,s,d,cap in rows:
            (delays_premium if cap else delays_normal).append(r["delays"][j])
        if controls is not None:
            paid.extend(r["delays"][j] for j in r["paid_ids"])
            paid_control.extend(controls[e][j] for j in r["paid_ids"])
        for k in ("offered","delivered","fast","cpu","hop_bytes","budget","spent","unused","guard_exclusions"):
            totals[k]+=r.get(k,0)
        epochs.append(dict(f.history[-1],scenario=scenario,share=share,input_hash=r["input_hash"],delivery_hash=r["delivery_hash"]))
    f.check()
    assert totals["spent"]*SCALE==f.tot["revenue"]
    assert totals["spent"]+totals["unused"]==totals["budget"]
    if mode=="zero_seed":assert f.cash==0 and not f.active and f.tot["builds"]==0 and totals["fast"]==0
    if mode=="neutral":assert f.cash==f.seed and f.tot["revenue"]==0
    row=dict(mode=mode,level=level,pattern=pattern,seed=seed,
        input_hash=gps.hashobj(input_hashes),delivery_hash=gps.hashobj(delivery_hashes),
        initial=f.seed,final=f.cash,active_end=sorted(f.active),
        normal_p95=gps.p95(delays_normal),premium_p95=gps.p95(delays_premium),
        normal_mean=sum(delays_normal)/len(delays_normal),premium_mean=sum(delays_premium)/len(delays_premium),
        paid_n=len(paid),paid_p95=gps.p95(paid) if paid else None,
        paid_control_p95=gps.p95(paid_control) if paid_control else None,
        paid_mean=sum(paid)/len(paid) if paid else None,
        paid_control_mean=sum(paid_control)/len(paid_control) if paid_control else None,
        paid_slower=sum(a>b for a,b in zip(paid,paid_control)),
        net=f.cash-f.seed,**f.tot,**totals,epochs=epochs)
    return row,control_delays

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for pattern in PATTERNS:
        for level in COSTS:
            for seed in SEEDS:
                group=[];controls=None
                for mode in MODES:
                    r,c=simulate(mode,level,pattern,seed,controls)
                    if mode=="neutral":controls=c
                    group.append(r);rows.append(r)
                    print("FUND_ROW",json.dumps(r,sort_keys=True),flush=True)
                    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
                assert len({r["input_hash"] for r in group})==len({r["delivery_hash"] for r in group})==1
    assert len(rows)==180 and all(r["offered"]==r["delivered"] for r in rows)
    assert sum(r.get("builds",0) for r in rows if r["mode"]=="guarded")>0
    assert sum(r.get("retirements",0) for r in rows if r["mode"]=="guarded")>0
    assert sum(r["guard_exclusions"] for r in rows if r["mode"]=="guarded")>0
    for level in COSTS:
        for mode in MODES:
            rs=[r for r in rows if r["mode"]==mode and r["level"]==level]
            print("FUND_SUMMARY",json.dumps(dict(level=level,mode=mode,cases=len(rs),
                normal_p95=sum(r["normal_p95"] for r in rs)/len(rs),
                premium_p95=sum(r["premium_p95"] for r in rs)/len(rs),
                normal_mean=sum(r["normal_mean"] for r in rs)/len(rs),
                premium_mean=sum(r["premium_mean"] for r in rs)/len(rs),
                final_mean=sum(r["final"] for r in rs)/len(rs),
                net_positive=sum(r["net"]>=0 for r in rs),
                revenue=sum(r.get("revenue",0) for r in rs),
                capex=sum(r.get("capex",0) for r in rs),
                maintenance=sum(r.get("maintenance",0) for r in rs),
                variable=sum(r.get("variable",0) for r in rs),
                builds=sum(r.get("builds",0) for r in rs),
                retirements=sum(r.get("retirements",0) for r in rs),
                fast=sum(r["fast"] for r in rs),paid_slower=sum(r["paid_slower"] for r in rs))),flush=True)
    print("FUND_PASS",len(rows),"trajectories",sum(len(r["epochs"]) for r in rows),"epochs",sum(r["delivered"] for r in rows),"unique deliveries",flush=True)
if __name__=="__main__":main()
