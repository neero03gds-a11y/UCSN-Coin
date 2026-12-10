#!/usr/bin/env python3
"""Compare static, replacement, and add-only T05/M1/R2-P9 overlay policies.
Preserve existing engine files and financial, packet, port and P9 invariants.
"""
import argparse,csv,importlib,itertools,json,tempfile
from pathlib import Path
from run_quorum_integration import build as build_quorum
from run_three_modes import patch
HERE=Path(__file__).resolve().parent

def build(work):
    engine,sim,stage,base_cpu,scale=build_quorum(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("QUORUM_MODE=0","QUORUM_MODE=0\nGROWTH_MODE=0\nfrom growth_gate import GrowthGate")
    rep("learned=rewire=split=share=True;gate=Gate(mob)",
        """learned=rewire=split=share=True;gate=Gate(mob)
    initial_edges={ue(*e) for e in g.edges}
    initial_mobile=set(mob)
    growth_pending=None;growth_events=[]
    if GROWTH_MODE==-1:rewire=False
    elif GROWTH_MODE>0:gate=GrowthGate(mob,GROWTH_MODE)""")
    rep("        out.update(three_mode=THREE_MODE,**mode_router.report())",
        """        out.update(three_mode=THREE_MODE,**mode_router.report())
        current_edges={ue(*e) for e in g.edges}
        if GROWTH_MODE!=0:assert initial_edges<=current_edges
        out.update(growth_mode=GROWTH_MODE,original_edges_preserved=len(initial_edges&current_edges),
                   original_fast_edges_preserved=len(initial_mobile&mob),
                   growth_final_edges=g.number_of_edges(),growth_events=repr(growth_events))
        if GROWTH_MODE>0:
            assert growth_pending is None
            assert len(gate.added)==g.number_of_edges()-len(initial_edges)
            assert gate.proposed==gate.activated==len(gate.added)<=GROWTH_MODE
            out.update(gate.growth_report())
        else:
            out.update(growth_requested=0,growth_activated=0,growth_scored=0,
                       growth_hops=0,growth_used_edges=0,growth_edge_hops='[]')""")
    rep("        nonlocal pending,paths,rewire_requests,rewire_done,topology_updates,min_edges,max_edges\n        if pending:",
        """        nonlocal pending,paths,rewire_requests,rewire_done,topology_updates,min_edges,max_edges,growth_pending
        if GROWTH_MODE>0:
            if growth_pending is not None:
                new,due=growth_pending
                if t>=due:
                    gate.activate(g,mob,new);birth[new]=t;growth_pending=None
                    paths=routes(g);topology_updates+=1;max_edges=max(max_edges,g.number_of_edges())
                    growth_events.append((t,'activate',new))
            assert initial_edges<={ue(*e) for e in g.edges}
            assert g.number_of_edges()<=len(initial_edges)+GROWTH_MODE
            if t==0 or t%EPOCH or t>horizon:return
            for k in set(dem)|set(dem_ema):dem_ema[k]=.6*dem_ema.get(k,0)+.4*dem[k]
            for k in set(flow)|set(flow_ema):flow_ema[k]=.6*flow_ema.get(k,0)+.4*flow[k]
            new=gate.propose(g,mob,t,dem_ema,flow_ema,dem,
                             allow=growth_pending is None and t<horizon-SETUP)
            if new is not None:
                growth_pending=(new,t+SETUP);growth_events.append((t,'request',new))
            gate.reset();dem.clear();flow.clear();return
        if pending:""")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"growth_results.csv")
    p.add_argument("--seeds",type=int,nargs="+",default=[401])
    p.add_argument("--profiles",nargs="+",default=["local75","hotspot","corridor"])
    p.add_argument("--ticks",type=int,default=180)
    p.add_argument("--repeat",action="store_true")
    p.add_argument("--modes",type=int,nargs="+",default=[-1,0,4,8])
    args=p.parse_args()
    assert 0<args.ticks<=180 and set(args.modes)<={-1,0,4,8}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=args.ticks
        sim.MAX_DRAIN=6000;stage.FLUSH_TICKS=40
        charge=round(.50*base_cpu*scale/10)
        for seed,profile in itertools.product(args.seeds,args.profiles):
            reference=None
            for mode in args.modes:
                sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
                sim.GROWTH_MODE=mode
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                state=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
                if reference is None:reference=state
                assert state==reference
                assert sum(result[c+"_route_messages"] for c in ("user","system","block"))==result["network_messages"]
                assert sum(result[c+"_served_hops"] for c in ("user","system","block"))==round(result["hop_kb_tx"]*result["offered"])
                assert result["block_chosen_hops"]==result["block_route_messages"]
                assert result["source_quorums"]==result["offered"]
                assert result["destination_quorums"]==result["acknowledged"]==result["success"]
                assert result["protocol_rejected"]==result["offered"]-result["success"]
                assert result["protocol_cpu_units"]==result["protocol_messages"]*.25
                if mode!=0:
                    assert result["original_edges_preserved"]==268
                    assert result["original_fast_edges_preserved"]==16
                    assert result["rewire_done"]==0
                if mode>0:
                    assert result["growth_final_edges"]==268+result["growth_activated"]
                    assert result["growth_used_edges"]<=result["growth_activated"]<=mode
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","growth_mode","ticks","offered","success","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","system_on_time","system_requests","hop_kb_tx","network_messages","blocks","cpu_units","cpu_util_cut","protocol_messages","legacy_completed","legacy_outstanding","legacy_network_queue","legacy_cpu_tasks","final_tick","rewire_done","original_edges_preserved","original_fast_edges_preserved","growth_final_edges","growth_requested","growth_activated","growth_scored","growth_hops","growth_used_edges","growth_edge_hops","growth_events","state_hash","repeat_verified")
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated add-only configurations",flush=True)
if __name__=="__main__":main()
