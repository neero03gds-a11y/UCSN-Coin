"""Add-only T03.2-style congestion gate. Original links never retired.
The physical port and directional edge budgets are inherited unchanged.
No future measurements, no true distributed discovery or setup traffic.
"""
from collections import Counter
import networkx as nx
from gate_controller import (Gate,ue,rp,EPOCH,STREAK,MIN_DEMAND,MIN_HOPS,
    MEAN_WAIT,DELAYED_FRACTION,MIN_SPARE,MIN_GAIN,N,REG,GROUPS,NODE_CAP,EDGE_CAP)

class GrowthGate(Gate):
    def __init__(self,mob,limit):
        super().__init__(mob)
        self.original=set(mob)
        self.limit=limit
        self.added=set()
        self.new_hops=Counter()
        self.proposed=0
        self.activated=0
        self.scored=0
    def observe(self,e,p,wait):
        super().observe(e,p,wait)
        if ue(*e) in self.added:self.new_hops[ue(*e)]+=1
    def propose(self,g,mob,t,dem_ema,flow_ema,dem,allow=True):
        assert self.original<=mob and self.added==set(mob)-self.original
        qualified=set()
        for k in sorted(set(self.hops)|set(dem)|set(self.streak)):
            h=self.hops[k];w=self.wait[k]/max(1,h)
            f=self.delayed[k]/max(1,h)
            q=k[0]!=k[1] and dem[k]>=MIN_DEMAND and h>=MIN_HOPS and w>=MEAN_WAIT and f>=DELAYED_FRACTION
            self.streak[k]=self.streak[k]+1 if q else 0
            if self.streak[k]>=STREAK:qualified.add(k)
        self.active_candidates+=len(qualified)
        self.records.append((t,[(k,dem[k],round(self.wait[k]/max(1,self.hops[k]),3),round(self.delayed[k]/max(1,self.hops[k]),3),self.streak[k]) for k in sorted(qualified)]))
        if not allow:
            self.reasons["pending_or_cutoff"]+=1;return None
        if len(self.added)>=self.limit:
            self.reasons["growth_cap"]+=1;return None
        if not qualified:
            self.reasons["no_persistent_congestion"]+=1;return None
        graph=nx.DiGraph()
        graph.add_nodes_from(range(N))
        for a,b in g.edges:
            for e in ((a,b),(b,a)):
                graph.add_edge(*e,weight=1+self.edge_wait[e]/max(1,self.edge_use[e]))
        dd=dict(nx.all_pairs_dijkstra_path_length(graph,weight="weight"))
        added_degree=Counter(n for e in self.added for n in e)
        best=None
        for pair in sorted(qualified,key=lambda k:(-self.wait[k],k))[:3]:
            flows=[(s,d,w) for (s,d),w in sorted(flow_ema.items()) if w>.15 and rp(s,d)==pair]
            for a in GROUPS[pair[0]]:
                for b in GROUPS[pair[1]]:
                    if a==b or g.has_edge(a,b) or added_degree[a]>=1 or added_degree[b]>=1:continue
                    ab=max(0,min(EDGE_CAP,NODE_CAP-self.tx[a]/EPOCH,NODE_CAP-self.rx[b]/EPOCH))
                    ba=max(0,min(EDGE_CAP,NODE_CAP-self.tx[b]/EPOCH,NODE_CAP-self.rx[a]/EPOCH))
                    if ab+ba<MIN_SPARE:continue
                    ga=gb=wa=wb=0.
                    for s,d,w in flows:
                        da=dd[s][a]+1+dd[b][d];db=dd[s][b]+1+dd[a][d]
                        gain=max(0,dd[s][d]-min(da,db))
                        if da<=db:ga+=w*gain;wa+=w
                        else:gb+=w*gain;wb+=w
                    val=ga*min(1,ab*EPOCH/max(.01,wa))+gb*min(1,ba*EPOCH/max(.01,wb))-MIN_GAIN
                    self.scored+=1
                    if val>0:
                        candidate=(val,ue(a,b))
                        if best is None or candidate>best:best=candidate
        if best is None:
            self.reasons["no_net_gain_or_ports"]+=1;return None
        val,new=best
        self.proposed+=1;self.gain_total+=val;self.reasons["growth"]+=1
        self.records.append((t,"growth",new,round(val,3)))
        return new
    def activate(self,g,mob,new):
        assert new not in mob and not g.has_edge(*new)
        assert len(self.added)<self.limit
        assert not any(n in e for n in new for e in self.added)
        g.add_edge(*new);mob.add(new);self.added.add(new);self.home[new]=new
        self.activated+=1
        assert self.original<=mob
    def metrics(self,mob):
        out=super().metrics(mob)
        out["original_mobile_edges"]=len(self.original&mob)
        return out
    def growth_report(self):
        return dict(growth_requested=self.proposed,growth_activated=self.activated,
                    growth_scored=self.scored,growth_hops=sum(self.new_hops.values()),
                    growth_used_edges=sum(v>0 for v in self.new_hops.values()),
                    growth_edge_hops=repr(sorted(self.new_hops.items())))
