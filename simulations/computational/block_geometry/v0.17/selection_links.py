#!/usr/bin/env python3
"""Mixed spatial/temporal closure and marginal causal coverage.
The caller supplies only locally accepted blocks. Immutable ancestor bitsets
are cached globally inside a simulation run, not future or unknown ancestry.
"""
from collections import defaultdict
from temporal_links import fcc_distance, linked
from network_sim import neighbors
from functools import lru_cache

MIXED_MODELS=('3D_mixed_distance','3D_mixed_coverage')
COVERAGE_MODEL='3D_time_coverage'
NEW_MODELS=MIXED_MODELS+(COVERAGE_MODEL,)

@lru_cache(maxsize=250000)
def neighbor_set(q):
    return frozenset(neighbors(q))

def new_mask(blocks, masks, parents, k):
    assert k == len(masks)
    mask=1<<k
    for p in parents:
        mask|=masks[p]
    masks.append(mask)

def init_masks(blocks):
    masks=[]
    for k,b in enumerate(blocks):
        new_mask(blocks,masks,b.parents,k)
    return masks

def mixed_frontier(blocks,accepted,coords,t,initial,window):
    """All empty-as-known sites with a linked, recent spatial/remote pair.
    Existing pair may use either orientation of its causal hash edge.
    """
    recent={i for i in accepted if i>=initial and 0<t-blocks[i].t<=window}
    partners=defaultdict(set)
    for a in sorted(recent):
        for b in blocks[a].parents:
            if b in recent:
                partners[a].add(b);partners[b].add(a)
    candidates=defaultdict(list)
    for a in sorted(partners):
        ac=blocks[a].coord
        for q in neighbor_set(ac):
            if q in coords:continue
            near=neighbor_set(q)
            for b in sorted(partners[a]):
                bc=blocks[b].coord
                if bc!=q and bc not in near:
                    candidates[q].append((a,b))
    return candidates

def choose_mixed(model,blocks,masks,coord,pairs):
    def key(pair):
        a,b=pair
        distance=fcc_distance(coord,blocks[b].coord)
        secondary=(distance,blocks[b].t,blocks[b].h,blocks[a].t,blocks[a].h)
        if model=='3D_mixed_coverage':
            return ((masks[a]|masks[b]).bit_count(),)+secondary
        return secondary
    return max(pairs,key=key)

def choose_coverage(blocks,masks,accepted,coord,geometric,t,initial,window):
    recent=[i for i in accepted if i>=initial and 0<t-blocks[i].t<=window]
    adjacent=neighbor_set(coord)
    remote=[i for i in recent if i not in geometric and blocks[i].coord not in adjacent and blocks[i].coord!=coord]
    base=masks[geometric[0]]|masks[geometric[1]]
    def key(i):
        return ((masks[i]&~base).bit_count(),fcc_distance(coord,blocks[i].coord),blocks[i].t,blocks[i].h)
    if not remote:return (),0
    chosen=max(remote,key=key);gain=key(chosen)[0]
    # Keep optional third edge only if it adds a previously unreachable block.
    return ((chosen,),gain) if gain else ((),0)

def validate_new(model,blocks,geom,time,initial,window):
    for k in range(initial,len(blocks)):
        b=blocks[k];g=geom[k];r=time[k]
        assert len(set(g+r))==len(g+r) and set(g+r)==set(b.parents)
        assert all(p<k for p in b.parents)
        assert all(blocks[p].coord in neighbor_set(b.coord) for p in g)
        assert all(initial<=p<k and 0<b.t-blocks[p].t<=window and blocks[p].coord not in neighbor_set(b.coord) and blocks[p].coord!=b.coord for p in r)
        if model in MIXED_MODELS and r:
            assert len(g)==len(r)==1 and linked(blocks,g[0],r[0])
            assert initial<=g[0]<k and 0<b.t-blocks[g[0]].t<=window
        else:
            assert len(g)==2 and linked(blocks,*g)
            assert blocks[g[0]].coord in neighbor_set(blocks[g[1]].coord)
            assert len(r)<= (1 if model==COVERAGE_MODEL else 0)
