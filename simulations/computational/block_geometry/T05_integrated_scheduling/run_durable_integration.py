#!/usr/bin/env python3
"""Persistent owner state integration on the approved M1 + T05 Q1 + growth candidate.
No archived source mutation. Compare identical topology and financial inputs.
"""
import argparse,csv,importlib,itertools,json,tempfile
from pathlib import Path
from run_growth_integration import build as build_growth
from run_three_modes import patch
HERE=Path(__file__).resolve().parent
PERSIST_FIELDS=("durable_holds","atomic_postings","rolled_back","postcommit_replays","db_reopens","projection_checks","durable_balance_match","outbox_rows")

def build(work):
    engine,sim,stage,base_cpu,scale=build_growth(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("QUORUM_MODE=0","QUORUM_MODE=0\nPERSIST_MODE=0\nfrom durable_owner import DurablePilot")
    rep("assert book.reserve(j,w,k,t)","assert book.reserve(j,w,k,t)\n                if PERSIST_MODE:protocol.persist_hold(j,w,k)")
    rep("""        protocol=QuorumPilot(seed,GROUPS,REG,txs,dests,send,protocol_debit,
                             lambda j:protocol_finish(j,True),
                             lambda j:protocol_finish(j,False),QUORUM_MODE==2)""",
        """        args=(seed,GROUPS,REG,txs,dests,send,protocol_debit,
              lambda j:protocol_finish(j,True),lambda j:protocol_finish(j,False),QUORUM_MODE==2)
        if PERSIST_MODE:
            protocol=DurablePilot(*args,initial=initial,owners=owners,
                                  snapshot=lambda:(bal,fees,ops),recover=PERSIST_MODE==2)
        else:protocol=QuorumPilot(*args)""")
    rep("        out.update(quorum_mode=QUORUM_MODE,protocol_cpu_units=protocol_cpu/CPU_SCALE,",
        """        if not PERSIST_MODE:
            protocol_results.update(durable_holds=0,atomic_postings=0,rolled_back=0,postcommit_replays=0,
                db_reopens=0,projection_checks=0,durable_balance_match=False,outbox_rows=0)
        out.update(persist_mode=PERSIST_MODE)
        out.update(quorum_mode=QUORUM_MODE,protocol_cpu_units=protocol_cpu/CPU_SCALE,""")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"durable_results.csv")
    p.add_argument("--seeds",type=int,nargs="+",default=[401])
    p.add_argument("--profiles",nargs="+",default=["local75","hotspot","corridor"])
    p.add_argument("--ticks",type=int,default=180)
    p.add_argument("--repeat",action="store_true")
    p.add_argument("--modes",type=int,nargs="+",default=[0,1,2])
    args=p.parse_args()
    assert 0<args.ticks<=180 and set(args.modes)<={0,1,2}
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
                sim.GROWTH_MODE=8;sim.PERSIST_MODE=mode
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                assert result["source_quorums"]==result["offered"]
                assert result["destination_quorums"]==result["acknowledged"]==result["success"]
                assert result["original_edges_preserved"]==268
                assert result["original_fast_edges_preserved"]==16
                assert result["growth_used_edges"]<=result["growth_activated"]<=8
                assert result["protocol_cpu_units"]==result["protocol_messages"]*.25
                assert sum(result[c+"_route_messages"] for c in ("user","system","block"))==result["network_messages"]
                assert sum(result[c+"_served_hops"] for c in ("user","system","block"))==round(result["hop_kb_tx"]*result["offered"])
                assert result["block_chosen_hops"]==result["block_route_messages"]
                if mode:
                    assert result["durable_balance_match"]
                    assert result["durable_holds"]==result["success"]
                    assert result["atomic_postings"]==result["outbox_rows"]==2*result["success"]
                    assert result["projection_checks"]==result["atomic_postings"]
                if mode==2:
                    assert result["rolled_back"]==result["postcommit_replays"]>0
                    assert result["db_reopens"]==2*result["rolled_back"]
                # Persistence currently adds host I/O, not extra model time.
                # Require the entire modeled execution to match P0, not only
                # balances, while keeping real timing metrics out of comparison.
                matched=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units","network_messages","blocks","block_digest","selection_digest","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","final_tick","growth_events","protocol_messages","hop_kb_tx"))
                if reference is None:reference=matched
                assert matched==reference,(seed,profile,mode,matched,reference)
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","persist_mode","ticks","offered","success","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","hop_kb_tx","network_messages","blocks","final_tick","legacy_outstanding","growth_activated","protocol_messages","durable_writes","protocol_cpu_units","state_hash","block_digest","selection_digest","repeat_verified","runtime_s")+PERSIST_FIELDS
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated persistent owner configurations",flush=True)
if __name__=="__main__":main()
