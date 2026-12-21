#!/usr/bin/env python3
"""Solid Klein-bottle growth with adaptive angle. Independent topology/packet experiment.
The native cells are triangulated 3D products with a reflection seam. 4D coordinates
represent the non-orientable mapping torus; no overlapping projection is an edge.
Uses the committed 2026-12-21 Möbius packet-model functions, equal capacity.
"""
import csv,itertools,json,math,random,statistics,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import networkx as nx
from scipy.spatial.distance import cdist
ROOT=Path(__file__).resolve().parent
# Local experiment or sibling committed experiment.
for p in (ROOT.parent/'mobius',ROOT.parent/'2026-12-21-mobius'):
    if (p/'simulate.py').exists():sys.path.insert(0,str(p));break
import simulate as s
ORIGINAL_TOPOLOGY=s.topology
import hybrid as h
HYBRID_TOPOLOGY=h.hybrid
# hybrid.py installs its topology function on the imported module; restore base.
s.topology=ORIGINAL_TOPOLOGY

SIZES={64:(4,4),216:(9,6),512:(16,8)}
ANGLES=[10,30,45,60,90,120,137,137.5,180]
FIXED=[10,45,90,137.5,180]
MODES=['adaptive','adaptive_hybrid']+[f'fixed_{a}' for a in FIXED]+[f'hybrid_{a}' for a in FIXED]
BITS=list(itertools.product(range(2),repeat=2))
def edge(a,b):return tuple(sorted((a,b)))
def native(k,steps):
    """Freudenthal tetrahedralize each product cube: 6 tets per station.
    Seam swaps x,y (reflection across diagonal); cross-section diagonal is invariant.
    All shared section faces coincide. Square cross-section is a topological disk.
    """
    base=k*steps*4
    def node(t,u,v):
        if t==steps:t=0;u,v=v,u
        return base+4*t+2*u+v
    tetra=[]
    for t in range(steps):
        for perm in itertools.permutations(range(3)):
            c=[0,0,0];vs=[node(t,*c[1:])]
            for j in perm:
                c[j]=1;vs.append(node(t+c[0],*c[1:]))
            assert len(set(vs))==4
            tetra.append(tuple(vs))
    es={edge(a,b) for tet in tetra for a,b in itertools.combinations(tet,2)}
    assert len(es)==14*steps and len(tetra)==6*steps
    return es,tetra

def coords(k,steps,angle):
    R=3.;A=1.8;w=.28;theta=math.radians(angle)
    er=np.array([math.cos(theta),math.sin(theta),0,0]);et=np.array([-math.sin(theta),math.cos(theta),0,0])
    ez=np.array([0,0,1,0]);ew=np.array([0,0,0,1]);xyz=[]
    for t in range(steps):
        phi=2*math.pi*t/steps
        center=(R+A*math.sin(phi))*er+A*(1-math.cos(phi))*ez
        normal=-math.sin(phi)*er+math.cos(phi)*ez
        twist=math.cos(phi/2)*et+math.sin(phi/2)*ew
        for u,v in BITS:
            u=2*u-1;v=2*v-1;p=(u+v)/math.sqrt(2);q=(u-v)/math.sqrt(2)
            xyz.append(center+w*(p*normal+q*twist))
    return np.array(xyz)
def portion(total,k,stages):
    return total*k//stages-total*(k-1)//stages
def gap(a,b):return abs((a-b+180)%360-180)

def extend(g,allxyz,chosen,delta,k,steps,geo_count,long_count,degree_cap,seed):
    """Append one cycle, never delete or rewire existing edges.
    One vertex per seam cross-section is paired to a nearby prior seam vertex.
    Other geometric links chosen by 4D proximity; shortcut budget identical to FCC.
    """
    theta=(chosen[-1]+delta)%360;newxyz=coords(k,steps,theta);nold=len(g);nnew=len(newxyz)
    ng=g.copy();ng.add_nodes_from(range(nold,nold+nnew));nes,tets=native(k,steps);ng.add_edges_from(nes)
    assert max(dict(ng.degree).values())<=degree_cap
    # Reserve one spare port where possible for long edges.
    capgeo=degree_cap-1 if long_count else degree_cap
    d=cdist(allxyz,newxyz)
    geo=[];fast=[];ring=[]
    # Explicit distributed seam links: two from new seam to old anchor(s), no common hub.
    seams=[(gap(theta,a),i) for i,a in enumerate(chosen)];seams.sort()
    for lane in (0,3):
        if len(geo)>=geo_count:break
        for _,oldk in seams:
            a=oldk*steps*4+lane;b=nold+lane
            if ng.degree(a)<capgeo and ng.degree(b)<capgeo and not ng.has_edge(a,b):
                ng.add_edge(a,b);geo.append(edge(a,b));ring.append(edge(a,b));break
    # Rank by logical 4D distance and prefer under-connected endpoints as tie-breaker.
    cand=sorted((round(float(d[a,j]),9),a,nold+j) for a in range(nold) for j in range(nnew))
    for _,a,b in cand:
        if len(geo)>=geo_count:break
        if not ng.has_edge(a,b) and ng.degree(a)<capgeo and ng.degree(b)<capgeo:
            ng.add_edge(a,b);geo.append(edge(a,b))
    # If geometry alone cannot join (zero seam capacity), allow a connected cross edge
    # within the same cap rather than create a separate component.
    if len(geo)!=geo_count:return None
    if not nx.is_connected(ng):return None
    if long_count:
        ds=s.matrix(ng)
        cs=[(a,b) for a in range(nold) for b in range(nold,nold+nnew) if ds[a,b]>=3 and ng.degree(a)<degree_cap and ng.degree(b)<degree_cap]
        random.Random(seed*1009+k).shuffle(cs)
        # Unique endpoints within each growth step; earlier steps may have reused peers.
        used=set()
        for a,b in cs:
            if a in used or b in used:continue
            if ng.degree(a)<degree_cap and ng.degree(b)<degree_cap and not ng.has_edge(a,b):
                ng.add_edge(a,b);fast.append(edge(a,b));used.update((a,b))
                if len(fast)==long_count:break
        if len(fast)!=long_count:
            # Complete a maximum-cardinality bipartite matching without changing prior links.
            ng.remove_edges_from(fast);m=nx.Graph();m.add_edges_from(cs)
            matches=nx.algorithms.bipartite.maximum_matching(m,top_nodes={a for a,b in cs})
            fast=sorted((a,b) for a,b in matches.items() if a<nold)[:long_count]
            if len(fast)!=long_count:return None
            ng.add_edges_from(fast)
    assert max(dict(ng.degree).values())<=degree_cap and nx.is_connected(ng)
    xyz=np.vstack([allxyz,newxyz])
    return ng,xyz,geo,fast,ring,tets,theta

def score(g,load=False):
    # Training objective uses only the grown graph. No traffic trial labels or future cycles.
    d=s.matrix(g);v=d[np.triu_indices(len(g),1)]
    # Favor average and tail hop count, penalize degree imbalance; all terms in hop-like units.
    value=float(v.mean()+.25*np.percentile(v,95,method='higher')+.10*v.max()+.15*statistics.pstdev(dict(g.degree).values()))
    if load:
        # Fixed independent training pairs, deterministic shortest-path tie breaks.
        # Estimate busiest directed link/node against the *same* 2/4 packet caps.
        n=len(g);adj=[tuple(sorted(g[u])) for u in range(n)]
        rng=random.Random(9203+n);pairs=[(a,b) for a in range(n) for b in range(n) if a!=b] if n<=64 else [(rng.randrange(n),rng.randrange(n)) for _ in range(8*n)]
        pairs=[(a,b) for a,b in pairs if a!=b]
        from collections import Counter
        out=Counter();inc=Counter();links=Counter()
        for a,b in pairs:
            u=a
            while u!=b:
                options=[w for w in adj[u] if d[w,b]==d[u,b]-1]
                w=options[(a*19+b*13+u*7)%len(options)]
                out[u]+=1;inc[w]+=1;links[u,w]+=1;u=w
        factor=n/len(pairs)
        peak=max(max(out.values())*factor/4,max(inc.values())*factor/4,max(links.values())*factor/2)
        value+=3*peak
    return value

def build(n,mode,seed=401):
    cycles,steps=SIZES[n];base,_,_,_=s.fcc(n)
    total=base.number_of_edges();cap=max(dict(base.degree).values())
    native_per=len(native(0,steps)[0]);extra=total-cycles*native_per;fast_total=n//4 if 'hybrid' in mode else 0
    assert extra>fast_total
    g=nx.Graph();g.add_nodes_from(range(steps*4));es,tets=native(0,steps);g.add_edges_from(es)
    xyz=coords(0,steps,0);chosen=[0.];deltas=[];values=[];geo=[];fast=[];ring=[];candidate_records=[]
    for k in range(1,cycles):
        long_count=portion(fast_total,k,cycles-1);geo_count=portion(extra-fast_total,k,cycles-1)
        options=ANGLES if mode.startswith('adaptive') else [float(mode.split('_')[-1])]
        evaluated=[]
        for delta in options:
            theta=(chosen[-1]+delta)%360
            # Adaptive selection avoids coincident anchor sectors; fixed controls may repeat.
            if mode.startswith('adaptive') and min(gap(theta,a) for a in chosen)<2.5:continue
            v=extend(g,xyz,chosen,delta,k,steps,geo_count,long_count,cap,seed)
            if v is not None:evaluated.append((score(v[0],load="load" in mode),delta,v))
        if not evaluated:raise RuntimeError(('no feasible growth',n,mode,k,geo_count,long_count,chosen))
        evaluated.sort(key=lambda t:(t[0],t[1]));val,delta,v=evaluated[0]
        candidate_records.append(dict(cycle=k,selected=delta,score=val,choices=[[a,z] for z,a,_ in evaluated]))
        g,xyz,gg,ff,rr,tt,theta=v;chosen.append(theta);deltas.append(delta);values.append(val);geo.extend(gg);fast.extend(ff);ring.extend(rr);tets.extend(tt)
    assert g.number_of_edges()==total and len(g)==n and len(fast)==fast_total
    assert len(set(geo)|set(fast))==extra and nx.is_connected(g)
    return g,xyz,geo,fast,ring,tets,chosen,deltas,candidate_records

def topology(n,mode):
    if mode=='v2':return s.fcc(n)
    if mode=='mobius10':return HYBRID_TOPOLOGY(n,10)
    g,xyz,geo,fast,ring,*_=build(n,mode)
    return g,xyz,set(geo)|set(fast),set(ring)

def static_job(args):
    n,mode=args
    if mode in ('v2','mobius10'):
        g,xyz,cross,ring=topology(n,mode);chosen=[];deltas=[];records=[];nt=0;long=n//4;geo=len(cross)-long
    else:
        g,xyz,gg,ff,ring,tets,chosen,deltas,records=build(n,mode);nt=len(tets);geo=len(gg);long=len(ff)
    met=s.distances(g);fault=s.faults(g)
    d=s.matrix(g);a,b=np.unravel_index(np.argmax(d),d.shape);p=nx.shortest_path(g,int(a),int(b))
    return dict(n=n,mode=mode,edges=g.number_of_edges(),max_degree=max(dict(g.degree).values()),tetrahedra=nt,geometry_links=geo,shortcut_links=long,
                **met,**fault,angles=chosen,deltas=deltas,worst_path=p,candidates=records)

def traffic_job(args):
    n,mode,seed,offered,fault=args
    # Reuse EXACT packet simulator and common workload; topology name is mode.
    s.topology=topology
    row=s.traffic_job((n,mode,seed,offered,fault));row['mode']=row.pop('angle')
    return row

def verify_tets(n,mode):
    g,xyz,geo,fast,ring,tets,chosen,deltas,recs=build(n,mode)
    # A true triangulation's native faces must meet one (boundary) or two (interior) cells.
    from collections import Counter
    f=Counter(tuple(sorted(face)) for tet in tets for face in itertools.combinations(tet,3))
    assert set(f.values())<={1,2}
    # Each nondegenerate tetra has affine dimension 3 in the 4D embedding.
    ranks=[np.linalg.matrix_rank(xyz[list(t)][1:]-xyz[t[0]],tol=1e-8) for t in tets]
    assert min(ranks)==3
    return dict(tetrahedra=len(tets),boundary_faces=sum(v==1 for v in f.values()),interior_faces=sum(v==2 for v in f.values()))

def output_graphs():
    data={}
    for mode in ['v2','mobius10']+MODES:
        if mode in ('v2','mobius10'):
            g,xyz,cross,ring=topology(64,mode);geo=set(cross);fast=set();theta=[];delta=[];tets=[]
        else:
            g,xyz,gg,ff,ring,tets,theta,delta,_=build(64,mode);geo=set(gg);fast=set(ff)
        d=s.matrix(g);a,b=np.unravel_index(np.argmax(d),d.shape)
        data[mode]=dict(coords=xyz.round(5).tolist(),edges=[[a,b,3 if edge(a,b) in fast else 2 if edge(a,b) in ring else 1 if edge(a,b) in geo else 0] for a,b in g.edges],
            tets=tets,angles=theta,deltas=delta,worst_path=nx.shortest_path(g,int(a),int(b)),path=s.distances(g))
    return data

def write_csv(name,rows,omit=()):
    if not rows:return
    with (ROOT/name).open('w',newline='') as f:
        keys=[k for k in rows[0] if k not in omit];w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)

def main():
    allm=['v2','mobius10']+MODES
    static=[];traffic=[]
    for n in SIZES:
        print('mesh verified',n,verify_tets(n,'adaptive_hybrid'),flush=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for x in pool.map(static_job,itertools.product(SIZES,allm)):
            static.append(x);print('static',x['n'],x['mode'],round(x['mean_hops'],3),x['diameter'],x['deltas'],flush=True)
        write_csv('topology.csv',static,omit=('candidates',))
        (ROOT/'angle_decisions.json').write_text(json.dumps([{'n':r['n'],'mode':r['mode'],'angles':r['angles'],'deltas':r['deltas'],'choices':r['candidates']} for r in static if r['mode'].startswith('adaptive')],indent=2))
        # Same offered work and seed for each 64-node case; normal and 10% fixed edge loss.
        jobs=[(64,m,seed,64,fault) for m in allm for seed in s.SEEDS for fault in [False,True]]
        for x in pool.map(traffic_job,jobs):
            traffic.append(x);print('traffic',x['mode'],x['seed'],x['fault'],x['p95_ms'],flush=True)
        write_csv('traffic.csv',traffic)
    (ROOT/'graphs.json').write_text(json.dumps(output_graphs(),separators=(',',':')))
    (ROOT/'results.json').write_text(json.dumps({'static':static,'traffic':traffic},indent=2))

if __name__=='__main__':main()
