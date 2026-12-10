#!/usr/bin/env python3
"""Restore parallel ledger regression using the accumulated recovery engine.
Ledger structure and communication topology are independent factors.
H3-H5 remain focused pilots and are NOT included here.
"""
import argparse,json,tempfile,itertools
from pathlib import Path
from run_recovery_integration import build,REC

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
    p.add_argument("--ledger",choices=("r2","dag2"),required=True)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--modes",type=int,nargs="+",default=[0,2])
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
        charge=round(.50*base_cpu*scale/10)
        state=None
        for mode in args.modes:
            sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
            sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=mode
            r=engine(args.seed,args.model,args.profile,args.ledger,charge,audit=args.ledger=="r2")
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
            rows.append(row);print(json.dumps(row),flush=True)
            args.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    print("PASS",len(rows),"paired ledger recovery configurations",flush=True)
if __name__=="__main__":main()
