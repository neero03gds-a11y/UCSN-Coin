#!/usr/bin/env python3
"""Exploratory system-payment transport reservation on the exact I01/I05 engine.
This is NOT T05.3 certificate/consensus integration. Keep the existing T04.1
serial reference and oracle, I05 CPU charging and P9 audit. No source mutation:
build a private temporary engine from version-controlled inputs.
"""
import argparse
import csv
import itertools
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent

def patch(source, old, new):
    assert source.count(old) == 1, (old, source.count(old))
    return source.replace(old, new)

def build(work):
    shutil.copytree(BASE / "I01_R2_DAG2_integrated/engine", work / "engine")
    for folder, name in (
        ("I05_cpu_budget", "build_budget.py"),
        ("I05_cpu_budget", "run_budget.py"),
        ("I02_cpu_selection", "fast_selection.py"),
        ("I04_1_exact_P9", "exact_rank.py"),
    ):
        shutil.copyfile(BASE / folder / name, work / name)
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(work))
    from build_budget import build as budget_build
    budget_build(work)
    lp=work/"engine/ledger_stage.py"
    ls=lp.read_text()
    ls=patch(ls,"from collections import defaultdict, deque, Counter","from collections import defaultdict, deque, Counter\nfrom dataclasses import replace")
    ls=patch(ls,"        self.mode=mode;self.seed=seed;self.txs=txs;self.send=send","        self.mode=mode;self.seed=seed;self.txs=txs;self.send=send\n        self.local_maps=None;self.map_data={}")
    ls=patch(ls,"        b=make_block(self.blocks,t*TICK_MS/1000,coord,parents,tx,nonce);new_mask(self.blocks,self.masks,parents,b.id);self.blocks.append(b)", """        payload=self.local_maps.payloads[n] if self.local_maps is not None else b''
        if payload:nonce=int.from_bytes(hashlib.sha256(nonce.to_bytes(32,'big')+payload).digest(),'big')
        b=make_block(self.blocks,t*TICK_MS/1000,coord,parents,tx,nonce)
        if payload:
            self.map_data[b.id]=payload
            b=replace(b,size=b.size+len(payload))
        new_mask(self.blocks,self.masks,parents,b.id);self.blocks.append(b)""")
    ls=patch(ls,"            self.accepted[n].add(i);self.accept_times[i][n]=t","""            if self.local_maps is not None:
                payload=self.map_data[i]
                original=int.from_bytes(hashlib.sha256(repr((self.seed,self.roots[i],self.born[i],tuple(self.txs[j] for j in b.tx),b.tx)).encode()).digest(),'big')
                assert self.nonces[i]==int.from_bytes(hashlib.sha256(original.to_bytes(32,'big')+payload).digest(),'big')
                self.local_maps.learn(n,payload)
            self.accepted[n].add(i);self.accept_times[i][n]=t""")
    compile(ls,str(lp),"exec");lp.write_text(ls)
    file = work / "engine/integrated_sim.py"
    source = file.read_text()
    source = patch(source, "def run(seed,model,policy,profile,ledger_mode=", """SYSTEM_SLOTS=0
SYSTEM_PATHS=0
LOGICAL_DYNAMIC=-1
THREE_MODE=0
from three_modes import Modes, ClassQueue, serve_classes, packet_class, LocalMaps, NAMES

def mixed_workload(seed, initial, txs):
    rng=random.Random(seed+852731)
    initial=initial[:]
    for r in range(8):
        initial[r*PER]=5000*10000
    records=[]; intents=[]
    for born,s,d,a,f,u,o in txs:
        intent=rng.choices(('immediate','scheduled','system','adaptive'),(35,20,20,25))[0]
        if d%PER==0:d+=1
        if intent=='system':
            s=(s//PER)*PER
            a=max(10000,a//6);f=u=0
        else:
            if s%PER==0:s+=1
            if s==d:d=(d//PER)*PER+1+(d%PER)%(PER-1)
        assert s!=d and (intent!='system' or f==u==0)
        records.append((born,s,d,a,f,u,o));intents.append(intent)
    return initial,records,intents

def run(seed,model,policy,profile,ledger_mode=""")
    source = patch(source, "initial,txs,rate=workload(seed,profile);ref=reference(initial,txs)", """initial,txs,rate=workload(seed,profile);initial,txs,intents=mixed_workload(seed,initial,txs);ref=reference(initial,txs)""")
    source = patch(source, "state_complete_t=None", """state_complete_t=None
    completion_ticks={};system_hops=reserved_hops=alternate_routes=no_disjoint=0
    baseline_cpu=Counter();class_served=Counter();class_borrowed=Counter()
    map_engine=LocalMaps(base,COORD) if THREE_MODE in (2,3) else None
    if map_engine is not None:chain.local_maps=map_engine
    mode_router=Modes(base,COORD,map_engine)
    if THREE_MODE:queues=defaultdict(lambda:ClassQueue(lambda pkt:packet_class(pkt,intents,PHASE_BASE)))
    def system_packet(pkt):
        j,phase,_,_=pkt
        return phase<PHASE_BASE and intents[j]=='system'
    def intent_metrics():
        out=dict(system_slots=SYSTEM_SLOTS,system_paths=SYSTEM_PATHS,system_hops=system_hops,
                 reserved_hops=reserved_hops,system_alternate_routes=alternate_routes,
                 system_no_disjoint=no_disjoint)
        for intent,deadline in (('immediate',25),('scheduled',60),('system',120),('adaptive',80)):
            ids=[j for j,v in enumerate(intents) if v==intent]
            ok=[j for j in ids if outcomes[j]]
            delays=[completion_ticks[j]-txs[j][0] for j in ok]
            out[intent+'_requests']=len(ids);out[intent+'_success']=len(ok)
            out[intent+'_on_time']=sum(v<=deadline for v in delays)
            out[intent+'_p95_ms']=p95(delays)*TICK_MS if delays else -1
        out.update(three_mode=THREE_MODE,**mode_router.report())
        out.update(map_payload_bytes=sum(map(len,chain.map_data.values())),map_blocks=len(chain.map_data),baseline_route_cpu_ns=sum(baseline_cpu.values()))
        for c,name in enumerate(NAMES):
            out[name+"_served_hops"]=class_served[c];out[name+"_borrowed_hops"]=class_borrowed[c]
        return out""")
    source = patch(source, "nonlocal sent,detours", "nonlocal sent,detours,alternate_routes,no_disjoint")
    source = patch(source, "ps=paths[s,d];offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps);p=min(ps[offset:]+ps[:offset],key=route_cost)", """if THREE_MODE:
            cls=packet_class((j,phase,(),0),intents,PHASE_BASE)
            p=mode_router.pick(s,d,g,paths,route_cost,t,cls,j,phase,THREE_MODE==3)
        else:
            started_cpu=time.process_time_ns()
            ps=paths[s,d];offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps);p=min(ps[offset:]+ps[:offset],key=route_cost)
            baseline_cpu['all']+=time.process_time_ns()-started_cpu""")
    source = patch(source,"sent+=1;detours+=len(p)>len(ps[0]);","sent+=1;detours+=len(p)>len(paths[s,d][0]);")
    source = patch(source, "outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born)", "outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born);completion_ticks[j]=t")
    start = source.index("        for _ in range(EDGE_CAP):\n            for e in order:")
    end = source.index("        if t%10==0:", start)
    old = source[start:end]
    assert "chain.hop_packets+=1" in old and "gate.observe(e,p,t-enqueued)" in old
    source = source[:start] + """        if THREE_MODE:
            def dispatch_hop(e,item,c):
                nonlocal hop_sends,system_hops
                (j,phase,p,h),enqueued=item;a,b=e
                qout[a]-=1;qin[b]-=1;hop_sends+=1;reserved[e]-=1
                system_hops+=c==1
                if c==2:chain.hop_packets+=1
                assert reserved[e]>=0 and (g.has_edge(*e) or (pending and ue(*e)==pending[0]))
                if gate:gate.observe(e,p,t-enqueued)
                edge_hist[e]=(1-ALPHA)*edge_hist[e]+ALPHA*(t-enqueued);nxt=h+1;transit.append((p[nxt] if nxt<len(p) else None,(j,phase,p,nxt)))
                if not queues[e]:active.discard(e)
            tx,rx,ec,served,borrowed=serve_classes(queues,order,NODE_CAP,EDGE_CAP,t,dispatch_hop)
            tx+= [0]*(N-len(tx));rx+= [0]*(N-len(rx))
            class_served.update(served);class_borrowed.update(borrowed)
        else:
            # Reserve at most SYSTEM_SLOTS of each node's existing ingress/egress
            # budget, never extra link/port capacity. Idle slots remain borrowable.
            # Ordinary pass retains FIFO; system pass extracts the earliest system
            # packet, preserving order of all other queued packets.
            for reserve_pass, rounds in ((True,SYSTEM_SLOTS),(False,EDGE_CAP)):
                for _ in range(rounds):
                    for e in order:
                        if not queues[e]:continue
                        a,b=e
                        if ec[e]>=EDGE_CAP or tx[a]>=NODE_CAP or rx[b]>=NODE_CAP:continue
                        index=0
                        if reserve_pass:
                            if tx[a]>=SYSTEM_SLOTS or rx[b]>=SYSTEM_SLOTS:continue
                            index=next((i for i,(pkt,_) in enumerate(queues[e]) if system_packet(pkt)),-1)
                            if index<0:continue
                        queues[e].rotate(-index)
                        (j,phase,p,h),enqueued=queues[e].popleft()
                        queues[e].rotate(index)
                        qout[a]-=1;qin[b]-=1;tx[a]+=1;rx[b]+=1;ec[e]+=1;hop_sends+=1;reserved[e]-=1
                        if reserve_pass:reserved_hops+=1
                        if system_packet((j,phase,p,h)):system_hops+=1
                        if phase>=PHASE_BASE:chain.hop_packets+=1
                        assert reserved[e]>=0 and (g.has_edge(*e) or (pending and ue(*e)==pending[0]))
                        if gate:gate.observe(e,p,t-enqueued)
                        edge_hist[e]=(1-ALPHA)*edge_hist[e]+ALPHA*(t-enqueued);nxt=h+1;transit.append((p[nxt] if nxt<len(p) else None,(j,phase,p,nxt)))
                        if not queues[e]:active.discard(e)
""" + source[end:]
    source = patch(source, "return dict(**ledger_metrics,selection_charge_msu=", "return dict(**intent_metrics(),**ledger_metrics,selection_charge_msu=")
    compile(source, str(file), "exec")
    file.write_text(source)
    from run_budget import engine_run, BASE_CPU, CPU_SCALE
    import integrated_sim as sim
    import ledger_stage as stage
    return engine_run,sim,stage,BASE_CPU,CPU_SCALE

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=HERE/"three_modes_results.csv")
    parser.add_argument("--seeds",type=int,nargs="+",default=[401,402,403])
    parser.add_argument("--profiles",nargs="+",default=["local75","hotspot","corridor"])
    parser.add_argument("--ticks",type=int,default=180)
    parser.add_argument("--repeat",action="store_true")
    args=parser.parse_args()
    assert 0<args.ticks<=180
    args.out.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=args.ticks
        stage.FLUSH_TICKS=40
        charge=round(.50*base_cpu*scale/10)
        for seed,profile in itertools.product(args.seeds,args.profiles):
            reference=None
            for mode in range(4):
                sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=mode
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                state=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
                if reference is None:reference=state
                assert state==reference
                assert result["map_blocks"]==(result["blocks"] if mode in (2,3) else 0)
                if mode:
                    assert sum(result[c+"_route_messages"] for c in ("user","system","block"))==result["network_messages"]
                    assert sum(result[c+"_served_hops"] for c in ("user","system","block"))==result["network_messages"]*0+round(result["hop_kb_tx"]*result["offered"])
                    assert result["block_chosen_hops"]==result["block_route_messages"]
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","three_mode","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","system_on_time","system_requests","hop_kb_tx","success","blocks","block_origin_fragments","ledger_messages","map_payload_bytes","map_blocks","map_attempts","map_success","map_fallback","system_crossover","user_candidate_search","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns","user_route_messages","system_route_messages","block_route_messages","user_chosen_hops","system_chosen_hops","block_chosen_hops","user_borrowed_hops","system_borrowed_hops","block_borrowed_hops","state_hash","repeat_verified")
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated three-mode configurations",flush=True)
if __name__=="__main__":
    main()
