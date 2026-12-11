#!/usr/bin/env python3
"""Stage 6: common H0/H2 integrated cost-time comparison.

R2/DAG2/previous NSN_OPEN are controls. NSN_COST adds safe extra-edge
retirement, adaptive spatial/temporal parent proposals, exact route
pruning and pressure-aware learning. The OFF arm has the same options
with no neural inference/training. Financial engine is unchanged.
"""
import argparse,importlib,json,math,tempfile
from pathlib import Path
from run_open_neural_modes import build as build_open,OPEN_FIELDS,validate as validate_open
from run_neural_overlay_integration import EXTRA_FIELDS
from run_three_modes import patch
from run_three_system_parity import identity,PARITY,METRICS
from neural_parents import NeuralParents
from spacetime_parents import SpaceTimeParents
from cost_time_objective import Prices,Resources,Objective,pareto

CANDIDATES=("r2","dag2","nsn_open","nsn_cost_off","nsn_cost")
COST_FIELDS=("cost_mode","time_weight","all_edge_ticks","extra_edge_ticks",
             "cost_growth_retired","cost_growth_blocked_retire","cost_growth_proposals_scored",
             "cost_growth_edge_ticks","cost_growth_setups","cost_growth_epochs",
             "user_evaluated","user_pruned","system_evaluated","system_pruned","block_evaluated","block_pruned",
             "interval_8","interval_16","interval_32","interval_64","fallback_routes",
             "successful_payment_p95_ms","helper_cost_choices","helper_cost_ns","helper_charge","helper_jobs")

def build(work):
    engine,sim,stage,base_cpu,scale=build_open(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("OPEN_MODE=0","OPEN_MODE=0\nCOST_MODE=0\nTIME_WEIGHT=.5\nHELPER_CHARGE=20\nfrom cost_growth import CostGrowthGate\nfrom neural_regulation import RegulatedModes,helper_choice")
    rep("gate=OpenGrowthGate(mob) if OPEN_MODE==2 else LocalGrowthGate(mob,GROWTH_MODE) if OVERLAY_MODE==2 else GrowthGate(mob,GROWTH_MODE)",
        "gate=CostGrowthGate(mob,TIME_WEIGHT) if COST_MODE else OpenGrowthGate(mob) if OPEN_MODE==2 else LocalGrowthGate(mob,GROWTH_MODE) if OVERLAY_MODE==2 else GrowthGate(mob,GROWTH_MODE)")
    rep("mode_router=OpenModes(base,COORD,seed,queues,qout,edge_hist) if OPEN_MODE else NeuralModes(base,COORD,seed,queues,qout,edge_hist) if OVERLAY_MODE else Modes(base,COORD,map_engine)",
        """mode_router=RegulatedModes(base,COORD,seed,queues,qout,edge_hist,learn=COST_MODE==1,time_weight=TIME_WEIGHT) if COST_MODE else OpenModes(base,COORD,seed,queues,qout,edge_hist) if OPEN_MODE else NeuralModes(base,COORD,seed,queues,qout,edge_hist) if OVERLAY_MODE else Modes(base,COORD,map_engine)
    all_edge_ticks=extra_edge_ticks=helper_cost_choices=helper_cost_ns=0""")
    rep("assert gate.proposed==gate.activated==len(gate.added)",
        "assert gate.proposed==gate.activated==len(gate.added)+(gate.retired if COST_MODE else 0)")
    rep("                    gate.activate(g,mob,new);birth[new]=t;growth_pending=None",
        """                    if COST_MODE:gate.activate(g,mob,new,t)
                    else:gate.activate(g,mob,new)
                    birth[new]=t;growth_pending=None""")
    rep("            if t==0 or t%EPOCH or t>horizon:return",
        "            if t==0 or t%EPOCH or (t>horizon and not (COST_MODE and gate.added)):return")
    rep("            begin_ns=time.process_time_ns()\n            new=gate.propose",
        """            begin_ns=time.process_time_ns()
            if COST_MODE:
                removed=gate.retirement(g,mob,t,reserved)
                if removed is not None:
                    assert not queues[removed] and not queues[removed[::-1]]
                    birth.pop(removed,None);paths=routes(g);topology_updates+=1
                    growth_events.append((t,'retire',removed))
            new=gate.propose""")
    # Count the actual elapsed modeled lifetime of all active connections,
    # including drain. No free edge bandwidth, no mutation of original links.
    rep("        plans.clear()\n        if t<horizon:",
        """        all_edge_ticks+=g.number_of_edges()
        extra_edge_ticks+=g.number_of_edges()-len(initial_edges)
        if COST_MODE:gate.account_tick()
        plans.clear()
        if t<horizon:""")
    rep("assert overlay_cpu==overlay_counts[90]*ROUTE_CHARGE+overlay_counts[91]*TRAIN_CHARGE+overlay_counts[92]*GROWTH_CHARGE+overlay_counts[93]*SYSTEM_CHARGE+overlay_counts[94]*BLOCK_CHARGE",
        "assert overlay_cpu==overlay_counts[90]*ROUTE_CHARGE+overlay_counts[91]*TRAIN_CHARGE+overlay_counts[92]*GROWTH_CHARGE+overlay_counts[93]*SYSTEM_CHARGE+overlay_counts[94]*BLOCK_CHARGE+overlay_counts[95]*HELPER_CHARGE")
    rep("if kind in (90,91,92,93,94):overlay_cpu+=used","if kind in (90,91,92,93,94,95):overlay_cpu+=used")
    rep("elif kind in (90,93,94):send_now(*overlay_jobs.pop(j))",
        """elif kind in (90,93,94):send_now(*overlay_jobs.pop(j))
                    elif kind==95:send(*overlay_jobs.pop(j))""")
    rep("cpu_pending[n]+=PRE;plans[o,n]+=PRE;send(o,n,j,2)",
        "cpu_pending[n]+=PRE;plans[o,n]+=PRE;submit_overlay(o,95,HELPER_CHARGE,(o,n,j,2))")
    rep("    def choose_helper(j,o):\n        if not share:return o",
        """    def choose_helper(j,o):
        nonlocal helper_cost_choices,helper_cost_ns
        started_ns=time.process_time_ns()
        if not share:return o""")
    rep("        return min(cand,key=lambda n:(load(n)+PRE/CPU+estimate(o,n)+max(estimate(n,so),estimate(n,ro)),n!=o,n))",
        """        if COST_MODE:n=helper_choice(cand,o,so,ro,load,estimate,lambda a,b:0 if a==b else len(paths[a,b][0]),TIME_WEIGHT)
        else:n=min(cand,key=lambda n:(load(n)+PRE/CPU+estimate(o,n)+max(estimate(n,so),estimate(n,ro)),n!=o,n))
        helper_cost_ns+=time.process_time_ns()-started_ns;helper_cost_choices+=1
        return n""")
    rep('        if OPEN_MODE:out.update(mode_router.open_report())',
        """        out.update(cost_mode=COST_MODE,time_weight=TIME_WEIGHT,all_edge_ticks=all_edge_ticks,
                   extra_edge_ticks=extra_edge_ticks,helper_cost_choices=helper_cost_choices,helper_cost_ns=helper_cost_ns,
                   helper_charge=HELPER_CHARGE,helper_jobs=overlay_counts[95],
                   successful_payment_p95_ms=p95([(completion_ticks[j]-txs[j][0])*TICK_MS for j,ok in enumerate(outcomes) if ok]))
        if COST_MODE:
            out.update(gate.cost_report(),**mode_router.cost_route_report(),**mode_router.regulation_report())
            assert out["cost_growth_edge_ticks"]==extra_edge_ticks
        else:
            out.update({k:0 for k in ("cost_growth_retired","cost_growth_blocked_retire","cost_growth_proposals_scored",
                      "cost_growth_edge_ticks","cost_growth_setups","cost_growth_epochs",
                      "user_evaluated","user_pruned","system_evaluated","system_pruned","block_evaluated","block_pruned",
                      "interval_8","interval_16","interval_32","interval_64","fallback_routes")})
        if OPEN_MODE:out.update(mode_router.open_report())""")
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
            sim.COST_MODE=1 if candidate=="nsn_cost" else 2 if candidate=="nsn_cost_off" else 0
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
                    assert (r["route_neural_updates"]>0)==(sim.COST_MODE==1)
                else:assert r["nsn_proposals"]==r["blocks"] and r["nsn_updates"]>0
            validate(r,candidate,a.mode)
            row={k:r[k] for k in METRICS+EXTRA_FIELDS+OPEN_FIELDS+COST_FIELDS}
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
                charge_ms(r["user_route_cpu_ns"]/max(1,r["overlay_route_jobs"])/1e6),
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
    print("PASS",len(rows),"integrated cost-time configurations",flush=True)
if __name__=="__main__":main()
