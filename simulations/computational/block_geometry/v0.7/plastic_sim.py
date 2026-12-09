#!/usr/bin/env python3
"""UCSN v0.7 pilot: optional random candidate discovery with damped adaptive FCC shortcuts.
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

def star(center,s):
    vs=list(itertools.product((-1,1),repeat=3)); coords=set(); es=set()
    for sign in (-1,1):
        corners=[np.array(center)+s*np.array(v) for v in vs if math.prod(v)==sign]
        for a,b in itertools.combinations(corners,2):
            c=(a+b)//2; x,y,z=(ID[tuple(p)] for p in (a,c,b)); coords.update((x,y,z));es.update((edge(x,y),edge(y,z)))
    assert len(coords)==14 and len(es)==24
    return es
STAR1=star((2,2,2),2); STAR2=star((3,3,2),2); STARS=STAR1|STAR2
assert len(STARS)==48 and not STARS&BASE
assert star((2,2,3),1)<=BASE

def spiral():
    # Snap a 3-turn expanding helix to distinct FCC sites; require actual shortcuts.
    used=[]; es=set()
    for k in range(49):
        t=k/48; a=6*math.pi*t; r=.4*(6.25**t)
        goal=np.array([2.5+r*math.cos(a),2.5+r*math.sin(a),.25+4.5*t])
        order=np.argsort(np.linalg.norm(P-goal,axis=1),kind='stable')
        v=next(int(i) for i in order if i not in used and (not used or edge(used[-1],i) not in BASE))
        if used:es.add(edge(used[-1],v))
        used.append(v)
    assert len(es)==48 and not es&BASE
    return es
SPIRAL=spiral()

def random_links(seed,count=48):
    rng=random.Random(seed+852); candidates=sorted(set(EDGES)-BASE);rng.shuffle(candidates);out=set();degree=Counter()
    for a,b in candidates:
        if degree[a]<4 and degree[b]<4:
            out.add((a,b));degree[a]+=1;degree[b]+=1
            if len(out)==count:break
    assert len(out)==count
    return out

def matched_links(seed,template):
    # Match the entire squared-length histogram; the same max extra degree applies.
    rng=random.Random(seed+1193);out=set();degree=Counter()
    bins=Counter(round(D[e]**2) for e in template)
    for length,count in sorted(bins.items(),key=lambda x:x[1]):
        candidates=[e for e in EDGES if e not in BASE and round(D[e]**2)==length];rng.shuffle(candidates)
        n=0
        for a,b in candidates:
            if degree[a]<4 and degree[b]<4:
                out.add((a,b));degree[a]+=1;degree[b]+=1;n+=1
                if n==count:break
        assert n==count,(length,count,n)
    assert Counter(round(D[e]**2) for e in out)==bins
    return out

def static_links(seed,policy):
    if policy=='star':return STARS.copy()
    if policy=='spiral':return SPIRAL.copy()
    if policy=='random':return random_links(seed)
    if policy=='random_star':return matched_links(seed,STARS)
    if policy=='random_spiral':return matched_links(seed,SPIRAL)
    if policy.startswith('hybrid'):return STAR1.copy()
    return set()

def base_matrix(links,weights=None):
    a=np.full((N,N),np.inf);np.fill_diagonal(a,0)
    for i,j in links:
        a[i,j]=a[j,i]=1 if weights is None else weights[i,j]
    return a
BASEH=floyd_warshall(base_matrix(BASE),directed=False)
PROFILES={'shift':[(180,20,600000),(620,20,300000),(280,20,600000)],
          'stress':[(180,20,300000),(780,12,100000),(280,20,300000)]}
POLICIES=('plastic_control','plastic')
SAMPLE_SIZES={'adaptive_random8_slow':8, 'adaptive_random24_slow':24}

def sample_candidates(candidates, old, sample_size, seed, initiator, epoch):
    """Explore a bounded random subset; always retain the incumbent for comparison."""
    if sample_size is None: return candidates
    pool=sorted(j for j in candidates if j!=old)
    rng=random.Random((seed+1)*1000000007+initiator*100003+epoch*1009)
    picked=rng.sample(pool,min(sample_size,len(pool)))
    if old in candidates: picked.append(old)
    return picked

HORIZON=36; END=48; TX_BYTES=250; BG_BYTES=4000

def inputs(profile,seed):
    rng=random.Random(seed+77); arrivals=[];bg=[]; activity=[]; caps=[]; bws=[]
    # Paired inputs: a rotating set of 24 high-capacity peers and a spatially localized source hotspot.
    order=list(range(N));rng.shuffle(order)
    for phase,(load,hi,bw) in enumerate(PROFILES[profile]):
        high={order[(phase*24+k)%N] for k in range(24)}
        caps.append(np.array([hi if i in high else hi/4 for i in range(N)]))
        bws.append(np.full(N,bw,dtype=float))
        hot=np.argsort(np.linalg.norm(P-np.array([(phase*2)%6,0 if phase%2 else 5,2]),axis=1))[:18].tolist()
        for k in range(12*load):
            t=phase*12+(k+.5)/load; src=rng.choice(hot) if rng.random()<.7 else rng.randrange(N);arrivals.append((t,src))
        # Equal fixed background application traffic, not a block dissemination protocol.
        for k in range(12*60):
            t=phase*12+(k+.5)/60; a,b=rng.sample(range(N),2);bg.append((t,a,b))
    # Different offline set in each seed; all topologies share it.
    offline=order[48:60]; activity=[(12,i,False) for i in offline]+[(23,i,True) for i in offline]
    # Pair RTT/one-way delays independent of lattice, same per seed and policy.
    rr=np.random.default_rng(seed+300);lat=rr.uniform(.025,.075,(N,N));lat=(lat+lat.T)/2;np.fill_diagonal(lat,0)
    return arrivals,bg,activity,np.array(caps),np.array(bws),lat

def run(profile,seed,policy,trace=None):
    arrivals,bg,churn,caps,bws,lat=inputs(profile,seed); n_tx=len(arrivals)
    fixed=static_links(seed,policy)
    slow=policy.endswith('_slow'); sample_size=SAMPLE_SIZES.get(policy)
    # 48 possible directed initiators, or 24 in hybrid. Each may hold one extra link.
    # Their target can accept at most 4 total extra links (including fixed). Fixed roster, rotating load.
    init=random.Random(seed+519).sample(range(N),48 if policy.startswith('adaptive') else 24 if policy.startswith('hybrid') else 0)
    plastic=policy in ('plastic','plastic_control','plastic_need')
    use_memory=policy in ('plastic','plastic_need')
    need_driven=policy=='plastic_need'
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
    def phase(t):return min(2,int(t//12))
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
            life.append(t-births.pop(e));strength.pop(e,None);idle.pop(e,None)
            last_change[i]=t;changes+=1
        for i,j in list(active.items()):
            e=edge(i,j)
            if not (online[i] and online[j]):drop(i,t);continue
            # Reinforce successful forwarded bytes, with saturation and decay.
            observed=min(1.,usage[e]/2000.)
            strength[e]=.7*strength[e]+.3*observed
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
            candidates=sample_candidates(candidates,old,8,seed,i,int(t//2))
            if not candidates:continue
            def score(j):
                spare=max(.1,stale_cap[j]/(1+stale_q[j]))
                return (BASEH[i,j]-1)*spare/(1+10*lat[i,j])
            j=max(candidates,key=lambda j:(score(j),-j))
            if old is not None:
                retain=1.75*(1+strength[edge(i,old)]) if use_memory else 1.75
                if j==old or score(j)<=retain*score(old):continue
                drop(i,t)
            active[i]=j;deg[i]+=1;deg[j]+=1;last_change[i]=t;changes+=1;handshakes+=1
            e=edge(i,j);births[e]=t;strength[e]=0.;idle[e]=0
            for a,b in ((i,j),(j,i)):
                st=max(t,out[a],inc[b]);en=st+128*8/min(bws[phase(st),a],bws[phase(st),b]);out[a]=en;inc[b]=en;telebytes+=128
        linkset=BASE|{edge(i,j) for i,j in active.items()}
        assert len(linkset-BASE)<=48 and max(Counter(v for e in linkset-BASE for v in e).values(),default=0)<=4
    def adapt(t):
        nonlocal linkset,changes,handshakes,telebytes
        if plastic:adapt_plastic(t);return
        if not init:return
        deg=Counter(v for e in fixed for v in e)
        for i,j in list(active.items()):
            if not online[i] or not online[j]:del active[i];changes+=1
            else:deg[i]+=1;deg[j]+=1
        # Each initiator scores candidates independently from stale advertised rates/queues.
        # Sequential pair acceptance: target has a free link slot; no global optimization.
        # Known full roster and shared stale reports are explicit simplifying assumptions.
        for i in init:
            if not online[i] or t-last_change[i]<(10 if slow else 4):continue
            old=active.get(i)
            def value(j):
                # Potential benefit from bypassing base hops, discounted for loaded processor.
                spare=max(.1,stale_cap[j]/(1+stale_q[j]))
                return (BASEH[i,j]-1)*spare/(1+10*lat[i,j])
            cand=[j for j in range(N) if online[j] and j!=i and edge(i,j) not in BASE and edge(i,j) not in fixed and (j==old or deg[j]<4) and (j==old or active.get(j)!=i)]
            if old is None and deg[i]>=4:continue
            if not cand:continue
            cand=sample_candidates(cand,old,sample_size,seed,i,int(t//2))
            j=max(cand,key=lambda j:(value(j),-j))
            if old is not None and (j==old or value(j)<=(1.75 if slow else 1.25)*value(old)):continue
            if old is not None:deg[i]-=1;deg[old]-=1;changes+=1
            active[i]=j;deg[i]+=1;deg[j]+=1;last_change[i]=t;changes+=1;handshakes+=1
            # Model 2×128-byte setup on direct transport, charged to shared ports.
            # Discovery/report dissemination is not charged (see limitations).
            for a,b in ((i,j),(j,i)):
                st=max(t,out[a],inc[b]);en=st+128*8/min(bws[phase(st),a],bws[phase(st),b]);out[a]=en;inc[b]=en;telebytes+=128
        linkset=BASE|fixed|{edge(i,j) for i,j in active.items()}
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
            if int(t)%2==0:adapt(t)
            rebuild(t);history.append((t,len(linkset-BASE),sum(online),len(complete),float(np.mean(np.maximum(0,cpu-t)))))
            if trace is not None and int(t)%2==0:
                extra=sorted(linkset-BASE);live=[e for e in extra if all(online[v] for v in e)]
                trace.append(dict(time=t,edges=[list(e) for e in live],strength=[round(strength.get(e,0),4) for e in live],online=online.astype(int).tolist(),capacity=caps[phase(t)].tolist(),wait=np.maximum(0,cpu-t).round(3).tolist(),completed=len(complete),changes=changes,retired=len(life),mean_retired_life=float(np.mean(life)) if life else 0.,activation=activation.round(3).tolist() if need_driven else None))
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
    return dict(profile=profile,seed=seed,policy=policy,peers=N,base_edges=len(BASE),arrivals=n_tx,completed=total,completion=total/n_tx,tx_per_s=sum(t<=HORIZON for t in complete.values())/HORIZON,p95_s=float(np.percentile(delay,95)) if total else math.nan,within1=float(sum(delay<=1))/n_tx,within3=float(sum(delay<=3))/n_tx,tx_hops=tx_hops/n_tx,bytes_per_completed=wire/max(1,total),background_completed=bg_ok,background_offered=len(bg),mean_extra_links=float(np.mean([h[1] for h in history])),link_changes=changes,handshakes=handshakes,handshake_bytes=telebytes,retries=int(np.maximum(0,attempts-1).sum()))

def topology(seed,policy):
    extras=static_links(seed,policy); edges=BASE|extras; ds=floyd_warshall(base_matrix(edges),directed=False); vals=ds[np.triu_indices(N,1)];deg=Counter(v for e in edges for v in e)
    return dict(seed=seed,policy=policy,peers=N,base_edges=len(BASE),extra_edges=len(extras),mean_hops=float(vals.mean()),p95_hops=float(np.percentile(vals,95)),diameter=int(vals.max()),max_degree=max(deg.values()),mean_extra_length=float(np.mean([D[e] for e in extras])) if extras else 0.)

def write(path,rows):
    with open(path,'w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',nargs='+',type=int,default=[31,32,33]);ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--policies',nargs='+',default=list(POLICIES));ap.add_argument('--out',type=Path,default=Path('.'));a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for seed,profile,policy in itertools.product(a.seeds,a.profiles,a.policies):
        r=run(profile,seed,policy);rows.append(r);print(profile,seed,policy,round(r['tx_per_s'],2),round(r['p95_s'],3),round(r['completion'],3),flush=True)
    write(a.out/'overlay_results.csv',rows);write(a.out/'topology_results.csv',[topology(s,p) for s,p in itertools.product(a.seeds,('base','star','spiral','random','random_star','random_spiral'))])
    # Mean and sample SD, per profile/policy. Preserve raw runs.
    summary=[]
    for profile,policy in itertools.product(a.profiles,a.policies):
        grp=[r for r in rows if r['profile']==profile and r['policy']==policy]; row={'profile':profile,'policy':policy,'runs':len(grp)}
        for k in ('tx_per_s','p95_s','completion','within1','within3','tx_hops','bytes_per_completed','background_completed','mean_extra_links','link_changes','retries'):
            vals=[r[k] for r in grp];row[k]=float(np.mean(vals));row[k+'_sd']=float(np.std(vals,ddof=1)) if len(vals)>1 else 0.
        summary.append(row)
    write(a.out/'summary.csv',summary)
if __name__=='__main__':main()
