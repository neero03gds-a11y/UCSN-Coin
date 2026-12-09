#!/usr/bin/env python3
"""UCSN v0.3: position planning, routing and actual transaction delivery.
Research simulator, no online consensus/finality or real mining. Stdlib only.
"""
import argparse,csv,hashlib,heapq,itertools,math,random,time
from collections import defaultdict,deque
from functools import lru_cache
from pathlib import Path
from network_sim import make_block,settle,frontier,ledger,p95,neighbors
from ucsn_geometry_sim import D2,D3,add,radius2


def H(*v):
    return int.from_bytes(hashlib.sha256(repr(v).encode()).digest()[:8],'big')


@lru_cache(maxsize=24)
def _bootstrap(model,count):
    dim=2 if model=='2D' else 3 if model=='3D' else 0
    blocks=[make_block([],0,(0,)*dim,(),(),0)]
    blocks.append(make_block(blocks,0,(D2 if dim==2 else D3)[0] if dim else (), (0,),(),1))
    if dim:
        coords={b.coord:b.id for b in blocks}
        while len(blocks)<count:
            f=frontier(coords,blocks); p=min(f,key=lambda q:(radius2(q),q))
            b=make_block(blocks,0,p,f[p],(),len(blocks));blocks.append(b);coords[p]=b.id
    return tuple(blocks)

def bootstrap(model,count):
    return list(_bootstrap(model,count))

def overlay(n,shape):
    if shape=='ring':
        net=[set() for _ in range(n)]
        for i in range(n):
            for k in (1,2):
                j=(i+k)%n
                if i!=j: net[i].add(j);net[j].add(i)
        return net
    bs=bootstrap(shape,n); index={b.coord:b.id for b in bs}
    return [{index[q] for q in neighbors(b.coord) if q in index} for b in bs]


def shortest(net,src,dst,cost,start=0):
    """Dijkstra with FIFO arrival-time edge function; deterministic ties."""
    if src==dst:return (src,)
    best={src:start};pred={};heap=[(start,src)]
    while heap:
        t,u=heapq.heappop(heap)
        if t!=best[u]:continue
        if u==dst:
            path=[u]
            while path[-1]!=src:path.append(pred[path[-1]])
            return tuple(reversed(path))
        for v in sorted(net[u]):
            a=cost(u,v,t)
            if a<best.get(v,math.inf):
                best[v]=a;pred[v]=u;heapq.heappush(heap,(a,v))
    raise ValueError('Disconnected overlay')


def run(model='3D',seed=0,n=12,attempts=240,warm=2,position='bucket',epoch=.5,
        routing='shared',assignment='uniform',shape='ring',hetero=False,backup=False,
        rate=20,txrate=300,delay=.15,bw=1e6):
    rng=random.Random(seed); trng=random.Random(seed+100000); net=overlay(n,shape)
    links={(i,j):delay*(.5+rng.random()) for i in range(n) for j in sorted(net[i])}
    weights=[4 if hetero and i<n//4 else 1 for i in range(n)]
    proposals=[];t=0.
    for _ in range(attempts):
        t+=rng.expovariate(rate);node=rng.choices(range(n),weights,k=1)[0]
        proposals.append((t,node,rng.getrandbits(64),rng.random()))
    horizon=t; offered=math.floor(horizon*txrate); cap=20; txsize=250
    sources=[-1]+[trng.randrange(n) for _ in range(offered)]
    blocks=bootstrap(model,warm);initial=len(blocks);dim=2 if model=='2D' else 3 if model=='3D' else 0
    seen=[set(range(initial)) for _ in range(n)];arrivals=[dict.fromkeys(range(initial),0.) for _ in range(n)]
    mem=[set() for _ in range(n)]; txseen=[set() for _ in range(n)]; own={}; delivered={};route_lengths=[]
    busy={};queue=[];serial=0;blockbytes=txbytes=0;skips=references=0;plan_updates=0;plan_sites=0;plan_s=0.;last_epoch=-1;plan={};assign_counts=[0]*n
    served=[set() for _ in range(n)]
    local_pending=[[0]*n for _ in range(n)]; local_ack=[set() for _ in range(n)]
    weightsum=sum(weights); slots=[i for i,w in enumerate(weights) for _ in range(w)]
    # True physical overlay routes, not historical block hash edges.
    @lru_cache(maxsize=None)
    def path(src,dst,kind):
        return shortest(net,src,dst,lambda u,v,t:t+(1 if kind=='hop' else links[u,v]+txsize*8/bw))
    def push(t,kind,node,data,src=-1):
        nonlocal serial
        serial+=1;heapq.heappush(queue,(t,serial,kind,node,data,src))
    def transmit(t,kind,u,v,data,size):
        nonlocal blockbytes,txbytes
        link=(u,v);finish=max(t,busy.get(link,0.))+size*8/bw;busy[link]=finish
        push(finish+links[link],kind,v,data,u)
        if kind=='block':blockbytes+=size
        else:txbytes+=size
    def receive_block(t,node,i,src):
        if i in seen[node]:return
        b=blocks[i];seen[node].add(i);arrivals[node][i]=t
        if assignment=='local_adaptive':
            for j in b.tx:
                if sources[j]==node and j not in local_ack[node]:
                    local_ack[node].add(j);local_pending[node][own[j]]-=1
                    assert local_pending[node][own[j]]>=0
        for j in sorted(net[node]):
            if j!=src:transmit(t,'block',node,j,i,b.size)
    def receive_flood(t,node,j,src):
        if j in txseen[node]:return
        txseen[node].add(j);mem[node].add(j)
        if node==own[j]:delivered[j]=t
        for k in sorted(net[node]):
            if k!=src:transmit(t,'flood',node,k,j,txsize)
    def forward(t,route,j,k):
        u=route[k]
        if k==len(route)-1:
            mem[u].add(j)
            if u==own[j]:delivered.setdefault(j,t)
        else:transmit(t,'direct',u,route[k+1],(route,j,k+1),txsize)
    for t,node,nonce,u in proposals:push(t,'proposal',node,(nonce,u))
    if routing!='shared':
        for j in range(1,offered+1):push(j/txrate,'newtx',sources[j],j)
    started=time.perf_counter()
    while queue:
        t,_,kind,node,data,src=heapq.heappop(queue)
        if kind=='block':receive_block(t,node,data,src);continue
        if kind=='flood':receive_flood(t,node,data,src);continue
        if kind=='direct':
            route,j,k=data;forward(t,route,j,k);continue
        if kind=='newtx':
            j=data
            if assignment=='uniform':dest=H(seed,j,'tx')%n
            elif assignment=='weighted':dest=slots[H(seed,j,'tx')%weightsum]
            elif assignment=='balanced':
                # Oracle for exploratory upper bound: global assigned load / known work share.
                dest=min(range(n),key=lambda i:(assign_counts[i]/weights[i],H(seed,j,i)))
            elif assignment=='adaptive':
                # Oracle: outstanding assignments less locally proposed primary transactions,
                # scaled by the configured work share. Not accepted/finalized service.
                dest=min(range(n),key=lambda i:((assign_counts[i]-len(served[i]))/weights[i],H(seed,j,i)))
            elif assignment=='local_adaptive':
                # Sender knows only its own dispatched transfers and blocks received locally.
                dest=min(range(n),key=lambda i:(local_pending[node][i]/weights[i],H(seed,j,i)))
                local_pending[node][dest]+=1
            else:raise ValueError(assignment)
            own[j]=dest;assign_counts[dest]+=1
            if routing=='flood':receive_flood(t,node,j,-1);continue
            destinations=[dest]
            if backup:destinations.append((dest+1+H(j,'backup')%(n-1))%n)
            for d in destinations:
                if routing=='queue':
                    # Snapshot of all link queues, not available to real decentralized routers.
                    route=shortest(net,node,d,lambda u,v,a:max(a,busy.get((u,v),0.))+txsize*8/bw+links[u,v],t)
                elif routing=='local_queue':
                    # Source knows its own outgoing queues; other link costs are static.
                    route=shortest(net,node,d,lambda u,v,a:max(a,busy.get((u,v),0.) if u==node else 0.)+txsize*8/bw+links[u,v],t)
                else:route=path(node,d,routing)
                route_lengths.append(len(route)-1);forward(t,route,j,0)
            continue
        nonce,u=data;accepted,coords,_,_=settle(model,seen[node],blocks)
        order=sorted(accepted,key=lambda i:(blocks[i].depth,blocks[i].h));spent,_=ledger(order,blocks)
        coord=()
        if model=='linear':parents=(order[-1],)
        elif model.startswith('dag'):
            limit=int(model[3:]);used={p for i in accepted for p in blocks[i].parents};newest=order[::-1]
            parents=tuple(([i for i in newest if i not in used]+[i for i in newest if i in used])[:limit])
        else:
            f=frontier(coords,blocks);options=sorted(f)
            if not options:raise RuntimeError('No valid frontier')
            if position in ('bucket','exclusive'):
                mine=[q for q in options if H(q)%n==node]
                if mine or position=='exclusive':options=mine
            elif position.startswith('plan'):
                e=math.floor(t/epoch)
                if e!=last_epoch:
                    pstart=time.perf_counter();cut=e*epoch
                    # Oracle checkpoint: every peer had received these blocks by cut.
                    common={i for i in seen[0] if all(a.get(i,math.inf)<=cut for a in arrivals)}
                    _,commoncoords,_,_=settle(model,common,blocks)
                    ff=frontier(commoncoords,blocks)
                    ready=sorted(ff,key=lambda q:(H(seed,e,q,'plan'),q))
                    plan={q:(k+e)%n for k,q in enumerate(ready)}
                    last_epoch=e;plan_updates+=1;plan_sites+=len(ready);plan_s+=time.perf_counter()-pstart
                mine=[q for q in options if plan.get(q)==node]
                if mine or position=='plan':options=mine
            elif position!='uniform':raise ValueError(position)
            if not options:skips+=1;continue
            coord=options[min(int(u*len(options)),len(options)-1)];parents=f[coord]
            assert all(blocks[p].coord in neighbors(coord) for p in parents)
            assert any(q in parents for p in parents for q in blocks[p].parents)
        available=math.floor(t*txrate)
        if routing=='shared':
            # Exact same shared mempool assumption as v0.2; only position policy changes.
            candidates=itertools.chain(range(node+1,available+1,n),(j for j in range(1,available+1) if (j-1)%n!=node))
        elif routing=='flood':
            # All have copies, but prioritize assigned owner. Other transactions fill spare capacity.
            candidates=iter(sorted(mem[node],key=lambda j:(own[j]!=node,j)))
        else:candidates=iter(sorted(mem[node]))
        tx=[]
        for j in candidates:
            if j not in spent:tx.append(j)
            if len(tx)==cap:break
        assert all(j<=available for j in tx)
        if routing!='shared':served[node].update(j for j in tx if own[j]==node)
        b=make_block(blocks,t,coord,parents,tx,nonce);blocks.append(b);references+=len(parents);receive_block(t,node,b.id,-1)
    assert all(len(s)==len(blocks) for s in seen)
    final,_,coll,dep=settle(model,seen[0],blocks);order=sorted(final,key=lambda i:(blocks[i].depth,blocks[i].h));spent,dups=ledger(order,blocks)
    assert all(settle(model,s,blocks)[0]==final for s in seen)
    assert all(0<j<=offered for j in spent)
    made=len(blocks)-initial;accepted=len(final)-initial
    assert made+skips==attempts
    if routing!='shared':assert len(delivered)==offered
    if dim:assert accepted+coll+dep==made
    if dim:
        assert len({blocks[i].coord for i in final})==len(final)
        assert all(any(q in blocks[i].parents for p in blocks[i].parents for q in blocks[p].parents) for i in final if i>=2)
    incl=[blocks[i].t-j/txrate for j,i in spent.items()]
    delivery=[v-j/txrate for j,v in delivered.items()]
    statehash=hashlib.sha256(repr(sorted(spent)).encode()).hexdigest()
    return dict(model=model,seed=seed,peers=n,attempts=attempts,warm=warm,position=position,epoch=epoch,routing=routing,assignment=assignment,overlay=shape,hetero=int(hetero),backup=int(backup),rate=rate,txrate=txrate,delay=delay,bw=bw,horizon_s=horizon,offered=offered,made=made,skipped=skips,accepted=accepted,acceptance=accepted/attempts,collision=coll,dependency_rejected=dep,unique_tx=len(spent),duplicate_tx=dups,tx_per_s=len(spent)/horizon,inclusion_p95_s=p95(incl),owner_delivery_p95_s=p95(delivery),owner_delivered=len(delivered),mean_direct_hops=sum(route_lengths)/max(1,len(route_lengths)),block_bytes=blockbytes,tx_bytes=txbytes,bytes_per_unique=(blockbytes+txbytes)/max(1,len(spent)),mean_parents=references/max(1,made),plan_updates=plan_updates,mean_plan_sites=plan_sites/max(1,plan_updates),plan_cpu_wall_s=plan_s,drain_s=max(0,t-horizon),state_hash=statehash,runtime_s=time.perf_counter()-started)


def geometric_test(model,count,seed,pairs=500):
    bs=bootstrap(model,count);coords={b.coord:b.id for b in bs};rng=random.Random(seed)
    # Unit-edge distances on infinite triangular/FCC lattices (not arbitrary occupied subsets).
    def metric(a,b):
        d=tuple(x-y for x,y in zip(a,b));v=list(map(abs,d))
        return max(v+[abs(sum(d))]) if model=='2D' else max(max(v),sum(v)//2)
    graph=[set() for _ in bs]
    for b in bs:
        for p in b.parents:graph[b.id].add(p);graph[p].add(b.id)
    def bfs(s,t,directed):
        visited={s};q=deque([(s,0)])
        while q:
            i,d=q.popleft()
            if i==t:return d
            for j in (bs[i].parents if directed else graph[i]):
                if j not in visited:visited.add(j);q.append((j,d+1))
        return None
    rows=[]
    for _ in range(pairs):
        a,b=rng.sample(range(count),2);a,b=max(a,b),min(a,b)
        ideal=metric(bs[a].coord,bs[b].coord);und=bfs(a,b,False);direct=bfs(a,b,True)
        assert und>=ideal and (direct is None or direct>=und)
        rows.append(dict(model=model,count=count,seed=seed,source=a,target=b,ideal=ideal,undirected=und,directed='' if direct is None else direct))
    return rows


def write(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)


def trial_run(kwargs):
    return run(**kwargs)

def experiment(kind,out,offset=0,limit=None,workers=1):
    rows=[];tasks=[]
    def trial(**kwargs):tasks.append(kwargs)
    if kind=='position':
        for n,attempts,warm in [(12,240,2),(48,600,2),(48,600,150)]:
            for model in ('2D','3D'):
                for pos,epoch in [('uniform',.5),('bucket',.5),('exclusive',.5),('plan',.5),('plan',2.),('plan_fallback',.5)]:
                    for seed in range(3):trial(model=model,n=n,attempts=attempts,warm=warm,position=pos,epoch=epoch,seed=seed)
    elif kind=='routing':
        # Same ring/latencies/schedules within each seed/model. Real transaction delivery.
        for model in ('2D','3D','dag6'):
            for route in ('flood','hop','latency','queue'):
                for seed in range(3):trial(model=model,n=24,attempts=360,warm=2,position='bucket',routing=route,seed=seed)
        # Same physical overlay within comparison; different degree/density across overlays.
        for shape in ('2D','3D'):
            for route in ('hop','latency','queue'):
                for seed in range(3):trial(model='3D',n=24,attempts=360,position='bucket',routing=route,shape=shape,seed=seed)
    elif kind=='assignment':
        for hetero in (False,True):
            for policy,backup in [('uniform',False),('weighted',False),('balanced',False),('adaptive',False),('weighted',True)]:
                for seed in range(3):trial(model='3D',n=24,attempts=360,position='bucket',routing='latency',assignment=policy,hetero=hetero,backup=backup,seed=seed)
    elif kind=='joint':
        for pos in ('bucket','plan','plan_fallback'):
            for route in ('flood','latency'):
                for seed in range(3):trial(model='3D',n=24,attempts=360,warm=150,position=pos,routing=route,assignment='weighted',backup=route!='flood',hetero=True,seed=seed)
    elif kind=='local':
        for hetero in (False,True):
            for backup in (False,True):
                for seed in range(3):trial(model='3D',n=24,attempts=360,position='bucket',routing='latency',assignment='local_adaptive',hetero=hetero,backup=backup,seed=seed)
    elif kind=='stress':
        for bandwidth in (1e6,250000):
            for route in ('hop','latency','local_queue','queue'):
                for seed in range(3):trial(model='3D',n=24,attempts=360,position='bucket',routing=route,assignment='weighted',hetero=True,bw=bandwidth,seed=seed)
    elif kind=='geometry':
        for model in ('2D','3D'):
            for seed in range(3):rows.extend(geometric_test(model,1000,seed))
    if tasks:
        from multiprocessing import Pool
        selected=tasks[offset:offset+limit if limit else None]
        if workers>1:
            with Pool(workers) as pool: rows=pool.map(trial_run,selected)
        else:rows=list(map(trial_run,selected))
    write(out,rows)
    print(kind,len(rows),'rows saved to',out,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kind',choices=['position','routing','assignment','joint','local','stress','geometry']);p.add_argument('--csv',type=Path);p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int);p.add_argument('--workers',type=int,default=1);a=p.parse_args();experiment(a.kind,a.csv or Path(a.kind+'_results.csv'),a.offset,a.limit,a.workers)
