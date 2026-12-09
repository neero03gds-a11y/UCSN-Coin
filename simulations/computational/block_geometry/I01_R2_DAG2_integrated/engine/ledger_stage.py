"""Causal local block construction after T04.1's oracle settlement.
Full modeled block payload multicast on a stable base-tree, with each branch
routed via the shared adaptive packet network. No distributed state consensus.
"""
from collections import defaultdict, deque, Counter
from functools import lru_cache
import hashlib, math, random, time, statistics
import networkx as nx
from adaptive_sim import initial_blocks
from network_sim import make_block
from planning_sim import H
from relaxed_links import relaxed_frontier, spatial_pair, validate as validate_relaxed
from selection_links import init_masks, new_mask, choose_coverage
from temporal_links import graph_metrics
from t01_multipath import N, TICK_MS, PACKET_BYTES, p95

MAX_TX=40; FLUSH_TICKS=40; WINDOW=30.; PHASE_BASE=1000; STRIDE=32

def phase_for(node,frag):return PHASE_BASE+node*STRIDE+frag

def decode(phase):return divmod(phase-PHASE_BASE,STRIDE)

class Ledger:
    def __init__(self,mode,seed,base,txs,send):
        assert mode in ('r2','dag2')
        self.mode=mode;self.seed=seed;self.txs=txs;self.send=send
        self.blocks=list(initial_blocks('3D' if mode=='r2' else 'dag2'));self.initial=len(self.blocks)
        self.masks=init_masks(self.blocks);self.accepted=[set(range(self.initial)) for _ in range(N)]
        self.full=[set(range(self.initial)) for _ in range(N)];self.wait=[defaultdict(set) for _ in range(N)]
        self.fragments=[defaultdict(set) for _ in range(N)];self.pending=[deque() for _ in range(N)]
        self.accept_times=defaultdict(dict);self.born={};self.first={};self.all_time={};self.success_times={};self.geo={};self.temp={};self.nonces={};self.roots={}
        self.selection_cpu=0.;self.source_trees=[];self.hop_packets=0;self.block_messages=0;self.block_fragments=0;self.max_pending=0;self.missing_on_full=0
        for s in range(N):
            tree=nx.bfs_tree(base,s,sort_neighbors=sorted);self.source_trees.append([tuple(sorted(tree.successors(n))) for n in range(N)])
        self.rng=[random.Random(seed*100003+n*7919) for n in range(N)]
    def settled(self,j,t):
        assert j not in self.success_times
        self.success_times[j]=t;self.pending[self.txs[j][6]].append(j)
    def select(self,n,t):
        accepted=self.accepted[n];blocks=self.blocks;coord=();geom=();temp=()
        if self.mode=='r2':
            coords={blocks[k].coord:k for k in sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h),reverse=True)}
            f=relaxed_frontier(accepted,coords,blocks);options=sorted(f)
            if not options:return None
            mine=[q for q in options if H(q)%N==n]
            if mine:options=mine
            coord=self.rng[n].choice(options)
            geom=spatial_pair('3D_relax2',blocks,self.masks,accepted,coord,f[coord]);assert len(geom)==2
            temp,_=choose_coverage(blocks,self.masks,accepted,coord,geom,t*TICK_MS/1000,self.initial,WINDOW)
            parents=tuple(sorted(geom+temp))
        else:
            used={p for k in accepted for p in blocks[k].parents};newest=sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h),reverse=True)
            parents=tuple(([k for k in newest if k not in used]+[k for k in newest if k in used])[:2])
        assert set(parents)<=accepted and len(set(parents))==len(parents) and 2<=len(parents)<=3
        return coord,parents,geom,temp
    def propose(self,t,flush):
        self.max_pending=max(self.max_pending,sum(map(len,self.pending)))
        for n in range(N):
            q=self.pending[n]
            if not q or (len(q)<MAX_TX and not flush and t-self.success_times[q[0]]<FLUSH_TICKS):continue
            start=time.process_time();chosen=self.select(n,t);self.selection_cpu+=time.process_time()-start
            if chosen is None:continue
            coord,parents,geom,temp=chosen;tx=tuple(q.popleft() for _ in range(min(MAX_TX,len(q))))
            # Bind the original transaction records to the inherited hash constructor.
            nonce=int.from_bytes(hashlib.sha256(repr((self.seed,n,t,tuple(self.txs[j] for j in tx),tx)).encode()).digest(),'big')
            b=make_block(self.blocks,t*TICK_MS/1000,coord,parents,tx,nonce);new_mask(self.blocks,self.masks,parents,b.id);self.blocks.append(b)
            self.roots[b.id]=n;self.nonces[b.id]=nonce;self.born[b.id]=t;self.geo[b.id]=geom;self.temp[b.id]=temp
            for j in tx:assert j not in self.first;self.first[j]=t
            self.full[n].add(b.id);self._accept(n,b.id,t)
            count=math.ceil(b.size/PACKET_BYTES);assert count<STRIDE
            self.block_fragments+=count
            for child in self.source_trees[n][n]:
                for frag in range(count):self.send(n,child,b.id,phase_for(child,frag))
    def receive(self,k,phase,t):
        n,frag=decode(phase);b=self.blocks[k];count=math.ceil(b.size/PACKET_BYTES)
        assert 0<=frag<count and frag not in self.fragments[n][k]
        self.fragments[n][k].add(frag)
        for child in self.source_trees[self.roots[k]][n]:self.send(n,child,k,phase_for(child,frag))
        if len(self.fragments[n][k])==count:
            del self.fragments[n][k];assert k not in self.full[n];self.full[n].add(k)
            missing=set(b.parents)-self.accepted[n]
            if missing:
                self.missing_on_full+=1
                for p in missing:self.wait[n][p].add(k)
            else:self._accept(n,k,t)
    def _accept(self,n,k,t):
        todo=[k]
        while todo:
            i=todo.pop();b=self.blocks[i]
            if i in self.accepted[n] or not set(b.parents)<=self.accepted[n]:continue
            assert i in self.full[n]
            # Model validates a hash against the serialized original workload, not real wire bytes/signatures.
            check=make_block(self.blocks,b.t,b.coord,b.parents,b.tx,self.nonces[i]);assert check.h==b.h
            self.accepted[n].add(i);self.accept_times[i][n]=t
            if len(self.accept_times[i])==N:self.all_time[i]=t
            todo.extend(sorted(self.wait[n].pop(i,set())))
    def finished(self):
        return not any(self.pending) and len(self.all_time)==len(self.blocks)-self.initial
    def metrics(self,horizon,t,success):
        assert self.finished() and len(self.first)==success==len(self.success_times)
        assert all(len(s)==len(self.blocks) for s in self.accepted)
        assert all(not w for w in self.wait) and all(not f for f in self.fragments)
        assert self.block_messages==self.block_fragments*(N-1)
        if self.mode=='r2':validate_relaxed('3D_relax2',self.blocks,self.geo,self.temp,self.initial,WINDOW)
        else:assert all(len(b.parents)==2 for b in self.blocks[self.initial:])
        new=self.blocks[self.initial:];gm=graph_metrics(self.blocks,set(range(len(self.blocks))),self.initial,self.seed)
        exact=sum((self.masks[b.id]>>self.initial).bit_count()-1 for b in new)/max(1,len(new)*(len(new)-1)/2)
        tx_all={j:self.all_time[b.id] for b in new for j in b.tx};assert set(tx_all)==set(self.success_times)
        assert all(self.success_times[j]<=self.first[j]<=tx_all[j] for j in tx_all)
        return dict(ledger=self.mode,blocks=len(new),mean_block_tx=success/max(1,len(new)),mean_parents=statistics.mean(len(b.parents) for b in new),block_payload_bytes=sum(b.size for b in new),block_origin_fragments=self.block_fragments,ledger_messages=self.block_messages,ledger_hop_packets=self.hop_packets,ledger_missing_parent_arrivals=self.missing_on_full,selection_cpu_ms_block=self.selection_cpu*1000/max(1,len(new)),ledger_peak_pending=self.max_pending,ledger_created_cut=sum(v<horizon for v in self.first.values()),ledger_all_cut=sum(v<=horizon for v in tx_all.values()),ledger_created_tps=sum(v<horizon for v in self.first.values())/(horizon*TICK_MS/1000),ledger_all_tps=sum(v<=horizon for v in tx_all.values())/(horizon*TICK_MS/1000),ledger_p95_creation_ms=p95([(self.first[j]-self.txs[j][0])*TICK_MS for j in tx_all]),ledger_p95_all_ms=p95([(tx_all[j]-self.txs[j][0])*TICK_MS for j in tx_all]),ledger_p95_propagation_ms=p95([(self.all_time[b.id]-self.born[b.id])*TICK_MS for b in new]),ledger_drain_ms=max(0,t-horizon)*TICK_MS,exact_directed_reach=exact,**gm)
