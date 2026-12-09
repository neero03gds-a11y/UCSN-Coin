#!/usr/bin/env python3
"""T03.1: state-locality, independent preprocessing, causal load estimates,
parallel candidate routes and budgeted reallocation of remote overlay links.
Ordered-input atomic commit oracle; not an actual consensus or payment protocol.
"""
import argparse,csv,itertools,random,time,statistics
from collections import Counter,defaultdict,deque
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import networkx as nx
from t01_multipath import topology,candidates,N,REG,GROUPS,MODELS,NODE_CAP,EDGE_CAP,TICK_MS,PACKET_BYTES,SNAP_LAG,p95,COORD
import t03_state as old
from gate_controller import Gate
from t03_state import TICKS,MAX_DRAIN,CPU,W,PER,reference,digest,placements
POLICIES=('baseline','split_local','adaptive','learn','learn_links','gated_links')
PROFILES=('local75','hotspot','corridor','recovery')
EPOCH=20;DWELL=30;SETUP=3;EXTRA=16;PRE=8;ALPHA=.15

def workload(seed,profile):
    if profile=='recovery':
        initial,hot,rate=workload(seed,'corridor');_,local,_=old.workload(seed,'local75')
        # Same first 900 ms as corridor, then 2700 ms balanced local arrivals.
        _,later,_=old.workload(seed+1000,'local75')
        return initial,hot[:TICKS//2*rate]+local[TICKS//2*rate:]+[(t+TICKS,*rest) for t,*rest in later],rate
    if profile!='corridor':return old.workload(seed,profile)
    initial,txs,rate=old.workload(seed,'hotspot');rng=random.Random(seed+5397);out=[]
    for t,s,d,a,f,u,o in txs:
        pair=(0,7) if t<TICKS//2 else (2,5);home=s//PER
        if home in pair and rng.random()<.8:d=(pair[1] if home==pair[0] else pair[0])*PER+rng.randrange(PER)
        out.append((t,s,d,a,f,u,o))
    return initial,out,rate

def ue(a,b):return tuple(sorted((a,b)))
def rp(a,b):return ue(REG[a],REG[b])
def mobile_edges(g,seed,model):
    if model=='fcc':
        xyz=[(a+b,a+c,b+c) for a,b,c in COORD]
        e={ue(a,b) for a,b in g.edges if sum((x-y)**2 for x,y in zip(xyz[a],xyz[b]))!=2}
    else:
        rng=random.Random(seed+12345);h=nx.Graph();h.add_nodes_from(range(N))
        for a,b in sorted(ue(a,b) for a,b in g.edges if REG[a]!=REG[b]):h.add_edge(a,b,weight=rng.randrange(1,100000))
        match=nx.max_weight_matching(h,maxcardinality=True);e=set(sorted(ue(a,b) for a,b in match)[:EXTRA])
    base=g.copy();base.remove_edges_from(e)
    assert len(e)==EXTRA and len({x for p in e for x in p})==2*EXTRA and nx.is_connected(base)
    return e,base

def routes(g):
    edges,paths=candidates(g)
    return {k:[tuple(edges[e] for e in p) for p in ps] for k,ps in paths.items()}
def jain(vals):return sum(vals)**2/(len(vals)*sum(x*x for x in vals)) if any(vals) else 1.

def run(seed,model,policy,profile):
    start=time.perf_counter();g,_,_=topology(seed,model);mob,base=mobile_edges(g,seed,model);paths=routes(g)
    learned=policy in ('learn','learn_links','gated_links');rewire=policy in ('learn_links','gated_links');split=policy!='baseline';share=policy in ('adaptive','learn','learn_links','gated_links');gate=Gate(mob) if policy=='gated_links' else None
    initial,txs,rate=workload(seed,profile);ref=reference(initial,txs);expected=digest(*ref);owners=placements(seed)['affinity'];total=len(txs);horizon=total//rate
    bal=initial[:];outcomes=[None]*total;fees=ops=vol=0;last=[-1]*W;children=defaultdict(list)
    deps=[0]*total;inputs=[0]*total;receipts=[0]*total;started=[False]*total;done=[False]*total;dests=[None]*total;helper=[None]*total
    cpuq=[deque() for _ in range(N)];cpu_pending=[0]*N;cpu_busy=[0]*N;cpu_hist=[0.]*N
    queues=defaultdict(deque);active=set();qout=[0]*N;qin=[0]*N;reserved=Counter();edge_hist=defaultdict(float)
    zero=({},tuple([0]*N),tuple([0]*N),tuple([0]*N),{},tuple([0.]*N));snapshots=deque([zero]*(SNAP_LAG+1),maxlen=SNAP_LAG+1)
    transit=[];lat=[];sent=delivered=hop_sends=cpu_used=cpu_cutoff=completed=success=completed_cut=success_cut=0
    peak_net=peak_cpu=remote_pre=other_region_pre=detours=0;port_tx=[0]*N;port_rx=[0]*N;route_choices=defaultdict(set)
    dem=Counter();dem_ema={};flow=Counter();flow_ema={};birth={e:-DWELL for e in mob};pending=None;events=[];rewire_requests=rewire_done=0;max_edges=g.number_of_edges();min_edges=max_edges;topology_updates=0
    plans=Counter();t=0
    def enqueue(e,pkt):
        queues[e].append((pkt,t));active.add(e);a,b=e;qout[a]+=1;qin[b]+=1
    def route_cost(p):
        stale_e,stale_o,stale_i,_,stale_hist,_=snapshots[0];c=0.
        for k,e in enumerate(p):
            a,b=e;qe=len(queues[e]) if k==0 else stale_e.get(e,0);qo=qout[a] if k==0 else stale_o[a]
            c+=1+max(qe/EDGE_CAP,qo/NODE_CAP,stale_i[b]/NODE_CAP)
            if learned:c+=.5*stale_hist.get(e,0.)
        return c
    def send(s,d,j,phase):
        nonlocal sent,detours
        if s==d:receive(j,phase);return
        ps=paths[s,d];offset=(j*31+phase*7+s)%len(ps);p=min(ps[offset:]+ps[:offset],key=route_cost)
        sent+=1;detours+=len(p)>len(ps[0]);dem[rp(s,d)]+=1;flow[(s,d)]+=1
        if t<horizon:route_choices[s,d].add(p[0][1])
        for e in p:reserved[e]+=1
        enqueue(p[0],(j,phase,p,0))
    def add_cpu(n,j,kind,work,already=False):
        if not already:cpu_pending[n]+=work
        cpuq[n].append([j,kind,work])
    def ready(j):
        if deps[j] or inputs[j] or started[j]:return
        started[j]=True;so,ro=dests[j];debit=12-PRE if split else 12;credit=4
        if so==ro:add_cpu(so,j,1,debit+credit)
        else:add_cpu(so,j,1,debit);add_cpu(ro,j,1,credit)
    def dispatch_inputs(j,n):
        for d in sorted(set(dests[j])):send(n,d,j,0)
    def receive(j,phase):
        if phase==0:
            inputs[j]-=1;assert inputs[j]>=0;ready(j)
        elif phase==2:add_cpu(helper[j],j,2,PRE,True)
        else:
            receipts[j]-=1;assert receipts[j]>=0
            if receipts[j]==0:commit(j)
    def commit(j):
        nonlocal completed,success,fees,ops,vol
        born,s,d,a,f,u,_=txs[j];assert started[j] and not done[j] and not deps[j] and not inputs[j]
        ok=bal[s]>=a+f+u;assert ok==ref[1][j],(seed,model,policy,profile,j)
        if ok:bal[s]-=a+f+u;bal[d]+=a;fees+=f;ops+=u;vol+=a
        assert bal[s]>=0;outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born)
        if ok:success+=1
        for c in children.pop(j,[]):deps[c]-=1;assert deps[c]>=0;ready(c)
    def estimate(a,b):
        return 0. if a==b else min(route_cost(p) for p in paths[a,b][:2])
    def choose_helper(j,o):
        if not share:return o
        so,ro=dests[j];_,_,_,stale_cpu,_,stale_hist=snapshots[0]
        def load(n):return (cpu_pending[n] if n==o else stale_cpu[n]+plans[o,n])/CPU+(2*stale_hist[n] if learned else 0)
        near=set(GROUPS[REG[o]])|set(g[o])|{o};local=sorted(near,key=lambda n:(load(n),n))[:7]
        remote=[min(GROUPS[r],key=lambda n:(load(n),n)) for r in range(8) if r!=REG[o]]
        remote=sorted(remote,key=lambda n:(load(n),len(paths[o,n][0]),n))[:4]
        cand=set(local+remote+[o,so,ro])
        return min(cand,key=lambda n:(load(n)+PRE/CPU+estimate(o,n)+max(estimate(n,so),estimate(n,ro)),n!=o,n))
    def adapt():
        nonlocal pending,paths,rewire_requests,rewire_done,topology_updates,min_edges,max_edges
        if pending:
            olde,newe,due=pending
            if due is None and not (reserved[olde] or reserved[olde[::-1]]):
                assert not queues[olde] and not queues[olde[::-1]]
                pending=olde,newe,t+SETUP;due=t+SETUP
            if due is not None and t>=due:
                g.add_edge(*newe);mob.add(newe);birth[newe]=t;pending=None;paths=routes(g);topology_updates+=1;rewire_done+=1
                events.append((t,'activate',olde,newe));max_edges=max(max_edges,g.number_of_edges())
                assert len(mob)==EXTRA and len({x for e in mob for x in e})==2*EXTRA
        if t==0 or t%EPOCH or t>horizon:return
        for k in set(dem)|set(dem_ema):dem_ema[k]=.6*dem_ema.get(k,0)+.4*dem[k]
        for k in set(flow)|set(flow_ema):flow_ema[k]=.6*flow_ema.get(k,0)+.4*flow[k]
        if gate:
            choice=gate.swap(g,mob,birth,t,dem_ema,flow_ema,dem,allow=not pending and t<horizon-SETUP)
            if choice:
                    olde,newe=choice;g.remove_edge(*olde);mob.remove(olde);paths=routes(g);pending=olde,newe,None;topology_updates+=1;rewire_requests+=1
                    min_edges=min(min_edges,g.number_of_edges());events.append((t,'retire',olde,newe));assert nx.is_connected(g)
            gate.reset();dem.clear();flow.clear();return
        dem.clear();flow.clear()
        if pending or t>=horizon-SETUP:return
        counts=Counter(rp(a,b) for a,b in g.edges)
        def pressure(k):return dem_ema.get(k,0.)/(1+counts[k])
        want=sorted((k for k in dem_ema if k[0]!=k[1] and dem_ema[k]>=20),key=lambda k:(-pressure(k),k))
        available=sorted((e for e in mob if t-birth[e]>=DWELL),key=lambda e:(pressure(rp(*e)),e))
        for pair in want[:3]:
            for olde in available:
                if rp(*olde)==pair or pressure(pair)<1.5*max(1.,pressure(rp(*olde))):continue
                used={x for e in mob if e!=olde for x in e};a0,b0=pair
                cand=[(a,b) for a in GROUPS[a0] for b in GROUPS[b0] if a not in used and b not in used and not g.has_edge(a,b)]
                if not cand:continue
                flows=sorted((s,d,w) for (s,d),w in flow_ema.items() if rp(s,d)==pair and w>.15)
                def hops(s,d):return 0 if s==d else len(paths[s,d][0])
                def merit(e):
                    a,b=e;gain=0.
                    for s,d,w in flows:
                        x,y=(a,b) if REG[s]==a0 else (b,a)
                        gain+=w*max(0,hops(s,d)-(hops(s,x)+1+hops(y,d)))
                    return gain/(1+(qout[a]+qin[a]+qout[b]+qin[b])/(4*NODE_CAP))
                newe=max(cand,key=lambda e:(merit(e),-sum(qout[n]+qin[n] for n in e),tuple(-n for n in e)))
                if merit(newe)<=0:continue
                newe=ue(*newe);g.remove_edge(*olde);mob.remove(olde);paths=routes(g);pending=olde,newe,None;topology_updates+=1;rewire_requests+=1
                min_edges=min(min_edges,g.number_of_edges());events.append((t,'retire',olde,newe));assert nx.is_connected(g);return
    for t in range(horizon+MAX_DRAIN+1):
        old_transit=transit;transit=[]
        for e,pkt in old_transit:
            if e is None:delivered+=1;receive(pkt[0],pkt[1])
            else:enqueue(e,pkt)
        if t==horizon:completed_cut=completed;success_cut=success;cpu_cutoff=cpu_used
        if rewire:adapt()
        if t>=horizon and completed==total and pending is None:break
        plans.clear()
        if t<horizon:
            for j in range(t*rate,(t+1)*rate):
                _,s,d,_,_,_,o=txs[j];dests[j]=owners[s],owners[d]
                ps={last[s],last[d]}-{-1};ps={p for p in ps if not done[p]};deps[j]=len(ps)
                for p in ps:children[p].append(j)
                last[s]=last[d]=j;inputs[j]=receipts[j]=len(set(dests[j]))
                if not split:dispatch_inputs(j,o)
                else:
                    n=choose_helper(j,o);helper[j]=n;remote_pre+=n!=o;other_region_pre+=REG[n]!=REG[o];cpu_pending[n]+=PRE;plans[o,n]+=PRE;send(o,n,j,2)
        for k in range(N):
            n=(k+t)%N;budget=CPU
            while budget and cpuq[n]:
                task=cpuq[n][0];j,kind,work=task;used=min(budget,work);budget-=used;cpu_used+=used;cpu_pending[n]-=used;task[2]-=used
                if task[2]==0:
                    cpuq[n].popleft()
                    if kind==2:dispatch_inputs(j,n)
                    else:send(n,txs[j][6],j,1)
                else:break
            cpu_hist[n]=(1-ALPHA)*cpu_hist[n]+ALPHA*(CPU-budget)/CPU
            if t<horizon:cpu_busy[n]+=CPU-budget
            assert cpu_pending[n]>=0
        peak_cpu=max(peak_cpu,sum(map(len,cpuq)));peak_net=max(peak_net,sum(qout))
        tx=[0]*N;rx=[0]*N;ec=Counter();order=sorted(active);offset=(t*137+seed*31)%max(1,len(order));order=order[offset:]+order[:offset]
        for _ in range(EDGE_CAP):
            for e in order:
                if not queues[e]:continue
                a,b=e
                if tx[a]>=NODE_CAP or rx[b]>=NODE_CAP:continue
                (j,phase,p,h),enqueued=queues[e].popleft();qout[a]-=1;qin[b]-=1;tx[a]+=1;rx[b]+=1;ec[e]+=1;hop_sends+=1;reserved[e]-=1
                assert reserved[e]>=0 and (g.has_edge(*e) or (pending and ue(*e)==pending[0]))
                if gate:gate.observe(e,p,t-enqueued)
                edge_hist[e]=(1-ALPHA)*edge_hist[e]+ALPHA*(t-enqueued);nxt=h+1;transit.append((p[nxt] if nxt<len(p) else None,(j,phase,p,nxt)))
                if not queues[e]:active.discard(e)
        if t%10==0:
            for e in list(edge_hist):
                if not ec[e]:edge_hist[e]*=.8
        assert max(tx)<=NODE_CAP and max(rx)<=NODE_CAP and max(ec.values(),default=0)<=EDGE_CAP
        if t<horizon:
            if gate:gate.ports(tx,rx)
            for n in range(N):port_tx[n]+=tx[n];port_rx[n]+=rx[n]
        snapshots.append(({e:len(queues[e]) for e in active},tuple(qout),tuple(qin),tuple(cpu_pending),dict(edge_hist),tuple(cpu_hist)))
    assert completed==total and all(done) and not active and not transit and all(not q for q in cpuq) and not any(cpu_pending) and not any(reserved.values()),(seed,model,policy,profile,t,completed,total)
    assert sent==delivered and cpu_used==16*total and sum(bal)+fees+ops==sum(initial) and digest(bal,outcomes,fees,ops,vol)==expected
    region_cpu=[sum(cpu_busy[n] for n in ns) for ns in GROUPS]
    extra=gate.metrics(mob) if gate else dict(gated_pair_epochs=0,gate_reasons='',return_requests=0,estimated_net_gain=0.,original_mobile_edges=0,gate_log='')
    return dict(**extra,seed=seed,model=model,profile=profile,policy=policy,offered=total,completed_cut=completed_cut,success_cut=success_cut,completion_pct=100*completed_cut/total,success_tps=success_cut/(horizon*TICK_MS/1000),decision_tps=completed_cut/(horizon*TICK_MS/1000),completed=completed,success=success,rejected=total-success,p95_ms=p95(lat)*TICK_MS,mean_ms=statistics.mean(lat)*TICK_MS,drain_ms=max(0,t-horizon)*TICK_MS,hop_kb_tx=hop_sends/total,network_messages=sent,detour_pct=100*detours/max(1,sent),multipath_pair_pct=100*sum(len(v)>1 for v in route_choices.values())/max(1,len(route_choices)),peak_network=peak_net,peak_cpu_tasks=peak_cpu,cpu_units=cpu_used,cpu_util_cut=100*cpu_cutoff/(N*CPU*horizon),cpu_jain=jain(cpu_busy),region_cpu_jain=jain(region_cpu),port_jain=jain([a+b for a,b in zip(port_tx,port_rx)]),remote_pre_pct=100*remote_pre/total,other_region_pre_pct=100*other_region_pre/total,rewire_requests=rewire_requests,rewire_done=rewire_done,topology_updates=topology_updates,min_routable_edges=min_edges,max_routable_edges=max_edges,link_events=repr(events),initial_supply_units=sum(initial),final_wallet_units=sum(bal),commission_units=fees,ops_units=ops,gross_volume_units=vol,state_hash=expected,oracle_match=True,runtime_s=round(time.perf_counter()-start,6))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);ap.add_argument('--models',nargs='+',default=list(MODELS));ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--policies',nargs='+',default=list(POLICIES));ap.add_argument('--workers',type=int,default=4);ap.add_argument('--out',type=Path,default=Path('results.csv'));a=ap.parse_args()
    jobs=list(itertools.product(a.seeds,a.models,a.policies,a.profiles))
    with ProcessPoolExecutor(max_workers=a.workers) as pool,a.out.open('w') as f:
        fut={pool.submit(run,*job):job for job in jobs};writer=None
        for future in as_completed(fut):
            r=future.result()
            if writer is None:writer=csv.DictWriter(f,fieldnames=r);writer.writeheader()
            writer.writerow(r);f.flush();print(r['seed'],r['model'],r['profile'],r['policy'],round(r['completion_pct'],2),r['p95_ms'],r['rewire_done'],r['runtime_s'],flush=True)
if __name__=='__main__':main()
