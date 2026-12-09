"""Local FCC tetrahedral center candidates; no extra block proposal capacity.
T1 keeps C2 at ordinary sites; T2 restricts temporal links to centers.
A center uses 3 hash-linked vertices of a fully occupied geometric tetrahedron.
"""
from functools import lru_cache
from itertools import combinations
from selection_links import neighbor_set
from temporal_links import linked

CENTER_MODELS=('3D_center_t1','3D_center_t2')
CENTER_SHARE=.20

def is_center(q):
    return len(q)==3 and all(x%1==.5 for x in q)

def distance(a,b):
    # FCC graph metric for integer sites; continuous extension for centers,
    # NOT a graph-hop distance for fractional coordinates.
    d=[abs(x-y) for x,y in zip(a,b)]
    return max(max(d),sum(d)/2)

@lru_cache(maxsize=250000)
def cells_for_face(a,b,c):
    assert not any(is_center(q) for q in (a,b,c))
    assert b in neighbor_set(a) and c in neighbor_set(a) and c in neighbor_set(b)
    return tuple((v,tuple(sum(q[i] for q in (a,b,c,v))/4 for i in range(3)))
                 for v in sorted(neighbor_set(a)&neighbor_set(b)&neighbor_set(c)))

def spatial_frontier(accepted,coords,blocks,base_frontier):
    return base_frontier({k for k in accepted if not is_center(blocks[k].coord)},coords,blocks)

def center_frontier(accepted,coords,blocks,masks):
    result={}
    for k in sorted(accepted):
        b=blocks[k];q=b.coord
        if is_center(q):continue
        gp=[p for p in b.parents if p in accepted and blocks[p].coord in neighbor_set(q)]
        for p,r in combinations(gp,2):
            a,c=blocks[p].coord,blocks[r].coord
            if c not in neighbor_set(a) or not linked(blocks,p,r):continue
            face=tuple(sorted((k,p,r)))
            for v,center in cells_for_face(*sorted((q,a,c))):
                if v not in coords or center in coords:continue
                rank=((masks[k]|masks[p]|masks[r]).bit_count(),tuple((blocks[x].depth,blocks[x].h) for x in face))
                if center not in result or rank>result[center][0]:result[center]=(rank,face,v)
    return {q:(f,v) for q,(_,f,v) in result.items()}

def select_time(blocks,masks,accepted,coord,g,t,initial,window,center_only=False):
    base=0
    for p in g:base|=masks[p]
    near=neighbor_set(coord) if not is_center(coord) else frozenset()
    candidates=(p for p in accepted if p>=initial and 0<t-blocks[p].t<=window
                and p not in g and blocks[p].coord!=coord and blocks[p].coord not in near
                and (not center_only or is_center(blocks[p].coord)))
    def key(p):return ((masks[p]&~base).bit_count(),distance(coord,blocks[p].coord),blocks[p].t,blocks[p].h)
    p=max(candidates,key=key,default=None)
    if p is None:return (),0
    gain=key(p)[0]
    return ((p,),gain) if gain else ((),0)

def validate_centers(model,blocks,geo,times,cell_apex,initial,window):
    for k in range(initial,len(blocks)):
        b=blocks[k];g=geo[k];r=times[k];assert len(set(g+r))==len(g+r) and set(g+r)==set(b.parents)
        assert all(p<k for p in b.parents) and len(r)<=1
        assert all(initial<=p<k and 0<b.t-blocks[p].t<=window and blocks[p].coord!=b.coord for p in r)
        if is_center(b.coord):
            assert len(g)==3 and all(linked(blocks,p,q) for p,q in combinations(g,2))
            points=tuple(sorted(blocks[p].coord for p in g));assert len(set(points))==3
            apex=cell_apex[k];assert (blocks[apex].coord,b.coord) in cells_for_face(*points) and apex<k
            assert all(is_center(blocks[p].coord) for p in r)
        else:
            assert len(g)==2 and linked(blocks,*g) and blocks[g[0]].coord in neighbor_set(blocks[g[1]].coord)
            assert all(blocks[p].coord in neighbor_set(b.coord) for p in g)
            assert all(blocks[p].coord not in neighbor_set(b.coord) for p in r)
            if model=='3D_center_t2':assert not r
