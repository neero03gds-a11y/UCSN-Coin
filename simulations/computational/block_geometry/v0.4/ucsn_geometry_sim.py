#!/usr/bin/env python3
"""UCSN exploratory geometric block-DAG growth (not a consensus simulator).
Pure Python, no external dependencies. Each block (except the first two)
references every already occupied unit-distance site and closes >=1 triangle.
Run: python ucsn_geometry_sim.py --sizes 1000 10000 100000 --csv results.csv
"""
import argparse
import csv
import hashlib
import heapq
import itertools
import struct
from pathlib import Path

D2 = ((1,0),(-1,0),(0,1),(0,-1),(1,-1),(-1,1))
D3 = tuple(p for p in itertools.product((-1,0,1), repeat=3) if sum(x*x for x in p)==2)

def add(a,b):
    return tuple(x+y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def radius2(p):
    if len(p)==2:
        q,r=p
        return q*q+r*r+q*r
    return sum(x*x for x in p)//2  # FCC unit edge = sqrt(2), parity even

def digest(p, parent_digests):
    # Coordinates are fixed-width signed integers; parent hashes sorted canonically.
    raw=struct.pack('>B'+'q'*len(p),len(p),*p)+b''.join(sorted(parent_digests))
    return hashlib.sha256(raw).digest()


def line(sizes):
    h=None
    for n in range(1,max(sizes)+1):
        h=digest((n-1,),[] if h is None else [h])
        if n in sizes:
            yield dict(model='linear',blocks=n,edges=n-1,triangles=0,tetrahedra=0,
                avg_parents=(n-1)/n,avg_degree=2*(n-1)/n,max_degree=min(n-1,2),
                max_parents=min(n-1,1),max_shortest_hash_path=n-1,longest_hash_path=n-1,
                tips=1,eligible_positions=1,tip_hash=h.hex())


def grow(dirs,sizes):
    dim=len(dirs[0]); n_dirs=len(dirs); idx={d:i for i,d in enumerate(dirs)}
    reverse=[idx[tuple(-x for x in d)] for d in dirs]
    pairs=[(1<<i)|(1<<j) for i,j in itertools.combinations(range(n_dirs),2)
           if sub(dirs[i],dirs[j]) in idx]
    triples=[(1<<i)|(1<<j)|(1<<k) for i,j,k in itertools.combinations(range(n_dirs),3)
             if all(sub(dirs[a],dirs[b]) in idx for a,b in ((i,j),(i,k),(j,k)))]
    triangle_counts=[sum(mask&p==p for p in pairs) for mask in range(1<<n_dirs)]
    tetra_counts=[sum(mask&p==p for p in triples) for mask in range(1<<n_dirs)]
    # Site record: shortest parent path, longest parent path, current degree,
    # child count, hash. A site is occupied at most once in this model.
    sites={}; pending={}; heap=[]
    edges=triangles=tetrahedra=0
    max_degree=max_parents=max_shortest=longest=tips=0
    origin=(0,)*dim
    for n in range(1,max(sizes)+1):
        if n==1: p=origin
        elif n==2: p=(1,0) if dim==2 else (1,1,0)
        else:
            if not heap: raise RuntimeError('No eligible position')
            _,p=heapq.heappop(heap)
        mask=pending.pop(p,0)
        parents=[sites[add(p,d)] for i,d in enumerate(dirs) if mask&(1<<i)]
        assert n<=2 or triangle_counts[mask]>0
        assert n!=2 or len(parents)==1
        short=1+min(rec[0] for rec in parents) if parents else 0
        long=1+max(rec[1] for rec in parents) if parents else 0
        h=digest(p,[rec[4] for rec in parents])
        k=len(parents)
        sites[p]=[short,long,k,0,h]
        edges+=k; triangles+=triangle_counts[mask]; tetrahedra+=tetra_counts[mask]
        max_parents=max(max_parents,k); max_degree=max(max_degree,k)
        max_shortest=max(max_shortest,short); longest=max(longest,long)
        tips+=1
        for rec in parents:
            rec[2]+=1; max_degree=max(max_degree,rec[2])
            if rec[3]==0: tips-=1
            rec[3]+=1
        # All occupied adjacent pairs are linked by the younger member. A triangle
        # therefore exists exactly when two occupied neighbor offsets are adjacent.
        for i,d in enumerate(dirs):
            q=add(p,d)
            if q in sites: continue
            old=pending.get(q,0); new=old|(1<<reverse[i]); pending[q]=new
            if triangle_counts[old]==0 and triangle_counts[new]>0:
                # Compact growth: nearest to genesis, lexicographic tie-break.
                heapq.heappush(heap,(radius2(q),q))
        if n in sizes:
            yield dict(model='2D_triangular' if dim==2 else '3D_FCC',blocks=n,
                edges=edges,triangles=triangles,tetrahedra=tetrahedra,
                avg_parents=edges/n,avg_degree=2*edges/n,max_degree=max_degree,
                max_parents=max_parents,max_shortest_hash_path=max_shortest,
                longest_hash_path=longest,tips=tips,eligible_positions=len(heap),tip_hash=h.hex())


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sizes',nargs='+',type=int,default=[1000,10000,100000])
    ap.add_argument('--csv',type=Path,default=Path('ucsn_geometry_results.csv'))
    args=ap.parse_args(); sizes=set(args.sizes)
    if min(sizes)<3: ap.error('sizes must be >=3')
    rows=list(line(sizes))+list(grow(D2,sizes))+list(grow(D3,sizes))
    with args.csv.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    for r in rows: print(' | '.join(f'{k}={v:.4f}' if isinstance(v,float) else f'{k}={v}' for k,v in r.items() if k!='tip_hash'))

if __name__=='__main__': main()
