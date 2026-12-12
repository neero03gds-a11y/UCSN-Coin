#!/usr/bin/env python3
"""PREMIUM.3: causal payback and dormant corridor lifecycle.
Preserve PREMIUM.2 transport, demand, costs, and matched historical controls.
Provider-funded arm has zero NETWORK initial cash but explicit provider capital.
No monetary protocol modification, no physical cost calibration or M1 evidence.
"""
import argparse,collections,json,math
from pathlib import Path
import run_h3_premium_funding as old
import run_h3_premium_transport as transport
import run_h3_gps_traffic as gps

MODES=("neutral","guarded","zero_seed","payback_retire","payback_sleep","provider")
HORIZON=4 # economic evaluation horizon, not knowledge of future traffic
HOLD=3
SLEEP_MAX=4
SHARE=20 # provider arm network share of realized contribution margin, percent

class Lifecycle:
    def __init__(self,mode,level):
        self.mode=mode
        self.build,self.maint,self.var=old.prices(level)
        self.initial=0 if mode=="provider" else old.SEED
        self.provider_initial=old.SEED if mode=="provider" else 0
        self.cash=self.initial+self.provider_initial
        self.network_cash=0 if mode=="provider" else None
        self.active=set();self.dormant={};self.age={};self.removed={};self.weak=collections.Counter()
        self.tot=collections.Counter();self.history=[]
    def sleep_cost(self,g):return math.ceil(self.maint[g]/10)
    def wake_cost(self,g):return math.ceil(self.build[g]/10)
    def running_cost(self):
        return sum(self.maint[g] for g in self.active)+sum(self.sleep_cost(g) for g in self.dormant)
    def check(self):
        assert self.cash>=0 and not self.active.intersection(self.dormant)
        network=self.network_cash or 0
        assert self.initial+self.provider_initial+self.tot["revenue"]==self.cash+network+self.tot["capex"]+self.tot["maintenance"]+self.tot["variable"]+self.tot["wake_cost"]
        if self.mode=="provider":
            assert self.network_cash==self.tot["network_share"]
            assert self.provider_initial+self.tot["revenue"]==self.cash+self.tot["network_share"]+self.tot["capex"]+self.tot["maintenance"]+self.tot["variable"]+self.tot["wake_cost"]
    def forecast(self,g):
        # Causal estimate from previous two completed epochs only.
        # For an inactive link estimate a conservative fraction of eligible
        # unmet demand, with an explicit cap on predicted paid volume.
        recent=self.history[-2:]
        if not recent:return 0
        observations=[]
        for h in recent:
            if g in h["active"]:
                observations.append(h["gate_margin"][str(g)])
            else:
                eligible=h["unserved_affordable"] if g==9 else min(h["unserved_affordable"],h["high_cap"])
                paid=min(150,eligible//4)
                observations.append(paid*4*(transport.TARIFF[g]*old.SCALE-self.var[g]))
        return sum(observations)//len(observations)
    def add(self,g,e,pilot=False):
        assert g not in self.active
        wake=g in self.dormant
        cost=self.wake_cost(g) if wake else self.build[g]
        next_maintenance=self.running_cost()+self.maint[g]-(self.sleep_cost(g) if wake else 0)
        if not pilot:
            forecast=self.forecast(g)
            if self.mode=="provider":forecast=forecast*(100-SHARE)//100
            margin=forecast-self.maint[g]
            if margin<=0 or margin*HORIZON<cost:
                self.tot["payback_reject"]+=1;return False
        if self.cash<cost+2*next_maintenance:
            self.tot["cash_reject"]+=1;return False
        self.cash-=cost
        if wake:
            del self.dormant[g];self.tot["wake_cost"]+=cost;self.tot["wakes"]+=1
        else:self.tot["capex"]+=cost;self.tot["builds"]+=1
        self.active.add(g);self.age[g]=e;self.weak[g]=0;return True
    def remove(self,g,e):
        self.active.remove(g);self.removed[g]=e
        if self.mode!="payback_retire":
            self.dormant[g]=e;self.tot["sleeps"]+=1
        else:self.tot["retirements"]+=1
    def begin(self,e):
        before=self.cash
        if e==0:self.add(9,e,pilot=True)
        else:
            prev=self.history[-1]
            for g in sorted(self.active):
                self.weak[g]=self.weak[g]+1 if prev["gate_margin"][str(g)]<self.maint[g] else 0
                if self.weak[g]>=2 and e-self.age[g]>=HOLD:self.remove(g,e)
            for g in sorted(self.dormant):
                if e-self.dormant[g]>=SLEEP_MAX:
                    del self.dormant[g];self.tot["retirements"]+=1
            if 9 not in self.active and prev["affordable"]>=35:
                # Do not wake immediately in the same epoch it slept.
                if self.removed.get(9,-1)<e:self.add(9,e)
            if 9 in self.active and 10 not in self.active and prev["high_cap"]>=35 and prev["unserved_affordable"]>=35:
                if self.removed.get(10,-1)<e:self.add(10,e)
        # No debt, no uncharged maintenance. All epochs fully drain first.
        while self.running_cost()>self.cash:
            if self.dormant:
                g=max(self.dormant,key=lambda h:(self.sleep_cost(h),h))
                del self.dormant[g];self.tot["retirements"]+=1
            elif self.active:
                g=max(self.active,key=lambda h:(self.maint[h],h))
                self.active.remove(g);self.tot["retirements"]+=1
            else:raise AssertionError("unfunded empty network")
            self.tot["unfunded"]+=1
        maint=self.running_cost();self.cash-=maint;self.tot["maintenance"]+=maint
        self.tot["dormant_maintenance"]+=sum(self.sleep_cost(g) for g in self.dormant)
        self.check();return before,maint
    def finish(self,e,r,rows,before,maint):
        revenue=r["spent"]*old.SCALE
        per={str(g):r["fast_by_gate"][str(g)]*4*self.var[g] for g in transport.FAST}
        variable=sum(per.values());assert variable<=revenue
        margin=revenue-variable
        # Explicit supplier risk: provider pays fixed setup and running costs.
        # Network receives a share of realized margin, not new money.
        share=margin*SHARE//100 if self.mode=="provider" else 0
        self.cash+=margin-share
        if self.mode=="provider":self.network_cash+=share
        self.tot["revenue"]+=revenue;self.tot["variable"]+=variable;self.tot["network_share"]+=share
        self.check()
        h=dict(epoch=e,opening=before,closing=self.cash,network_cash=self.network_cash or 0,
            active=sorted(self.active),dormant=sorted(self.dormant),maintenance=maint,
            revenue=revenue,variable=variable,share=share,
            gate_margin={str(g):r["fast_by_gate"][str(g)]*4*transport.TARIFF[g]*old.SCALE-per[str(g)] for g in transport.FAST},
            affordable=sum(c>=4 for j,t,s,d,c in rows),high_cap=sum(c>=8 for j,t,s,d,c in rows),
            unserved_affordable=sum(c>=4 for j,t,s,d,c in rows)-r["fast"],
            fast=r["fast"],normal_p95=r["normal_p95"],premium_p95=r["premium_p95"],
            guard_exclusions=r.get("guard_exclusions",0),builds=self.tot["builds"],wakes=self.tot["wakes"],
            sleeps=self.tot["sleeps"],retirements=self.tot["retirements"],
            capex=self.tot["capex"],wake_cost=self.tot["wake_cost"])
        self.history.append(h)

def simulate(mode,level,pattern,seed,controls):
    f=Lifecycle(mode,level);tot=collections.Counter()
    normal=[];premium=[];paid=[];paid_control=[];ih=[];dh=[]
    for e,(share,scenario) in enumerate(zip(*old.PATTERNS[pattern])):
        rows=old.work(seed,e,share);before,maint=f.begin(e)
        m=old.Epoch(scenario,rows,f.active,True);r=m.run()
        assert r["offered"]==r["delivered"] and r["spent"]+r["unused"]==r["budget"]
        assert set(r["paid_ids"])<=set(j for j,t,s,d,c in rows if c>=4)
        f.finish(e,r,rows,before,maint)
        ih.append(r["input_hash"]);dh.append(r["delivery_hash"])
        for j,t,s,d,cap in rows:(premium if cap else normal).append(r["delays"][j])
        paid.extend(r["delays"][j] for j in r["paid_ids"])
        paid_control.extend(controls[e][j] for j in r["paid_ids"])
        for k in ("offered","delivered","fast","cpu","hop_bytes","budget","spent","unused","guard_exclusions"):tot[k]+=r.get(k,0)
    f.check()
    assert tot["spent"]*old.SCALE==f.tot["revenue"] and tot["spent"]+tot["unused"]==tot["budget"]
    return dict(mode=mode,level=level,pattern=pattern,seed=seed,
        input_hash=gps.hashobj(ih),delivery_hash=gps.hashobj(dh),
        initial=f.initial,provider_initial=f.provider_initial,final=f.cash+(f.network_cash or 0),
        provider_final=f.cash if mode=="provider" else 0,network_final=f.network_cash if mode=="provider" else f.cash,
        net=f.cash+(f.network_cash or 0)-f.initial-f.provider_initial,
        normal_p95=gps.p95(normal),premium_p95=gps.p95(premium),
        normal_mean=sum(normal)/len(normal),premium_mean=sum(premium)/len(premium),
        paid_n=len(paid),paid_p95=gps.p95(paid) if paid else None,
        paid_control_p95=gps.p95(paid_control) if paid else None,
        paid_mean=sum(paid)/len(paid) if paid else None,
        paid_control_mean=sum(paid_control)/len(paid) if paid else None,
        paid_slower=sum(a>b for a,b in zip(paid,paid_control)),
        active_end=sorted(f.active),dormant_end=sorted(f.dormant),
        **f.tot,**tot,epochs=f.history)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    prior={}
    for path in sorted(Path(__file__).parent.glob("h3_premium_funding_verified_49007768353_rows_*.jsonl")):
        for line in path.read_text().splitlines():
            r=json.loads(line);prior[r["mode"],r["level"],r["pattern"],r["seed"]]=r
    assert len(prior)==180
    rows=[];a.out.write_text("")
    for pattern in old.PATTERNS:
        for level in old.COSTS:
            for seed in old.SEEDS:
                group=[];controls=None
                for mode in MODES:
                    if mode in ("neutral","guarded","zero_seed"):
                        r,c=old.simulate(mode,level,pattern,seed,controls)
                        if mode=="neutral":controls=c
                        prev=prior[mode,level,pattern,seed]
                        assert r==prev,("historical control mismatch",mode,level,pattern,seed)
                    else:r=simulate(mode,level,pattern,seed,controls)
                    group.append(r);rows.append(r)
                    print("FUND3_ROW",json.dumps(r,sort_keys=True),flush=True)
                    with a.out.open("a") as out:out.write(json.dumps(r,sort_keys=True)+"\n")
                assert len({r["input_hash"] for r in group})==len({r["delivery_hash"] for r in group})==1
    assert len(rows)==216 and all(r["offered"]==r["delivered"] for r in rows)
    # Do not force a favorable economic outcome or actual wake on every trace.
    # Record coverage; a missing event is a coverage limitation, not a pass.
    for level in old.COSTS:
        for mode in MODES:
            rs=[r for r in rows if r["mode"]==mode and r["level"]==level]
            print("FUND3_SUMMARY",json.dumps(dict(level=level,mode=mode,cases=len(rs),
              final_mean=sum(r["final"] for r in rs)/len(rs),
              net_positive=sum(r["net"]>=0 for r in rs),
              normal_p95=sum(r["normal_p95"] for r in rs)/len(rs),
              premium_p95=sum(r["premium_p95"] for r in rs)/len(rs),
              provider_recovered=sum(r.get("provider_final",0)>=r.get("provider_initial",1) for r in rs) if mode=="provider" else None,
              network_final_mean=sum(r.get("network_final",r["final"]) for r in rs)/len(rs),
              paid=sum(r["paid_n"] for r in rs),paid_slower=sum(r["paid_slower"] for r in rs),
              builds=sum(r.get("builds",0) for r in rs),sleeps=sum(r.get("sleeps",0) for r in rs),
              wakes=sum(r.get("wakes",0) for r in rs),retirements=sum(r.get("retirements",0) for r in rs),
              payback_reject=sum(r.get("payback_reject",0) for r in rs))),flush=True)
    print("FUND3_PASS",len(rows),"trajectories",sum(len(r["epochs"]) for r in rows),"epochs",sum(r["delivered"] for r in rows),"unique deliveries",flush=True)
if __name__=="__main__":main()
