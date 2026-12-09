#!/usr/bin/env python3
"""T02: read-only independent compute jobs, explicit input/result packet transfers.
No ledger, mining, balance ownership, consensus, or real CPU calibration.
"""
import argparse,csv,itertools,math,random,statistics,time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import networkx as nx
from t01_multipath import topology,candidates,N,REG,GROUPS,NODE_CAP,EDGE_CAP,TICK_MS,PACKET_BYTES,SNAP_LAG,p95
CPU_CAP=8; JOBS_PER_TICK=32; OFFER_TICKS=300; MAX_DRAIN=2000
MODELS=('fcc','regional_free','free'); POLICIES=('local','region','near','remote'); PROFILES=('balanced_small','hotspot_small','hotspot_large')
SEEDS=(301,302,303)

def workload(seed,profile):
    rng=random.Random(seed+32000);out=[]
    for t in range(OFFER_TICKS):
        hot=(0,7) if t<OFFER_TICKS//2 else (2,5)
        group=GROUPS[hot[0]]+GROUPS[hot[1]]
        row=[]
        for _ in range(JOBS_PER_TICK):
            s=rng.choice(group) if profile!='balanced_small' and rng.random()<.75 else rng.randrange(N)
            row.append((s,rng.choice((8,12,16)),4 if profile=='hotspot_large' else 1,rng.getrandbits(31)))
        out.append(row)
    return out

def run(seed,model,policy,profile,prepared=None):
    started=time.perf_counter()
    if prepared is None:
        g,base,swaps=topology(seed,model);edges,paths=candidates(g)
    else:g,base,swaps,edges,paths=prepared
    m=len(edges);w=workload(seed,profile)
    # Each source can consult all 8 local-region nodes, its direct overlay
    # neighbors outside its region, plus 8 sampled nonlocal candidates.
    loc=[tuple(GROUPS[REG[s]]) for s in range(N)]
    near=[tuple(sorted(set(loc[s])|set(g[s]))) for s in range(N)]
    far=[]
    for s in range(N):
        pool=sorted(set(range(N))-set(near[s]));random.Random(seed*1009+s).shuffle(pool);far.append(tuple(pool[:8]))
    eq=[deque() for _ in edges];qout=[0]*N;qin=[0]*N;active=set();transit=[]
    ready=[deque() for _ in range(N)];assigned=[0]*N;ready_work=[0]*N
    # Immutable jobs store source, worker, arrival, CPU units, input packet count, tag.
    jobs=[];remaining=[];input_seen=[];completed_ids=set();completion=[];cpu_done=[]
    results_pending=[];completed_cut=0;compute_cut=0;cpu_used=0;cpu_used_cut=0;hop_sends=0;hop_cut=0;peak_waiting=0;peak_assigned=0;offload=0;cross=0;far_offload=0;locality=0;wire_packets=0;cpu_delays=[];input_delays=[];result_delays=[];cpu_end={};ready_at={};maxnode=0;maxedge=0;local_wins=0
    history=deque([(tuple(assigned),tuple([0]*m),tuple(qout),tuple(qin))]*(SNAP_LAG+1),maxlen=SNAP_LAG+1)
    # Source-local dispatch memory for the current tick, not other sources' future assignments.
    def enqueue(e,pkt):
        eq[e].append(pkt);active.add(e);a,b=edges[e];qout[a]+=1;qin[b]+=1
    def finish(j,t):
        assert j not in completed_ids
        completed_ids.add(j);completion.append(t-jobs[j][2]);result_delays.append(t-cpu_end[j])
    def deliver(pkt,t):
        j,kind,p,h=pkt;s,d,born,work,n,tag=jobs[j]
        if kind==0:
            input_seen[j]+=1
            assert input_seen[j]<=n
            if input_seen[j]==n:
                ready[d].append(j);ready_work[d]+=work;ready_at[j]=t;input_delays.append(t-born)
        else:finish(j,t)
    def send(s,d,j,kind,count,tag,stale):
        nonlocal wire_packets
        _,se,so,si=stale
        ps=paths[s,d]
        for k in range(count):
            offset=(tag+k)%len(ps)
            def cost(p):
                c=0.
                for z,e in enumerate(p):
                    a,b=edges[e];aout=qout[a] if z==0 else so[a];q=len(eq[e]) if z==0 else se[e]
                    c+=1+max(q/EDGE_CAP,aout/NODE_CAP,si[b]/NODE_CAP)
                return c
            p=min(ps[offset:]+ps[:offset],key=cost)
            enqueue(p[0],(j,kind,p,0));wire_packets+=1
    for t in range(OFFER_TICKS+MAX_DRAIN):
        for e,pkt in transit:
            if e<0:deliver(pkt,t)
            else:enqueue(e,pkt)
        transit=[]
        stale=history[0];sa,se,so,si=stale
        for j in results_pending:
            s,d,born,work,n,tag=jobs[j]
            if s==d:finish(j,t)
            else:send(d,s,j,1,1,tag,stale)
        results_pending=[]
        if t==OFFER_TICKS:
            completed_cut=len(completed_ids);compute_cut=len(cpu_done);cpu_used_cut=cpu_used;hop_cut=hop_sends
        if t>=OFFER_TICKS and len(completed_ids)==len(jobs):break
        if t<OFFER_TICKS:
            planned={}
            # Estimate path cost using three-tick old shared telemetry.  Current
            # first hop local queues are visible; reservations from this source
            # in this tick are counted. No omniscient remote assignment.
            def path_cost(s,d,source):
                def pc(p):
                    return sum(1+max((len(eq[e]) if i==0 and s==source else se[e])/EDGE_CAP,(qout[edges[e][0]] if i==0 and s==source else so[edges[e][0]])/NODE_CAP,si[edges[e][1]]/NODE_CAP) for i,e in enumerate(p))
                return min(map(pc,paths[s,d]))
            for s,work,n,tag in w[t]:
                d=s
                if policy!='local':
                    pool=loc[s] if policy=='region' else near[s] if policy=='near' else near[s]+far[s]
                    def estimate(v):
                        if v==s:return (assigned[s]+work)/CPU_CAP
                        # CPU telemetry counts assigned but not yet processed work;
                        # transport has real packet queues. Input serialization penalty.
                        return (sa[v]+planned.get((s,v),0)+work)/CPU_CAP+path_cost(s,v,s)+path_cost(v,s,s)+(n-1)/EDGE_CAP
                    local=estimate(s)
                    d=min(pool,key=lambda v:(estimate(v)+(1.0 if v!=s else 0.),v!=s,(v+tag)%N))
                j=len(jobs);jobs.append((s,d,t,work,n,tag));remaining.append(work);input_seen.append(0);assigned[d]+=work
                if d==s:
                    ready[s].append(j);ready_work[s]+=work;ready_at[j]=t;input_delays.append(0);local_wins+=1
                else:
                    offload+=1;cross+=REG[s]!=REG[d];far_offload+=d in far[s];locality+=REG[s]==REG[d]
                    planned[s,d]=planned.get((s,d),0)+work
                    send(s,d,j,0,n,tag,stale)
        peak_waiting=max(peak_waiting,sum(qout));peak_assigned=max(peak_assigned,max(assigned))
        # Work-conserving FIFO CPU at each worker, no shared global CPU budget.
        for d in range(N):
            budget=CPU_CAP
            while budget and ready[d]:
                j=ready[d][0];n=min(budget,remaining[j]);remaining[j]-=n;budget-=n;assigned[d]-=n;ready_work[d]-=n;cpu_used+=n
                if not remaining[j]:
                    ready[d].popleft();cpu_done.append(j);cpu_end[j]=t+1;cpu_delays.append(t+1-ready_at[j]);results_pending.append(j)
            assert assigned[d]>=ready_work[d]>=0
        # Actual T01 directional edge capacities and shared per-node send/receive caps.
        tx=[0]*N;rx=[0]*N;ec={};order=sorted(active);offset=(t*137+seed*31)%max(1,len(order));order=order[offset:]+order[:offset]
        for _ in range(EDGE_CAP):
            for e in order:
                if not eq[e]:continue
                a,b=edges[e]
                if tx[a]>=NODE_CAP or rx[b]>=NODE_CAP:continue
                j,kind,p,h=eq[e].popleft();qout[a]-=1;qin[b]-=1;tx[a]+=1;rx[b]+=1;ec[e]=ec.get(e,0)+1;hop_sends+=1
                h+=1;transit.append((p[h] if h<len(p) else -1,(j,kind,p,h)))
                if not eq[e]:active.discard(e)
        assert max(tx)<=NODE_CAP and max(rx)<=NODE_CAP and max(ec.values(),default=0)<=EDGE_CAP
        maxnode=max(maxnode,max(tx),max(rx));maxedge=max(maxedge,max(ec.values(),default=0))
        history.append((tuple(assigned),tuple(map(len,eq)),tuple(qout),tuple(qin)))
    n=len(jobs);assert n==OFFER_TICKS*JOBS_PER_TICK
    assert len(completed_ids)<=len(cpu_done)<=n
    assert cpu_used+sum(assigned)==sum(j[3] for j in jobs)
    assert sum(assigned)==sum(remaining)
    assert len(set(cpu_done))==len(cpu_done)
    if len(completed_ids)==n:
        assert not any(assigned) and not any(qout) and not transit and not results_pending
        assert wire_packets==sum(j[4]+1 for j in jobs if j[0]!=j[1])
    return dict(seed=seed,model=model,policy=policy,profile=profile,nodes=N,edges=g.number_of_edges(),offered=n,completed=len(completed_ids),completed_cutoff=completed_cut,completion_cutoff=completed_cut/n,compute_cutoff=compute_cut,job_per_s=completed_cut/(OFFER_TICKS*TICK_MS/1000),p95_ms=p95(completion)*TICK_MS,mean_ms=statistics.mean(completion)*TICK_MS,p95_input_ms=p95(input_delays)*TICK_MS,p95_cpu_ms=p95(cpu_delays)*TICK_MS,p95_result_ms=p95(result_delays)*TICK_MS,drain_ms=max(0,t-OFFER_TICKS)*TICK_MS,offload_fraction=offload/n,cross_region_fraction=cross/n,far_candidate_fraction=far_offload/n,wire_packets=wire_packets,hop_bytes=hop_sends*PACKET_BYTES,hop_bytes_per_job=hop_sends*PACKET_BYTES/n,cpu_units=sum(j[3] for j in jobs),cpu_used_cutoff=cpu_used_cut,cpu_util_cutoff=cpu_used_cut/(N*CPU_CAP*OFFER_TICKS),peak_node_work=peak_assigned,peak_net_queue=peak_waiting,mean_shortest=nx.average_shortest_path_length(g),max_node_packets_tick=maxnode,max_edge_packets_tick=maxedge,runtime_s=round(time.perf_counter()-started,6))

def batch(args):
    seed,model,profile,policies=args
    g,base,swaps=topology(seed,model);edges,paths=candidates(g);p=(g,base,swaps,edges,paths)
    return [run(seed,model,policy,profile,p) for policy in policies]

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',nargs='+',type=int,default=list(SEEDS));p.add_argument('--models',nargs='+',choices=MODELS,default=list(MODELS));p.add_argument('--profiles',nargs='+',choices=PROFILES,default=list(PROFILES));p.add_argument('--policies',nargs='+',choices=POLICIES,default=list(POLICIES));p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('results.csv'));a=p.parse_args()
    tasks=[(s,m,f,a.policies) for s,m,f in itertools.product(a.seeds,a.models,a.profiles)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool,a.out.open('w',newline='') as f:
        writer=None
        for rows in pool.map(batch,tasks):
            for r in rows:
                if writer is None:writer=csv.DictWriter(f,fieldnames=r);writer.writeheader()
                writer.writerow(r);f.flush();print(r['seed'],r['model'],r['profile'],r['policy'],round(r['completion_cutoff']*100,2),r['p95_ms'],r['drain_ms'],flush=True)
if __name__=='__main__':main()
