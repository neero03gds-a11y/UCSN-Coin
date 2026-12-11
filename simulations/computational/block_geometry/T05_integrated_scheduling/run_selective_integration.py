#!/usr/bin/env python3
"""Selective USER routing MLP activation; identical N-SN parent and growth policies."""
import argparse,importlib,json,math,tempfile
from pathlib import Path
from run_open_neural_modes import OPEN_FIELDS,validate as validate_open
from run_cost_time_integration import build as build_cost
from run_neural_overlay_integration import EXTRA_FIELDS
from run_three_modes import patch
from run_three_system_parity import identity,PARITY,METRICS
from neural_parents import NeuralParents
from spacetime_parents import SpaceTimeParents
from cost_time_objective import Prices,Resources,Objective,pareto

CANDIDATES=("nsn_always","nsn_off","nsn_remote","nsn_adaptive")
SCOPE_FIELDS=("local_on","local_off","remote_on","remote_off","inferences","feedback","scope_feedback_ns")
COST_FIELDS=("cost_mode","time_weight","all_edge_ticks","extra_edge_ticks",
             "cost_growth_retired","cost_growth_blocked_retire","cost_growth_proposals_scored",
             "cost_growth_edge_ticks","cost_growth_setups","cost_growth_epochs",
             "user_evaluated","user_pruned","system_evaluated","system_pruned","block_evaluated","block_pruned",
             "interval_8","interval_16","interval_32","interval_64","fallback_routes",
             "successful_payment_p95_ms","helper_cost_choices","helper_cost_ns","helper_charge","helper_jobs")

def build(work):
    engine,sim,stage,base_cpu,scale=build_cost(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("COST_MODE=0","COST_MODE=0\nSCOPE_MODE='always'\nfrom neural_selective import SelectiveModes")
    rep("RegulatedModes(base,COORD,seed,queues,qout,edge_hist,learn=COST_MODE==1,time_weight=TIME_WEIGHT)",
        "SelectiveModes(base,COORD,seed,queues,qout,edge_hist,learn=True,time_weight=TIME_WEIGHT,scope=SCOPE_MODE)")
    rep("            if e is None:delivered+=1;receive(pkt[0],pkt[1])",
        """            if e is None:
                if COST_MODE:mode_router.delivered(pkt,t)
                delivered+=1;receive(pkt[0],pkt[1])""")
    rep('out.update(gate.cost_report(),**mode_router.cost_route_report(),**mode_router.regulation_report())',
        'out.update(gate.cost_report(),**mode_router.cost_route_report(),**mode_router.regulation_report(),**mode_router.scope_report())')
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def validate(r,candidate,mode):
    # The archived add-only validator checks lifetime activations against
    # final edges. For a retirement-enabled arm first check real final edges
    # against net activations, then reuse the other unchanged invariants.
    assert r["growth_final_edges"]==268+r["growth_activated"]-r["cost_growth_retired"]
    assert r["cost_growth_retired"]<=r["growth_activated"]
    proxy=dict(r,growth_final_edges=268+r["growth_activated"])
    validate_open(proxy,candidate,mode)
    assert r["helper_jobs"]==r["helper_cost_choices"]==r["offered"]
    if r["cost_mode"]:
        assert r["cost_growth_setups"]==r["growth_activated"]
        assert r["cost_growth_edge_ticks"]==r["extra_edge_ticks"]
        assert r["helper_cost_choices"]==r["offered"]
        for name in ("user","system","block"):
            assert r[name+"_evaluated"]+r[name+"_pruned"]==r[name+"_candidate_sum"]

def measured_cost(row):
    # Explicit model prices for known counters; 256 bytes/edge is an
    # experimental metadata estimate, not actual heap usage.
    resources=Resources(hops=row["hop_kb_tx"]*row["offered"],cpu=row["cpu_units"],
             edge_ticks=row["all_edge_ticks"],setup=row["growth_activated"],
             memory_ticks=256*row["all_edge_ticks"])
    return Prices().cost(resources)/row["offered"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profile",choices=("local75","hotspot","corridor"),required=True)
    p.add_argument("--mode",type=int,choices=(0,2),required=True)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--cal-seed",type=int,default=401)
    p.add_argument("--seed",type=int,default=402)
    p.add_argument("--weight",type=float,default=.5)
    p.add_argument("--window",type=int,default=40)
    a=p.parse_args()
    assert a.cal_seed!=a.seed and 40<a.ticks<=360 and 0<a.weight<1 and a.window>0
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import run_budget
        original=run_budget.ORIGINAL
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=a.mode;sim.TIME_WEIGHT=a.weight
        def workload_hash(seed):
            initial,txs,rate=sim.workload(seed,a.profile)
            initial,txs,intents=sim.mixed_workload(seed,initial,txs)
            g,_,_=sim.topology(seed,"fcc")
            return identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        def run_one(candidate,seed,charges):
            parent,route,train,growth,system,block,helper=charges
            sim.ROUTE_CHARGE=route;sim.TRAIN_CHARGE=train;sim.GROWTH_CHARGE=growth
            sim.SYSTEM_CHARGE=system;sim.BLOCK_CHARGE=block;sim.HELPER_CHARGE=helper
            neural=candidate.startswith("nsn")
            sim.OVERLAY_MODE=2 if neural else 0
            sim.OPEN_MODE=2 if neural else 0
            sim.COST_MODE=1;sim.SCOPE_MODE=candidate.removeprefix("nsn_")
            ranker=(SpaceTimeParents(seed,sim.COORD,a.window,a.weight,learn=sim.COST_MODE==1)
                    if sim.COST_MODE else NeuralParents(seed,sim.N,learn=True) if neural else None)
            if ranker is not None:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(seed,"fcc",a.profile,"dag2" if neural else candidate,parent,audit=candidate=="r2")
            finally:run_budget.ORIGINAL=original
            if ranker is not None:
                r.update(ranker.report())
                if sim.COST_MODE:
                    assert r["st_parent_proposals"]==r["blocks"]
                    assert sum(r["st_parent_modes"].values())==r["blocks"]
                    assert (r["st_parent_updates"]>0)==(sim.COST_MODE==1)
                    assert (r["route_neural_updates"]>0)==(candidate!="nsn_off")
                    assert r["local_on"]+r["local_off"]+r["remote_on"]+r["remote_off"]==r["feedback"]==r["user_route_messages"]
                    if candidate=="nsn_off":assert r["inferences"]==0 and r["local_on"]==r["remote_on"]==0
                    if candidate=="nsn_remote":assert r["local_on"]==r["remote_off"]==0
                    if candidate=="nsn_always":assert r["local_off"]==r["remote_off"]==0
                else:assert r["nsn_proposals"]==r["blocks"] and r["nsn_updates"]>0
            validate(r,candidate,a.mode)
            row={k:r[k] for k in METRICS+EXTRA_FIELDS+OPEN_FIELDS+COST_FIELDS+SCOPE_FIELDS}
            row.update(candidate=candidate,input_hash=workload_hash(seed),ticks=a.ticks,
                       charge_ms=parent/scale*10/base_cpu,time_window_ticks=a.window)
            if ranker is not None:row.update(ranker.report())
            row.update(model_cost_per_request=measured_cost(row),
                       excluded_costs=["physical_energy","disk_io","setup_keepalive_packets","telemetry","actual_heap_memory"])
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
            r=run_one(candidate,a.cal_seed,(round(.5*base_cpu*scale/10),20,50,800,20,1,20))
            r.update(phase="calibration",cal_seed=a.cal_seed);cal.append(r);save(r)
        matched(cal)
        def charge_ms(ms):return max(1,math.ceil(ms*base_cpu*scale/10))
        costs={}
        for r in cal:
            costs[r["candidate"]]=(charge_ms(r["selection_cpu_ms_block"]),
                charge_ms((r["user_route_cpu_ns"]+r["scope_feedback_ns"])/max(1,r["overlay_route_jobs"])/1e6),
                charge_ms(r["route_neural_train_ns"]/max(1,r["overlay_train_jobs"])/1e6),
                charge_ms(r["overlay_growth_ns"]/max(1,r["overlay_growth_jobs"])/1e6),
                charge_ms(r["system_route_cpu_ns"]/max(1,r["overlay_system_jobs"])/1e6),
                charge_ms(r["block_route_cpu_ns"]/max(1,r["overlay_block_jobs"])/1e6),
                charge_ms(r["helper_cost_ns"]/max(1,r["helper_jobs"])/1e6))
        test=[]
        for candidate in reversed(CANDIDATES):
            r=run_one(candidate,a.seed,costs[candidate])
            r.update(phase="evaluation",cal_seed=a.cal_seed,calibration_charges=costs[candidate])
            test.append(r);save(r)
        matched(test)
        feasible=[dict(r,cost=r["model_cost_per_request"],delay=r["successful_payment_p95_ms"],feasible=True) for r in test]
        print("PARETO",a.profile,a.mode,a.weight,[r["candidate"] for r in pareto(feasible)],flush=True)
    print("PASS",len(rows),"selective activation configurations",flush=True)
if __name__=="__main__":main()
