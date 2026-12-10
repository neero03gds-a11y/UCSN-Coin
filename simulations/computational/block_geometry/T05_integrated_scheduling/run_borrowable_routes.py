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
    file = work / "engine/integrated_sim.py"
    source = file.read_text()
    source = patch(source, "def run(seed,model,policy,profile,ledger_mode=", """SYSTEM_SLOTS=0
SYSTEM_PATHS=0
LOGICAL_DYNAMIC=-1
from borrowable_routes import BorrowableRoutes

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
    role_router=BorrowableRoutes(max(1,LOGICAL_DYNAMIC))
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
        out.update(logical_dynamic=LOGICAL_DYNAMIC,**role_router.report())
        return out""")
    source = patch(source, "nonlocal sent,detours", "nonlocal sent,detours,alternate_routes,no_disjoint")
    source = patch(source, "p=min(ps[offset:]+ps[:offset],key=route_cost)", """p=min(ps[offset:]+ps[:offset],key=route_cost)
        if LOGICAL_DYNAMIC>=0:
            p=role_router.pick(s,d,ps,route_cost,t,phase<PHASE_BASE and intents[j]=='system',phase>=PHASE_BASE,p)
        elif SYSTEM_PATHS==2 and phase<PHASE_BASE and intents[j]=='system':
            # Different first hop is insufficient; compare undirected edge sets.
            primary=set(ue(*e) for e in p)
            alt=[q for q in ps if not primary.intersection(ue(*e) for e in q)]
            if alt:
                q=min(alt,key=route_cost)
                if (j+phase)%2 and route_cost(q)<=1.5*route_cost(p):
                    p=q;alternate_routes+=1
            else:no_disjoint+=1""")
    source = patch(source, "outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born)", "outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born);completion_ticks[j]=t")
    start = source.index("        for _ in range(EDGE_CAP):\n            for e in order:")
    end = source.index("        if t%10==0:", start)
    old = source[start:end]
    assert "chain.hop_packets+=1" in old and "gate.observe(e,p,t-enqueued)" in old
    source = source[:start] + """        # Reserve at most SYSTEM_SLOTS of each node's existing ingress/egress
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
    parser.add_argument("--out",type=Path,default=HERE/"borrowable_results.csv")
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
            for slots,dynamic in ((0,-1),(1,-1),(1,1),(1,2)):
                sim.SYSTEM_SLOTS=slots;sim.SYSTEM_PATHS=0;sim.LOGICAL_DYNAMIC=dynamic
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                state=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
                if reference is None:reference=state
                assert state==reference
                assert result["reserved_hops"]<=result["system_hops"]
                if not slots:assert result["reserved_hops"]==0
                if dynamic>=0:
                    assert result["messages"]==result["network_messages"]
                    assert result["block_unchanged"]==result["block_messages"]
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks;result["flush_ms"]=400
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","system_slots","logical_dynamic","system_on_time","system_requests","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","hop_kb_tx","system_fixed","system_dynamic","system_fallback","idle_borrow","active_borrow","user_yields","invalid_remaps","congestion_remaps","role_switches","reduced_dynamic_epochs","used_pairs","used_route_sum","used_route_max","used_multiroute_pairs","block_unchanged","block_messages","system_used_pairs","system_used_route_sum","user_used_pairs","user_used_route_sum","state_hash","repeat_verified","success","blocks")
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated borrowable-route configurations",flush=True)
if __name__=="__main__":
    main()
