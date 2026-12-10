#!/usr/bin/env python3
"""Integrated cost/time N-SN comparison, shared H2 engine.
No production consensus, real hardware or real monetary cost claim."""
import argparse,importlib,json,math,tempfile
from pathlib import Path
from run_open_neural_modes import build as build_open,OPEN_FIELDS,validate as validate_open
from run_neural_overlay_integration import EXTRA_FIELDS
from run_three_modes import patch
from run_three_system_parity import identity,PARITY,METRICS
from neural_parents import NeuralParents

EXTRA=("cost_mode","route_simple","route_search","route_feedback","route_feedback_ns",
       "route_policy_switches","growth_retired","growth_setup_cost","growth_maintenance_epochs",
       "growth_extra_edge_ticks","growth_retired_edges")

def build(work):
    engine,sim,stage,base_cpu,scale=build_open(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("OPEN_MODE=0","OPEN_MODE=0\nCOST_MODE=0\nCOST_WEIGHT=.5\nfrom neural_cost_time import CostModes,CostGrowth")
    rep("gate=OpenGrowthGate(mob) if OPEN_MODE==2 else",
        "gate=CostGrowth(mob,COST_WEIGHT) if COST_MODE else OpenGrowthGate(mob) if OPEN_MODE==2 else")
    rep("mode_router=OpenModes(base,COORD,seed,queues,qout,edge_hist) if OPEN_MODE else",
        "mode_router=CostModes(base,COORD,seed,queues,qout,edge_hist,weight=COST_WEIGHT,learn=COST_MODE==2) if COST_MODE else OpenModes(base,COORD,seed,queues,qout,edge_hist) if OPEN_MODE else")
    rep("assert gate.proposed==gate.activated==len(gate.added)",
        """assert gate.proposed==gate.activated
            assert gate.activated-(gate.retired if COST_MODE else 0)==len(gate.added)""")
    rep("        if OPEN_MODE:out.update(mode_router.open_report())",
        """        out.update(cost_mode=COST_MODE)
        if COST_MODE:out.update(mode_router.cost_report())
        else:out.update(route_simple=0,route_search=0,route_feedback=0,route_feedback_ns=0,route_policy_switches=0)
        if not COST_MODE:out.update(growth_retired=0,growth_setup_cost=4*gate.activated,
            growth_maintenance_epochs=0,growth_extra_edge_ticks=extra_edge_ticks,growth_retired_edges="[]")
        if OPEN_MODE:out.update(mode_router.open_report())""")
    rep("    overlay_cpu=0;overlay_jobs={};overlay_seq=0;overlay_counts=Counter();overlay_growth_ns=0",
        "    overlay_cpu=0;overlay_jobs={};overlay_seq=0;overlay_counts=Counter();overlay_growth_ns=0\n    extra_edge_ticks=0")
    rep("            if t==0 or t%EPOCH or t>horizon:return",
        """            if t==0 or t%EPOCH or t>horizon:return""") if False else None
    rep("            gate.reset();dem.clear();flow.clear();return",
        """            if COST_MODE and growth_pending is None:
                retired=gate.retire_ready(g,mob,reserved,queues,t)
                if retired is not None:
                    paths=routes(g);topology_updates+=1;min_edges=min(min_edges,g.number_of_edges())
                    growth_events.append((t,'retire',retired))
            gate.reset();dem.clear();flow.clear();return""")
    rep("            if e is None:delivered+=1;receive(pkt[0],pkt[1])",
        """            if e is None:
                if COST_MODE:mode_router.delivered(pkt,t)
                delivered+=1;receive(pkt[0],pkt[1])""")
    rep("        if rewire:adapt()","""        if rewire:adapt()
        extra_edge_ticks+=len(gate.added)
        if COST_MODE:gate.edge_ticks+=len(gate.added)""")
    # Deterministic reference, budgets, certificates, and financial logic
    # are not changed. Route feedback runs in simulator observer; measured
    # separately and included in the following per-route calibration.
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def validate(r,candidate,mode):
    # Old validator assumes add-only. Supply net edges only to that
    # invariant and independently check the lifetime activation counters.
    if r["cost_mode"]:
        assert r["growth_activated"]>=r["growth_retired"]
        assert r["growth_final_edges"]==268+r["growth_activated"]-r["growth_retired"]
        assert r["route_simple"]+r["route_search"]==r["route_feedback"]==r["network_messages"]
        rr=dict(r,growth_final_edges=268+r["growth_activated"])
        validate_open(rr,candidate,mode)
    else:validate_open(r,candidate,mode)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profile",choices=("local75","hotspot","corridor"),required=True)
    p.add_argument("--mode",type=int,choices=(0,2),required=True)
    p.add_argument("--ticks",type=int,default=180)
    p.add_argument("--cal-ticks",type=int,default=60)
    p.add_argument("--cal-seed",type=int,default=401)
    p.add_argument("--seed",type=int,default=402)
    p.add_argument("--weights",type=float,nargs="+",default=[.2,.5,.8])
    a=p.parse_args()
    assert a.cal_seed!=a.seed and 40<a.ticks<=360 and 40<a.cal_ticks<=180
    assert all(0<w<1 for w in a.weights)
    candidates=[("r2",.5),("dag2",.5),("nsn_open",.5),("nsn_cost_off",.5)]+[("nsn_cost",w) for w in a.weights]
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        from neural_cost_time import SpaceTimeParents
        import run_budget
        original=run_budget.ORIGINAL
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=a.mode
        def workload_hash(seed):
            initial,txs,rate=sim.workload(seed,a.profile)
            initial,txs,intents=sim.mixed_workload(seed,initial,txs)
            g,_,_=sim.topology(seed,"fcc")
            return identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        def run_one(candidate,weight,seed,charges,ticks):
            parent,route,train,growth,system,block=charges
            sim.TICKS=sim.old.TICKS=ticks
            sim.ROUTE_CHARGE=route;sim.TRAIN_CHARGE=train;sim.GROWTH_CHARGE=growth
            sim.SYSTEM_CHARGE=system;sim.BLOCK_CHARGE=block
            sim.OVERLAY_MODE=2 if candidate.startswith("nsn") else 0
            sim.OPEN_MODE=2 if candidate.startswith("nsn") else 0
            sim.COST_MODE=2 if candidate=="nsn_cost" else 1 if candidate=="nsn_cost_off" else 0
            sim.COST_WEIGHT=weight
            ranker=(SpaceTimeParents(seed,sim.N,weight=weight,learn=sim.COST_MODE==2) if sim.COST_MODE else
                    NeuralParents(seed,sim.N,learn=True) if candidate.startswith("nsn") else None)
            if ranker is not None:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(seed,"fcc",a.profile,"dag2" if ranker is not None else candidate,
                         parent,audit=candidate=="r2")
            finally:run_budget.ORIGINAL=original
            if ranker is not None:
                r.update(ranker.report())
                assert r["nsn_proposals"]==r["blocks"]
                assert (r["nsn_updates"]>0)==(sim.COST_MODE!=1)
                assert (r["route_neural_updates"]>0)==(sim.COST_MODE!=1)
            validate(r,candidate,a.mode)
            row={k:r[k] for k in METRICS+EXTRA_FIELDS+OPEN_FIELDS+EXTRA}
            # Normalize separate resource costs; not monetary prices.
            # Network packet-hop: 1, CPU unit: 1, new edge setup: 4,
            # extra-link maintenance: 1 per 20 link-ticks. All arms charged.
            row["resource_cost_proxy"]=r["hop_kb_tx"]*r["offered"]+r["cpu_units"]+4*r["growth_activated"]+r["growth_extra_edge_ticks"]/20
            row["cost_per_success"]=row["resource_cost_proxy"]/max(1,r["success"])
            row.update(candidate=candidate,weight=weight,input_hash=workload_hash(seed),ticks=ticks,
                       charge_ms=parent/scale*10/base_cpu)
            if ranker is not None:row.update(ranker.report())
            return row
        def matched(group):
            assert len(group)==len(candidates)
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert len({r["input_hash"] for r in group})==1
        def save(row):
            rows.append(row);print(json.dumps(row),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        cal=[]
        for candidate,w in candidates:
            r=run_one(candidate,w,a.cal_seed,(round(.5*base_cpu*scale/10),20,50,800,20,1),a.cal_ticks)
            r.update(phase="calibration",cal_seed=a.cal_seed);cal.append(r);save(r)
        matched(cal)
        def charge_ms(ms):return max(1,math.ceil(ms*base_cpu*scale/10))
        costs={}
        for r in cal:
            feedback=r["route_feedback_ns"]/max(1,r["route_feedback"])
            costs[r["candidate"],r["weight"]]=(charge_ms(r["selection_cpu_ms_block"]),
                charge_ms((r["user_route_cpu_ns"]/max(1,r["overlay_route_jobs"])+feedback)/1e6),
                charge_ms(r["route_neural_train_ns"]/max(1,r["overlay_train_jobs"])/1e6),
                charge_ms(r["overlay_growth_ns"]/max(1,r["overlay_growth_jobs"])/1e6),
                charge_ms((r["system_route_cpu_ns"]/max(1,r["overlay_system_jobs"])+feedback)/1e6),
                charge_ms((r["block_route_cpu_ns"]/max(1,r["overlay_block_jobs"])+feedback)/1e6))
        test=[]
        for candidate,w in reversed(candidates):
            r=run_one(candidate,w,a.seed,costs[candidate,w],a.ticks)
            r.update(phase="evaluation",cal_seed=a.cal_seed,calibration_charges=costs[candidate,w])
            test.append(r);save(r)
        matched(test)
    print("PASS",len(rows),"cost-time parity cases",flush=True)
if __name__=="__main__":main()
