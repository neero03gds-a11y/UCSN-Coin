#!/usr/bin/env python3
"""Ideal synchronized rounds: frontier occupancy only; no consensus or network."""
import argparse, csv, random, math
from pathlib import Path
from ucsn_geometry_sim import D2,D3,add,sub,radius2

class Frontier:
    def __init__(self,dirs):
        self.dirs=dirs; self.dim=len(dirs[0]); self.ds=set(dirs)
        self.occupied=set(); self.near={}; self.ready=set(); self.edges=set()
        self.put((0,)*self.dim); self.put(dirs[0])
    def put(self,p,parents=None):
        assert p not in self.occupied
        parents=set(self.near.get(p,[])) if parents is None else set(parents)
        self.edges.update(frozenset((p,a)) for a in parents)
        self.occupied.add(p); self.ready.discard(p); self.near.pop(p,None)
        for d in self.dirs:
            q=add(p,d)
            if q in self.occupied: continue
            old=self.near.setdefault(q,[])
            if any(a in parents for a in old): self.ready.add(q)
            old.append(p)

def run(model,workers,policy,seed,rounds=100):
    rng=random.Random(seed); f=Frontier(D2 if model=='2D' else D3) if model!='linear' else None
    if f:
        while len(f.occupied)<1000: f.put(min(f.ready,key=lambda p:(radius2(p),p)))
    accepted=0; positions=0; max_positions=0
    for _ in range(rounds):
        if f:
            ready=sorted(f.ready,key=lambda p:(radius2(p),p)); positions+=len(ready); max_positions=max(max_positions,len(ready))
            if policy=='compact': choices=[ready[0]]*workers
            else: choices=rng.choices(ready,k=workers)
            chosen=set(choices)
            # All choices reference only pre-round parents. No new links between
            # simultaneous blocks; future triangles require an actual parent edge.
            snapshot={p:tuple(f.near[p]) for p in chosen}
            for p in sorted(chosen): f.put(p,snapshot[p])
            accepted+=len(chosen)
        else: accepted+=1; positions+=1; max_positions=1
    return dict(model=model,workers=workers,policy=policy,seed=seed,rounds=rounds,attempts=workers*rounds,accepted=accepted,acceptance=accepted/(workers*rounds),mean_frontier=positions/rounds,max_frontier=max_positions)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path,default=Path('parallel_results.csv')); a=p.parse_args()
    rows=[run(m,w,p,s) for m in ['linear','2D','3D'] for w in [8,32,128] for p in (['compact'] if m=='linear' else ['compact','uniform']) for s in range(3)]
    with a.csv.open('w',newline='') as f: wr=csv.DictWriter(f,fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
