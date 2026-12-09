"""Equal-hop routing extension of UCSN v0.7 adaptive_random8_slow."""
import heapq
import random
import numpy as np
from scipy.sparse.csgraph import floyd_warshall

class EqualRoutes:
    def __init__(self, mode, seed, n):
        if mode not in ('original','equal_random','equal_load','equal_split','equal_split_shared'): raise ValueError(mode)
        self.mode=mode; self.rng=random.Random(seed+810719); self.n=n
        self.eligible=self.alternatives=self.changed=self.requests=self.base_hops=self.selected_hops=0
        self.own_out=np.zeros((n,n)); self.own_in=np.zeros((n,n)); self.epoch=None
        self.shared_out=np.zeros(n); self.shared_in=np.zeros(n)
        self.message_bytes=self.alt_bytes=self.changed_bytes=0
        self.tx_alts=self.bg_alts=self.tx_changed=self.bg_changed=0

    def rebuild(self,t,adj,w,lat,bandwidth,stale_wait):
        self.adj=[tuple(sorted(a)) for a in adj]; self.w=w; self.lat=lat
        self.bandwidth=bandwidth; self.stale_wait=stale_wait; self.cache={}
        # Source-local dispatch accounting, not remote real-time observations.
        if self.epoch!=int(t):
            self.own_out.fill(0); self.own_in.fill(0); self.shared_out.fill(0); self.shared_in.fill(0); self.epoch=int(t)
        if self.mode=='original': return
        self.hops=floyd_warshall(w,directed=True,unweighted=True)
        self.suffix=np.full((self.n,self.n),np.inf); np.fill_diagonal(self.suffix,0.)
        # Cheapest weighted suffix within minimum-hop routes: A* lower bound.
        for h in range(1,int(np.max(self.hops[np.isfinite(self.hops)]))+1):
            for i,d in zip(*np.where(self.hops==h)):
                self.suffix[i,d]=min(w[i,j]+self.suffix[j,d] for j in self.adj[i] if self.hops[j,d]==h-1)

    def candidates(self,s,d,original):
        key=(s,d)
        if key in self.cache:return self.cache[key]
        h=len(original)-1
        # Preserve weighted v0.7 route when it deliberately uses more hops.
        if h<=1 or self.hops[s,d]!=h:
            self.cache[key]=(original,);return (original,)
        # At most eight cheapest equal-hop paths; no loop (hop distance decreases).
        frontier=[(float(self.suffix[s,d]),0.,(s,))];paths=[]
        limit=1.20*sum(self.w[a,b] for a,b in zip(original,original[1:]))
        while frontier and len(paths)<8:
            est,cost,p=heapq.heappop(frontier)
            if est>limit+1e-12:break
            i=p[-1]
            if i==d:paths.append(p);continue
            for j in self.adj[i]:
                if self.hops[j,d]!=self.hops[i,d]-1:continue
                nc=cost+self.w[i,j]
                heapq.heappush(frontier,(float(nc+self.suffix[j,d]),float(nc),p+(j,)))
        if original not in paths:paths=[original]+paths[:7]
        result=tuple(paths)
        assert all(len(p)==len(original) and len(set(p))==len(p) for p in result)
        self.cache[key]=result;return result

    def choose(self,s,d,original,size):
        self.requests+=1;self.base_hops+=len(original)-1;self.message_bytes+=size
        if self.mode=='original': selected=original
        else:
            paths=self.candidates(s,d,original)
            self.eligible+=len(original)>2 and self.hops[s,d]==len(original)-1
            self.alternatives+=len(paths)>1
            if len(paths)>1:
                self.alt_bytes+=size
                if size==250:self.tx_alts+=1
                else:self.bg_alts+=1
            if self.mode=='equal_random':
                selected=self.rng.choice(paths) if len(paths)>1 else original
            else:
                # Actual packet size, stale outgoing wait and source's own recent
                # planned port work. Shared endpoints are not free capacity.
                def cost(p):
                    return sum(self.lat[a,b]+size*8/min(self.bandwidth[a],self.bandwidth[b])+min(.25,self.stale_wait[a])+max(self.own_out[s,a],self.own_in[s,b]) for a,b in zip(p,p[1:]))
                if self.mode.startswith('equal_split') and len(paths)>1:
                    # Route whole messages probabilistically, across the same bounded
                    # equal-hop candidates, including BOTH tx and background bytes.
                    # The shared arm is an idealized coordinated reference only.
                    def split_cost(p):
                        if self.mode=='equal_split_shared':
                            return sum(self.lat[a,b]+size*8/min(self.bandwidth[a],self.bandwidth[b])+min(.25,self.stale_wait[a])+max(self.shared_out[a],self.shared_in[b]) for a,b in zip(p,p[1:]))
                        return cost(p)
                    costs=[max(1e-9,split_cost(p)) for p in paths]
                    weights=[(min(costs)/c)**2 for c in costs]
                    selected=self.rng.choices(paths,weights=weights,k=1)[0]
                else:
                    selected=min(paths,key=lambda p:(cost(p),p!=original,p)) if len(paths)>1 else original
                for a,b in zip(selected,selected[1:]):
                    dt=size*8/min(self.bandwidth[a],self.bandwidth[b]);self.own_out[s,a]+=dt;self.own_in[s,b]+=dt
                    self.shared_out[a]+=dt;self.shared_in[b]+=dt
        self.changed+=selected!=original;self.selected_hops+=len(selected)-1
        if selected!=original:
            self.changed_bytes+=size
            if size==250:self.tx_changed+=1
            else:self.bg_changed+=1
        assert len(selected)==len(original)
        return selected

    def metrics(self):
        return dict(route_requests=self.requests,eligible_equal=self.eligible,alternative_available=self.alternatives,alternative_selected=self.changed,reference_planned_hops=self.base_hops,selected_planned_hops=self.selected_hops,planned_message_bytes=self.message_bytes,alternative_available_bytes=self.alt_bytes,alternative_selected_bytes=self.changed_bytes,tx_alternative_available=self.tx_alts,bg_alternative_available=self.bg_alts,tx_alternative_selected=self.tx_changed,bg_alternative_selected=self.bg_changed)
