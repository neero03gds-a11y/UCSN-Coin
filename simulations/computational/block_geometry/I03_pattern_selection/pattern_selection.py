"""Exact R2: translated FCC stencil, 12-bit occupancy, direct radius-2 lookup,
rolling time buckets. Local monotone acceptance only; unchanged selection rule.
"""
from collections import defaultdict
from math import floor
from functools import lru_cache
from ucsn_geometry_sim import D3
from fast_selection import owner
from temporal_links import fcc_distance
from t01_multipath import TICK_MS
from ledger_stage import WINDOW

OFF1=tuple(D3)
OFF2=tuple(sorted((set(OFF1)|{(a[0]+b[0],a[1]+b[1],a[2]+b[2]) for a in OFF1 for b in OFF1})-{(0,0,0)}))
BIT={d:1<<i for i,d in enumerate(OFF1)}
UPDATE=tuple((dx,dy,dz,BIT[(-dx,-dy,-dz)]) for dx,dy,dz in OFF1)
SPATIAL=tuple((dx,dy,dz,1 if (dx,dy,dz) in BIT else 2) for dx,dy,dz in OFF2)
assert len(OFF1)==12 and len(OFF2)==54

@lru_cache(maxsize=100000)
def neighbor_pattern(q):
    x,y,z=q
    return tuple(((x+dx,y+dy,z+dz),bit) for dx,dy,dz,bit in UPDATE)

@lru_cache(maxsize=100000)
def spatial_pattern(q):
    x,y,z=q
    return tuple(((x+dx,y+dy,z+dz),d) for dx,dy,dz,d in SPATIAL)

class PatternIndex:
    def __init__(self):
        self.known=set();self.coords=defaultdict(list);self.occupancy={}
        self.front=set();self.buckets=defaultdict(set);self.timebins=defaultdict(list)
        self.clock=-float('inf')
    def add(self,i,blocks,initial):
        self.known.add(i);b=blocks[i];q=b.coord
        if q not in self.coords:
            self.occupancy.pop(q,None)
            if q in self.front:
                self.front.remove(q);self.buckets[owner(q)].remove(q)
            for v,bit in neighbor_pattern(q):
                if v in self.coords or v in self.front:continue
                old=self.occupancy.get(v,0)
                if old and old!=bit:
                    del self.occupancy[v]
                    self.front.add(v);self.buckets[owner(v)].add(v)
                else:self.occupancy[v]=bit
        self.coords[q].append(i)
        if i>=initial:self.timebins[floor(b.t)].append(i)
    def sync(self,accepted,blocks,t,initial):
        assert self.clock<=t and self.known<=accepted,'nonmonotone local view or clock'
        self.clock=t
        for i in accepted-self.known:self.add(i,blocks,initial)
        lower=floor(t-WINDOW)
        for k in tuple(self.timebins):
            if k<lower:del self.timebins[k]
    def options(self,n):return sorted(self.buckets.get(n) or self.front)
    def spatial_candidates(self,coord):
        get=self.coords.get
        return [(i,d) for q,d in spatial_pattern(coord) for i in get(q,())]

def stable_best(items,rank,accepted):
    best=None;key=None;ties=None
    for item in items:
        k=rank(item)
        if key is None or k>key:best,key,ties=item,k,None
        elif k==key:
            if ties is None:ties={best[0]:best}
            ties[item[0]]=item
    if ties is not None:
        # Original max() uses accepted set iteration order on a complete rank tie.
        best=next(ties[i] for i in accepted if i in ties)
    return best

def spatial(blocks,masks,accepted,index,coord):
    items=index.spatial_candidates(coord)
    first=stable_best(items,lambda p:(masks[p[0]].bit_count(),-p[1],blocks[p[0]].t,blocks[p[0]].h),accepted)
    a=first[0];missing=~masks[a];ac=blocks[a].coord
    second=stable_best((p for p in items if blocks[p[0]].coord!=ac),lambda p:((masks[p[0]]&missing).bit_count(),-p[1],blocks[p[0]].t,blocks[p[0]].h),accepted)
    assert second is not None
    return a,second[0]

def temporal(blocks,masks,accepted,index,coord,geom,t):
    missing=~(masks[geom[0]]|masks[geom[1]])
    near={coord}|{q for q,bit in neighbor_pattern(coord)}
    best=None;key=None;best_gain=0;ties=None
    current=floor(t)
    for k,ids in index.timebins.items():
        if k>current:continue
        for i in ids:
            gain=(masks[i]&missing).bit_count()
            if not gain or gain<best_gain:continue
            b=blocks[i]
            if not 0<t-b.t<=WINDOW or b.coord in near or i in geom:continue
            rank=(gain,fcc_distance(coord,b.coord),b.t,b.h)
            if key is None or rank>key:best,key,best_gain,ties=i,rank,gain,None
            elif rank==key:
                if ties is None:ties={best}
                ties.add(i)
    if ties is not None:best=next(i for i in accepted if i in ties)
    return (best,) if best is not None else ()

def select(ledger,n,t,index):
    accepted=ledger.accepted[n];blocks=ledger.blocks;now=t*TICK_MS/1000
    index.sync(accepted,blocks,now,ledger.initial)
    options=index.options(n)
    if not options:return None
    coord=ledger.rng[n].choice(options)
    geom=spatial(blocks,ledger.masks,accepted,index,coord)
    temp=temporal(blocks,ledger.masks,accepted,index,coord,geom,now)
    return coord,tuple(sorted(geom+temp)),geom,temp
