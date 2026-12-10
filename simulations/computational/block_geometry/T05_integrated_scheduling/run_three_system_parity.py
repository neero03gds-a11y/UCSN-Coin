#!/usr/bin/env python3
"""Common functional-parity and calibrated-cost gate for R2, DAG2, N-SN.

Same runner, same workload/overlay/physical budgets/recovery mode.
Calibrate each selector on a separate seed on this runner, then charge
its measured mean CPU to the shared scheduler on a held-out workload.
The calibration includes N-SN training + inference; actual selector time
is also measured again. Not a real-time hardware or finality benchmark.
"""
import argparse,hashlib,json,math,tempfile
from pathlib import Path
from run_recovery_integration import build,REC
from neural_parents import NeuralParents

CANDIDATES=("r2","dag2","nsn_off","nsn")
PARITY=("state_hash","success","rejected","initial_supply_units","final_wallet_units",
        "commission_units","ops_units","gross_volume_units")
METRICS=("seed","profile","model","ledger","recovery_mode","offered","success","rejected",
         "state_hash","initial_supply_units","final_wallet_units","commission_units","ops_units","gross_volume_units",
         "system_p95_ms","immediate_p95_ms","p95_ms","mean_ms","system_on_time","system_requests",
         "ledger_p95_all_ms","ledger_p95_propagation_ms","ledger_all_cut","ledger_all_tps",
         "completed_cut","success_cut","success_tps","hop_kb_tx","network_messages","blocks",
         "mean_parents","mean_block_tx","block_payload_bytes","ledger_messages","ledger_hop_packets",
         "exact_directed_reach","exact_audit_count","selection_charge_msu","selection_cpu_ms_block",
         "ledger_cpu_units","ledger_cpu_deferred","ledger_cpu_wait_ticks","cpu_units","cpu_util_cut",
         "growth_activated","original_edges_preserved","growth_final_edges","final_tick",
         "legacy_outstanding","protocol_messages","atomic_postings","durable_balance_match",
         "protocol_cpu_units","block_digest","selection_digest","runtime_s")+REC

def identity(values):
    return hashlib.sha256(repr(values).encode()).hexdigest()

def validate(r,candidate,mode):
    assert r["oracle_match"] and r["final_held_units"]==0 and r["durable_balance_match"]
    assert r["completed"]==r["offered"]
    assert r["exact_audit_count"]==(r["blocks"] if candidate=="r2" else 0)
    assert r["source_quorums"]==r["offered"]
    assert r["destination_quorums"]==r["acknowledged"]==r["success"]
    assert r["atomic_postings"]==r["outbox_rows"]==2*r["success"]
    assert r["original_edges_preserved"]==268 and r["original_fast_edges_preserved"]==16
    assert r["growth_used_edges"]<=r["growth_activated"]<=8
    assert r["protocol_cpu_units"]==r["protocol_messages"]*.25
    assert r["ledger_cpu_jobs"]==r["blocks"]
    assert abs(r["ledger_cpu_units"]-r["blocks"]*r["selection_charge_msu"]/1000)<1e-8
    assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
    assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
    assert r["block_chosen_hops"]==r["block_route_messages"]
    if mode:
        assert r["transport_rows"]==r["transport_acked"] and r["actor_restarts"]>0
    if mode==2:assert r["retry_messages"]>0 and r["dropped_sends"]>0

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profile",choices=("local75","hotspot","corridor"),required=True)
    p.add_argument("--model",choices=("fcc","free","regional_free"),default="fcc")
    p.add_argument("--mode",type=int,choices=(0,1,2),required=True)
    p.add_argument("--cal-seed",type=int,default=401)
    p.add_argument("--seed",type=int,default=402)
    p.add_argument("--ticks",type=int,default=60)
    p.add_argument("--factor",type=float,default=1.)
    a=p.parse_args()
    assert a.cal_seed!=a.seed and 0<a.ticks<=180 and 0<a.factor<=10
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import run_budget
        original=run_budget.ORIGINAL
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=18000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=a.mode
        def workload_hash(seed):
            initial,txs,rate=sim.workload(seed,a.profile)
            initial,txs,intents=sim.mixed_workload(seed,initial,txs)
            g,_,_=sim.topology(seed,a.model)
            return identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        def run_one(candidate,seed,charge):
            ranker=NeuralParents(seed,sim.N,learn=candidate=="nsn") if candidate.startswith("nsn") else None
            if ranker is not None:run_budget.ORIGINAL=lambda ledger,n,t:ranker.select(ledger,n,t)
            try:
                r=engine(seed,a.model,a.profile,"dag2" if ranker is not None else candidate,
                         charge,audit=candidate=="r2")
            finally:run_budget.ORIGINAL=original
            if ranker is not None:
                r.update(ranker.report())
                assert r["nsn_proposals"]==r["blocks"]
                assert (r["nsn_updates"]>0)==(candidate=="nsn")
            validate(r,candidate,a.mode)
            row={k:r[k] for k in METRICS}
            row.update(candidate=candidate,input_hash=workload_hash(seed),ticks=a.ticks,
                       charge_ms=charge/scale*10/base_cpu)
            if ranker is not None:row.update(ranker.report())
            return row
        def assert_match(group):
            assert len(group)==len(CANDIDATES)
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert len({r["input_hash"] for r in group})==1
        cal=[]
        for candidate in CANDIDATES:
            r=run_one(candidate,a.cal_seed,round(.5*base_cpu*scale/10))
            r.update(phase="calibration",cal_seed=a.cal_seed,calibration_ms=r["selection_cpu_ms_block"])
            cal.append(r);rows.append(r)
            print(json.dumps(r),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        assert_match(cal)
        charges={r["candidate"]:max(1,math.ceil(r["calibration_ms"]*a.factor*base_cpu*scale/10)) for r in cal}
        # Reverse order relative to calibration to reduce fixed-order bias.
        test=[]
        for candidate in reversed(CANDIDATES):
            r=run_one(candidate,a.seed,charges[candidate])
            cm=next(v["calibration_ms"] for v in cal if v["candidate"]==candidate)
            r.update(phase="evaluation",cal_seed=a.cal_seed,calibration_ms=cm,
                     calibration_factor=a.factor,actual_to_charged=r["selection_cpu_ms_block"]/r["charge_ms"])
            test.append(r);rows.append(r)
            print(json.dumps(r),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        assert_match(test)
    print("PASS",len(rows),"common parity calibration/evaluation cases",flush=True)
if __name__=="__main__":main()
