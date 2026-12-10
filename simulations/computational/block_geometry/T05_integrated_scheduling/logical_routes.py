"""Per-directed-pair logical route roles, independent of the ledger.
A route role is not a physical bandwidth reservation. In-flight paths remain
immutable and are drained by the inherited transport when an edge is retired.
"""
from collections import Counter

class RouteRoles:
    def __init__(self, dynamic, epoch=20, improvement=1.5):
        assert dynamic in (0,1,2)
        self.dynamic=dynamic
        self.epoch=epoch
        self.improvement=improvement
        self.state={}
        self.metrics=Counter()

    @staticmethod
    def edges(path):
        return {tuple(sorted(e)) for e in path}

    def pick(self,s,d,paths,cost,t,system):
        assert paths
        key=s,d
        cls="system" if system else "user"
        # Preserve at least one user-only path whenever the candidates permit.
        # Distinct candidate routes can still share edges/ports.
        if len(paths)==1:
            self.metrics["degraded_messages"]+=1
            self.state.pop(key,None)
            return paths[0]
        ranked=sorted(paths,key=lambda p:(cost(p),len(p),p))
        old=self.state.get(key)
        new_epoch=old is None or t//self.epoch!=old["epoch"]
        invalid=old is not None and (old["fixed"] not in paths or any(p not in paths for p in old["dynamic"]))
        if new_epoch or invalid:
            fixed=old["fixed"] if old else ranked[0]
            if fixed not in paths:
                fixed=ranked[0]
                self.metrics["fixed_invalid_remaps"]+=1
            elif old and new_epoch and cost(fixed)>self.improvement*cost(ranked[0]) and cost(fixed)-cost(ranked[0])>=2:
                fixed=ranked[0]
                self.metrics["fixed_congestion_remaps"]+=1
            dynamic=[]
            remaining=[p for p in ranked if p!=fixed]
            used=self.edges(fixed)
            for _ in range(min(self.dynamic,len(paths)-2)):
                p=min(remaining,key=lambda p:(len(used & self.edges(p)),cost(p),p))
                dynamic.append(p);remaining.remove(p);used.update(self.edges(p))
            if len(dynamic)<self.dynamic:self.metrics["reduced_dynamic_epochs"]+=1
            counts=old["counts"] if old else Counter()
            if old and not new_epoch: counts=old["counts"]
            ratio=counts["system"]/max(1,sum(counts.values()))
            # One lane is activated at >=20% system demand, two at >=60%.
            # Idle/user-only epochs return shared lanes to user traffic.
            # On the first use of a pair, the first message determines the ratio.
            if old is None:ratio=float(system)
            nsys=min(len(dynamic),int(ratio>=.20)+int(ratio>=.60))
            roles={p:("system" if i<nsys else "user") for i,p in enumerate(dynamic)}
            if old:
                self.metrics["dynamic_role_switches"]+=sum(old["roles"][p]!=roles[p] for p in set(old["roles"]) & set(roles))
                self.metrics["dynamic_route_remaps"]+=len(set(dynamic)-set(old["dynamic"]))
            self.metrics["role_epochs"]+=1
            self.metrics["overlapping_dynamic_routes"]+=sum(bool(self.edges(fixed)&self.edges(p)) for p in dynamic)
            old=dict(fixed=fixed,dynamic=tuple(dynamic),roles=roles,epoch=t//self.epoch,counts=Counter() if new_epoch else counts)
            self.state[key]=old
        fixed=old["fixed"];roles=old["roles"];dyn=set(old["dynamic"])
        old["counts"][cls]+=1
        allowed=([fixed] if system else [p for p in ranked if p!=fixed and p not in dyn])+[p for p in dyn if roles[p]==cls]
        assert allowed
        selected=min(allowed,key=lambda p:(cost(p),len(p),p))
        assert (selected!=fixed or system) and (selected not in dyn or roles[selected]==cls)
        self.metrics["fixed_system_messages"]+=int(selected==fixed)
        self.metrics["dynamic_system_messages"]+=int(selected in dyn and system)
        self.metrics["dynamic_user_messages"]+=int(selected in dyn and not system)
        self.metrics["ordinary_user_messages"]+=int(selected!=fixed and selected not in dyn)
        return selected

    def report(self):
        return {k:self.metrics[k] for k in (
            "fixed_system_messages","dynamic_system_messages","dynamic_user_messages",
            "ordinary_user_messages","degraded_messages","fixed_invalid_remaps",
            "fixed_congestion_remaps","dynamic_role_switches","dynamic_route_remaps",
            "role_epochs","overlapping_dynamic_routes","reduced_dynamic_epochs")}
