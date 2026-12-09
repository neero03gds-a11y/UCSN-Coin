#!/usr/bin/env python3
"""Causally known rolling-window links and offline hash-graph metrics."""
from collections import deque
from functools import lru_cache
import random
from network_sim import neighbors

@lru_cache(maxsize=250000)
def fcc_distance(a,b):
    delta=[abs(x-y) for x,y in zip(a,b)]
    return max(max(delta),sum(delta)//2)

def linked(blocks,a,b):
    return a in blocks[b].parents or b in blocks[a].parents

def choose_temporal(model,blocks,accepted,coord,geometric,t,initial,window):
    recent={i for i in accepted if i>=initial and 0<t-blocks[i].t<=window}
    adjacent=set(neighbors(coord))
    remote={i for i in recent if i not in geometric and blocks[i].coord not in adjacent and blocks[i].coord!=coord}
    def key(i):return (fcc_distance(coord,blocks[i].coord),blocks[i].t,blocks[i].h)
    temporal=()
    if model=='3D_time1':
        if remote:temporal=(max(remote,key=key),)
    else:
        # Reuse a geometric parent if possible: one new edge closes a temporal triangle.
        shared=[i for i in remote if any(g in recent and linked(blocks,i,g) for g in geometric)]
        if shared:temporal=(max(shared,key=key),)
        else:
            pairs=[(i,p) for i in sorted(remote) for p in blocks[i].parents if p in remote]
            if pairs:
                temporal=tuple(sorted(max(pairs,key=lambda pair:tuple(sorted((key(pair[0]),key(pair[1])),reverse=True)))))
    parents=geometric+temporal
    triangle=bool(temporal) and any(a in recent and b in recent and (a in temporal or b in temporal) and linked(blocks,a,b) for a in parents for b in parents if a<b)
    if model=='3D_time_triangle' and temporal:assert triangle
    return temporal,triangle,[t-blocks[i].t for i in temporal],[fcc_distance(coord,blocks[i].coord) for i in temporal]

def validate_temporal(model,blocks,geometric,temporal,initial,window):
    for k in range(initial,len(blocks)):
        b=blocks[k];g=geometric[k];r=temporal[k]
        assert len(g)==2 and linked(blocks,*g)
        assert blocks[g[0]].coord in neighbors(blocks[g[1]].coord)
        assert all(blocks[p].coord in neighbors(b.coord) for p in g)
        assert len(r)<=(1 if model=='3D_time1' else 2)
        assert len(set(g+r))==len(g+r) and set(g+r)==set(b.parents)
        assert all(initial<=p<k and 0<b.t-blocks[p].t<=window and blocks[p].coord not in neighbors(b.coord) and blocks[p].coord!=b.coord for p in r)
        if model=='3D_time_triangle' and r:
            assert any((a in r or c in r) and linked(blocks,a,c) and 0<b.t-blocks[a].t<=window and 0<b.t-blocks[c].t<=window for a in b.parents for c in b.parents if a<c)

def graph_metrics(blocks,final,initial,seed,samples=512):
    """Uniform new-block pair sample, shortest paths in immutable hash graph."""
    nodes=sorted(final); new=[i for i in nodes if i>=initial]
    undirected={i:[] for i in nodes}; parents={i:blocks[i].parents for i in nodes}; anc={};coverage=[]
    for j in nodes:
        mask=0
        for p in parents[j]:
            assert p<j and p in final
            undirected[p].append(j);undirected[j].append(p)
            mask|=anc[p]|(1<<p)
        anc[j]=mask
        if j>initial:coverage.append((mask>>initial).bit_count()/max(1,j-initial))
    rng=random.Random(seed+186015);pairs=[tuple(sorted(rng.sample(new,2))) for _ in range(samples)] if len(new)>1 else []
    def bfs(start,adj):
        dist={start:0};q=deque([start])
        while q:
            u=q.popleft()
            for v in adj[u]:
                if v not in dist:dist[v]=dist[u]+1;q.append(v)
        return dist
    grouped={}
    for a,b in pairs:grouped.setdefault(b,[]).append(a)
    ulen=[];dlen=[];reachable=0
    for b,targets in grouped.items():
        u=bfs(b,undirected);d=bfs(b,parents)
        for a in targets:
            assert a in u
            ulen.append(u[a]); ok=bool(anc[b]&(1<<a));assert ok==(a in d)
            if ok:reachable+=1;dlen.append(d[a])
    return dict(graph_pairs=len(pairs),mean_undirected_hops=sum(ulen)/max(1,len(ulen)),
        directed_reach=reachable/max(1,len(pairs)),mean_directed_hops=sum(dlen)/max(1,len(dlen)),
        mean_prior_ancestor_fraction=sum(coverage)/max(1,len(coverage)))
