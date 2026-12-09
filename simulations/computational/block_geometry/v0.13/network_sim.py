#!/usr/bin/env python3
"""Exploratory event-driven network + deterministic post-drain settlement.
Not Bitcoin/Kaspa implementations or a safe finality protocol. No real PoW.
"""
import argparse,csv,hashlib,heapq,itertools,math,random,time
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
from ucsn_geometry_sim import D2,D3,add

@dataclass(frozen=True)
class Block:
    id:int; t:float; coord:tuple; parents:tuple; depth:int; tx:tuple; h:bytes; size:int

def make_block(blocks,t,coord,parents,tx,nonce):
    depth=max((blocks[p].depth for p in parents),default=-1)+1
    raw=repr((coord,tuple(tx),nonce)).encode()+b''.join(sorted(blocks[p].h for p in parents))
    return Block(len(blocks),t,coord,tuple(parents),depth,tuple(tx),hashlib.sha256(raw).digest(),80+32*max(0,len(parents)-1)+8*len(coord)+250*len(tx))

@lru_cache(maxsize=100000)
def neighbors(p):
    return tuple(add(p,d) for d in (D2 if len(p)==2 else D3))

def settle(model,known,blocks):
    """Parent-before-child rank; geometric occupancy winner is lowest rank/hash.
    Rejected-parent descendants cannot be reattached. No online finality claimed."""
    accepted=set(); coords={}; collision=dependency=0
    order=sorted(known,key=lambda i:(blocks[i].depth,blocks[i].h))
    for i in order:
        b=blocks[i]
        if any(p not in accepted for p in b.parents): dependency+=1; continue
        if model in ('2D','3D') and b.coord in coords: collision+=1; continue
        accepted.add(i)
        if model in ('2D','3D'): coords[b.coord]=i
    if model=='linear':
        head=max(accepted,key=lambda i:(blocks[i].depth,blocks[i].h)); chain=set()
        while True:
            chain.add(head)
            if not blocks[head].parents: break
            head=blocks[head].parents[0]
        accepted=chain
    return accepted,coords,collision,dependency

def frontier(coords,blocks):
    # Empty site is eligible iff it neighbors an ACTUAL hash-linked pair.
    possible={}
    for p,i in coords.items():
        for q in neighbors(p):
            if q not in coords: possible.setdefault(q,[]).append(i)
    eligible={}
    for q,ids in possible.items():
        s=set(ids)
        if any(p in s for i in ids for p in blocks[i].parents): eligible[q]=tuple(sorted(ids))
    return eligible

def ledger(order,blocks):
    """One pre-funded unit per input ID; apply at most once (retry/duplicate).
    No general account balances, signatures, or transaction P2P gossip."""
    spent={}; duplicate=0
    for i in order:
        for tx in blocks[i].tx:
            if tx in spent: duplicate+=1
            else: spent[tx]=i
    return spent,duplicate

def p95(xs):
    return sorted(xs)[math.ceil(.95*len(xs))-1] if xs else 0

def run(model,scenario,seed,attempts=240,n=12,policy="fifo",position_policy="uniform",guard=0.0):
    rate,delay,bw,txrate=(4,.020,5e6,60) if scenario=='low' else (20,.150,1e6,300)
    cap=20; rng=random.Random(seed); network=[set() for _ in range(n)]
    for i in range(n):
        for j in ((i+1)%n,(i+2)%n): network[i].add(j); network[j].add(i)
    # Same connected graph and proposal opportunities across models for each seed.
    links={(i,j):delay*(.5+rng.random()) for i in range(n) for j in sorted(network[i])}
    proposals=[]; t=0
    for _ in range(attempts):
        t+=rng.expovariate(rate); proposals.append((t,rng.randrange(n),rng.getrandbits(64),rng.random()))
    horizon=t; dim=2 if model=='2D' else 3 if model=='3D' else 0
    blocks=[]; blocks.append(make_block(blocks,0,(0,)*dim,(),(),0))
    blocks.append(make_block(blocks,0,(D2 if dim==2 else D3)[0] if dim else (), (0,),(),1))
    seen=[{0,1} for _ in range(n)]; arrivals=[{0:0,1:0} for _ in range(n)]
    prior=[{0,1} for _ in range(n)]; rollback=peak_rollback=0
    queue=[]; serial=0; busy={}; sent=0; missing=0; references=0; elapsed=time.perf_counter()
    def push(t,kind,node,data,src=-1):
        nonlocal serial
        serial+=1; heapq.heappush(queue,(t,serial,kind,node,data,src))
    def receive(t,node,i,src):
        nonlocal sent,missing
        if i in seen[node]: return
        b=blocks[i]; missing+=int(any(p not in seen[node] for p in b.parents))
        seen[node].add(i); arrivals[node][i]=t
        for j in sorted(network[node]):
            if j==src: continue
            link=(node,j); finish=max(t,busy.get(link,0))+b.size*8/bw; busy[link]=finish
            push(finish+links[link],'delivery',j,i,node); sent+=b.size
    for t,node,nonce,u in proposals: push(t,'proposal',node,(nonce,u))
    while queue:
        t,_,kind,node,data,src=heapq.heappop(queue)
        if kind=='delivery': receive(t,node,data,src); continue
        nonce,u=data; accepted,coords,_,_=settle(model,seen[node],blocks)
        removed=len(prior[node]-accepted); rollback+=removed; peak_rollback=max(peak_rollback,removed); prior[node]=accepted
        order=sorted(accepted,key=lambda i:(blocks[i].depth,blocks[i].h)); spent,_=ledger(order,blocks)
        coord=()
        if model=='linear': parents=(order[-1],)
        elif model.startswith('dag'):
            limit=int(model[3:]); used={p for i in accepted for p in blocks[i].parents}
            newest=order[::-1]; tips=[i for i in newest if i not in used]; other=[i for i in newest if i in used]
            parents=tuple((tips+other)[:limit])
        else:
            f=frontier(coords,blocks)
            if not f: raise RuntimeError('No valid triangle frontier')
            options=sorted(f)
            if guard:
                mature=[q for q in options if all(t-blocks[p].t>=guard for p in f[q])]
                if mature: options=mature
            if position_policy=="bucket":
                own=[q for q in options if int.from_bytes(hashlib.sha256(repr(q).encode()).digest()[:8],"big")%n==node]
                if own: options=own
            coord=options[int(u*len(options))]; parents=f[coord]
            assert all(blocks[p].coord in neighbors(coord) for p in parents)
            assert any(q in parents for p in parents for q in blocks[p].parents)
        available=math.floor(t*txrate); tx=[]
        if policy=="stripe":
            first=node+1
            preferred=range(first,available+1,n)
            candidates=itertools.chain(preferred,(j for j in range(1,available+1) if (j-1)%n!=node))
        else: candidates=range(1,available+1)
        for j in candidates:
            if j not in spent: tx.append(j)
            if len(tx)==cap: break
        b=make_block(blocks,t,coord,parents,tx,nonce); blocks.append(b); references+=len(parents)
        receive(t,node,b.id,-1)
    assert all(len(s)==len(blocks) for s in seen)
    final,_,collision,dependency=settle(model,seen[0],blocks)
    order=sorted(final,key=lambda i:(blocks[i].depth,blocks[i].h)); spent,duplicates=ledger(order,blocks)
    # Independently replay each peer's local complete view; agreement after drain only.
    state=lambda ids: hashlib.sha256(repr(sorted(ledger(sorted(ids,key=lambda i:(blocks[i].depth,blocks[i].h)),blocks)[0])).encode()).hexdigest()
    state_hash=state(final); assert all(settle(model,s,blocks)[0]==final for s in seen)
    assert all(state(settle(model,s,blocks)[0])==state_hash for s in seen)
    assert all(0<j<=math.floor(blocks[i].t*txrate) for j,i in spent.items())
    if dim:
        assert len({blocks[i].coord for i in final})==len(final)
        assert all(any(q in blocks[i].parents for p in blocks[i].parents for q in blocks[p].parents) for i in final if i>=2)
    for node in range(n):
        removed=len(prior[node]-final); rollback+=removed; peak_rollback=max(peak_rollback,removed)
    assert len(spent)<=math.floor(horizon*txrate)
    incl=[blocks[i].t-j/txrate for j,i in spent.items()]
    prop=[max(a[i] for a in arrivals)-blocks[i].t for i in range(2,len(blocks))]
    accepted=len(final)-2; storage=sum(blocks[i].size for i in final if i>=2)
    return dict(model=model,scenario=scenario,policy=policy,position_policy=position_policy,guard_s=guard,seed=seed,peers=n,attempts=attempts,horizon_s=round(horizon,6),drain_s=round(t-horizon,6),offered_tx=math.floor(horizon*txrate),accepted_blocks=accepted,acceptance=accepted/attempts,collision=collision,dependency_rejected=dependency,unique_tx=len(spent),duplicate_tx=duplicates,tx_per_s=len(spent)/horizon,inclusion_p95_s=p95(incl),propagation_p95_s=p95(prop),network_bytes=sent,bytes_per_unique_tx=sent/max(1,len(spent)),storage_bytes=storage,mean_parents=references/attempts,missing_parent_arrivals=missing,rollback_removals=rollback,peak_local_rollback=peak_rollback,state_hash=state_hash,runtime_s=round(time.perf_counter()-elapsed,6))

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path,default=Path('network_results.csv')); p.add_argument('--attempts',type=int,default=240); p.add_argument('--seeds',type=int,default=3); p.add_argument("--peers",type=int,default=12); p.add_argument("--policies",nargs="+",choices=["fifo","stripe"],default=["fifo","stripe"]); p.add_argument("--scenarios",nargs="+",choices=["low","high"],default=["low","high"]); a=p.parse_args()
    rows=[]
    for scenario in a.scenarios:
        for policy in a.policies:
            for seed in range(a.seeds):
                for m in ['linear','dag3','dag6','2D','3D']:
                    r=run(m,scenario,seed,a.attempts,a.peers,policy); rows.append(r); print(scenario,policy,seed,m,round(r['acceptance'],3),round(r['tx_per_s'],2),flush=True)
    with a.csv.open('w',newline='') as f: wr=csv.DictWriter(f,fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
