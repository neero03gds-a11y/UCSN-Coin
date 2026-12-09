#!/usr/bin/env python3
"""UCSN v0.13 multilayer FCC ledger comparison; v0.12 pull transport.
Post-drain deterministic settlement; NOT online consensus, actual PoW or finality.
Uses unchanged geometry and network helpers from v0.4.
"""
import argparse,csv,heapq,math,random,time,hashlib
from collections import defaultdict
from temporal_links import choose_temporal, graph_metrics, validate_temporal, fcc_distance, linked
from selection_links import MIXED_MODELS, COVERAGE_MODEL, NEW_MODELS, init_masks, new_mask, mixed_frontier, choose_mixed, choose_coverage, validate_new
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from network_sim import make_block,settle as original_settle,frontier,ledger,p95,neighbors
from planning_sim import H,overlay
from adaptive_sim import initial_blocks
from integrated_links import Links, EqualHop
from selfreg_sim import CHURN, rates, schedule, phase

PHASE=12.; HORIZON=36.; END=48.; TXSIZE=250; MAXCAP=40
POLICIES=('fixed40','full1','self','reactive')
PROFILES={'shift':[(100,18,2e6),(420,18,1e6),(220,13,2e6)],
          'stress':[(100,18,1e6),(500,12,.35e6),(220,20,1e6)]}
# All policies see identical exogenous participation, opportunity and demand schedules.
# Late joiners start with bootstrap only. Brief failures of nonadjacent peers.
CHURN=((0.,14,False),(0.,15,False),(7.,14,True),(7.,15,True),
       (12.,1,False),(12.,5,False),(12.,9,False),(12.,13,False),
       (23.,1,True),(23.,5,True),(23.,9,True),(23.,13,True),
       (29.,3,False),(29.,11,False),(34.,3,True),(34.,11,True))

def phase(t):return min(2,int(t//PHASE))
def rates(profile,t,n):
    p=phase(t);total=PROFILES[profile][p][1]
    w=[4 if (i-p*(n//4))%n<n//4 else 1 for i in range(n)]
    return [total*v/sum(w) for v in w]

@lru_cache(maxsize=250000)
def coordhash(q):return H(q)

def schedule(profile,seed,n,churn):
    rng=random.Random(seed+144); trng=random.Random(seed+625)
    rel=[0.];srcs=[-1];props=[]
    def available(t):
        a=set(range(n))
        for ts,i,on in churn:
            if ts>t:break
            if on:a.add(i)
            else:a.discard(i)
        return sorted(a)
    for p,(load,rate,bw) in enumerate(PROFILES[profile]):
        start=p*PHASE;end=start+PHASE
        for k in range(int(load*PHASE)):
            t=start+(k+.5)/load;rel.append(t);srcs.append(trng.choice(available(t)))
    # Poisson opportunities are NOT redistributed when a peer goes offline.
    for p in range(4):
        start=p*PHASE;end=start+PHASE;pr=min(2,p);rate=PROFILES[profile][pr][1]
        t=start;w=rates(profile,start,n)
        while True:
            t+=rng.expovariate(rate)
            if t>=end:break
            node=rng.choices(range(n),w,k=1)[0];props.append((t,node,rng.getrandbits(64),rng.random()))
    return rel,srcs,props

GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2','3D_cross2','3D_time1','3D_time_triangle')+NEW_MODELS
TIME_MODELS = ('3D_time1','3D_time_triangle')
CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS

def settle(model,known,blocks):
    if model=='3D_strict':
        return original_settle('3D',known,blocks)
    if model not in ('3D_multi','3D_multi2')+CROSS_MODELS:
        return original_settle(model,known,blocks)
    # Multiple immutable blocks may share a coordinate. All parent-valid blocks
    # survive; lowest depth/hash represents the site when extending geometry.
    accepted=set(); coords={}; dependency=0
    for k in sorted(known,key=lambda k:(blocks[k].depth,blocks[k].h)):
        b=blocks[k]
        if any(p not in accepted for p in b.parents): dependency+=1; continue
        accepted.add(k);coords.setdefault(b.coord,k)
    return accepted,coords,0,dependency

def frontier_cross(accepted,coords,blocks):
    """All locally accepted blocks at adjacent sites can be candidate parents.
    Only empty-as-known target sites; real hash edge required between parents.
    Coordinates still describe occupancy, not a representative-only parent filter.
    """
    possible={}
    for i in sorted(accepted):
        for q in neighbors(blocks[i].coord):
            if q not in coords: possible.setdefault(q,[]).append(i)
    eligible={}
    for q,ids in possible.items():
        linked=set(ids)
        if any(p in linked and blocks[p].coord in neighbors(blocks[i].coord) for i in ids for p in blocks[i].parents):
            eligible[q]=tuple(ids)
    return eligible

def run(model,profile,policy,seed,n=16,churn_on=True,connection='base',routing='original',port_factor=4.,dedup=False,propagation="pull",request_timeout=8.,window=30.):
    assert propagation in ("push","pull") and request_timeout>0
    assert n==16,'churn schedule calibrated for 16 peers'
    start_cpu=time.process_time();rng=random.Random(seed+17)
    geom_record={}; time_record={}; time_triangles=0; extra_ages=[]; extra_lengths=[]
    net=overlay(n,'3D')
    # Generate every pair's latency BEFORE selecting shortcuts, paired across all arms.
    links={(i,j):.1*(.5+rng.random()) for i in range(n) for j in range(n) if i!=j}
    overlay_ctl=Links(net,links,seed,enabled=connection=='adaptive8')
    routes_ctl=EqualHop(n,enabled=routing=='equal_load')
    port_out=[0.]*n;port_in=[0.]*n
    edge_versions=defaultdict(int)
    block_pending={};dedup_count=dedup_bytes=0
    # Per-receiver block acquisition: only locally received advertisements are used.
    # One outstanding logical request per block, with bounded exponential timeout.
    donors=[defaultdict(set) for _ in range(n)]
    requested=[{} for _ in range(n)]; request_tries=[defaultdict(int) for _ in range(n)]
    request_serial=0; pull_requests=pull_timeouts=0; redundant_blocks=0
    block_receipts=[]; last_network=0.; frontier_sizes=[]; parent_counts=[]; cross_uses=0; cross_refs=0; candidate_pairs=[]; new_depths=[]
    churn=CHURN if churn_on else ()
    rel,srcs,props=schedule(profile,seed,n,churn);offered=len(rel)-1
    initial_rates=rates(profile,0,n);phase_rates=[rates(profile,p*PHASE,n) for p in range(3)]
    selfreg=policy in ('self','reactive');dynamic=policy!='fixed40'
    blocks=list(initial_blocks("3D" if model in GEO_MODELS else model));initial=len(blocks)
    masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]
    seen=[set(range(initial)) for _ in range(n)];mem=[set() for _ in range(n)];cache=[None]*n
    online=[True]*n;generation=[0]*n
    reports=[{} for _ in range(n)];report_seen=[{} for _ in range(n)]
    # Each source tracks its own outstanding transaction IDs and most recent recipient.
    own=[-1]*(offered+1);tries=[0]*(offered+1);next_retry=[0.]*(offered+1)
    waiting=[set() for _ in range(n)];outstanding=[[0]*n for _ in range(n)]
    first_delivery={};busy={};events=[];serial=0;traffic=defaultdict(int)
    control=[0.]*n;mode=['normal']*n;last_switch=[-10.]*n;target=[1.]*n
    next_report=[0.]*n;report_seq=[0]*n;last_block=[-1.]*n
    mode_switches=0;mode_samples=defaultdict(int);rho_samples=[];queue_samples=[];history=[]
    skipped=offline_props=retry_sent=lost_messages=position_fallback=0;last=0.;sizes=[];owner_skips=0
    def bw(t):return PROFILES[profile][phase(t)][2]*port_factor
    def push(t,kind,node,data=None,src=-1):
        nonlocal serial
        serial+=1;heapq.heappush(events,(t,serial,kind,node,data,src))
    def transmit(t,kind,u,v,data,size):
        nonlocal lost_messages
        # Local transport observes directly connected peers' availability only.
        if not online[u] or not online[v] or v not in net[u]:lost_messages+=1;return
        nonlocal dedup_count,dedup_bytes
        version=edge_versions[min(u,v),max(u,v)]
        # Optional common transport control: do not schedule the same block twice
        # concurrently over the same connection generation. No remote ledger oracle.
        key=(u,v,data,generation[u],generation[v],version) if dedup and kind=='block' else None
        if key is not None and block_pending.get(key,-1.)>t:
            dedup_count+=1;dedup_bytes+=size;return
        # All edges share one ingress and one egress port per peer. An extra
        # logical edge does not buy extra physical bandwidth. Same for both DAGs.
        s=max(t,port_out[u],port_in[v]);finish=s+size*8/bw(s)
        port_out[u]=port_in[v]=busy[u,v]=finish
        traffic[kind]+=size
        if key is not None:block_pending[key]=finish+links[u,v]
        push(finish+links[u,v], 'packet',v,(kind,data,generation[u],generation[v],version),u)
    def state(i):
        if cache[i] is None:
            acc,coords,_,_=settle(model,seen[i],blocks)
            order=sorted(acc,key=lambda k:(blocks[k].depth,blocks[k].h));spent,_=ledger(order,blocks)
            cache[i]=(acc,coords,order,spent)
        return cache[i]
    def pending(i):return mem[i]-state(i)[3].keys()
    def ask(t,i,k,previous=-1):
        nonlocal request_serial,pull_requests
        if k in seen[i] or not online[i]:return
        old=requested[i].get(k)
        if old is not None:
            if online[old[0]] and old[0] in net[i]:return
            requested[i].pop(k,None)
        candidates=sorted(v for v in donors[i][k] if online[v] and v in net[i])
        if not candidates:return
        v=next((x for x in candidates if x!=previous),candidates[0])
        request_serial+=1;token=request_serial;request_tries[i][k]+=1
        requested[i][k]=(v,token);pull_requests+=1
        transmit(t,'request',i,v,k,40)
        delay=min(64.,request_timeout*2**min(3,request_tries[i][k]-1))
        push(t+delay,'pull_timeout',i,(k,token))
    def advertise_received(t,i,ids,src):
        for k in ids:
            if k not in seen[i]:
                donors[i][k].add(src);ask(t,i,k)
    def receive_block(t,i,k,src):
        nonlocal redundant_blocks
        if k in seen[i]:
            if src>=0:redundant_blocks+=1
            return
        seen[i].add(k);cache[i]=None;b=blocks[k]
        if src>=0:block_receipts.append(t-b.t)
        requested[i].pop(k,None);donors[i].pop(k,None);request_tries[i].pop(k,None)
        for v in sorted(net[i]):
            if v!=src:
                if propagation=='pull':transmit(t,'announce',i,v,k,40)
                else:transmit(t,'block',i,v,k,b.size)
    def receive_report(t,i,record,src):
        sender,ts,rate,q,edges,interval=record
        if ts<=report_seen[i].get(sender,-1.):return
        report_seen[i][sender]=ts;reports[i][sender]=record
        for v in sorted(net[i]):
            if v!=src:transmit(t,'telemetry',i,v,record,72+16*len(edges))
    def inventory(t,i):
        # Full hash inventories: deliberately conservative cost, same for all policies.
        ids=tuple(sorted(seen[i]))
        for v in sorted(net[i]):transmit(t,'inventory',i,v,ids,32+32*len(ids))
    def paths(src,t,live):
        edge_est={}
        if live:
            for u,ts,r,q,edges,interval in reports[src].values():
                if t-ts<=max(3.,3*interval):
                    for v,back,b,up in edges:edge_est[u,v]=(ts+back,b,up)
        # v0.7 simplification: current logical topology is globally known, while
        # load/queue estimates come from the v0.5 in-band reports, never an oracle.
        def edge_info(u,v):
            if live and u==src:return port_out[u],bw(t),online[v]
            if live:return edge_est.get((u,v),(0.,bw(0.),True))
            return 0.,bw(0.),True
        best={src:t};prev={};heap=[(t,src)]
        while heap:
            a,u=heapq.heappop(heap)
            if a!=best[u]:continue
            for v in sorted(net[u]):
                if u==src and not online[v]:continue
                free,b,up=edge_info(u,v)
                if not up:continue
                arrival=max(a,free)+TXSIZE*8/b+links[u,v]
                if arrival<best.get(v,math.inf):best[v]=arrival;prev[v]=u;heapq.heappush(heap,(arrival,v))
        out={}
        for i in best:
            p=[i]
            while p[-1]!=src:p.append(prev[p[-1]])
            out[i]=tuple(reversed(p))
        return best,out,edge_info
    def estimate(src,i,t):
        if src==i:return phase_rates[phase(t)][i],len(pending(i))
        rec=reports[src].get(i)
        if rec is None:
            # Prior only; unknown nodes not assumed permanently unavailable.
            return initial_rates[i]*.5,0.
        _,ts,r,q,_,interval=rec;age=t-ts
        # Smoothly penalize stale reports, but preserve exploration after a return.
        if age>max(3.,3*interval):r*=max(.05,math.exp(-(age-max(3.,3*interval))/3.))
        return max(.02,r),q*math.exp(-age/5.)
    def forward(t,p,j,k):
        i=p[k]
        if k==len(p)-1:
            mem[i].add(j);first_delivery.setdefault(j,t);return
        transmit(t,'tx',i,p[k+1],(p,j,k+1),TXSIZE)
    def dispatch(t,i,j):
        nonlocal retry_sent
        if tries[j]:retry_sent+=1
        best,route,edge_info=paths(i,t,dynamic)
        def score(k):
            if not dynamic:
                return (outstanding[i][k]/initial_rates[k]+best[k]-t,H(seed,j,tries[j],k))
            r,q=estimate(i,k,t)
            # Older reports are uncertain; locally known neighboring disconnects are excluded by routes.
            return (best[k]-t+(q+outstanding[i][k]+1)/(r*MAXCAP)+.5/r,H(seed,j,tries[j],k))
        # On retries exclude previous recipient if there is another reachable choice.
        candidates=[k for k in best if k!=own[j]] or list(best)
        dest=min(candidates,key=score)
        if own[j]>=0:outstanding[i][own[j]]-=1
        own[j]=dest;outstanding[i][dest]+=1;tries[j]+=1
        next_retry[j]=t+min(9.,3.*(1.45**(tries[j]-1)))+.25*(H(seed,j,tries[j])%100)/100
        original=route[dest]
        selected=routes_ctl.choose(i,dest,t,original,net,edge_info,links,TXSIZE)
        forward(t,selected,j,0)
    def update_control(t,i,q,age):
        nonlocal mode_switches
        r=phase_rates[phase(t)][i];local_wait=q/(r*MAXCAP)
        # Local queue pressure + delayed neighborhood queue pressure; normalized in seconds.
        recent=[qq/(max(.02,rr)*MAXCAP) for _,ts,rr,qq,_,interval in reports[i].values() if t-ts<=max(3.,3*interval)]
        raw=.7*local_wait+.3*(sum(recent)/len(recent) if recent else local_wait)
        control[i]=(.72*control[i]+.28*raw) if policy=='self' else raw
        x=control[i];old=mode[i];new=old
        # Hysteresis and 2 s dwell (self) vs immediate threshold selection (reactive).
        if policy=='self':
            if t-last_switch[i]>=2.:
                if old=='boost':new='normal' if x<.45 else old
                elif old=='eco':new='normal' if x>.18 else old
                else:new='boost' if x>.85 else 'eco' if x<.08 else old
        else:new='boost' if x>.65 else 'eco' if x<.12 else 'normal'
        if new!=old:mode[i]=new;last_switch[i]=t;mode_switches+=1
        # Mode affects batch/skip; target continuously bounded, no consensus rule change.
        desired=max(.45,min(2.5,1.35/(.55+x)))
        target[i]=.75*target[i]+.25*desired if policy=='self' else desired
        mode_samples[mode[i]]+=1;rho_samples.append(x)
    def adapt(t):
        # Same eight-candidate selection, dwell and improvement threshold as
        # v0.7. Score inputs use locally received report estimates, not true
        # remote queues. Full-roster discovery/slot acceptance still idealized.
        def info(i,j):
            r,q=estimate(i,j,t)
            return r,q/(max(.02,r)*MAXCAP)
        removed,added=overlay_ctl.adapt(t,online,info)
        for a,b in removed:
            edge_versions[a,b]+=1
            busy.pop((a,b),None);busy.pop((b,a),None)
        for a,b in added:
            # Charge v0.7 two 128-byte handshake messages against shared ports.
            # Link reservation is immediate; the setup is modeled as port work.
            for u,v in ((a,b),(b,a)):
                st=max(t,port_out[u],port_in[v]);en=st+128*8/bw(st)
                port_out[u]=port_in[v]=busy[u,v]=en;traffic['handshake']+=128
        if added:
            # A new neighbor exchanges real inventories (same format as v0.5).
            # No free block transfers upon connection establishment.
            for a,b in added:
                for u,v in ((a,b),(b,a)):
                    ids=tuple(sorted(seen[u]));transmit(t,'inventory',u,v,ids,32+32*len(ids))
    for ts,i,on in churn:push(ts,'churn',i,on)
    for t in range(0,int(END),2):push(float(t),'adapt',0)
    for t,i,nonce,u in props:push(t,'proposal',i,(nonce,u))
    for j in range(1,offered+1):push(rel[j],'newtx',srcs[j],j)
    for k in range(int(END/.5)+1):
        t=k*.5
        for i in range(n):push(t+i*.5/n,'tick',i)
    for k in range(1,int(END/4)+1):
        for i in range(n):push(k*4+i*.12,'inventory',i)
    for k in range(int(END)+1):push(float(k),'sample',0)
    # After END drain network messages, but do not initiate additional workload/mining/retries.
    while events:
        t,_,kind,i,data,src=heapq.heappop(events);last=t
        if kind=='churn':
            online[i]=data;generation[i]+=1;port_out[i]=port_in[i]=t
            for v in net[i]:busy.pop((i,v),None);busy.pop((v,i),None)
            if data:
                reports[i].clear();report_seen[i].clear();next_report[i]=t
                inventory(t,i)
                if propagation=="pull":
                    for k in sorted(donors[i]):ask(t,i,k)
            continue
        if kind=='adapt':adapt(t);continue
        if kind=='sample':
            if t<=END:
                qs=[len(pending(k)) for k in range(n) if online[k]]
                # Queue is local mempool occupancy (may count retries), not global unique backlog.
                queue_samples.append(sum(qs));history.append((t,sum(online),sum(qs),sum(mode[k]=='boost' for k in range(n) if online[k])))
            continue
        if kind=='pull_timeout':
            k,token=data;old=requested[i].get(k)
            if old is not None and old[1]==token and k not in seen[i]:
                pull_timeouts+=1;requested[i].pop(k,None);ask(t,i,k,old[0])
            continue
        if kind=='packet':
            last_network=t
            msg,payload,gu,gv,eg=data
            if dedup and msg=='block':block_pending.pop((src,i,payload,gu,gv,eg),None)
            if (not online[i] or not online[src] or generation[src]!=gu or generation[i]!=gv
                or i not in net[src] or edge_versions[min(i,src),max(i,src)]!=eg):lost_messages+=1;continue
            if msg=='tx':p,j,k=payload;forward(t,p,j,k)
            elif msg=='block':receive_block(t,i,payload,src)
            elif msg=='telemetry':receive_report(t,i,payload,src)
            elif msg=='announce':advertise_received(t,i,(payload,),src)
            elif msg=='request':
                if payload in seen[i]:transmit(t,'block',i,src,payload,blocks[payload].size)
            elif msg=='inventory':
                if propagation=='pull':
                    advertise_received(t,i,payload,src)
                else:
                    for b in sorted(seen[i]-set(payload),key=lambda b:(blocks[b].depth,b)):
                        transmit(t,'block',i,src,b,blocks[b].size)
            continue
        if t>=END:continue
        if not online[i]:
            if kind=='proposal':offline_props+=1
            if kind=='newtx':waiting[i].add(data)
            continue
        if kind=='inventory':inventory(t,i);continue
        if kind=='tick':
            spent=state(i)[3];qset=mem[i]-spent.keys();q=len(qset);age=t-rel[min(qset)] if q else 0.
            if selfreg:update_control(t,i,q,age)
            # Source observes accepted local chain state; requeue if an earlier inclusion was overturned.
            # Keep source IDs for entire run; suppress sends while locally included.
            for j in sorted(waiting[i]):
                if j in spent:
                    if own[j]>=0:outstanding[i][own[j]]-=1;own[j]=-1
                    continue
                if t>=next_retry[j]:dispatch(t,i,j)
            if dynamic and t+1e-9>=next_report[i]:
                interval=(2. if mode[i]=='eco' else .5 if mode[i]=='boost' else 1.) if selfreg else 1.
                edges=tuple((v,max(0.,port_out[i]-t),bw(t),online[v]) for v in sorted(net[i]))
                rec=(i,t,phase_rates[phase(t)][i],q,edges,interval);receive_report(t,i,rec,-1);next_report[i]=t+interval
            continue
        if kind=='newtx':
            waiting[i].add(data);dispatch(t,i,data);continue
        nonce,u=data;accepted,coords,order,spent=state(i);available=sorted(mem[i]-spent.keys());q=len(available)
        age=t-rel[available[0]] if q else 0.;r=phase_rates[phase(t)][i]
        cap=MAXCAP
        if policy!='fixed40':
            goal=target[i] if selfreg else 1.
            if not q:skipped+=1;continue
            if selfreg and mode[i]=='boost':cap=MAXCAP
            else:
                if q<8 and age<min(.5,goal/4) and t-last_block[i]<goal:skipped+=1;continue
                slots=max(1.,r*max(.05,goal-age));cap=min(MAXCAP,max(8,math.ceil(q/slots),math.ceil(q/2)))
                if selfreg and mode[i]=='eco':cap=min(cap,20)
        tx=available[:cap];coord=()
        if model in GEO_MODELS:
            f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)
            mixed=mixed_frontier(blocks,accepted,coords,t,initial,window) if model in MIXED_MODELS else {}
            options=sorted(set(f)|set(mixed));frontier_sizes.append(len(options))
            if not options:
                skipped+=1;continue
            if model=='3D_strict':
                # Identical immutable assignment for the fixed known roster.
                # No capacity-based ownership shifts or fallback.
                mine=[p for p in options if coordhash(p)%n==i]
                if not mine:
                    skipped+=1;owner_skips+=1;continue
            elif dynamic:
                rs=[estimate(i,k,t)[0] for k in range(n)]
                # Quantized bounded weighted preference. A fallback never reserves a site exclusively.
                slots=[k for k,rk in enumerate(rs) for _ in range(max(1,min(8,round(4*rk/max(rs)))))]
                mine=[p for p in options if slots[coordhash(p)%len(slots)]==i]
            else:mine=[p for p in options if coordhash(p)%n==i]
            if mine:options=mine
            else:position_fallback+=1
            coord=options[min(int(u*len(options)),len(options)-1)]
            if model in MIXED_MODELS and coord in mixed:
                mixed_opportunities+=1; mixed_uses+=1
                a,b=choose_mixed(model,blocks,masks,coord,mixed[coord]);geometric=(a,);temporal=(b,)
                geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                time_triangles+=1;extra_ages.append(t-blocks[b].t);extra_lengths.append(fcc_distance(coord,blocks[b].coord))
                gains.append((masks[b]&~masks[a]).bit_count())
                parents=tuple(sorted((a,b)));cross_uses+=int(coords[blocks[a].coord]!=a);cross_refs+=int(coords[blocks[a].coord]!=a)
            else:
                if model in MIXED_MODELS:mixed_fallback+=1
                parents=f[coord]
                if model in ('3D_multi2',)+CROSS_MODELS:
                    # Retain exactly one actually linked pair, sufficient for a triangle.
                    pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents and blocks[k].coord in neighbors(blocks[p].coord)]
                    candidate_pairs.append(len(pairs))
                    parents=tuple(sorted(max(pairs,key=lambda pair:tuple((blocks[x].depth,blocks[x].h) for x in pair))))
                    nonrep=sum(coords[blocks[p].coord]!=p for p in parents)
                    cross_uses+=bool(nonrep);cross_refs+=nonrep
                assert all(blocks[p].coord in neighbors(coord) for p in parents)
                assert any(k in parents for p in parents for k in blocks[p].parents)
                if model in TIME_MODELS:
                    geometric=parents
                    temporal,triangle,ages,lengths=choose_temporal(model,blocks,accepted,coord,geometric,t,initial,window)
                    geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                    time_triangles+=int(triangle);extra_ages.extend(ages);extra_lengths.extend(lengths)
                    parents=tuple(sorted(geometric+temporal))
                elif model==COVERAGE_MODEL:
                    geometric=parents;temporal,gain=choose_coverage(blocks,masks,accepted,coord,geometric,t,initial,window)
                    geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                    if temporal:
                        extra_ages.extend(t-blocks[p].t for p in temporal);extra_lengths.extend(fcc_distance(coord,blocks[p].coord) for p in temporal)
                        time_triangles+=int(any(g in accepted and 0<t-blocks[g].t<=window and linked(blocks,g,temporal[0]) for g in geometric))
                        gains.append(gain)
                    parents=tuple(sorted(geometric+temporal))
                elif model in MIXED_MODELS:
                    geom_record[len(blocks)]=parents;time_record[len(blocks)]=()
        else:
            used={p for k in accepted for p in blocks[k].parents};newest=order[::-1];parents=tuple(([k for k in newest if k not in used]+[k for k in newest if k in used])[:int(model[3:])])
        assert all(j in mem[i] and rel[j]<=t and j in first_delivery for j in tx)
        parent_counts.append(len(parents))
        b=make_block(blocks,t,coord,parents,tx,nonce);new_mask(blocks,masks,parents,b.id);blocks.append(b);sizes.append(len(tx));new_depths.append(b.depth);last_block[i]=t;receive_block(t,i,b.id,-1)
    # Explicitly measure divergence after the real message drain. No hidden forced synchronization.
    union=set().union(*seen);assert union==set(range(len(blocks)))
    final,_,coll,dep=settle(model,union,blocks);order=sorted(final,key=lambda k:(blocks[k].depth,blocks[k].h));spent,dups=ledger(order,blocks)
    local_final=[settle(model,s,blocks)[0] for s in seen];converged=sum(s==final for s in local_final)
    assert len(blocks)-initial+skipped+offline_props==len(props);assert len(spent)<=offered
    if model in GEO_MODELS:
        if model in ('3D','3D_strict'):
            assert len({blocks[k].coord for k in final})==len(final)
        assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in geom_record.get(k,blocks[k].parents)) for k in final if k>=initial)
        assert all(any(j in blocks[k].parents for p in blocks[k].parents for j in blocks[p].parents) for k in final if k>=2)
        assert len(final)-initial+coll+dep==len(blocks)-initial
        if model=='3D_strict': assert coll==dep==0
        if model in ('3D_multi2',)+CROSS_MODELS:
            assert coll==dep==0 and len(final)==len(blocks)
            if model in NEW_MODELS:validate_new(model,blocks,geom_record,time_record,initial,window)
            else:
                assert all(len(geom_record.get(k,blocks[k].parents))==2 and len({blocks[p].coord for p in geom_record.get(k,blocks[k].parents)})==2 for k in final if k>=initial)
                if model in TIME_MODELS:validate_temporal(model,blocks,geom_record,time_record,initial,window)
    else: assert coll==dep==0
    incl={j:blocks[k].t-rel[j] for j,k in spent.items()};made=len(blocks)-initial
    # Observer union metrics are post-drain; not online-confirmed throughput. Include all offered in deadline denominators.
    r=dict(model=model,profile=profile,policy=policy,seed=seed,churn=int(churn_on),peers=n,offered=offered,attempts=len(props),offline_props=offline_props,made=made,accepted=len(final)-initial,skipped=skipped,collision=coll,dependency_rejected=dep,unique_tx=len(spent),completion=len(spent)/offered,tx_per_s=sum(blocks[k].t<HORIZON for k in spent.values())/HORIZON,throughput_with_recovery=len(spent)/END,inclusion_p95=p95(list(incl.values())),within1=sum(v<=1 for v in incl.values())/offered,within3=sum(v<=3 for v in incl.values())/offered,retries=retry_sent,lost_messages=lost_messages,duplicate_tx=dups,converged_peers=converged,missing_block_copies=sum(len(union-s) for s in seen),block_bytes=traffic['block'],tx_bytes=traffic['tx'],telemetry_bytes=traffic['telemetry'],inventory_bytes=traffic['inventory'],bytes_per_unique=sum(traffic.values())/max(1,len(spent)),mode_switches=mode_switches,eco_fraction=mode_samples['eco']/max(1,sum(mode_samples.values())),normal_fraction=mode_samples['normal']/max(1,sum(mode_samples.values())),boost_fraction=mode_samples['boost']/max(1,sum(mode_samples.values())),peak_queue=max(queue_samples),queue_at_24=history[24][2],queue_at_35=history[35][2],queue_at_48=history[48][2],mean_block_fill=sum(sizes)/max(1,made),position_fallback=position_fallback,drain_s=max(0,last-END),cpu_s=time.process_time()-start_cpu,state_hash=hashlib.sha256(repr(sorted(spent)).encode()).hexdigest())
    for p in range(3):
        js=[j for j in range(1,offered+1) if phase(rel[j])==p];vals=[incl[j] for j in js if j in incl];r[f'phase{p}_completion']=len(vals)/len(js);r[f'phase{p}_within3']=sum(v<=3 for v in vals)/len(js);r[f'phase{p}_p95']=p95(vals)
    r.update(connection=connection,routing=routing,port_factor=port_factor,base_edges=overlay_ctl.base_edges,
        shortcut_changes=overlay_ctl.changes,shortcut_mean=overlay_ctl.mean_links(),handshake_bytes=traffic['handshake'],
        peer_capacity_bits_per_s_phase0=bw(0.),dedup=int(dedup),dedup_suppressed=dedup_count,dedup_bytes=dedup_bytes,**routes_ctl.metrics())
    # Same produced blocks, relaxed acceptance ONLY as an offline diagnostic.
    # This never affects online behavior and is not a proposed protocol.
    all_order=sorted(union,key=lambda k:(blocks[k].depth,blocks[k].h))
    all_spent,all_dups=ledger(all_order,blocks)
    lost_only=set(all_spent)-set(spent)
    r.update(propagation=propagation,request_timeout=request_timeout,pull_requests=pull_requests,
        pull_timeouts=pull_timeouts,announce_bytes=traffic['announce'],request_bytes=traffic['request'],
        redundant_full_receipts=redundant_blocks,receipt_p95_s=p95(block_receipts),
        network_drain_s=max(0,last_network-END),all_produced_unique=len(all_spent),
        rejected_only_unique=len(lost_only),never_produced_unique=offered-len(all_spent),
        all_produced_tx_per_s=sum(blocks[k].t<HORIZON for k in all_spent.values())/HORIZON,
        mean_parents=sum(parent_counts)/max(1,len(parent_counts)),
        mean_frontier=sum(frontier_sizes)/max(1,len(frontier_sizes)),
        owner_skips=owner_skips,
        occupied_sites=len({blocks[k].coord for k in final}) if model in GEO_MODELS else 0,
        extra_blocks_same_site=len(final)-len({blocks[k].coord for k in final}) if model in GEO_MODELS else 0)
    r.update(nonrepresentative_parent_blocks=cross_uses,nonrepresentative_parent_refs=cross_refs,mean_candidate_pairs=sum(candidate_pairs)/max(1,len(candidate_pairs)),max_new_depth=max(new_depths,default=0))
    assert len(lost_only)+len(spent)+r['never_produced_unique']==offered
    first_inclusion={}
    for k in sorted(final):
        for j in blocks[k].tx:first_inclusion.setdefault(j,blocks[k].t)
    r.update(phase_seconds=PHASE,horizon_s=HORIZON,end_s=END,window_s=window,
        temporal_blocks=sum(bool(p) for p in time_record.values()),temporal_refs=len(extra_ages),
        temporal_triangles=time_triangles,mean_temporal_age=sum(extra_ages)/max(1,len(extra_ages)),
        mean_temporal_distance=sum(extra_lengths)/max(1,len(extra_lengths)),
        chronological_tx_per_s=sum(t<HORIZON for t in first_inclusion.values())/HORIZON,
        chronological_p95=p95([t-rel[j] for j,t in first_inclusion.items()]),
        **graph_metrics(blocks,final,initial,seed))
    new_nodes=sorted(k for k in final if k>=initial)
    new_mask_final=sum(1<<k for k in new_nodes)
    exact_pairs=sum(((masks[k]^(1<<k))&new_mask_final).bit_count() for k in new_nodes)
    r.update(mixed_uses=mixed_uses,mixed_fallback=mixed_fallback,mixed_opportunities=mixed_opportunities,
        mean_marginal_gain=sum(gains)/max(1,len(gains)),exact_directed_reach=2*exact_pairs/max(1,len(new_nodes)*(len(new_nodes)-1)))
    return r,history

