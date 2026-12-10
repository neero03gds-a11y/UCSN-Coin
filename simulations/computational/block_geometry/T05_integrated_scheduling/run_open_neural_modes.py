#!/usr/bin/env python3
"""Compare bounded and open N-SN routing under the same three traffic modes."""
import argparse,importlib,json,math,tempfile
from pathlib import Path
from run_neural_overlay_integration import build as build_overlay,EXTRA_FIELDS
from run_three_modes import patch
from run_three_system_parity import identity,PARITY,METRICS
from neural_parents import NeuralParents

CANDIDATES=("r2","dag2","nsn_closed","nsn_open_routes","nsn_open")
OPEN_FIELDS=("open_mode","user_max_candidates","system_max_candidates","block_max_candidates",
             "user_more_than_8","system_more_than_8","block_more_than_8",
             "user_candidate_sum","system_candidate_sum","block_candidate_sum","block_detours",
             "overlay_system_jobs","overlay_block_jobs","overlay_system_charge","overlay_block_charge",
             "system_route_cpu_ns","block_route_cpu_ns","block_chosen_hops","block_route_messages",
             "user_route_messages","system_route_messages","max_node_degree","max_added_degree")

def build(work):
    engine,sim,stage,base_cpu,scale=build_overlay(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("OVERLAY_MODE=0","OVERLAY_MODE=0\nOPEN_MODE=0\nSYSTEM_CHARGE=20\nBLOCK_CHARGE=1\nfrom neural_open_modes import OpenPaths,OpenModes,OpenGrowthGate")
    rep("def routes(g):\n    edges,paths=candidates(g)",
        "def routes(g):\n    if OPEN_MODE:return OpenPaths(g)\n    edges,paths=candidates(g)")
    rep("return 0. if a==b else min(route_cost(p) for p in paths[a,b][:2])",
        "return 0. if a==b else min(route_cost(p) for p in (paths[a,b] if OPEN_MODE else paths[a,b][:2]))")
    rep("gate=LocalGrowthGate(mob,GROWTH_MODE) if OVERLAY_MODE==2 else GrowthGate(mob,GROWTH_MODE)",
        "gate=OpenGrowthGate(mob) if OPEN_MODE==2 else LocalGrowthGate(mob,GROWTH_MODE) if OVERLAY_MODE==2 else GrowthGate(mob,GROWTH_MODE)")
    rep("mode_router=NeuralModes(base,COORD,seed,queues,qout,edge_hist) if OVERLAY_MODE else Modes(base,COORD,map_engine)",
        "mode_router=OpenModes(base,COORD,seed,queues,qout,edge_hist) if OPEN_MODE else NeuralModes(base,COORD,seed,queues,qout,edge_hist) if OVERLAY_MODE else Modes(base,COORD,map_engine)")
    rep("assert g.number_of_edges()<=len(initial_edges)+GROWTH_MODE",
        "if OPEN_MODE!=2:assert g.number_of_edges()<=len(initial_edges)+GROWTH_MODE")
    rep("assert gate.proposed==gate.activated==len(gate.added)<=GROWTH_MODE",
        """assert gate.proposed==gate.activated==len(gate.added)
            if OPEN_MODE!=2:assert len(gate.added)<=GROWTH_MODE""")
    rep("assert overlay_cpu==overlay_counts[90]*ROUTE_CHARGE+overlay_counts[91]*TRAIN_CHARGE+overlay_counts[92]*GROWTH_CHARGE",
        "assert overlay_cpu==overlay_counts[90]*ROUTE_CHARGE+overlay_counts[91]*TRAIN_CHARGE+overlay_counts[92]*GROWTH_CHARGE+overlay_counts[93]*SYSTEM_CHARGE+overlay_counts[94]*BLOCK_CHARGE")
    rep("                   overlay_growth_ns=overlay_growth_ns)",
        """                   overlay_growth_ns=overlay_growth_ns,
                   overlay_system_jobs=overlay_counts[93],overlay_block_jobs=overlay_counts[94],
                   overlay_system_charge=SYSTEM_CHARGE,overlay_block_charge=BLOCK_CHARGE,open_mode=OPEN_MODE,
                   max_node_degree=max(dict(g.degree()).values()),
                   max_added_degree=max(Counter(n for e in gate.added for n in e).values(),default=0))
        if OPEN_MODE:out.update(mode_router.open_report())
        else:out.update({k:0 for k in ("user_max_candidates","system_max_candidates","block_max_candidates",
             "user_more_than_8","system_more_than_8","block_more_than_8",
             "user_candidate_sum","system_candidate_sum","block_candidate_sum","block_detours")})""")
    rep("""        if s!=d and packet_class((j,phase,(),0),intents,PHASE_BASE)==0:
            submit_overlay(s,90,ROUTE_CHARGE,(s,d,j,phase))
        else:send_now(s,d,j,phase)""",
        """        if s!=d:
            c=packet_class((j,phase,(),0),intents,PHASE_BASE)
            kind,work=((90,ROUTE_CHARGE),(93,SYSTEM_CHARGE),(94,BLOCK_CHARGE))[c]
            submit_overlay(s,kind,work,(s,d,j,phase))
        else:send_now(s,d,j,phase)""")
    rep("if kind in (90,91,92):overlay_cpu+=used","if kind in (90,91,92,93,94):overlay_cpu+=used")
    rep("elif kind==90:send_now(*overlay_jobs.pop(j))","elif kind in (90,93,94):send_now(*overlay_jobs.pop(j))")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def validate(r,candidate,mode):
    assert r["oracle_match"] and r["final_held_units"]==0 and r["durable_balance_match"]
    assert r["completed"]==r["offered"]
    assert r["exact_audit_count"]==(r["blocks"] if candidate=="r2" else 0)
    assert r["source_quorums"]==r["offered"]
    assert r["destination_quorums"]==r["acknowledged"]==r["success"]
    assert r["atomic_postings"]==r["outbox_rows"]==2*r["success"]
    assert r["original_edges_preserved"]==268 and r["original_fast_edges_preserved"]==16
    assert r["growth_used_edges"]<=r["growth_activated"]
    if r["open_mode"]!=2:assert r["growth_activated"]<=8 and r["max_added_degree"]<=1
    assert r["growth_final_edges"]==268+r["growth_activated"]
    assert r["protocol_cpu_units"]==r["protocol_messages"]*.25
    assert r["ledger_cpu_jobs"]==r["blocks"]
    assert abs(r["ledger_cpu_units"]-r["blocks"]*r["selection_charge_msu"]/1000)<1e-8
    assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
    assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
    assert r["block_chosen_hops"]==r["block_served_hops"]==r["ledger_hop_packets"]
    if not r["open_mode"]:assert r["block_chosen_hops"]==r["block_route_messages"]
    else:assert r["block_chosen_hops"]>=r["block_route_messages"]
    assert r["overlay_route_jobs"]==r["user_route_messages"]
    assert r["overlay_system_jobs"]==r["system_route_messages"]
    assert r["overlay_block_jobs"]==r["block_route_messages"]
    if mode:assert r["transport_rows"]==r["transport_acked"] and r["actor_restarts"]>0
    if mode==2:assert r["retry_messages"]>0 and r["dropped_sends"]>0

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profile",choices=("local75","hotspot","corridor"),required=True)
    p.add_argument("--mode",type=int,choices=(0,2),required=True)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--cal-seed",type=int,default=401)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert a.cal_seed!=a.seed and 40<a.ticks<=360
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import run_budget
        original=run_budget.ORIGINAL
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=a.mode
        def workload_hash(seed):
            initial,txs,rate=sim.workload(seed,a.profile)
            initial,txs,intents=sim.mixed_workload(seed,initial,txs)
            g,_,_=sim.topology(seed,"fcc")
            return identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        def run_one(candidate,seed,charges):
            parent,route,train,growth,system,block=charges
            sim.ROUTE_CHARGE=route;sim.TRAIN_CHARGE=train;sim.GROWTH_CHARGE=growth
            sim.SYSTEM_CHARGE=system;sim.BLOCK_CHARGE=block
            sim.OVERLAY_MODE=2 if candidate.startswith("nsn") else 0
            sim.OPEN_MODE=2 if candidate=="nsn_open" else 1 if candidate=="nsn_open_routes" else 0
            ranker=NeuralParents(seed,sim.N,learn=True) if candidate.startswith("nsn") else None
            if ranker is not None:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(seed,"fcc",a.profile,"dag2" if ranker is not None else candidate,
                         parent,audit=candidate=="r2")
            finally:run_budget.ORIGINAL=original
            if ranker is not None:
                r.update(ranker.report())
                assert r["nsn_proposals"]==r["blocks"] and r["nsn_updates"]>0
                assert r["route_neural_updates"]>0
            validate(r,candidate,a.mode)
            row={k:r[k] for k in METRICS+EXTRA_FIELDS+OPEN_FIELDS}
            row.update(candidate=candidate,input_hash=workload_hash(seed),ticks=a.ticks,
                       charge_ms=parent/scale*10/base_cpu)
            if ranker is not None:row.update(ranker.report())
            return row
        def matched(group):
            assert len(group)==len(CANDIDATES)
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert len({r["input_hash"] for r in group})==1
        def save(row):
            rows.append(row);print(json.dumps(row),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        cal=[]
        for candidate in CANDIDATES:
            r=run_one(candidate,a.cal_seed,(round(.5*base_cpu*scale/10),20,50,800,20,1))
            r.update(phase="calibration",cal_seed=a.cal_seed);cal.append(r);save(r)
        matched(cal)
        def charge_ms(ms):return max(1,math.ceil(ms*base_cpu*scale/10))
        costs={}
        for r in cal:
            costs[r["candidate"]]=(charge_ms(r["selection_cpu_ms_block"]),
                charge_ms(r["user_route_cpu_ns"]/max(1,r["overlay_route_jobs"])/1e6),
                charge_ms(r["route_neural_train_ns"]/max(1,r["overlay_train_jobs"])/1e6),
                charge_ms(r["overlay_growth_ns"]/max(1,r["overlay_growth_jobs"])/1e6),
                charge_ms(r["system_route_cpu_ns"]/max(1,r["overlay_system_jobs"])/1e6),
                charge_ms(r["block_route_cpu_ns"]/max(1,r["overlay_block_jobs"])/1e6))
        test=[]
        for candidate in reversed(CANDIDATES):
            r=run_one(candidate,a.seed,costs[candidate])
            r.update(phase="evaluation",cal_seed=a.cal_seed,calibration_charges=costs[candidate])
            test.append(r);save(r)
        matched(test)
    print("PASS",len(rows),"open three-mode overlay cases",flush=True)
if __name__=="__main__":main()
