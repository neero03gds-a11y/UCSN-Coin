"""Stage 4: cost/time path selection with exact lower-bound pruning.

No numerical cap on allowed next hops. Skip evaluation only when a
nonnegative lower bound cannot beat the current objective. Three modes
remain distinct queues and counters; block recipient tree unchanged.
"""
import time
from neural_open_modes import OpenModes
from three_modes import USER,SYSTEM,BLOCK,NAMES
from cost_time_objective import Objective

class CostModes(OpenModes):
    def __init__(self,*args,time_weight=.5,**kwargs):
        super().__init__(*args,**kwargs)
        self.obj=Objective(1,1,time_weight)
        self.cost_stats=self.open_stats
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        start=time.process_time_ns()
        try:
            ps=paths[s,d];name=NAMES[c]
            assert ps and all(len(a)<=len(b) for a,b in zip(ps,ps[1:]))
            self.open_stats[name+"_max_candidates"]=max(self.open_stats[name+"_max_candidates"],len(ps))
            self.open_stats[name+"_more_than_8"]+=len(ps)>8
            self.open_stats[name+"_candidate_sum"]+=len(ps)
            offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps)
            best=None;rawbest=None;pred={};evaluated=0
            for i,p in enumerate(ps):
                # route_cost is length plus nonnegative queue/history costs.
                # Neural delay penalty is also nonnegative.
                lower=self.obj.score(len(p),len(p))
                if best is not None and lower>best[0]+1e-12:break
                raw=cost(p);assert raw+1e-12>=len(p)
                penalty=0.
                if c==USER:
                    e=p[0]
                    if e not in pred:
                        pred[e]=self.models[s].forward(self.features(e,c))[1] if self.learn else .5
                        self.learn_stats["predictions"]+=1
                    penalty=2*pred[e]
                # Model hop-bytes as cost and queue-weighted ticks as time.
                # Shared CPU for planning/training is separately accounted.
                value=self.obj.score(len(p),raw+penalty)
                tie=(0 if c==BLOCK and len(p)==1 else 1,(i-offset)%len(ps))
                row=(value,tie,p)
                if best is None or row<best:best=row
                rawrow=(raw,tie,p)
                if rawbest is None or rawrow<rawbest:rawbest=rawrow
                evaluated+=1
            assert best is not None
            p=best[2]
            self.cost_stats[name+"_evaluated"]+=evaluated
            self.cost_stats[name+"_pruned"]+=len(ps)-evaluated
            if c==USER:
                self.metrics["user_candidate_search"]+=1
                self.learn_stats["route_decisions"]+=1
                # Baseline on evaluated subset only; not comparable to the
                # earlier exhaustive route_neural_choices_changed metric.
                self.learn_stats["changed_choices"]+=p!=rawbest[2]
            elif c==SYSTEM:
                key=s,d;old=self.system.get(key)
                if old is None:self.metrics["system_initial"]+=1
                elif old!=p:self.metrics["system_crossover"]+=1
                self.system[key]=p
            else:
                assert self.base.has_edge(s,d)
                self.open_stats["block_detours"]+=len(p)>1
            assert p[0][0]==s and p[-1][1]==d and all(g.has_edge(*e) for e in p)
            assert all(a[1]==b[0] for a,b in zip(p,p[1:]))
            assert len({s,*[e[1] for e in p]})==len(p)+1
            self.metrics[name+"_messages"]+=1
            self.metrics[name+"_chosen_hops"]+=len(p)
            self.used[(s,d,c)].add(p)
            return p
        finally:self.route_cpu[NAMES[c]]+=time.process_time_ns()-start
    def cost_route_report(self):
        return {name+"_"+k:self.cost_stats[name+"_"+k] for name in NAMES for k in ("evaluated","pruned")}
