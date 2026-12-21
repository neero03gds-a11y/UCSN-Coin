#!/usr/bin/env python3
"""T01 standalone packet-transport pilot. No ledger, consensus or physical topology claim."""
import argparse, csv, itertools, math, random, statistics, time
from collections import defaultdict, deque, Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import networkx as nx

N=64; SIDE=4; NODE_CAP=4; EDGE_CAP=2; TICK_MS=10; PACKET_BYTES=1000
OFFER_TICKS=300; MAX_DRAIN=1200; OFFER_PER_TICK=64; SNAP_LAG=3; K=8; EXTRA=16
COORD=list(itertools.product(range(SIDE),repeat=3))
REG=[(a//2)*4+(b//2)*2+c//2 for a,b,c in COORD]
GROUPS=[[i for i in range(N) if REG[i]==r] for r in range(8)]
MODELS=('fcc','regional_free','free'); POLICIES=('single','ecmp','adaptive'); PROFILES=('local75','remote75')

def fcc_graph(seed):
    g=nx.Graph();g.add_nodes_from(range(N))
    # Primitive FCC vectors (1,1,0),(1,0,1),(0,1,1).
    xyz=[(a+b,a+c,b+c) for a,b,c in COORD]
    for i,j in itertools.combinations(range(N),2):
        if sum((a-b)**2 for a,b in zip(xyz[i],xyz[j]))==2:g.add_edge(i,j)
    base=g.number_of_edges();d=dict(nx.all_pairs_shortest_path_length(g))
    cand=[(i,j) for i,j in itertools.combinations(range(N),2) if d[i][j]>=3 and REG[i]!=REG[j]]
    random.Random(seed+8100).shuffle(cand);used=set();added=0
    for i,j in cand:
        if i not in used and j not in used:
            g.add_edge(i,j);used.update((i,j));added+=1
            if added==EXTRA:break
    assert added==EXTRA
    return g,base

def region_counts(g):
    return Counter(tuple(sorted((REG[a],REG[b]))) for a,b in g.edges)

def rewire(g,seed,regional):
    h=g.copy();rng=random.Random(seed+(1200 if regional else 2400));swaps=0
    groups=defaultdict(list)
    # For regional control each endpoint keeps its degree into every region.
    for a,b in h.edges:
        if REG[a]>REG[b]:a,b=b,a
        groups[(REG[a],REG[b]) if regional else (0,0)].append((a,b))
    keys=[k for k,v in groups.items() if len(v)>=2]
    for _ in range(30*h.number_of_edges()):
        key=rng.choice(keys);es=groups[key];i,j=rng.sample(range(len(es)),2);a,b=es[i];c,d=es[j]
        if (not regional or key[0]==key[1]) and rng.randrange(2):c,d=d,c
        if len({a,b,c,d})<4 or h.has_edge(a,d) or h.has_edge(c,b):continue
        h.remove_edges_from([(a,b),(c,d)]);h.add_edges_from([(a,d),(c,b)]);es[i]=(a,d);es[j]=(c,b);swaps+=1
    assert nx.is_connected(h) and dict(g.degree)==dict(h.degree)
    if regional:
        assert region_counts(h)==region_counts(g)
        assert all(Counter(REG[x] for x in g[u])==Counter(REG[x] for x in h[u]) for u in g)
    return h,swaps

def topology(seed,model):
    g,base=fcc_graph(seed);swaps=0
    if model!='fcc':g,swaps=rewire(g,seed,model=='regional_free')
    return g,base,swaps

def candidates(g):
    # Each candidate uses a distinct initial next hop. The remainder is a
    # shortest simple suffix excluding source. Keep at most eight, <= shortest+2.
    adj=[sorted(g[i]) for i in range(N)];edge_list=[(i,j) for i in range(N) for j in adj[i]]
    edge_id={e:k for k,e in enumerate(edge_list)};paths={}
    for s in range(N):
        for d in range(N):
            if s==d:continue
            dist={d:0};q=deque([d])
            while q:
                u=q.popleft()
                for v in adj[u]:
                    if v!=s and v not in dist:dist[v]=dist[u]+1;q.append(v)
            cs=[]
            for v in adj[s]:
                if v not in dist:continue
                p=[s,v]
                while p[-1]!=d:
                    u=p[-1];opts=[w for w in adj[u] if w in dist and dist[w]==dist[u]-1]
                    p.append(opts[(s*19+d*13+v*7+u)%len(opts)])
                cs.append(tuple(p))
            cs.sort(key=lambda p:(len(p), ((p[1]+13*s+7*d)%N),p))
            shortest=len(cs[0]);cs=[p for p in cs if len(p)<=shortest+2][:K]
            assert shortest-1==nx.shortest_path_length(g,s,d)
            paths[s,d]=[tuple(edge_id[e] for e in zip(p,p[1:])) for p in cs]
    return edge_list,paths

def workload(seed,profile):
    rng=random.Random(seed+30000);out=[]
    for t in range(OFFER_TICKS):
        row=[]
        for _ in range(OFFER_PER_TICK):
            s=rng.randrange(N);local=rng.random() < (.75 if profile=='local75' else .25)
            dest=GROUPS[REG[s]] if local else [i for i in range(N) if REG[i]!=REG[s]]
            d=rng.choice(dest)
            while d==s:d=rng.choice(dest)
            row.append((s,d,rng.getrandbits(31)))
        out.append(row)
    return out

def p95(a):return sorted(a)[math.ceil(.95*len(a))-1] if a else float('nan')

def run(seed,model,policy,profile):
    start=time.perf_counter();g,base,swaps=topology(seed,model);edges,paths=candidates(g);m=len(edges)
    w=workload(seed,profile);queues=[deque() for _ in edges];qout=[0]*N;qin=[0]*N;active=set()
    snapshot=deque([(tuple([0]*m),tuple([0]*N),tuple([0]*N))]*(SNAP_LAG+1),maxlen=SNAP_LAG+1)
    received=[];latencies=[];hop_sends=0;hops_chosen=0;detours=0;sent_after=0;peak=0;max_node_tx=0;max_node_rx=0;max_edge_tx=0;serial=0;completed_by_cutoff=0;completed_ids=set();injection_delay=[]
    def enqueue(e,pkt):
        queues[e].append(pkt);active.add(e);u,v=edges[e];qout[u]+=1;qin[v]+=1
    transit=[]
    for t in range(OFFER_TICKS+MAX_DRAIN):
        for e,pkt in transit:
            if e<0:
                pid,born,path,h=pkt
                assert pid not in completed_ids;completed_ids.add(pid);received.append(t);latencies.append(t-born)
            else:enqueue(e,pkt)
        transit=[]
        if t==OFFER_TICKS:completed_by_cutoff=len(received)
        if t>=OFFER_TICKS and not active:break
        if t<OFFER_TICKS:
            stale_edge,stale_out,stale_in=snapshot[0]
            for s,d,tag in w[t]:
                ps=paths[s,d];minlen=len(ps[0]);equal=[p for p in ps if len(p)==minlen]
                if policy=='single':p=equal[(s*17+d*29+seed)%len(equal)]
                elif policy=='ecmp':p=equal[tag%len(equal)]
                else:
                    # Locally visible current first-hop egress, lagged remote queue snapshot.
                    # No future event information. Queue monitoring traffic is not charged.
                    def cost(p):
                        v=0.
                        for k,e in enumerate(p):
                            a,b=edges[e]
                            if k==0:qe=len(queues[e]);qo=qout[a]
                            else:qe=stale_edge[e];qo=stale_out[a]
                            qi=stale_in[b]
                            v+=1+max(qe/EDGE_CAP,qo/NODE_CAP,qi/NODE_CAP)
                        return v
                    offset=tag%len(ps);p=min(ps[offset:]+ps[:offset],key=cost)
                hops_chosen+=len(p);detours+=len(p)>minlen;serial+=1;enqueue(p[0],(serial,t,p,0))
        peak=max(peak,sum(qout))
        # Same directional link caps and shared node send/receive budgets in every model.
        tx=[0]*N;rx=[0]*N;ec={};order=sorted(active);offset=(t*137+seed*31)%max(1,len(order));order=order[offset:]+order[:offset]
        for _ in range(EDGE_CAP):
            for e in order:
                if not queues[e]:continue
                u,v=edges[e]
                if tx[u]>=NODE_CAP or rx[v]>=NODE_CAP:continue
                pid,born,p,h=queues[e].popleft();qout[u]-=1;qin[v]-=1;tx[u]+=1;rx[v]+=1;ec[e]=ec.get(e,0)+1;hop_sends+=1
                if h==0:injection_delay.append(t-born)
                nxt=h+1;transit.append((p[nxt] if nxt<len(p) else -1,(pid,born,p,nxt)))
                if not queues[e]:active.discard(e)
        assert max(tx)<=NODE_CAP and max(rx)<=NODE_CAP and max(ec.values(),default=0)<=EDGE_CAP
        max_node_tx=max(max_node_tx,max(tx));max_node_rx=max(max_node_rx,max(rx));max_edge_tx=max(max_edge_tx,max(ec.values(),default=0))
        snapshot.append((tuple(map(len,queues)),tuple(qout),tuple(qin)))
    if t<OFFER_TICKS:raise AssertionError('short run')
    if t==OFFER_TICKS:completed_by_cutoff=len(received)
    assert serial==OFFER_TICKS*OFFER_PER_TICK
    # Includes packets in transit if max drain exceeded; no artificial delivery.
    assert len(received)+sum(qout)+len(transit)==serial
    return dict(seed=seed,model=model,policy=policy,profile=profile,n=N,edges=g.number_of_edges(),base_fcc_edges=base,swaps=swaps,mean_degree=2*g.number_of_edges()/N,mean_shortest=nx.average_shortest_path_length(g),offered=serial,completed_by_cutoff=completed_by_cutoff,completion_by_cutoff=completed_by_cutoff/serial,completed=len(received),completion=len(received)/serial,goodput_mbps=completed_by_cutoff*PACKET_BYTES*8/(OFFER_TICKS*TICK_MS/1000)/1e6,p95_ms=p95(latencies)*TICK_MS,mean_ms=statistics.mean(latencies)*TICK_MS,p95_injection_ms=p95(injection_delay)*TICK_MS,drain_ms=max(0,t-OFFER_TICKS)*TICK_MS,peak_queue=peak,hop_bytes=hop_sends*PACKET_BYTES,mean_chosen_hops=hops_chosen/serial,detour_fraction=detours/serial,max_node_tx=max_node_tx,max_node_rx=max_node_rx,max_edge_tx=max_edge_tx,runtime_s=round(time.perf_counter()-start,6))

def task(x):return run(*x)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',nargs='+',type=int,default=[201,202,203]);ap.add_argument('--models',nargs='+',default=list(MODELS));ap.add_argument('--policies',nargs='+',default=list(POLICIES));ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--workers',type=int,default=4);ap.add_argument('--out',type=Path,default=Path('results.csv'));a=ap.parse_args()
    jobs=list(itertools.product(a.seeds,a.models,a.policies,a.profiles))
    with ProcessPoolExecutor(max_workers=a.workers) as pool, a.out.open('w') as f:
        writer=None
        for r in pool.map(task,jobs):
            if writer is None:writer=csv.DictWriter(f,fieldnames=r);writer.writeheader()
            writer.writerow(r);f.flush();print(r['seed'],r['model'],r['policy'],r['profile'],round(r['goodput_mbps'],2),r['p95_ms'],r['drain_ms'],flush=True)
if __name__=='__main__':main()

