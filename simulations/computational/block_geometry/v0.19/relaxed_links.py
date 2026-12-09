"""v0.18: staged relaxation of C2, only locally accepted ancestors.
Greedy marginal ancestor coverage (not exhaustive maximum set coverage).
"""
from collections import defaultdict
from functools import lru_cache
from network_sim import neighbors
from temporal_links import fcc_distance

RELAXED=('3D_relax1','3D_relax2','3D_relax3')
OPT='dag3_opt'

@lru_cache(maxsize=100000)
def nearby(q):
    return frozenset(neighbors(q))

@lru_cache(maxsize=100000)
def radius2(q):
    first=nearby(q)
    return (first | frozenset(v for p in first for v in nearby(p)))-{q}

def relaxed_frontier(accepted,coords,blocks):
    # Empty-as-known site rule; two distinct occupied unit neighbors,
    # but no existing hash edge required between those neighbors.
    candidates=defaultdict(list)
    for i in sorted(accepted):
        for q in nearby(blocks[i].coord):
            if q not in coords:candidates[q].append(i)
    return {q:tuple(ids) for q,ids in candidates.items()
            if len({blocks[i].coord for i in ids})>=2}

def greedy(blocks,masks,candidates,cap=3,coord=None,distinct=False):
    """Select greatest marginal ancestor coverage; geometry only breaks ties.
    Include at least two refs if available; omit third if it adds nothing.
    No future state; masks include the candidate itself.
    """
    remaining=list(candidates); selected=[]; union=0; gains=[]
    for _ in range(cap):
        if not remaining:break
        def rank(i):
            bonus=-fcc_distance(coord,blocks[i].coord) if coord is not None else 0
            return ((masks[i]&~union).bit_count(),bonus,blocks[i].t,blocks[i].h)
        best=max(remaining,key=rank);gain=(masks[best]&~union).bit_count()
        if len(selected)>=2 and not gain:break
        selected.append(best);gains.append(gain);union|=masks[best]
        if distinct:remaining=[i for i in remaining if blocks[i].coord!=blocks[best].coord]
        else:remaining.remove(best)
    return tuple(selected),gains

def spatial_pair(model,blocks,masks,accepted,coord,unit_ids):
    if model=='3D_relax1': candidates=unit_ids
    else:
        near=radius2(coord)
        candidates=[i for i in accepted if blocks[i].coord in near]
    return greedy(blocks,masks,candidates,cap=2,coord=coord,distinct=True)[0]

def validate(model,blocks,geom,temp,initial,window):
    for k in range(initial,len(blocks)):
        b=blocks[k];g=geom[k];r=temp[k]
        assert len(set(b.parents))==len(b.parents) and 2<=len(b.parents)<=3
        assert all(p<k for p in b.parents)
        assert set(g+r)==set(b.parents)
        if model in RELAXED[:2]:
            assert len(g)==2 and len({blocks[p].coord for p in g})==2
            assert all(1<=fcc_distance(b.coord,blocks[p].coord)<= (1 if model==RELAXED[0] else 2) for p in g)
            assert len(r)<=1 and all(initial<=p<k and 0<b.t-blocks[p].t<=window and fcc_distance(b.coord,blocks[p].coord)>1 for p in r)
        else:
            assert not r # no fixed spatial or time classification for relaxed3
