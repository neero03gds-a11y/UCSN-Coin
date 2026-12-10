#!/usr/bin/env python3
"""N-SN first shared-engine parent policy comparison; not production consensus."""
import argparse,json,tempfile,itertools
from pathlib import Path
from run_recovery_integration import build,REC
from neural_parents import NeuralParents

FIELDS=("seed","profile","model","ledger","recovery_mode","offered","success",
        "state_hash","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms",
        "ledger_p95_propagation_ms","hop_kb_tx","network_messages","blocks",
        "exact_directed_reach","exact_audit_count","selection_charge_msu",
        "selection_cpu_ms_block","cpu_units","growth_activated","original_edges_preserved",
        "growth_final_edges","final_tick","legacy_outstanding","protocol_messages",
        "atomic_postings","durable_balance_match","protocol_cpu_units","block_digest","selection_digest")+REC

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=401)
    p.add_argument("--profile",default="hotspot")
    p.add_argument("--model",choices=("fcc","free","regional_free"),required=True)
    p.add_argument("--ledger",choices=("r2","dag2","nsn_off","nsn"),required=True)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--modes",type=int,nargs="+",default=[0,2])
    p.add_argument("--charge-ms",type=float,default=.5)
    args=p.parse_args()
    assert 0<args.ticks<=180 and set(args.modes)<={0,1,2}
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=args.ticks
        sim.MAX_DRAIN=18000;stage.FLUSH_TICKS=40
        # Identical virtual charge isolates correctness and geometry effects.
        # Actual selector process CPU measured separately; no calibrated
        # comparative end-to-end performance claim from this first smoke.
        assert 0<args.charge_ms<=5
        charge=round(args.charge_ms*base_cpu*scale/10)
        import run_budget
        original=run_budget.ORIGINAL
        state=None
        for mode in args.modes:
            sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
            sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=mode
            neural=args.ledger.startswith("nsn")
            ranker=NeuralParents(args.seed,64,learn=args.ledger=="nsn") if neural else None
            if neural:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(args.seed,args.model,args.profile,"dag2" if neural else args.ledger,charge,audit=args.ledger=="r2")
            finally:run_budget.ORIGINAL=original
            if neural:
                r.update(ranker.report())
                assert r["nsn_proposals"]==r["blocks"]
                assert r["nsn_predictions"]>0
                assert (r["nsn_updates"]>0)==(args.ledger=="nsn")
            r["candidate"]=args.ledger
            assert r["oracle_match"] and r["final_held_units"]==0 and r["durable_balance_match"]
            assert r["exact_audit_count"]==(r["blocks"] if args.ledger=="r2" else 0)
            assert r["source_quorums"]==r["offered"]
            assert r["destination_quorums"]==r["acknowledged"]==r["success"]
            assert r["atomic_postings"]==r["outbox_rows"]==2*r["success"]
            assert r["original_edges_preserved"]==268
            assert r["original_fast_edges_preserved"]==16
            assert r["growth_used_edges"]<=r["growth_activated"]<=8
            assert r["protocol_cpu_units"]==r["protocol_messages"]*.25
            assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
            assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
            if mode:assert r["transport_rows"]==r["transport_acked"] and r["actor_restarts"]>0
            if mode==2:assert r["retry_messages"]>0 and r["dropped_sends"]>0
            matched=tuple(r[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
            if state is None:state=matched
            assert matched==state
            row={k:r[k] for k in FIELDS}
            row.update(candidate=args.ledger,virtual_charge_ms=args.charge_ms,ticks=args.ticks)
            if neural:row.update(ranker.report())
            rows.append(row);print(json.dumps(row),flush=True)
            args.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    print("PASS",len(rows),"neural candidate configurations",flush=True)
if __name__=="__main__":main()
