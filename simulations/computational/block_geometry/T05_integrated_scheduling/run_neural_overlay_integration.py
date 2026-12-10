#!/usr/bin/env python3
"""N-SN overlay integration and matched ablations, common H2 engine."""
import argparse,importlib,json,math,tempfile
from pathlib import Path
from run_recovery_integration import build as build_recovery
from run_three_modes import patch
from run_three_system_parity import validate,identity,PARITY,METRICS
from neural_parents import NeuralParents

CANDIDATES=("r2","dag2","nsn_parent","nsn_route","nsn_full")
EXTRA_FIELDS=("overlay_mode","overlay_cpu_units","overlay_route_jobs","overlay_train_jobs",
              "overlay_growth_jobs","overlay_route_charge","overlay_train_charge","overlay_growth_charge",
              "overlay_growth_ns","user_route_cpu_ns","route_neural_predictions","route_neural_updates",
              "route_neural_observations","route_neural_choices_changed","route_neural_decisions",
              "route_neural_train_ns","route_neural_mae","local_growth_samples",
              "local_growth_qualified","local_growth_cpu_ns","growth_used_edges","growth_hops",
              "growth_events")

def build(work):
    engine,sim,stage,base_cpu,scale=build_recovery(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("QUORUM_MODE=0","QUORUM_MODE=0\nOVERLAY_MODE=0\nROUTE_CHARGE=20\nTRAIN_CHARGE=50\nGROWTH_CHARGE=800\nfrom neural_overlay import NeuralModes,LocalGrowthGate")
    rep("    elif GROWTH_MODE>0:gate=GrowthGate(mob,GROWTH_MODE)",
        """    elif GROWTH_MODE>0:
        gate=LocalGrowthGate(mob,GROWTH_MODE) if OVERLAY_MODE==2 else GrowthGate(mob,GROWTH_MODE)""")
    rep("    mode_router=Modes(base,COORD,map_engine)",
        """    mode_router=NeuralModes(base,COORD,seed,queues,qout,edge_hist) if OVERLAY_MODE else Modes(base,COORD,map_engine)
    overlay_cpu=0;overlay_jobs={};overlay_seq=0;overlay_counts=Counter();overlay_growth_ns=0""")
    # Router must see actual class queues, not the pre-M1 defaultdict.
    rep("    if THREE_MODE:queues=defaultdict(lambda:ClassQueue(lambda pkt:packet_class(pkt,intents,PHASE_BASE)))",
        """    if THREE_MODE:queues=defaultdict(lambda:ClassQueue(lambda pkt:packet_class(pkt,intents,PHASE_BASE)))
    if OVERLAY_MODE:mode_router.queues=queues
    assert THREE_MODE==1 and GROWTH_MODE>0 and ROUTE_CHARGE>0 and TRAIN_CHARGE>0 and GROWTH_CHARGE>0""")
    rep("        out.update(three_mode=THREE_MODE,**mode_router.report())",
        """        out.update(three_mode=THREE_MODE,**mode_router.report())
        assert not overlay_jobs
        assert overlay_cpu==overlay_counts[90]*ROUTE_CHARGE+overlay_counts[91]*TRAIN_CHARGE+overlay_counts[92]*GROWTH_CHARGE
        out.update(overlay_mode=OVERLAY_MODE,overlay_cpu_units=overlay_cpu/CPU_SCALE,
                   overlay_route_jobs=overlay_counts[90],overlay_train_jobs=overlay_counts[91],
                   overlay_growth_jobs=overlay_counts[92],overlay_route_charge=ROUTE_CHARGE,
                   overlay_train_charge=TRAIN_CHARGE,overlay_growth_charge=GROWTH_CHARGE,
                   overlay_growth_ns=overlay_growth_ns)
        if OVERLAY_MODE:
            out.update(mode_router.neural_report())
            assert out["route_neural_decisions"]==overlay_counts[90]
            assert out["route_neural_updates"]==overlay_counts[91]
        else:
            out.update(route_neural_predictions=0,route_neural_updates=0,route_neural_observations=0,
                       route_neural_choices_changed=0,route_neural_decisions=0,route_neural_train_ns=0,
                       route_neural_mae=0.)
        if OVERLAY_MODE!=2:out.update(local_growth_samples=0,local_growth_qualified=0,local_growth_cpu_ns=0)""")
    rep("        queues[e].append((pkt,t));active.add(e);a,b=e;qout[a]+=1;qin[b]+=1",
        """        if OVERLAY_MODE:mode_router.record_enqueue(e,pkt,packet_class(pkt,intents,PHASE_BASE),t)
        queues[e].append((pkt,t));active.add(e);a,b=e;qout[a]+=1;qin[b]+=1""")
    rep("    def send(s,d,j,phase):\n        nonlocal sent,detours,alternate_routes,no_disjoint",
        """    def submit_overlay(n,kind,work,payload):
        nonlocal overlay_seq
        overlay_seq+=1;overlay_jobs[overlay_seq]=payload
        overlay_counts[kind]+=1
        add_cpu(n,overlay_seq,kind,work)
    def send(s,d,j,phase):
        # Both ordinary and neural user-route planning consumes the same
        # shared CPU queue. Block and system routing remain common and
        # separately measured, but not charged in this experiment.
        if s!=d and packet_class((j,phase,(),0),intents,PHASE_BASE)==0:
            submit_overlay(s,90,ROUTE_CHARGE,(s,d,j,phase))
        else:send_now(s,d,j,phase)
    def send_now(s,d,j,phase):
        nonlocal sent,detours,alternate_routes,no_disjoint""")
    rep("        nonlocal pending,paths,rewire_requests,rewire_done,topology_updates,min_edges,max_edges,growth_pending",
        "        nonlocal pending,paths,rewire_requests,rewire_done,topology_updates,min_edges,max_edges,growth_pending,overlay_growth_ns")
    rep("                if t>=due:\n                    gate.activate(g,mob,new);", "                if due is not None and t>=due:\n                    gate.activate(g,mob,new);")
    rep("""            new=gate.propose(g,mob,t,dem_ema,flow_ema,dem,
                             allow=growth_pending is None and t<horizon-SETUP)
            if new is not None:
                growth_pending=(new,t+SETUP);growth_events.append((t,'request',new))""",
        """            begin_ns=time.process_time_ns()
            new=gate.propose(g,mob,t,dem_ema,flow_ema,dem,
                             allow=growth_pending is None and t<horizon-SETUP)
            overlay_growth_ns+=time.process_time_ns()-begin_ns
            # One modeled controller/arbiter job per epoch on the same
            # physical CPU; activation waits for its work plus setup time.
            submit_overlay(0,92,GROWTH_CHARGE,new)
            if new is not None:
                growth_pending=(new,None);growth_events.append((t,'request',new))""")
    rep("if t>=horizon and completed==total and pending is None and (not chain or chain.finished()):",
        "if t>=horizon and completed==total and pending is None and growth_pending is None and (not chain or chain.finished()):")
    rep("                if kind>=110:protocol_cpu+=used",
        """                if kind>=110:protocol_cpu+=used
                if kind in (90,91,92):overlay_cpu+=used""")
    rep("                    elif kind>=110:protocol.step(j,kind-100)",
        """                    elif kind==90:send_now(*overlay_jobs.pop(j))
                    elif kind==91:mode_router.train(*overlay_jobs.pop(j))
                    elif kind==92:
                        new=overlay_jobs.pop(j)
                        if new is not None:
                            assert growth_pending==(new,None)
                            growth_pending=(new,t+SETUP)
                    elif kind>=110:protocol.step(j,kind-100)""")
    # Only the M1 branch is used here, so target the unique dispatch hook.
    rep("""                if gate:gate.observe(e,p,t-enqueued)
                edge_hist[e]=(1-ALPHA)*edge_hist[e]+ALPHA*(t-enqueued);nxt=h+1;transit.append""",
        """                if OVERLAY_MODE:
                    sample=mode_router.record_hop((j,phase,p,h),c,enqueued,t)
                    if sample is not None:submit_overlay(sample[0],91,TRAIN_CHARGE,sample)
                if OVERLAY_MODE==2:gate.observe_local(e,p,t-enqueued,c,h)
                elif gate:gate.observe(e,p,t-enqueued)
                edge_hist[e]=(1-ALPHA)*edge_hist[e]+ALPHA*(t-enqueued);nxt=h+1;transit.append""")
    rep("cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu and",
        "cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu+overlay_cpu and")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profile",choices=("local75","hotspot","corridor"),required=True)
    p.add_argument("--mode",type=int,choices=(0,2),required=True)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--cal-seed",type=int,default=401)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert a.cal_seed!=a.seed and 40<a.ticks<=180
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import run_budget
        original=run_budget.ORIGINAL
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=24000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=a.mode
        def workload_hash(seed):
            initial,txs,rate=sim.workload(seed,a.profile)
            initial,txs,intents=sim.mixed_workload(seed,initial,txs)
            g,_,_=sim.topology(seed,"fcc")
            return identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        def run_one(candidate,seed,charges):
            parent,route,train,growth=charges
            sim.ROUTE_CHARGE=route;sim.TRAIN_CHARGE=train;sim.GROWTH_CHARGE=growth
            sim.OVERLAY_MODE=2 if candidate=="nsn_full" else 1 if candidate=="nsn_route" else 0
            ranker=NeuralParents(seed,sim.N,learn=True) if candidate.startswith("nsn") else None
            if ranker is not None:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(seed,"fcc",a.profile,"dag2" if ranker is not None else candidate,
                         parent,audit=candidate=="r2")
            finally:run_budget.ORIGINAL=original
            if ranker is not None:
                r.update(ranker.report())
                assert r["nsn_proposals"]==r["blocks"] and r["nsn_updates"]>0
            validate(r,candidate,a.mode)
            assert r["overlay_route_jobs"]==r["user_route_messages"]
            if sim.OVERLAY_MODE:
                assert r["route_neural_updates"]>0 and r["route_neural_predictions"]>0
            row={k:r[k] for k in METRICS+EXTRA_FIELDS}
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
            r=run_one(candidate,a.cal_seed,(round(.5*base_cpu*scale/10),20,50,800))
            r.update(phase="calibration",cal_seed=a.cal_seed);cal.append(r);save(r)
        matched(cal)
        def charge_ms(ms):return max(1,math.ceil(ms*base_cpu*scale/10))
        costs={}
        for r in cal:
            costs[r["candidate"]]=(charge_ms(r["selection_cpu_ms_block"]),
                charge_ms(r["user_route_cpu_ns"]/max(1,r["overlay_route_jobs"])/1e6),
                charge_ms(r["route_neural_train_ns"]/max(1,r["overlay_train_jobs"])/1e6),
                charge_ms(r["overlay_growth_ns"]/max(1,r["overlay_growth_jobs"])/1e6))
        test=[]
        for candidate in reversed(CANDIDATES):
            r=run_one(candidate,a.seed,costs[candidate])
            r.update(phase="evaluation",cal_seed=a.cal_seed,calibration_charges=costs[candidate])
            test.append(r);save(r)
        matched(test)
    print("PASS",len(rows),"neural overlay parity/calibration cases",flush=True)
if __name__=="__main__":main()
