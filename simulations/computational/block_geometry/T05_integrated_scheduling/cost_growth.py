"""Stage 2: cost-aware growth and safe retirement of learned edges only.

A local source/destination-region demand estimate proposes edges. A shared
simulator arbiter checks endpoint port spare, cost and current adjacency.
Shortest-hop estimates are proxies, not measured counterfactual latency.
"""
from collections import Counter,defaultdict
import time,networkx as nx
from neural_open_modes import OpenGrowthGate
from gate_controller import EPOCH,MIN_SPARE,NODE_CAP,EDGE_CAP,REG,ue
from cost_time_objective import Prices,Objective,Resources

class CostGrowthGate(OpenGrowthGate):
    def __init__(self,mob,time_weight=.5):
        super().__init__(mob)
        self.prices=Prices();self.obj=Objective(1,1,time_weight)
        self.regional_streak=Counter();self.edge_birth={};self.bad=Counter()
        self.retired=0;self.blocked_retire=0;self.proposal_checks=0
        self.edge_ticks=0;self.setup_count=0;self.epoch_decisions=0
    def account_tick(self):
        self.edge_ticks+=len(self.added)
    def propose(self,g,mob,t,dem_ema,flow_ema,dem,allow=True):
        start=time.process_time_ns()
        try:
            assert self.original<=mob and self.added==set(mob)-self.original
            groups=defaultdict(list)
            for (s,d),(n,h,w) in self.local.items():
                if n:groups[s,REG[d]].append((d,n,h,w))
            best=None
            for key in sorted(set(groups)|set(self.regional_streak)):
                s,reg=key;flows=groups[key];count=sum(f[1] for f in flows)
                hops=sum(f[2] for f in flows)/max(1,count)
                waits=sum(f[3] for f in flows)/max(1,count)
                q=count>=4 and hops>=2 and waits>=.25
                self.regional_streak[key]=self.regional_streak[key]+1 if q else 0
                if self.regional_streak[key]<2:continue
                self.local_qualified+=1
                if not allow:continue
                ds=nx.single_source_shortest_path_length(g,s)
                for d,_,_,_ in flows:
                    if g.has_edge(s,d):continue
                    spare=max(0.,min(EDGE_CAP,NODE_CAP-self.tx[s]/EPOCH,NODE_CAP-self.rx[d]/EPOCH))
                    if spare<MIN_SPARE:continue
                    dd=nx.single_source_shortest_path_length(g,d)
                    # Forecast three epochs of the observed cohort, limited
                    # by actual port spare. The same candidate pays setup and
                    # maintenance, even when its expected hop savings are zero.
                    saved=sum(n*max(0,ds[x]-1-dd[x]) for x,n,_,_ in flows)
                    saved*=3*min(1.,spare*EPOCH/max(1,count))
                    cost=self.prices.cost(Resources(edge_ticks=3*EPOCH,setup=1,memory_ticks=256*3*EPOCH))
                    before=self.prices.cost(Resources(hops=saved))
                    # Saved hops approximate saved propagation ticks; don't
                    # add observed wait again as if guaranteed to disappear.
                    score=self.obj.improvement(before,saved,cost,0)
                    self.proposal_checks+=1;self.scored+=1
                    if score>0:
                        row=(score,ue(s,d))
                        if best is None or row>best:best=row
            if best is None:return None
            self.proposed+=1;self.gain_total+=best[0]
            self.records.append((t,"cost_growth",best[1],round(best[0],3)))
            return best[1]
        finally:self.local_cpu_ns+=time.process_time_ns()-start
    def activate(self,g,mob,new,t=0):
        super().activate(g,mob,new)
        self.edge_birth[new]=t;self.bad[new]=0;self.setup_count+=1
    def retirement(self,g,mob,t,reserved):
        start=time.process_time_ns()
        try:
            self.epoch_decisions+=1
            for e in sorted(self.added):
                if t-self.edge_birth[e]<3*EPOCH:continue
                # Optimistic bound on saved hops of this direct link.
                # If even this estimate doesn't pay maintenance, mark idle.
                a,b=e;used=self.edge_use[e]+self.edge_use[e[::-1]]
                h=g.copy();h.remove_edge(*e)
                saved=used*max(0,nx.shortest_path_length(h,a,b)-1)
                maintain=self.prices.cost(Resources(edge_ticks=EPOCH,memory_ticks=256*EPOCH))
                net=self.obj.improvement(self.prices.cost(Resources(hops=saved)),saved,maintain,0)
                self.bad[e]=self.bad[e]+1 if net<0 else 0
                if self.bad[e]<3:continue
                # No queued or in-flight packet may still require this edge.
                if reserved.get(e,0) or reserved.get(e[::-1],0):
                    self.blocked_retire+=1;continue
                g.remove_edge(*e);mob.remove(e);self.added.remove(e)
                self.home.pop(e);self.edge_birth.pop(e);self.bad.pop(e)
                self.retired+=1;self.records.append((t,"retire",e))
                assert nx.is_connected(g) and self.original<=mob
                return e
            return None
        finally:self.local_cpu_ns+=time.process_time_ns()-start
    def cost_report(self):
        return dict(cost_growth_retired=self.retired,cost_growth_blocked_retire=self.blocked_retire,
                    cost_growth_proposals_scored=self.proposal_checks,cost_growth_edge_ticks=self.edge_ticks,
                    cost_growth_setups=self.setup_count,cost_growth_epochs=self.epoch_decisions)
