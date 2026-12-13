"""I3c3c2: source-local deterministic open USER routing.

One locally known outgoing stable or authenticated shortcut edge followed
by a simple stable suffix. A bounded detour is permitted. No remote queue
oracle, neural inference, continuous ping, or change to financial/block
routing. The original signed regional negotiation and retry stay intact.
"""
from collections import deque
from dataclasses import replace
from h3_i3c3c1_retry_wire import RetryWire
from h3_i3c3a_regional_wire import candidate,WINDOW,SETUP
from h3_i3c2b_adaptive_helper import AdaptiveHelperWire
from h3_i3b2_shared_user_wire import UserWire
from h3_i3a1_m1_wire import NODE_CAP,EDGE_CAP,SUBTICKS

ROUTE=2000
HOP_WEIGHT=4
MAX_DETOUR=2

def suffix_dist(graph,source,dest):
    """Exact lower bound in stable topology excluding the visited source."""
    dist={dest:0};q=deque([dest])
    while q:
        u=q.popleft()
        for v in sorted(graph[u]):
            if v!=source and v not in dist:
                dist[v]=dist[u]+1;q.append(v)
    return dist

def choose(graph,source,dest,original,extra,depth,serial):
    assert original[0]==source and original[-1]==dest
    dist=suffix_dist(graph,source,dest)
    neighbors=sorted(set(graph[source])|set(extra))
    best=None;chosen=None;pruned=0;considered=0
    limit=len(original)-1+MAX_DETOUR
    for v in neighbors:
        if v not in dist or 1+dist[v]>limit:
            pruned+=1;continue
        hops=1+dist[v]
        # Nonnegative local queue pressure plus exact stable suffix bound.
        bound=HOP_WEIGHT*hops
        if best is not None and bound>best[0]:
            pruned+=1;continue
        score=(bound+depth(v),hops,(v-serial)%len(graph),v)
        considered+=1
        if best is not None and score>=best:
            continue
        path=[source,v]
        while path[-1]!=dest:
            u=path[-1]
            path.append(min(w for w in graph[u] if dist.get(w)==dist[u]-1))
        assert len(path)==len(set(path)) and len(path)-1==hops
        best=score;chosen=tuple(path)
    assert chosen is not None
    return chosen,considered,pruned

class OpenRouteWire(RetryWire):
    def __init__(self,*args,open_routes=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.open_routes=open_routes
        assert not open_routes or self.retry
        self.route_reservations={}
        # Matched post-drain targeted replay train. First establish a link
        # to owner 0, then offer original bytes to owner 1 as well. This
        # exercises a shortcut as the first hop of a longer USER path.
        # Same offered bytes and arrival times in every arm.
        plan=list(self.user_due);first={x[2].path[-1]:x[2] for x in plan if x[0]==0}
        assert 0 in first and 1 in first
        serial=max(x[1] for x in plan)
        for t,d,count in ((820,0,12),(836,0,2),(837,1,2),(844,1,2),
                          (852,0,2),(853,1,2),(860,1,2),(868,0,2),(869,1,2)):
            for _ in range(count):
                serial+=1;plan.append((t,serial,replace(first[d],serial=serial)))
        self.user_due=deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_expected=len(plan)

    def submit_user(self,p):
        if not self.open_routes:
            return super().submit_user(p)
        self.cpu.add(p.path[0],"user_route",ROUTE,lambda p=p:self.route_user(p))

    def route_user(self,p):
        s,d=p.path[0],p.path[-1];e=(s,d)
        self.regional_original_hops+=len(p.path)-1
        self.regional_original_bytes+=len(p.raw)*(len(p.path)-1)
        if e not in self.original_block_edges and e not in self.original_system_edges:
            q=self.observed[e]
            while q and q[0]<self.now-WINDOW:q.popleft()
            q.append(self.now)
            local_depth=sum(len(self.user_queue[a,b]) for a,b in self.original_block_edges if a==s)
            if e not in self.links and candidate(p.path,len(q),local_depth):
                self.links[e]="opening";self.reserved[e]=set()
                self.stats["regional_open_requested"]+=1
                self.cpu.add(s,"regional_setup_tx",SETUP,lambda e=e:self.start_open(e))
        extra={b for a,b in self.links if a==s and self.links[a,b]=="open"
               and len(self.user_queue[a,b])<EDGE_CAP*SUBTICKS}
        path,n,pruned=choose(self.block_stage.graph,s,d,p.path,extra,
                              lambda v:len(self.user_queue[s,v]),p.serial)
        self.stats["open_route_decisions"]+=1
        self.stats["open_route_considered"]+=n
        self.stats["open_route_pruned"]+=pruned
        self.stats["open_route_changed"]+=int(path!=p.path)
        self.stats["open_route_detours"]+=int(len(path)>len(p.path))
        delta=len(p.path)-len(path)
        self.stats["regional_saved_hops"]+=delta
        self.stats["regional_saved_bytes"]+=len(p.raw)*delta
        edge=path[:2]
        assert all(x in self.original_block_edges for x in zip(path[1:],path[2:]))
        if edge not in self.original_block_edges:
            assert edge[1] in extra and self.links[edge]=="open"
            assert p.serial not in self.route_reservations
            self.route_reservations[p.serial]=edge
            self.reserved[edge].add(p.serial)
            self.last_use[edge]=self.now
            self.stats["regional_used"]+=1
            self.stats["open_route_multihop_shortcut"]+=int(len(path)>2)
            self.stats["regional_peak_reserved"]=max(self.stats["regional_peak_reserved"],len(self.reserved[edge]))
        else:
            self.stats["open_route_stable_changed"]+=int(path!=p.path)
        UserWire.submit_user(self,replace(p,path=path))

    def arrive_user(self,p,a,b):
        if not self.open_routes:
            return super().arrive_user(p,a,b)
        edge=self.route_reservations.get(p.serial)
        if edge is not None and p.index==0:
            assert edge==(a,b)==p.path[:2] and self.links[edge] in ("open","draining")
            assert p.serial in self.reserved[edge]
            self.reserved[edge].remove(p.serial);del self.route_reservations[p.serial]
            self.last_use[edge]=self.now
            self.stats["regional_delivered"]+=1
            self.stats["open_route_multihop_delivered"]+=int(len(p.path)>2)
        return AdaptiveHelperWire.arrive_user(self,p,a,b)

    def check_user(self,cpu):
        super().check_user(cpu)
        if not self.open_routes:
            assert not self.route_reservations and not self.stats["open_route_decisions"]
            return
        s=self.stats
        assert not self.route_reservations
        assert s["open_route_decisions"]==s["user_origin_frames"]==cpu["cpu_completed_user_route"]
        assert cpu["cpu_used_user_route_msu"]==ROUTE*s["open_route_decisions"]
        assert s["open_route_multihop_shortcut"]==s["open_route_multihop_delivered"]
        assert s["open_route_changed"]>0 and s["open_route_stable_changed"]>0

def open_controls():
    import networkx as nx
    g=nx.Graph([(0,1),(1,2),(2,3),(0,4),(4,5),(5,3),(3,6)])
    p=(0,1,2,3)
    path,_,_=choose(g,0,3,p,{6},lambda v:0,1)
    assert path==(0,6,3)
    path,_,_=choose(g,0,3,p,{6},lambda v:100 if v==6 else 0,4)
    assert path==(0,4,5,3)
    path,_,_=choose(g,0,3,p,set(),lambda v:20 if v==1 else 0,1)
    assert path==(0,4,5,3)
    print("I3C3C2_OPEN_ROUTE_CONTROL_PASS",flush=True)
