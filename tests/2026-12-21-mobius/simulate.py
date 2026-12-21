#!/usr/bin/env python3
"""UCSN exploratory topology comparison, 2026-12-21.
Reference: exported T05 graph seed 401 from UCSN-Coin tests/2026-12-21-v2.
Candidate construction adapted from T05 OpenPaths and queue budgets from T01,
MIT (UCSN-Coin). This is a packet model, NOT S05 settlement or full T05 controller.
"""
import argparse, csv, itertools, json, math, random, statistics, time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import networkx as nx
from scipy.sparse.csgraph import shortest_path
from scipy.spatial.distance import pdist, squareform

ROOT=Path(__file__).resolve().parent
ANGLES=[0,10,30,45,60,90,120,137,137.5,180]
NODES=[64,216,512]
SEEDS=[701,702,703]
TICK_MS=10; NODE_CAP=4; EDGE_CAP=2; SNAP_LAG=3; OFFER_TICKS=150; DRAIN=1200
FAULT_TRIALS=30
def p95(a): return float(np.percentile(a,95,method='higher')) if len(a) else None

def fcc(n, seed=401):
    if n==64:
        r=json.loads((ROOT/'v2_route.json').read_text())
        g=nx.Graph();g.add_nodes_from(range(n));g.add_edges_from(map(tuple,r['edges']))
        # Ensure baseline and preserved official seed generator agree (test).
        xyz=np.array(r['coords'],float)
        cross={tuple(sorted((a,b))) for a,b in g.edges if np.sum((xyz[a]-xyz[b])**2)!=2}
        assert len(cross)==16
        return g,xyz,cross,set()
    side=round(n**(1/3)); assert side**3==n
    coords=list(itertools.product(range(side),repeat=3))
    xyz=np.array([(a+b,a+c,b+c) for a,b,c in coords],float)
    g=nx.Graph();g.add_nodes_from(range(n))
    g.add_edges_from((i,j) for i in range(n) for j in range(i+1,n) if sum((xyz[i]-xyz[j])**2)==2)
    d=shortest_path(nx.to_scipy_sparse_array(g,format='csr'),directed=False,unweighted=True)
    reg=[tuple(a//(side//2) for a in c) for c in coords]
    cand=[(i,j) for i in range(n) for j in range(i+1,n) if d[i,j]>=3 and reg[i]!=reg[j]]
    random.Random(seed+8100).shuffle(cand);used=set();added=set()
    for i,j in cand:
        if i not in used and j not in used:
            g.add_edge(i,j);used.update((i,j));added.add((i,j))
            if len(added)==n//4:break
    assert len(added)==n//4
    return g,xyz,added,set()

def mobius(n,angle,edges,cap):
    # 4,9,16 loops; 8,12,16 longitudinal stations; 2 transverse lanes.
    c,steps={64:(4,8),216:(9,12),512:(16,16)}[n]
    R=3.; A=1.8; w=.36
    xyz=[];cycle=[];g=nx.Graph();g.add_nodes_from(range(n))
    def node(k,t,l):return (k*steps+t)*2+l
    def seam_next(t,l):return (t+1,l) if t+1<steps else (0,1-l)
    def edge(a,b):return tuple(sorted((a,b)))
    for k in range(c):
        theta=math.radians(k*angle);er=np.array([math.cos(theta),math.sin(theta),0]);et=np.array([-math.sin(theta),math.cos(theta),0]);ez=np.array([0,0,1])
        for t in range(steps):
            phi=2*math.pi*t/steps
            center=(R+A*math.sin(phi))*er+A*(1-math.cos(phi))*ez
            normal=-math.sin(phi)*er+math.cos(phi)*ez
            transverse=math.cos(phi/2)*et+math.sin(phi/2)*normal
            for l in range(2):
                xyz.append(center+(2*l-1)*w*transverse);cycle.append(k)
                nt,nl=seam_next(t,l)
                g.add_edge(node(k,t,l),node(k,nt,nl))
            g.add_edge(node(k,t,0),node(k,t,1))
            # One triangular diagonal per strip cell; alternate diagonal for balance.
            l=t%2;nt,nl=seam_next(t,1-l)
            g.add_edge(node(k,t,l),node(k,nt,nl))
    ribbon=set(map(lambda e:edge(*e),g.edges))
    # Seam contacts form a ring of distinct logical peers; no shared genesis hub.
    ring=set()
    order=sorted(range(c),key=lambda k:(round((k*angle)%360,9),k))
    for k,h in zip(order,order[1:]+order[:1]):
        for l in range(2):
            e=edge(node(k,0,l),node(h,0,l));g.add_edge(*e);ring.add(e)
    xyz=np.array(xyz)
    ds=squareform(pdist(xyz));deg=dict(g.degree)
    # Closest *inter-cycle* pairs, with same max degree and edge budget as FCC.
    # Deterministic tie break; positions are logical, never measured network latency.
    pairs=[(round(float(ds[i,j]),10),i,j) for i in range(n) for j in range(i+1,n) if cycle[i]!=cycle[j] and not g.has_edge(i,j)]
    pairs.sort();cross=set()
    for _,a,b in pairs:
        if deg[a]<cap and deg[b]<cap:
            g.add_edge(a,b);cross.add((a,b));deg[a]+=1;deg[b]+=1
            if g.number_of_edges()==edges:break
    if g.number_of_edges()!=edges: raise AssertionError((n,angle,g.number_of_edges(),edges))
    assert nx.is_connected(g) and max(deg.values())<=cap and len(ribbon|ring|cross)==edges
    return g,xyz,cross,ring

def topology(n,angle):
    ref,xyz,cross,ring=fcc(n)
    if angle is None:return ref,xyz,cross,ring
    return mobius(n,angle,ref.number_of_edges(),max(dict(ref.degree).values()))

def matrix(g):
    return shortest_path(nx.to_scipy_sparse_array(g, nodelist=sorted(g),format='csr'),directed=False,unweighted=True)
def distances(g):
    d=matrix(g);v=d[np.triu_indices(len(g),1)];f=v[np.isfinite(v)]
    return dict(mean_hops=float(f.mean()),p95_hops=p95(f),diameter=int(f.max()),reachable=float(len(f)/len(v)))

def faults(g,seed=810):
    edges=sorted(tuple(sorted(e)) for e in g.edges);nodes=sorted(g)
    random_edge=[];random_node=[]
    for i in range(FAULT_TRIALS):
        rng=random.Random(seed+i);h=g.copy();h.remove_edges_from(rng.sample(edges,round(.1*len(edges))))
        random_edge.append(distances(h))
        rng=random.Random(seed+i+1000);h=g.copy();h.remove_nodes_from(rng.sample(nodes,round(.1*len(nodes))))
        random_node.append(distances(h))
    # Deliberately target links with largest unweighted edge betweenness; fixed initial ranking.
    eb=nx.edge_betweenness_centrality(g)
    ranked=sorted(eb,key=lambda e:(-eb[e],tuple(sorted(e))))
    h=g.copy();h.remove_edges_from(ranked[:round(.1*len(edges))]);target=distances(h)
    def avg(a,k):return statistics.mean(x[k] for x in a)
    return dict(edge_reach=avg(random_edge,'reachable'),edge_mean_hops=avg(random_edge,'mean_hops'),
                edge_p95_hops=avg(random_edge,'p95_hops'),edge_worst_diameter=max(x['diameter'] for x in random_edge),
                node_reach=avg(random_node,'reachable'),node_mean_hops=avg(random_node,'mean_hops'),
                target_reach=target['reachable'],target_diameter=target['diameter'])

def static_job(args):
    n,angle=args;g,xyz,cross,ring=topology(n,angle)
    d=matrix(g);s,t=np.unravel_index(np.argmax(d),d.shape);path=nx.shortest_path(g,int(s),int(t))
    return dict(n=n,angle=angle,edges=g.number_of_edges(),max_degree=max(dict(g.degree).values()),
                degree_sd=statistics.pstdev(dict(g.degree).values()),cross_edges=len(cross),ring_edges=len(ring),
                **distances(g),**faults(g),worst_pair=[int(s),int(t)],worst_path=path)

class CandidatePaths:
    """T05 OpenPaths rule: one shortest simple suffix per reachable first hop."""
    def __init__(self,g):
        self.adj={n:tuple(sorted(g[n])) for n in g};self.cache={}
        self.edges=[(a,b) for a in sorted(g) for b in self.adj[a]]
        self.eid={e:i for i,e in enumerate(self.edges)}
    def __getitem__(self,key):
        if key in self.cache:return self.cache[key]
        s,d=key;dist={d:0};q=deque([d])
        while q:
            u=q.popleft()
            for v in self.adj[u]:
                if v!=s and v not in dist:dist[v]=dist[u]+1;q.append(v)
        paths=[]
        for v in self.adj[s]:
            if v not in dist:continue
            p=[s,v]
            while p[-1]!=d:
                u=p[-1];opts=[w for w in self.adj[u] if w in dist and dist[w]==dist[u]-1]
                p.append(opts[(s*19+d*13+v*7+u)%len(opts)])
            paths.append(tuple(zip(p,p[1:])))
        paths.sort(key=lambda p:(len(p),(p[0][1]+13*s+7*d)%len(self.adj),p))
        result=[tuple(self.eid[e] for e in p) for p in paths]
        self.cache[key]=result;return result

def traffic_job(args):
    n,angle,seed,offered,fault=args;g,_,_,_=topology(n,angle)
    if fault:
        # Fixed 10% link loss before traffic starts. No artificial repair or drop reroute.
        # Rank sampling is independent of route/geometry and same seed per variant.
        es=sorted(tuple(sorted(e)) for e in g.edges);g.remove_edges_from(random.Random(seed+9000).sample(es,round(.1*len(es))))
    cp=CandidatePaths(g);edges=cp.edges;m=len(edges);rng=random.Random(seed)
    q=[deque() for _ in edges];qout=[0]*n;qin=[0]*n
    snap=deque([(tuple([0]*m),tuple([0]*n),tuple([0]*n))]*(SNAP_LAG+1),maxlen=SNAP_LAG+1)
    active=set();transit=[];lat=[];peak=sent=serial=unreachable=completed_cut=0
    hop_sum=0;detours=0;done=set();late=0
    def enq(e,p):q[e].append(p);active.add(e);a,b=edges[e];qout[a]+=1;qin[b]+=1
    for t in range(OFFER_TICKS+DRAIN+1):
        for e,p in transit:
            if e<0:
                pid,born,path,h=p;assert pid not in done;done.add(pid);lat.append(t-born)
            else:enq(e,p)
        transit=[]
        if t==OFFER_TICKS:completed_cut=len(lat)
        if t>=OFFER_TICKS and not active:break
        if t<OFFER_TICKS:
            old_edges,old_out,old_in=snap[0]
            for i in range(offered):
                s=rng.randrange(n);d=rng.randrange(n-1);d+=d>=s;tag=rng.getrandbits(31);serial+=1
                paths=cp[s,d]
                if not paths:unreachable+=1;continue
                def cost(p):
                    v=0.
                    for k,e in enumerate(p):
                        a,b=edges[e]
                        qe=len(q[e]) if k==0 else old_edges[e]
                        qo=qout[a] if k==0 else old_out[a]
                        v+=1+max(qe/EDGE_CAP,qo/NODE_CAP,old_in[b]/NODE_CAP)
                    return v
                offset=tag%len(paths);p=min(paths[offset:]+paths[:offset],key=cost)
                hop_sum+=len(p);detours+=len(p)>len(paths[0]);enq(p[0],(serial,t,p,0))
        peak=max(peak,sum(qout));tx=[0]*n;rx=[0]*n;order=sorted(active)
        off=(t*137+seed*31)%max(1,len(order));order=order[off:]+order[:off]
        for _ in range(EDGE_CAP):
            for e in order:
                if not q[e]:continue
                a,b=edges[e]
                if tx[a]>=NODE_CAP or rx[b]>=NODE_CAP:continue
                pid,born,p,h=q[e].popleft();qout[a]-=1;qin[b]-=1;tx[a]+=1;rx[b]+=1;sent+=1
                nxt=h+1;transit.append((p[nxt] if nxt<len(p) else -1,(pid,born,p,nxt)))
                if not q[e]:active.discard(e)
        assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
        snap.append((tuple(map(len,q)),tuple(qout),tuple(qin)))
    if t==OFFER_TICKS:completed_cut=len(lat)
    assert serial==offered*OFFER_TICKS and len(lat)+sum(qout)+len(transit)+unreachable==serial
    return dict(n=n,angle=angle,seed=seed,offered_per_tick=offered,fault=fault,packets=serial,delivered=len(lat),
                unreachable=unreachable,delivery=len(lat)/serial,by_cutoff=completed_cut/serial,
                mean_ms=statistics.mean(lat)*TICK_MS if lat else None,p95_ms=p95(lat)*TICK_MS if lat else None,
                p99_ms=float(np.percentile(lat,99,method='higher'))*TICK_MS if lat else None,
                max_ms=max(lat)*TICK_MS if lat else None,drain_ms=max(0,t-OFFER_TICKS)*TICK_MS,
                peak_queue=peak,hop_sends=sent,mean_chosen_hops=hop_sum/max(1,serial-unreachable),
                detour_fraction=detours/max(1,serial-unreachable))

def export_graphs():
    data={}
    for angle in [None]+ANGLES:
        g,xyz,cross,ring=topology(64,angle)
        if angle is None:
            # Distinguish original random shortcuts from native FCC nearest-neighbor edges.
            cross={tuple(sorted((a,b))) for a,b in g.edges if np.sum((xyz[a]-xyz[b])**2)!=2}
        data['v2' if angle is None else str(angle)]=dict(coords=xyz.round(5).tolist(),
            edges=[[a,b,2 if tuple(sorted((a,b))) in ring else 1 if tuple(sorted((a,b))) in cross else 0] for a,b in g.edges],
            path=distances(g))
    return data

def write_csv(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=4);ap.add_argument('--skip-fault-traffic',action='store_true');args=ap.parse_args()
    # Check known reference exact graph identity. Module is original T01 source saved alongside.
    import t01_reference
    g,_,_,_=fcc(64);ref,_=t01_reference.fcc_graph(401)
    assert set(map(frozenset,g.edges))==set(map(frozenset,ref.edges))
    assert len(g)==64 and g.number_of_edges()==268 and nx.diameter(g)==5
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        st=[]
        for x in pool.map(static_job,itertools.product(NODES,[None]+ANGLES)):
            st.append(x);print('static',x['n'],x['angle'],round(x['mean_hops'],3),x['diameter'],flush=True)
        write_csv('topology_results.csv',st)
        tr=[]
        jobs=[(64,a,s,l,False) for a in [None]+ANGLES for s in SEEDS for l in [16,64]]
        if not args.skip_fault_traffic:jobs += [(64,a,s,64,True) for a in [None]+ANGLES for s in SEEDS]
        for x in pool.map(traffic_job,jobs):
            tr.append(x);print('traffic',x['angle'],x['seed'],x['offered_per_tick'],x['fault'],x['p95_ms'],flush=True)
        write_csv('traffic_results.csv',tr)
    (ROOT/'graphs.json').write_text(json.dumps(export_graphs(),separators=(',',':')))
    (ROOT/'results.json').write_text(json.dumps({'static':st,'traffic':tr},indent=2))
if __name__=='__main__':main()
