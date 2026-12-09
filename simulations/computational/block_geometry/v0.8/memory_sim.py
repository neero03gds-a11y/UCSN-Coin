#!/usr/bin/env python3
"""UCSN v0.8: paired dormant-link memory experiment, derived from v0.7 plastic_need.
Independent of ledger and consensus. See README for assumptions.
"""
import argparse, csv, heapq, itertools, math, random
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
from scipy.sparse.csgraph import floyd_warshall

P=np.array([p for p in itertools.product(range(6),repeat=3) if sum(p)%2==0],dtype=int)
N=len(P); ID={tuple(p):i for i,p in enumerate(P)}
EDGES=list(itertools.combinations(range(N),2))
D=np.linalg.norm(P[:,None,:]-P[None,:,:],axis=2)
BASE={e for e in EDGES if abs(D[e]-math.sqrt(2))<1e-8}
def edge(a,b):return tuple(sorted((int(a),int(b))))

def base_matrix(links,weights=None):
    a=np.full((N,N),np.inf);np.fill_diagonal(a,0)
    for i,j in links:
        a[i,j]=a[j,i]=1 if weights is None else weights[i,j]
    return a
BASEH=floyd_warshall(base_matrix(BASE),directed=False)
PROFILES={'shift':(440,20,400000),'stress':(650,16,180000)}
POLICIES=('forget','recall','recall_bias')
SCENARIOS=('repeat','novel')
HORIZON=72; END=90; TX_BYTES=250; BG_BYTES=4000
PERIOD=30; BURST=12; TEST_START=60

def sample_candidates(candidates,old,sample_size,seed,initiator,epoch,remembered=()):
    pool=sorted(j for j in candidates if j!=old and j not in remembered)
    rng=random.Random((seed+1)*1000000007+initiator*100003+epoch*1009)
    picked=list(remembered)+rng.sample(pool,min(sample_size-len(remembered),len(pool)))
    if old in candidates:picked.append(old)
    return picked

def inputs(profile,seed,scenario):
    rng=random.Random(seed+77);arrivals=[];bg=[];activity=[];caps=[];bws=[]
    order=list(range(N));rng.shuffle(order)
    load,hi,bw=PROFILES[profile]
    for phase,pattern in enumerate((0,1,0 if scenario=='repeat' else 2)):
        high={order[(pattern*24+k)%N] for k in range(24)}
        caps.append(np.array([hi if i in high else hi/4 for i in range(N)]));bws.append(np.full(N,bw,dtype=float))
        hot=np.argsort(np.linalg.norm(P-np.array([(pattern*2)%6,0 if pattern%2 else 5,2]),axis=1))[:18].tolist()
        for k in range(BURST*load):
            t=phase*PERIOD+(k+.5)/load;src=rng.choice(hot) if rng.random()<.7 else rng.randrange(N);arrivals.append((t,src))
        for k in range(BURST*60):
            t=phase*PERIOD+(k+.5)/60;a,b=rng.sample(range(N),2);bg.append((t,a,b))
    rr=np.random.default_rng(seed+300);lat=rr.uniform(.025,.075,(N,N));lat=(lat+lat.T)/2;np.fill_diagonal(lat,0)
    return arrivals,bg,activity,np.array(caps),np.array(bws),lat

def run(profile,seed,policy,scenario):
    arrivals,bg,churn,caps,bws,lat=inputs(profile,seed,scenario);n_tx=len(arrivals)
    fixed=set();init=list(range(N));plastic=True;use_memory=True;need_driven=True;trace=None
    # Every arm collects the same history before the test; only recall policies read it in the third burst.
    archive=defaultdict(dict);peak={};last_used={};learned_rate={};recalls=Counter();test_history=[];test_recall_edges=set();learned_before_test=set();first_two_edges=set()
    demand=Counter(); activation=np.zeros(N)
    if plastic: init=list(range(N))
    usage=Counter(); strength={}; idle={}; births={}; life=[]
    active={}; last_change={i:-100 for i in init}; changes=0; handshakes=0; telebytes=0
    online=np.ones(N,dtype=bool); gen=np.zeros(N,dtype=int)
    out=np.zeros(N);inc=np.zeros(N);cpu=np.zeros(N); hist=[]; history=[]
    linkset=BASE|fixed; dist=None; pred=None; adj=None
    events=[]; serial=0; complete={}; attempts=np.zeros(n_tx,dtype=int); failed=0; wire=0; bytes_k=Counter(); hops=0; tx_hops=0; sent=0; bg_ok=0
    # Stale global view is common to ALL policies; not implemented distributed telemetry.
    # Fixed 2s delay, routing snapshots 1s, topology proposals every 2s.
    stale_cap=caps[0].copy();stale_wait=np.zeros(N);stale_q=np.zeros(N)
    def phase(t):return min(2,int(t//PERIOD))
    def push(t,kind,data):
        nonlocal serial
        serial+=1;heapq.heappush(events,(t,serial,kind,data))
    for j,(t,s) in enumerate(arrivals):push(t,'tx',(j,s))
    for t,s,d in bg:push(t,'bg',(s,d))
    for t,i,v in churn:push(t,'churn',(i,v))
    for t in range(END+1):push(t,'tick',None)
    # Routes are recomputed centrally using the same delayed observation for every method.
    def rebuild(t):
        nonlocal dist,pred,adj
        adj=[set() for _ in range(N)]; W=np.full((N,N),np.inf);np.fill_diagonal(W,0)
        for a,b in sorted(linkset):
            if not (online[a] and online[b]):continue
            adj[a].add(b);adj[b].add(a)
            # Estimated queue on outgoing peer; base latency and small-packet serialization.
            W[a,b]=lat[a,b]+TX_BYTES*8/bws[phase(t),a]+min(.25,stale_wait[a])
            W[b,a]=lat[a,b]+TX_BYTES*8/bws[phase(t),b]+min(.25,stale_wait[b])
        dist,pred=floyd_warshall(W,directed=True,return_predecessors=True)
    def route(s,d):
        if s==d:return (s,)
        if not math.isfinite(dist[s,d]):return None
        p=[int(d)]
        while p[-1]!=s:
            v=int(pred[s,p[-1]])
            if v<0 or len(p)>N:return None
            p.append(v)
        return tuple(reversed(p))
    def send(t,k,j,s,p,h,size):
        nonlocal wire,hops,tx_hops,sent,failed,bg_ok
        a=p[h]
        if h==len(p)-1:
            if k=='tx':
                done=max(t,cpu[a])+1/caps[phase(t),a];cpu[a]=done;push(done,'done',(j,s,a,int(gen[a])))
            elif k=='bg':bg_ok+=1
            return
        b=p[h+1]
        if need_driven:demand[a]+=1
        if edge(a,b) not in linkset or not online[a] or not online[b]:
            if k=='tx':retry(t,j,s)
            return
        # All outgoing edges share one sender's bandwidth, all incoming one receiver's.
        # A transfer reserves both ports at start; no extra capacity from shortcut links.
        start=max(t,out[a],inc[b]); end=start+size*8/min(bws[phase(start),a],bws[phase(start),b]);out[a]=end;inc[b]=end
        wire+=size;bytes_k[k]+=size;hops+=1;tx_hops+=k=='tx';sent+=1
        push(end+lat[a,b],'packet',(k,j,s,p,h+1,size,int(gen[a]),int(gen[b])))
    def retry(t,j,s):
        nonlocal failed
        if j in complete:return
        if attempts[j]>=3 or t+.6>END:failed+=1;return
        push(t+.6,'tx',(j,s))
    def adapt_plastic(t):
        nonlocal linkset,changes,handshakes,telebytes
        # All online peers may propose; no permanent high-capacity class.
        # Shared budget is an experimental resource constraint, not a deployed protocol.
        rng=random.Random((seed+19)*1000003+int(t//2)*30103)
        order=list(range(N));rng.shuffle(order)
        deg=Counter(v for i,j in active.items() for v in (i,j))
        def drop(i,t):
            nonlocal changes
            j=active.pop(i);e=edge(i,j);deg[i]-=1;deg[j]-=1
            # Archive only previously useful retired links, not current links.
            if peak.get(e,0)>=.3 and e in last_used:
                archive[i][j]=(peak[e],last_used[e],learned_rate[e])
                if len(archive[i])>8:
                    weakest=min(archive[i],key=lambda k:(archive[i][k][0]*2**(-(t-archive[i][k][1])/60),k))
                    del archive[i][weakest]
            peak.pop(e,None);last_used.pop(e,None);learned_rate.pop(e,None)
            life.append(t-births.pop(e));strength.pop(e,None);idle.pop(e,None)
            last_change[i]=t;changes+=1
        for i,j in list(active.items()):
            e=edge(i,j)
            if not (online[i] and online[j]):drop(i,t);continue
            # Reinforce successful forwarded bytes, with saturation and decay.
            observed=min(1.,usage[e]/2000.)
            strength[e]=.7*strength[e]+.3*observed
            if observed>0:
                last_used[e]=t
                if strength[e]>=peak.get(e,0):
                    peak[e]=strength[e];learned_rate[e]=float(stale_cap[j])
            idle[e]=idle[e]+1 if strength[e]<.12 else 0
        usage.clear()
        if need_driven:
            activation[:]=.5*activation+.5*np.array([demand[i] for i in range(N)])
            demand.clear()
        for i in order:
            if not online[i]:continue
            old=active.get(i)
            if old is not None and t-last_change[i]<10:continue
            if old is None and (len(active)>=48 or deg[i]>=4 or t-last_change[i]<4):continue
            # Probabilistic growth, rather than filling all slots at once.
            if old is None and rng.random()>(min(.45,.025*activation[i]) if need_driven else .12):continue
            # Prune unused mature connections. This is absent in the control.
            if old is not None and use_memory and idle[edge(i,old)]>=3:
                drop(i,t);continue
            candidates=[j for j in range(N) if online[j] and j!=i and edge(i,j) not in BASE and (j==old or deg[j]<4) and active.get(j)!=i]
            def memory(j):
                rec=archive[i].get(j)
                if rec is None:return 0.
                value,when,rate=rec
                match=min(rate,stale_cap[j])/max(rate,stale_cap[j])
                return value*2**(-(t-when)/60)*match
            remembered=[]
            if t>=TEST_START and policy!='forget':
                remembered=sorted((j for j in candidates if j!=old and memory(j)>=.15),key=lambda j:(-memory(j),j))[:2]
            candidates=sample_candidates(candidates,old,8,seed,i,int(t//2),remembered)
            if not candidates:continue
            def score(j):
                spare=max(.1,stale_cap[j]/(1+stale_q[j]))
                return (BASEH[i,j]-1)*spare/(1+10*lat[i,j])
            def priority(j):
                bonus=.35*memory(j) if t>=TEST_START and policy=='recall_bias' and j!=old else 0.
                return score(j)*(1+bonus)
            j=max(candidates,key=lambda j:(priority(j),-j))
            if old is not None:
                retain=1.75*(1+strength[edge(i,old)]) if use_memory else 1.75
                if j==old or score(j)<=retain*score(old):continue
                drop(i,t)
            active[i]=j;deg[i]+=1;deg[j]+=1;last_change[i]=t;changes+=1;handshakes+=1
            e=edge(i,j);births[e]=t;strength[e]=0.;idle[e]=0
            if t>=TEST_START:
                recalls['new_links']+=1
                recalls['archive_hits']+=int(j in archive[i])
                recalls['forced_candidates']+=int(j in remembered)
                if j in archive[i]:test_recall_edges.add(e)
            else:first_two_edges.add(e)
            for a,b in ((i,j),(j,i)):
                st=max(t,out[a],inc[b]);en=st+128*8/min(bws[phase(st),a],bws[phase(st),b]);out[a]=en;inc[b]=en;telebytes+=128
        linkset=BASE|{edge(i,j) for i,j in active.items()}
        assert len(linkset-BASE)<=48 and max(Counter(v for e in linkset-BASE for v in e).values(),default=0)<=4
    while events:
        t,_,k,data=heapq.heappop(events)
        if t>END:break
        if k=='churn':
            i,v=data;online[i]=v;gen[i]+=1;out[i]=inc[i]=cpu[i]=t
            rebuild(t);continue
        if k=='tick':
            # Record actual local counters, release only snapshots aged >=2s.
            hist.append((caps[phase(t)].copy(),np.maximum(0,out-t),np.maximum(0,cpu-t)))
            stale_cap,stale_wait,stale_q=hist[max(0,len(hist)-3)]
            if t==TEST_START:learned_before_test.update((i,j) for i,rs in archive.items() for j in rs)
            if int(t)%2==0:adapt_plastic(t)
            rebuild(t);history.append((t,len(linkset-BASE),sum(online),len(complete),float(np.mean(np.maximum(0,cpu-t)))))
            if int(t)%2==0:
                test_history.append(dict(time=t,edges=len(linkset-BASE),old_edges=len((linkset-BASE)&first_two_edges),archive_size=sum(len(rs) for rs in archive.values()),recall_edges=len((linkset-BASE)&test_recall_edges),completed=len(complete),changes=changes))
            continue
        if k=='tx':
            j,s=data
            if j in complete:continue
            if need_driven and attempts[j]==0 and online[s]:demand[s]+=1
            if not online[s]:
                if t+.6<=END:push(t+.6,'tx',(j,s))
                continue
            if dist is None:rebuild(t)
            # All policies use identical estimated shortest-path + service-time destination choice.
            score=dist[s]+stale_q+1/stale_cap;score=np.where(online,score,np.inf)
            d=int(np.argmin(score));p=route(s,d);attempts[j]+=1
            if p is None:retry(t,j,s);continue
            send(t,k,j,s,p,0,TX_BYTES);continue
        if k=='bg':
            s,d=data
            if online[s] and online[d]:
                p=route(s,d)
                if p:send(t,k,-1,s,p,0,BG_BYTES)
            continue
        if k=='packet':
            msg,j,s,p,h,size,ga,gb=data;a,b=p[h-1:h+1]
            # In-flight link removal is modeled as loss, same for all policies.
            if not online[a] or not online[b] or gen[a]!=ga or gen[b]!=gb or edge(a,b) not in linkset:
                if msg=='tx':retry(t,j,s)
                continue
            if plastic and edge(a,b) not in BASE:usage[edge(a,b)]+=size
            send(t,msg,j,s,p,h,size);continue
        if k=='done':
            j,s,a,g=data
            if online[a] and gen[a]==g:complete.setdefault(j,t)
            else:retry(t,j,s)
    delay=np.array([t-arrivals[j][0] for j,t in complete.items()]); total=len(complete);wire+=telebytes
    assert total<=n_tx and all(d>=0 for d in delay)
    result=dict(profile=profile,scenario=scenario,seed=seed,policy=policy,peers=N,base_edges=len(BASE),arrivals=n_tx,completed=total,completion=total/n_tx,tx_per_s=sum(t<=HORIZON for t in complete.values())/HORIZON,p95_s=float(np.percentile(delay,95)) if total else math.nan,within1=float(sum(delay<=1))/n_tx,within3=float(sum(delay<=3))/n_tx,tx_hops=tx_hops/n_tx,bytes_per_completed=wire/max(1,total),background_completed=bg_ok,background_offered=len(bg),mean_extra_links=float(np.mean([h[1] for h in history])),link_changes=changes,handshakes=handshakes,handshake_bytes=telebytes,retries=int(np.maximum(0,attempts-1).sum()))
    result.update(recall_links=recalls['archive_hits'],new_links_test=recalls['new_links'],memory_selected=recalls['forced_candidates'],archive_before_test=len(learned_before_test),extra_at_test=next(h['edges'] for h in test_history if h['time']==TEST_START),extra_before_test=next(h['edges'] for h in test_history if h['time']==TEST_START-2))
    for phase_id in range(3):
        a=phase_id*PERIOD;b=a+BURST
        ids=[j for j,(t,src) in enumerate(arrivals) if a<=t<b];n=len(ids)
        ds=[complete[j]-arrivals[j][0] for j in ids if j in complete]
        label=f'b{phase_id+1}_';first=[j for j in ids if arrivals[j][0]<a+4]
        result.update({label+'arrivals':n,label+'within3':sum(d<=3 for d in ds)/n,label+'within1':sum(d<=1 for d in ds)/n,label+'completed12':sum(j in complete and complete[j]<=b for j in ids)/n,label+'completed18':sum(j in complete and complete[j]<=b+6 for j in ids)/n,label+'completion':len(ds)/n,label+'p95':float(np.percentile(ds,95)) if ds else math.nan,label+'first4_within3':sum(j in complete and complete[j]-arrivals[j][0]<=3 for j in first)/len(first)})
    result['test_reused_edges']=len(test_recall_edges)
    return result,test_history

def write(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def task(cfg):
    profile,seed,policy,scenario=cfg
    result,history=run(profile,seed,policy,scenario)
    return result,[dict(profile=profile,scenario=scenario,seed=seed,policy=policy,**h) for h in history]

def main():
    from concurrent.futures import ProcessPoolExecutor
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',nargs='+',type=int,default=[42,43,44,45,46]);ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--policies',nargs='+',default=list(POLICIES));ap.add_argument('--scenarios',nargs='+',default=list(SCENARIOS));ap.add_argument('--workers',type=int,default=4);ap.add_argument('--out',type=Path,default=Path('.'));a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    configs=list(itertools.product(a.profiles,a.seeds,a.policies,a.scenarios));rows=[];hist=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r,h in pool.map(task,configs):
            rows.append(r);hist.extend(h);print(r['profile'],r['seed'],r['policy'],r['scenario'],round(r['b3_within3'],3),round(r['b3_completed12'],3),r['recall_links'],r['memory_selected'],flush=True)
    write(a.out/'memory_results.csv',rows);write(a.out/'memory_history.csv',hist)
if __name__=='__main__':main()
