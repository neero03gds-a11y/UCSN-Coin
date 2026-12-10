"""N-SN open logical routing: three traffic classes, no fixed path/edge count.

Every reachable first hop is considered, with one shortest simple suffix.
This is not enumeration of every simple path. Preserve the physical
budgets, immutable original edges and the logical dissemination recipients.
"""
import time
from collections import Counter,deque
from neural_overlay import NeuralModes,LocalGrowthGate
from three_modes import USER,SYSTEM,BLOCK,NAMES
from gate_controller import EPOCH,MIN_SPARE,MIN_GAIN,NODE_CAP,EDGE_CAP,ue,rp

class OpenPaths:
    def __init__(self,g):
        self.adj={n:tuple(sorted(g[n])) for n in g}
        self.cache={}
    def __getitem__(self,key):
        if key in self.cache:return self.cache[key]
        s,d=key
        assert s!=d
        dist={d:0};q=deque([d])
        while q:
            u=q.popleft()
            for v in self.adj[u]:
                if v!=s and v not in dist:
                    dist[v]=dist[u]+1;q.append(v)
        paths=[]
        for v in self.adj[s]:
            if v not in dist:continue
            p=[s,v]
            while p[-1]!=d:
                u=p[-1]
                opts=[w for w in self.adj[u] if w in dist and dist[w]==dist[u]-1]
                p.append(opts[(s*19+d*13+v*7+u)%len(opts)])
            paths.append(tuple(zip(p,p[1:])))
        paths.sort(key=lambda p:(len(p),(p[0][1]+13*s+7*d)%len(self.adj),p))
        assert paths and len({p[0][1] for p in paths})==len(paths)
        self.cache[key]=paths
        return paths

class OpenModes(NeuralModes):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.open_stats=Counter()
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        start=time.process_time_ns()
        ps=paths[s,d]
        name=NAMES[c]
        self.open_stats[name+"_max_candidates"]=max(self.open_stats[name+"_max_candidates"],len(ps))
        self.open_stats[name+"_more_than_8"]+=len(ps)>8
        self.open_stats[name+"_candidate_sum"]+=len(ps)
        if c==USER:
            self.route_cpu[name]+=time.process_time_ns()-start
            return super().pick(s,d,g,paths,cost,t,c,j,phase,geometric)
        try:
            # Distinct operating modes, not distinct physical links.
            # System messages prefer latency; block branches prefer direct
            # stable edges unless a detour gives meaningful cost benefit.
            if c==SYSTEM:
                key=s,d
                p=min(ps,key=cost)
                old=self.system.get(key)
                if old is None:self.metrics["system_initial"]+=1
                elif old!=p:self.metrics["system_crossover"]+=1
                self.system[key]=p
            else:
                assert self.base.has_edge(s,d)
                direct=((s,d),)
                best=min(ps,key=cost)
                p=best if cost(best)*1.25<cost(direct) else direct
                self.open_stats["block_detours"]+=len(p)>1
            assert p[0][0]==s and p[-1][1]==d and all(g.has_edge(*e) for e in p)
            assert all(a[1]==b[0] for a,b in zip(p,p[1:]))
            assert len({s,*[e[1] for e in p]})==len(p)+1
            self.metrics[name+"_messages"]+=1
            self.metrics[name+"_chosen_hops"]+=len(p)
            self.used[(s,d,c)].add(p)
            return p
        finally:self.route_cpu[name]+=time.process_time_ns()-start
    def open_report(self):
        return {k:self.open_stats[k] for k in (
            "user_max_candidates","system_max_candidates","block_max_candidates",
            "user_more_than_8","system_more_than_8","block_more_than_8",
            "user_candidate_sum","system_candidate_sum","block_candidate_sum","block_detours")}

class OpenGrowthGate(LocalGrowthGate):
    """Same local qualification/reward as closed policy, no fixed edge cap.

    One setup at a time remains an implementation throughput constraint,
    not a maximum number of connections. Actual port spare is checked.
    """
    def __init__(self,mob):
        super().__init__(mob,None)
    def propose(self,g,mob,t,dem_ema,flow_ema,dem,allow=True):
        start=time.process_time_ns()
        try:
            assert self.original<=mob and self.added==set(mob)-self.original
            eligible=[]
            for key in sorted(set(self.local)|set(self.weights)):
                a,b=key;n,h,w=self.local.get(key,(0,0.,0.))
                hops=h/max(1,n);wait=w/max(1,n)
                reward=n*max(0.,hops-1.)*(1+min(wait,8)/8)
                weight=.6*reward+.4*self.weights.get(key,0.)
                if weight<.05 and not n:
                    self.weights.pop(key,None);self.streak_local.pop(key,None);continue
                self.weights[key]=weight
                q=n>=4 and hops>=2 and wait>=.5
                self.streak_local[key]=self.streak_local[key]+1 if q else 0
                if self.streak_local[key]<2:continue
                self.local_qualified+=1
                if g.has_edge(a,b):continue
                spare=max(0.,min(EDGE_CAP,NODE_CAP-self.tx[a]/EPOCH,NODE_CAP-self.rx[b]/EPOCH))
                if spare<MIN_SPARE:continue
                val=weight*min(1.,spare*EPOCH/max(1,n))-MIN_GAIN
                self.scored+=1
                if val>0:eligible.append((val,ue(a,b)))
            self.active_candidates+=len(eligible)
            if not allow:self.reasons["pending_or_cutoff"]+=1;return None
            if not eligible:self.reasons["no_local_candidate"]+=1;return None
            val,edge=max(eligible)
            self.proposed+=1;self.gain_total+=val;self.reasons["open_growth"]+=1
            self.records.append((t,"open_growth",edge,round(val,3)))
            return edge
        finally:self.local_cpu_ns+=time.process_time_ns()-start
    def activate(self,g,mob,new):
        assert new not in mob and not g.has_edge(*new) and new[0]!=new[1]
        g.add_edge(*new);mob.add(new);self.added.add(new);self.home[new]=new
        self.activated+=1
        assert self.original<=mob
