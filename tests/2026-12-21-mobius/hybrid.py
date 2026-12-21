#!/usr/bin/env python3
"""Sensitivity: reserve N/4 of SAME edge budget for nonlocal shortcuts, like T01 FCC."""
import simulate as s
import random,itertools,json,statistics
from concurrent.futures import ProcessPoolExecutor
import networkx as nx
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
ANGLES=[0,10,30,45,60,90,120,137,137.5,180]
def hybrid(n,angle):
    ref,_,_,_=s.fcc(n);total=ref.number_of_edges();cap=max(dict(ref.degree).values());extra=n//4
    g,xyz,cross,ring=s.mobius(n,angle,total-extra,cap-1)
    d=s.matrix(g)
    cand=[(i,j) for i in range(n) for j in range(i+1,n) if d[i,j]>=3 and g.degree(i)<cap and g.degree(j)<cap]
    random.Random(401+8100).shuffle(cand)
    matching=nx.Graph();matching.add_nodes_from(range(n));matching.add_edges_from(cand)
    # First attempt the same seeded, disjoint greedy shortcut rule as V2.
    used=set();added=[]
    for i,j in cand:
        if i not in used and j not in used:
            added.append((i,j));used.update((i,j))
            if len(added)==extra:break
    if len(added)<extra:
        # Exact cardinality matching if greedy would underfill.
        added=sorted(nx.max_weight_matching(matching,maxcardinality=True))[:extra]
    assert len(added)==extra,(n,angle,len(added),extra)
    g.add_edges_from(added);assert g.number_of_edges()==total and max(dict(g.degree).values())<=cap
    return g,xyz,cross|set(tuple(sorted(e)) for e in added),ring

s.topology=hybrid
if __name__=='__main__':
    st=[];tr=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for x in pool.map(s.static_job,itertools.product([64,216,512],ANGLES)):
            st.append(x);print('hybrid static',x['n'],x['angle'],round(x['mean_hops'],3),x['diameter'],flush=True)
        s.write_csv('hybrid_topology.csv',st)
        for x in pool.map(s.traffic_job,[(64,a,seed,64,fault) for a in ANGLES for seed in s.SEEDS for fault in [False,True]]):
            tr.append(x);print('hybrid traffic',x['angle'],x['seed'],x['fault'],x['p95_ms'],flush=True)
        s.write_csv('hybrid_traffic.csv',tr)
    graphs={}
    for a in ANGLES:
        g,xyz,cross,ring=hybrid(64,a)
        graphs['h'+str(a)]={'coords':xyz.round(5).tolist(),'edges':[[u,v,2 if tuple(sorted((u,v))) in ring else 1 if tuple(sorted((u,v))) in cross else 0] for u,v in g.edges],'path':s.distances(g)}
    (ROOT/'hybrid_graphs.json').write_text(json.dumps(graphs,separators=(',',':')))
