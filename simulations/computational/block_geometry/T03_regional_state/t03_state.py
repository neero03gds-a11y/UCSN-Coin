#!/usr/bin/env python3
"""T03: account-state locality pilot. Ordered input and atomic commit oracle,
NOT distributed consensus, reservations, finality, or actual signed transactions.
T01 transport, matched 64 workers / 8 regions / link budgets. Integer amounts.
"""
import argparse,csv,hashlib,itertools,random,time,statistics
from collections import deque,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from t01_multipath import topology,candidates,N,REG,GROUPS,MODELS,NODE_CAP,EDGE_CAP,TICK_MS,PACKET_BYTES,SNAP_LAG,p95

TICKS=180; MAX_DRAIN=2500; CPU=8; W=1024; PER=W//8; SCALE=10000
POLICIES=('full','hash','affinity'); PROFILES=('low_local','local75','remote75','hotspot')
# Full: eight independently executed complete regional replicas. Hash/affinity:
# one owner per wallet, same balanced wallet counts, same atomic commit oracle.

def workload(seed,profile):
    rng=random.Random(seed+42000); initial=[rng.randint(15,200)*SCALE for _ in range(W)]
    rate=4 if profile=='low_local' else 24
    txs=[]
    for t in range(TICKS):
        for _ in range(rate):
            if profile=='hotspot' and rng.random()<.75:
                h=rng.choice((0,7) if t<TICKS//2 else (2,5))
            else:h=rng.randrange(8)
            s=h*PER+rng.randrange(PER)
            local=rng.random()<(.25 if profile=='remote75' else .75)
            d=h*PER+rng.randrange(PER) if local else rng.choice([r for r in range(8) if r!=h])*PER+rng.randrange(PER)
            while d==s:d=h*PER+rng.randrange(PER)
            amount=rng.randint(1,60)*SCALE
            fee=amount*(25 if rng.random()<.2 else 50)//10000; u=1000 # illustrative 0.1 UCSN
            origin=rng.choice(GROUPS[h]);txs.append((t,s,d,amount,fee,u,origin))
    return initial,txs,rate

def reference(initial,txs):
    bal=initial[:]; outcomes=[]; commission=ops=volume=0
    for _,s,d,a,f,u,_ in txs:
        ok=bal[s]>=a+f+u;outcomes.append(ok)
        if ok:bal[s]-=a+f+u;bal[d]+=a;commission+=f;ops+=u;volume+=a
    assert min(bal)>=0 and sum(bal)+commission+ops==sum(initial)
    return bal,outcomes,commission,ops,volume

def digest(bal,outcomes,fee,ops,volume):
    return hashlib.sha256(repr((bal,outcomes,fee,ops,volume)).encode()).hexdigest()

def placements(seed):
    # Balanced shuffled assignment, rather than a cryptographic hash, isolates
    # locality without confounding different account counts per worker.
    perm=list(range(W));random.Random(seed+731).shuffle(perm)
    return {'affinity':[GROUPS[w//PER][w%8] for w in range(W)],'hash':[x%N for x in perm]}

def run(seed,model,policy,profile,graph=None):
    start=time.perf_counter()
    if graph is None:
        g,_,_=topology(seed,model);edges,paths=candidates(g)
    else:g,edges,paths=graph
    initial,txs,rate=workload(seed,profile);ref=reference(initial,txs);expected=digest(*ref)
    replicas=8 if policy=='full' else 1; total=len(txs); jobs=total*replicas
    place=placements(seed); owners=place.get(policy)
    if owners:assert all(owners.count(i)==W//N for i in range(N))
    balances=[initial[:] for _ in range(replicas)];fees=[0]*replicas;ops=fees[:];vol=fees[:]
    outcomes=[[None]*total for _ in range(replicas)]
    last=[[-1]*W for _ in range(replicas)];children=defaultdict(list)
    deps=[0]*jobs;inputs=[0]*jobs;receipts=[0]*jobs;done=[False]*jobs;started=[False]*jobs;jobowners=[None]*jobs
    cpuq=[deque() for _ in range(N)]; queues=[deque() for _ in edges];active=set();qout=[0]*N;qin=[0]*N
    snapshot=deque([(tuple([0]*len(edges)),tuple([0]*N),tuple([0]*N))]*(SNAP_LAG+1),maxlen=SNAP_LAG+1)
    transit=[]; hop_sends=sent=delivered=cpu_used=cpu_cutoff=0;lat=[];ok_lat=[];remaining=[replicas]*total
    completed=success=0;completed_cut=success_cut=0;commits=0;peak_net=peak_cpu=0;cross=0;logical_cross=0
    t=0
    def enqueue(e,pkt):
        queues[e].append(pkt);active.add(e);a,b=edges[e];qout[a]+=1;qin[b]+=1
    def send(s,d,j,phase):
        nonlocal sent
        if s==d:receive(j,phase);return
        stale_e,stale_o,stale_i=snapshot[0];ps=paths[s,d]
        def cost(p):
            c=0.
            for k,e in enumerate(p):
                a,b=edges[e];qe=len(queues[e]) if k==0 else stale_e[e];qo=qout[a] if k==0 else stale_o[a]
                c+=1+max(qe/EDGE_CAP,qo/NODE_CAP,stale_i[b]/NODE_CAP)
            return c
        offset=(j*31+phase*7+s)%len(ps);p=min(ps[offset:]+ps[:offset],key=cost)
        sent+=1;enqueue(p[0],(j,phase,p,0))
    def ready(j):
        if deps[j] or inputs[j] or started[j]:return
        started[j]=True
        # Same total CPU work (12 debit/validate + 4 credit) per logical copy.
        so,ro=jobowners[j]
        if so==ro:cpuq[so].append([j,16])
        else:cpuq[so].append([j,12]);cpuq[ro].append([j,4])
    def receive(j,phase):
        if phase==0:
            inputs[j]-=1;assert inputs[j]>=0;ready(j)
        else:
            receipts[j]-=1;assert receipts[j]>=0
            if receipts[j]==0:commit(j)
    def commit(j):
        nonlocal commits,completed,success
        i,r=divmod(j,replicas);born,s,d,a,f,u,_=txs[i]
        assert started[j] and not done[j] and not deps[j] and not inputs[j]
        # Atomic simulator transition after both state tasks and receipts.
        # No distributed locking protocol or commit notification is modeled.
        b=balances[r];ok=b[s]>=a+f+u
        assert ok==ref[1][i],(seed,model,policy,i)
        if ok:b[s]-=a+f+u;b[d]+=a;fees[r]+=f;ops[r]+=u;vol[r]+=a
        assert b[s]>=0;outcomes[r][i]=ok;done[j]=True;commits+=1
        remaining[i]-=1
        if remaining[i]==0:
            completed+=1;lat.append(t-born)
            if ok:success+=1;ok_lat.append(t-born)
        for c in children.pop(j,[]):deps[c]-=1;assert deps[c]>=0;ready(c)
    for t in range(TICKS+MAX_DRAIN+1):
        old=transit;transit=[]
        for e,pkt in old:
            if e==-1:
                delivered+=1;receive(pkt[0],pkt[1])
            else:enqueue(e,pkt)
        if t==TICKS:completed_cut=completed;success_cut=success;cpu_cutoff=cpu_used
        if t>=TICKS and completed==total:break
        if t<TICKS:
            for i in range(t*rate,(t+1)*rate):
                _,s,d,_,_,_,origin=txs[i]
                if s//PER!=d//PER:logical_cross+=1
                for r in range(replicas):
                    j=i*replicas+r
                    so,ro=(GROUPS[r][s%8],GROUPS[r][d%8]) if policy=='full' else (owners[s],owners[d])
                    jobowners[j]=(so,ro)
                    if REG[so]!=REG[ro]:cross+=1
                    ps={last[r][s],last[r][d]}-{-1};ps={p for p in ps if not done[p]}
                    deps[j]=len(ps)
                    for p in ps:children[p].append(j)
                    last[r][s]=last[r][d]=j
                    dest=sorted({so,ro});inputs[j]=receipts[j]=len(dest)
                    for x in dest:send(origin,x,j,0)
        # Rotate worker order; tasks started from earlier dependencies or input.
        for k in range(N):
            n=(k+t)%N;budget=CPU
            while budget and cpuq[n]:
                task=cpuq[n][0];j,work=task;used=min(budget,work);budget-=used;cpu_used+=used;task[1]-=used
                if task[1]==0:
                    cpuq[n].popleft();origin=txs[j//replicas][6];send(n,origin,j,1)
                else:break
            assert budget>=0
        peak_cpu=max(peak_cpu,sum(map(len,cpuq)));peak_net=max(peak_net,sum(qout))
        tx=[0]*N;rx=[0]*N;ec={};order=sorted(active);offset=(t*137+seed*31)%max(1,len(order));order=order[offset:]+order[:offset]
        for _ in range(EDGE_CAP):
            for e in order:
                if not queues[e]:continue
                a,b=edges[e]
                if tx[a]>=NODE_CAP or rx[b]>=NODE_CAP:continue
                j,phase,p,h=queues[e].popleft();qout[a]-=1;qin[b]-=1;tx[a]+=1;rx[b]+=1;ec[e]=ec.get(e,0)+1;hop_sends+=1
                nxt=h+1;transit.append((p[nxt] if nxt<len(p) else -1,(j,phase,p,nxt)))
                if not queues[e]:active.discard(e)
        assert max(tx)<=NODE_CAP and max(rx)<=NODE_CAP and max(ec.values(),default=0)<=EDGE_CAP
        snapshot.append((tuple(map(len,queues)),tuple(qout),tuple(qin)))
    assert completed==total and commits==jobs and all(done) and not active and not transit and all(not q for q in cpuq),(model,policy,profile,t,completed,total)
    assert sent==delivered and cpu_used==16*jobs and success==sum(ref[1])
    for r in range(replicas):
        assert sum(balances[r])+fees[r]+ops[r]==sum(initial)
        assert digest(balances[r],outcomes[r],fees[r],ops[r],vol[r])==expected
    return dict(seed=seed,model=model,policy=policy,profile=profile,peers=N,edges=g.number_of_edges(),replicas=replicas,offered=total,offered_tps=rate*1000/TICK_MS,completed_cut=completed_cut,success_cut=success_cut,completion_pct=100*completed_cut/total,success_tps=success_cut/(TICKS*TICK_MS/1000),decision_tps=completed_cut/(TICKS*TICK_MS/1000),completed=completed,success=success,rejected=total-success,p95_ms=p95(lat)*TICK_MS,success_p95_ms=p95(ok_lat)*TICK_MS,mean_ms=statistics.mean(lat)*TICK_MS,drain_ms=max(0,t-TICKS)*TICK_MS,hop_bytes=hop_sends*PACKET_BYTES,hop_kb_tx=hop_sends/total,network_messages=sent,peak_network=peak_net,peak_cpu_tasks=peak_cpu,cpu_units=cpu_used,cpu_util_cut=100*cpu_cutoff/(N*CPU*TICKS),cross_owner_region_pct=100*cross/jobs,logical_cross_pct=100*logical_cross/total,initial_supply_units=sum(initial),final_wallet_units=sum(ref[0]),commission_units=ref[2],ops_units=ref[3],gross_volume_units=ref[4],state_hash=expected,oracle_match=True,runtime_s=round(time.perf_counter()-start,6))

def batch(job):
    seed,model,policies,profiles=job;g,_,_=topology(seed,model);edges,paths=candidates(g);graph=g,edges,paths
    return [run(seed,model,p,pr,graph) for pr in profiles for p in policies]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);ap.add_argument('--models',nargs='+',default=list(MODELS));ap.add_argument('--policies',nargs='+',default=list(POLICIES));ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--workers',type=int,default=4);ap.add_argument('--out',type=Path,default=Path('results.csv'));a=ap.parse_args()
    jobs=[(s,m,a.policies,a.profiles) for s,m in itertools.product(a.seeds,a.models)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool,a.out.open('w') as f:
        wr=None
        for rs in pool.map(batch,jobs):
            for r in rs:
                if wr is None:wr=csv.DictWriter(f,fieldnames=r);wr.writeheader()
                wr.writerow(r);f.flush();print(r['seed'],r['model'],r['profile'],r['policy'],round(r['completion_pct'],2),r['p95_ms'],r['drain_ms'],flush=True)
if __name__=='__main__':main()
