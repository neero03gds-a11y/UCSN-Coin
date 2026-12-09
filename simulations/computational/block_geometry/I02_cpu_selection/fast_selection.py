"""Exact R2 selection optimizations for I01; no change to ledger rules.
Only immutable coordinate hashes and locally accepted blocks are indexed.
"""
from collections import defaultdict, Counter
from functools import lru_cache
from planning_sim import H
from relaxed_links import nearby, radius2, greedy
from temporal_links import fcc_distance
from t01_multipath import N,TICK_MS
from ledger_stage import WINDOW

@lru_cache(maxsize=100000)
def owner(q):
    return H(q)%N

def temporal(blocks,masks,accepted,coord,geom,t,initial):
    base=masks[geom[0]]|masks[geom[1]]
    missing=~base; near=nearby(coord)
    best_gain=0; best=None; best_tie=None
    for i in accepted:
        b=blocks[i]
        if i<initial or not 0<t-b.t<=WINDOW or i in geom or b.coord==coord or b.coord in near:continue
        gain=(masks[i]&missing).bit_count()
        if gain<=0 or gain<best_gain:continue
        tie=(fcc_distance(coord,b.coord),b.t,b.h)
        if gain>best_gain or tie>best_tie:
            best_gain,best,best_tie=gain,i,tie
    return (best,) if best is not None else ()

class Index:
    def __init__(self):
        self.known=set();self.coords=defaultdict(list);self.count=Counter();self.front=set()
    def add(self,i,blocks):
        self.known.add(i);q=blocks[i].coord
        if q not in self.coords:
            self.front.discard(q)
            for v in nearby(q):
                self.count[v]+=1
                if self.count[v]>=2 and v not in self.coords:self.front.add(v)
        self.coords[q].append(i)
    def sync(self,accepted,blocks):
        # I01 acceptance is monotone. No shared mutable peer state or future knowledge.
        if not self.known<=accepted:raise AssertionError('nonmonotone local view')
        for i in accepted-self.known:self.add(i,blocks)

def select(ledger,n,t,index=None):
    accepted=ledger.accepted[n];blocks=ledger.blocks
    if index is None:index=Index()
    index.sync(accepted,blocks)
    if isinstance(index,BucketIndex):
        options=index.options(n)
    else:
        options=sorted(index.front)
        options=[q for q in options if owner(q)==n] or options
    if not options:return None
    coord=ledger.rng[n].choice(options)
    # Maintain I01's original iteration order, including exact rank ties.
    candidates={i for q in radius2(coord) for i in index.coords.get(q,())}
    geom=greedy(blocks,ledger.masks,(i for i in accepted if i in candidates),cap=2,coord=coord,distinct=True)[0]
    assert len(geom)==2
    temp=temporal(blocks,ledger.masks,accepted,coord,geom,t*TICK_MS/1000,ledger.initial)
    return coord,tuple(sorted(geom+temp)),geom,temp

class BucketIndex:
    """Only empty sites matter: zero/one/two-or-more occupied neighbors.
    Partition eligible sites by their unchanged deterministic owner preference.
    """
    def __init__(self):
        self.known=set();self.coords=defaultdict(list);self.single=set();self.front=set();self.buckets=defaultdict(set)
    def add(self,i,blocks):
        self.known.add(i);q=blocks[i].coord
        if q not in self.coords:
            self.single.discard(q)
            if q in self.front:
                self.front.remove(q);self.buckets[owner(q)].remove(q)
            for v in nearby(q):
                if v in self.coords or v in self.front:continue
                if v in self.single:
                    self.single.remove(v);self.front.add(v);self.buckets[owner(v)].add(v)
                else:self.single.add(v)
        self.coords[q].append(i)
    def sync(self,accepted,blocks):
        if not self.known<=accepted:raise AssertionError('nonmonotone local view')
        for i in accepted-self.known:self.add(i,blocks)
    def options(self,n):
        return sorted(self.buckets.get(n) or self.front)
