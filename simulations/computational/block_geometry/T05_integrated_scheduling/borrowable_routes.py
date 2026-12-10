"""Borrowable route roles with non-exclusive block/control transport.
No extra bandwidth. Fixed is a preferred system path, not a closed pipe.
All decisions use the inherited stale route-cost estimate. No new fault claims.
"""
from collections import Counter, defaultdict

class BorrowableRoutes:
    def __init__(self,dynamic,epoch=20,active_ticks=5):
        assert dynamic in (1,2)
        self.dynamic=dynamic
        self.epoch=epoch
        self.active_ticks=active_ticks
        self.state={}
        self.metrics=Counter()
        self.used=defaultdict(set)
        self.used_class=defaultdict(set)
    @staticmethod
    def edges(p):
        return {tuple(sorted(e)) for e in p}
    def pick(self,s,d,paths,cost,t,system,block=False,baseline=None):
        key=s,d
        cls="block" if block else "system" if system else "user"
        assert paths and baseline in paths
        # The baseline block path is never restricted by payment lane roles.
        selected=baseline
        if not block:
            old=self.state.get(key)
            ranked=sorted(paths,key=lambda p:(cost(p),len(p),p))
            if old is None:
                # Do not impose roles on pairs that have never had system demand.
                if system:
                    old=dict(fixed=ranked[0],dynamic=(),epoch=-1,last_system=t,
                             counts=Counter(),active=0)
                    self.state[key]=old
            if old is not None:
                fresh=old["epoch"]!=t//self.epoch
                invalid=old["fixed"] not in paths or any(p not in paths for p in old["dynamic"])
                if fresh or invalid:
                    fixed=old["fixed"]
                    if fixed not in paths:
                        fixed=ranked[0];self.metrics["invalid_remaps"]+=1
                    elif fresh and cost(fixed)>1.5*cost(ranked[0]) and cost(fixed)-cost(ranked[0])>=2:
                        fixed=ranked[0];self.metrics["congestion_remaps"]+=1
                    remain=[p for p in ranked if p!=fixed];chosen=[];used=self.edges(fixed)
                    for _ in range(min(self.dynamic,max(0,len(paths)-2))):
                        p=min(remain,key=lambda p:(len(used & self.edges(p)),cost(p),p))
                        chosen.append(p);remain.remove(p);used.update(self.edges(p))
                    self.metrics["reduced_dynamic_epochs"]+=int(len(chosen)<self.dynamic)
                    if fresh:
                        ratio=old["counts"]["system"]/max(1,sum(old["counts"].values()))
                        if old["epoch"]<0:ratio=float(system)
                        active=min(len(chosen),int(ratio>=.20)+int(ratio>=.60))
                        self.metrics["role_switches"]+=abs(active-old["active"])
                        old["counts"]=Counter()
                    else:active=min(old["active"],len(chosen))
                    old.update(fixed=fixed,dynamic=tuple(chosen),active=active,epoch=t//self.epoch)
                old["counts"][cls]+=1
                fixed=old["fixed"];shared=old["dynamic"];preferred=[fixed,*shared[:old["active"]]]
                if system:
                    old["last_system"]=t
                    best=min(preferred,key=lambda p:(cost(p),len(p),p))
                    # Prefer roles only when reasonably close to best. A deadline
                    # must not be sacrificed merely to retain a route label.
                    if cost(best)<=1.15*cost(baseline):
                        selected=best
                    else:self.metrics["system_fallback"]+=1
                    self.metrics["system_fixed"]+=int(selected==fixed)
                    self.metrics["system_dynamic"]+=int(selected in shared)
                elif t-old["last_system"]<self.active_ticks:
                    ordinary=[p for p in ranked if p not in preferred]
                    if baseline in preferred and ordinary and cost(ordinary[0])<=1.10*cost(baseline):
                        selected=ordinary[0];self.metrics["user_yields"]+=1
                    elif baseline in preferred:self.metrics["active_borrow"]+=1
                elif baseline in preferred:self.metrics["idle_borrow"]+=1
        self.used[key].add(selected)
        self.used_class[(key,cls)].add(selected)
        self.metrics["messages"]+=1
        self.metrics["block_messages"]+=int(block)
        self.metrics["block_unchanged"]+=int(block and selected==baseline)
        return selected
    def report(self):
        m={k:self.metrics[k] for k in ("invalid_remaps","congestion_remaps","reduced_dynamic_epochs",
           "role_switches","system_fallback","system_fixed","system_dynamic","user_yields",
           "active_borrow","idle_borrow","messages","block_messages","block_unchanged")}
        m.update(used_pairs=len(self.used),used_route_sum=sum(map(len,self.used.values())),
                 used_route_max=max(map(len,self.used.values()),default=0),
                 used_multiroute_pairs=sum(len(v)>1 for v in self.used.values()))
        for cls in ("block","system","user"):
            v=[len(paths) for (key,c),paths in self.used_class.items() if c==cls]
            m[cls+"_used_pairs"]=len(v);m[cls+"_used_route_sum"]=sum(v)
        return m
