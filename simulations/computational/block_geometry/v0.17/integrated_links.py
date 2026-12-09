"""Bounded v0.7 sampled shortcuts and optional v0.10-like equal-hop unicast.
No memory, pruning by utility, or extra network bandwidth.
"""
from collections import Counter, deque
import heapq, math, random

def edge(a,b):return tuple(sorted((a,b)))

def sample_candidates(candidates, old, sample_size, seed, initiator, epoch):
    # Identical candidate sampler to v0.7.
    pool=sorted(j for j in candidates if j!=old)
    rng=random.Random((seed+1)*1000000007+initiator*100003+epoch*1009)
    picked=rng.sample(pool,min(sample_size,len(pool)))
    if old in candidates:picked.append(old)
    return picked

def distances(net,s):
    d={s:0};q=deque([s])
    while q:
        u=q.popleft()
        for v in sorted(net[u]):
            if v not in d:d[v]=d[u]+1;q.append(v)
    return d

class Links:
    def __init__(self,net,lat,seed,enabled):
        self.net=net;self.lat=lat;self.seed=seed;self.n=len(net)
        self.base=[set(v) for v in net];self.base_edges=sum(map(len,net))//2
        self.hops=[distances(self.base,i) for i in range(self.n)]
        # 48/108 of v0.7 scaled to the v0.5 16-peer roster: seven initiators.
        self.init=random.Random(seed+519).sample(range(self.n),round(48*self.n/108)) if enabled else []
        self.active={};self.last={i:-100 for i in self.init};self.changes=0;self.samples=[]
    def adapt(self,t,online,info):
        before={edge(i,j) for i,j in self.active.items()}
        deg=Counter()
        for i,j in list(self.active.items()):
            if not online[i] or not online[j]:del self.active[i];self.changes+=1
            else:deg[i]+=1;deg[j]+=1
        for i in self.init:
            if not online[i] or t-self.last[i]<10:continue
            old=self.active.get(i)
            def value(j):
                r,q=info(i,j)
                return (self.hops[i][j]-1)*max(.1,r/(1+q))/(1+10*self.lat[i,j])
            cand=[j for j in range(self.n) if online[j] and j!=i and j not in self.base[i]
                  and (j==old or deg[j]<4) and (j==old or self.active.get(j)!=i)]
            if old is None and deg[i]>=4:continue
            if not cand:continue
            cand=sample_candidates(cand,old,8,self.seed,i,int(t//2))
            j=max(cand,key=lambda j:(value(j),-j))
            if old is not None and (j==old or value(j)<=1.75*value(old)):continue
            if old is not None:deg[i]-=1;deg[old]-=1;self.changes+=1
            self.active[i]=j;deg[i]+=1;deg[j]+=1;self.last[i]=t;self.changes+=1
        after={edge(i,j) for i,j in self.active.items()}
        removed=sorted(before-after);added=sorted(after-before)
        for a,b in removed:self.net[a].remove(b);self.net[b].remove(a)
        for a,b in added:self.net[a].add(b);self.net[b].add(a)
        assert len(after)<=len(self.init) and max(deg.values(),default=0)<=4
        assert all(self.base[i]<=self.net[i] for i in range(self.n))
        self.samples.append(len(after))
        return removed,added
    def mean_links(self):return sum(self.samples)/max(1,len(self.samples))

class EqualHop:
    """Same conservative candidate gates as v0.10; adapted to time-dependent
    v0.5 path costs. Source-local planned ports, no global allocator."""
    def __init__(self,n,enabled):
        self.n=n;self.enabled=enabled;self.epoch=-1
        self.plans={};self.requests=0;self.alternatives=0;self.changed=0;self.original_hops=0;self.selected_hops=0
    def choose(self,s,d,t,original,net,edge_info,lat,size):
        self.requests+=1;h=len(original)-1;self.original_hops+=h
        if not self.enabled or h<=1:
            self.selected_hops+=h;return original
        if int(t)!=self.epoch:self.plans.clear();self.epoch=int(t)
        # Directed graph of links considered up by the same source-local estimator.
        adj=[[] for _ in net];rev=[[] for _ in net]
        for u,ns in enumerate(net):
            for v in sorted(ns):
                if edge_info(u,v)[2]:adj[u].append(v);rev[v].append(u)
        dd=distances(rev,d)
        if dd.get(s)!=h:self.selected_hops+=h;return original
        def arrival(p):
            at=t
            for a,b in zip(p,p[1:]):
                free,bw,_=edge_info(a,b);at=max(at,free)+size*8/bw+lat[a,b]
            return at
        limit=t+1.20*(arrival(original)-t)
        # Monotonically decreasing hop distance means paths cannot cycle.
        # Positive costs permit best-first enumeration; at most 8 complete paths.
        heap=[(t,(s,))];paths=[]
        while heap and len(paths)<8:
            at,p=heapq.heappop(heap)
            if at>limit+1e-10:break
            u=p[-1]
            if u==d:paths.append(p);continue
            for v in adj[u]:
                if dd.get(v)!=dd[u]-1:continue
                free,bw,_=edge_info(u,v);nxt=max(at,free)+size*8/bw+lat[u,v]
                if nxt<=limit+1e-10:heapq.heappush(heap,(nxt,p+(v,)))
        if original not in paths:paths=[original]+paths[:7]
        self.alternatives+=len(paths)>1
        # Same-source planned port times only; never reads other sources' future sends.
        def cost(p):
            at=t
            for a,b in zip(p,p[1:]):
                free,bw,_=edge_info(a,b)
                planned=max(self.plans.get((s,a,'o'),0.),self.plans.get((s,b,'i'),0.))
                at=max(at,free)+size*8/bw+lat[a,b]+planned
            return at
        selected=min(paths,key=lambda p:(cost(p),p!=original,p)) if len(paths)>1 else original
        for a,b in zip(selected,selected[1:]):
            dt=size*8/edge_info(a,b)[1]
            for k in ((s,a,'o'),(s,b,'i')):self.plans[k]=self.plans.get(k,0.)+dt
        self.changed+=selected!=original;self.selected_hops+=len(selected)-1
        assert len(selected)==len(original) and len(set(selected))==len(selected)
        return selected
    def metrics(self):
        return dict(route_requests=self.requests,alternative_available=self.alternatives,
                    alternative_selected=self.changed,original_hops=self.original_hops,selected_hops=self.selected_hops)
