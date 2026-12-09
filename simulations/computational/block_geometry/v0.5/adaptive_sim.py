#!/usr/bin/env python3
"""UCSN v0.4: capacity/latency feedback with simulated link queues.
Exploratory post-drain settlement, not online finality or real PoW.
"""
import argparse,csv,heapq,math,random,time,hashlib
from collections import defaultdict
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from network_sim import make_block,settle,frontier,ledger,p95
from planning_sim import H,bootstrap,overlay

HORIZON=30.; PHASE=10.; TXSIZE=250; MAXCAP=40; REPORT=1.0
POLICIES=('v03_20','fixed40','capacity40','full1','full3','oracle3','work1','lean1')
# Arrival rate, aggregate mining opportunity rate, per-direction link bitrate.
PROFILES={'shift':[(100,18,2e6),(420,18,1e6),(220,13,2e6)],
          'stress':[(100,18,1e6),(500,12,.35e6),(220,20,1e6)]}

def phase(t):return min(2,int(t//PHASE))
def speed(i,p,n):return 4 if (i-p*(n//4))%n<n//4 else 1

def rates(profile,p,n):
    total=PROFILES[profile][p][1];w=[speed(i,p,n) for i in range(n)];return [total*v/sum(w) for v in w]

@lru_cache(maxsize=200000)
def coordhash(q):return H(q)

def schedule(profile,seed,n):
    rng=random.Random(seed+144); trng=random.Random(seed+625); rel=[0.];srcs=[-1]; props=[]
    for p,(load,rate,bw) in enumerate(PROFILES[profile]):
        start=p*PHASE;end=start+PHASE
        for k in range(int(load*PHASE)):
            rel.append(start+(k+.5)/load);srcs.append(trng.randrange(n))
        t=start;w=rates(profile,p,n)
        while True:
            t+=rng.expovariate(rate)
            if t>=end:break
            node=rng.choices(range(n),w,k=1)[0];props.append((t,node,rng.getrandbits(64),rng.random()))
    return rel,srcs,props

@lru_cache(maxsize=2)
def initial_blocks(model):
    if model=='3D':return tuple(bootstrap(model,80))
    bs=[]
    for i in range(80):bs.append(make_block(bs,0,(),tuple(range(max(0,i-6),i)),(),i))
    return tuple(bs)

def run(model,profile,policy,seed,n=16):
    start_cpu=time.process_time();rng=random.Random(seed+17);net=overlay(n,'ring')
    links={(i,j):.10*(.5+rng.random()) for i in range(n) for j in sorted(net[i])}
    rel,srcs,props=schedule(profile,seed,n);offered=len(rel)-1
    initial_rates=rates(profile,0,n); phase_rates=[rates(profile,p,n) for p in range(3)]
    dynamic=policy in ('capacity40','full1','full3','oracle3','work1','lean1');oracle=policy=='oracle3';work=policy in ('work1','lean1');full=policy.startswith('full') or oracle or work
    target=1. if policy in ('full1','work1','lean1') else 3.;report_interval=2.5 if policy=='lean1' else REPORT;maxcap=20 if policy=='v03_20' else MAXCAP
    blocks=list(initial_blocks(model));initial=len(blocks)
    seen=[set(range(initial)) for _ in range(n)];mem=[set() for _ in range(n)];cache=[None]*n
    report_seen=[{} for _ in range(n)];reports=[{} for _ in range(n)]
    # Per-source outstanding counts (decremented on first locally seen inclusion, not finality).
    own=[-1]*(offered+1);unack=[[0]*n for _ in range(n)];acks=[set() for _ in range(n)]
    inflight=[0]*n; proposed_once=set();delivered={};busy={};events=[];serial=0
    traffic=defaultdict(int);skips=0;last=0.;sizes=[];hopcount=0;position_fallback=0;last_block=[-1.]*n
    def bw(t):return PROFILES[profile][phase(t)][2]
    def push(t,kind,node,data,src=-1):
        nonlocal serial
        serial+=1;heapq.heappush(events,(t,serial,kind,node,data,src))
    def transmit(t,kind,u,v,data,size):
        s=max(t,busy.get((u,v),0.));finish=s+size*8/bw(s);busy[u,v]=finish
        traffic[kind]+=size;push(finish+links[u,v],kind,v,data,u)
    def state(i):
        if cache[i] is None:
            accepted,coords,_,_=settle(model,seen[i],blocks)
            order=sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h));spent,_=ledger(order,blocks)
            cache[i]=(accepted,coords,order,spent)
        return cache[i]
    def pending(i):return mem[i]-state(i)[3].keys()
    def block_receive(t,i,k,src):
        if k in seen[i]:return
        seen[i].add(k);cache[i]=None;b=blocks[k]
        for j in b.tx:
            if srcs[j]==i and j not in acks[i]:
                acks[i].add(j);unack[i][own[j]]-=1;assert unack[i][own[j]]>=0
        for v in sorted(net[i]):
            if v!=src:transmit(t,'block',i,v,k,b.size)
    def report_receive(t,i,record,src):
        sender,ts,rate,q,edges=record
        if ts<=report_seen[i].get(sender,-1.):return
        report_seen[i][sender]=ts;reports[i][sender]=record
        for v in sorted(net[i]):
            if v!=src:transmit(t,'telemetry',i,v,record,64+16*len(edges))
    def forward(t,path,j,k):
        i=path[k]
        if k==len(path)-1:
            mem[i].add(j);delivered[j]=t;return
        transmit(t,'tx',i,path[k+1],(path,j,k+1),TXSIZE)
    @lru_cache(maxsize=None)
    def static_paths(src):
        return paths(src,0.,lambda u,v,a:a+links[u,v]+TXSIZE*8/PROFILES[profile][0][2])
    def paths(src,t,cost):
        best={src:t};prev={};heap=[(t,src)]
        while heap:
            a,u=heapq.heappop(heap)
            if a!=best[u]:continue
            for v in sorted(net[u]):
                b=cost(u,v,a)
                if b<best.get(v,math.inf):best[v]=b;prev[v]=u;heapq.heappush(heap,(b,v))
        out={}
        for i in range(n):
            p=[i]
            while p[-1]!=src:p.append(prev[p[-1]])
            out[i]=tuple(reversed(p))
        return best,out
    def estimate(src,i,t):
        if oracle:return phase_rates[phase(t)][i],inflight[i]
        if src==i:return phase_rates[phase(t)][i],len(pending(i))
        if i not in reports[src]:return initial_rates[i],0
        _,ts,r,q,_=reports[src][i]
        return r,q*math.exp(-(t-ts)/3.)
    for t,i,nonce,u in props:push(t,'proposal',i,(nonce,u))
    for j in range(1,offered+1):push(rel[j],'newtx',srcs[j],j)
    if dynamic and not oracle:
        for i in range(n):
            for k in range(int(HORIZON/report_interval)):
                push(k*report_interval+i*report_interval/n,'report',i,None)
    while events:
        t,_,kind,i,data,src=heapq.heappop(events);last=t
        if kind=='tx':p,j,k=data;forward(t,p,j,k);continue
        if kind=='block':block_receive(t,i,data,src);continue
        if kind=='telemetry':report_receive(t,i,data,src);continue
        if kind=='report':
            edges=tuple((v,max(0.,busy.get((i,v),0.)-t),bw(t)) for v in sorted(net[i]))
            record=(i,t,phase_rates[phase(t)][i],len(pending(i)),edges);report_receive(t,i,record,-1);continue
        if kind=='newtx':
            j=data
            if dynamic:
                edge_est={}
                if not oracle:
                    for u,ts,r,q,edges in reports[i].values():
                        for v,back,b in edges:edge_est[u,v]=(ts+back,b)
                def cost(u,v,a):
                    if oracle or u==i:free=busy.get((u,v),0.);b=bw(t)
                    else:free,b=edge_est.get((u,v),(0.,PROFILES[profile][0][2]))
                    return max(a,free)+TXSIZE*8/b+links[u,v]
                best,route=paths(i,t,cost)
                def score(k):
                    r,q=estimate(i,k,t);q+=0 if oracle else unack[i][k]
                    return (best[k]-t+(q+1)/(r*maxcap)+.5/r,H(seed,j,k))
                dest=min(range(n),key=score)
            else:
                best,route=static_paths(i)
                dest=min(range(n),key=lambda k:(unack[i][k]/initial_rates[k],H(seed,j,k)))
            own[j]=dest;unack[i][dest]+=1;inflight[dest]+=1
            p=route[dest];hopcount+=len(p)-1;forward(t,p,j,0);continue
        nonce,u=data;accepted,coords,order,spent=state(i);available=sorted(mem[i]-spent.keys());q=len(available)
        if full:
            age=t-rel[available[0]] if q else 0.
            if not q or (q<8 and age<min(.5,target/4) and t-last_block[i]<target):skips+=1;continue
            mu=phase_rates[phase(t)][i];slots=max(1.,mu*max(.05,target-age))
            cap=maxcap if work else min(maxcap,max(8,math.ceil(q/slots),math.ceil(q/2)))
        else:cap=maxcap
        tx=available[:cap];coord=()
        if model=='3D':
            f=frontier(coords,blocks);options=sorted(f)
            if full:
                rs=[estimate(i,k,t)[0] for k in range(n)];mn=min(rs);slots=[k for k,r in enumerate(rs) for _ in range(max(1,min(8,round(r/mn))))]
                mine=[p for p in options if slots[coordhash(p)%len(slots)]==i]
            else:mine=[p for p in options if coordhash(p)%n==i]
            if mine:options=mine
            else:position_fallback+=1
            coord=options[min(int(u*len(options)),len(options)-1)];parents=f[coord]
            assert any(k in parents for p in parents for k in blocks[p].parents)
        else:
            used={p for k in accepted for p in blocks[k].parents};newest=order[::-1];parents=tuple(([k for k in newest if k not in used]+[k for k in newest if k in used])[:6])
        for j in tx:
            assert j in delivered and delivered[j]<=t and rel[j]<=t and own[j]==i
            if j not in proposed_once:proposed_once.add(j);inflight[i]-=1
        b=make_block(blocks,t,coord,parents,tx,nonce);blocks.append(b);sizes.append(len(tx));last_block[i]=t;block_receive(t,i,b.id,-1)
    assert len(delivered)==offered and all(len(s)==len(blocks) for s in seen)
    final,_,coll,dep=settle(model,seen[0],blocks);order=sorted(final,key=lambda k:(blocks[k].depth,blocks[k].h));spent,dups=ledger(order,blocks)
    assert all(settle(model,s,blocks)[0]==final for s in seen)
    assert len(blocks)-initial+skips==len(props);assert len(spent)<=offered
    if model=='3D':
        assert len({blocks[k].coord for k in final})==len(final)
        assert all(any(j in blocks[k].parents for p in blocks[k].parents for j in blocks[p].parents) for k in final if k>=2)
        assert len(final)-initial+coll+dep==len(blocks)-initial
    incl={j:blocks[k].t-rel[j] for j,k in spent.items()};made=len(blocks)-initial;accepted=len(final)-initial
    result=dict(model=model,profile=profile,policy=policy,seed=seed,peers=n,offered=offered,attempts=len(props),made=made,accepted=accepted,skipped=skips,collision=coll,dependency_rejected=dep,accepted_per_attempt=accepted/len(props),accepted_per_made=accepted/max(1,made),unique_tx=len(spent),tx_per_s=len(spent)/HORIZON,completion=len(spent)/offered,inclusion_p95=p95(list(incl.values())),delivery_p95=p95([t-rel[j] for j,t in delivered.items()]),within_1=sum(v<=1 for v in incl.values())/offered,within_3=sum(v<=3 for v in incl.values())/offered,mean_tx_per_block=sum(sizes)/max(1,made),block_bytes=traffic['block'],tx_bytes=traffic['tx'],telemetry_bytes=traffic['telemetry'],bytes_per_unique=sum(traffic.values())/max(1,len(spent)),duplicate_tx=dups,position_fallback=position_fallback,mean_hops=hopcount/offered,drain_s=max(0,last-HORIZON),cpu_s=time.process_time()-start_cpu,state_hash=hashlib.sha256(repr(sorted(spent)).encode()).hexdigest())
    for p in range(3):
        js=[j for j in range(1,offered+1) if phase(rel[j])==p];vals=[incl[j] for j in js if j in incl];result[f'phase{p}_completion']=len(vals)/len(js);result[f'phase{p}_within3']=sum(v<=3 for v in vals)/len(js);result[f'phase{p}_p95']=p95(vals)
    return result

def job(a):return run(*a)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',type=Path,default=Path('adaptive_results.csv'));p.add_argument('--workers',type=int,default=4);p.add_argument('--seeds',type=int,default=3);p.add_argument('--peers',type=int,default=16);p.add_argument('--profiles',nargs='+',choices=PROFILES,default=list(PROFILES));p.add_argument('--models',nargs='+',choices=['3D','dag6'],default=['3D','dag6']);p.add_argument('--policies',nargs='+',choices=POLICIES,default=list(POLICIES));a=p.parse_args()
    args=[(m,profile,pol,seed,a.peers) for profile in a.profiles for m in a.models for pol in a.policies for seed in range(a.seeds)]
    with a.csv.open('w',newline='') as f,ProcessPoolExecutor(max_workers=a.workers) as pool:
        writer=None
        for r in pool.map(job,args):
            if writer is None:writer=csv.DictWriter(f,fieldnames=list(r));writer.writeheader()
            writer.writerow(r);f.flush();print(r['profile'],r['model'],r['policy'],r['seed'],round(r['tx_per_s'],2),round(r['within_3'],3),round(r['cpu_s'],2),flush=True)
