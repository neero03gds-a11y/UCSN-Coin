#!/usr/bin/env python3
"""H0/H1/H2 integrated recovery experiment. Preserves prior stages.
H1/H2 restart protocol actor caches; physical nodes/ledger stay online.
"""
import argparse,csv,importlib,itertools,json,tempfile
from pathlib import Path
from run_durable_integration import build as build_durable
from run_three_modes import patch
HERE=Path(__file__).resolve().parent
REC=("transport_rows","transport_acked","receipt_messages","retry_messages","dropped_sends","dropped_receipts","offline_deliveries","duplicate_deliveries","actor_restarts","restored_requests","restored_proofs","restored_wallets","restored_holds","restored_timers")

def build(work):
    engine,sim,stage,base_cpu,scale=build_durable(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("PERSIST_MODE=0","PERSIST_MODE=0\nRECOVERY_MODE=0\nfrom recovery_pilot import RecoveryPilot")
    rep("        out.update(persist_mode=PERSIST_MODE)","""        out.update(persist_mode=PERSIST_MODE,recovery_mode=RECOVERY_MODE)
        if not RECOVERY_MODE:
            protocol_results.update({k:0 for k in ("transport_rows","transport_acked","receipt_messages","retry_messages","dropped_sends","dropped_receipts","offline_deliveries","duplicate_deliveries","actor_restarts","restored_requests","restored_proofs","restored_wallets","restored_holds","restored_timers")})""")
    rep("    if QUORUM_MODE:\n        args=", """    def restore_owner(n,wallet,holds):
        # Rebuild the owner's volatile financial projection from durable rows.
        # T04.1 scheduling timestamps/terminal metadata survive this local
        # protocol-cache fault; this is not a complete process restart.
        ws={w for w,_ in wallet}
        assert ws=={w for w,o in enumerate(owners) if o==n}
        assert all(bal[w]==value for w,value in wallet)
        expected={j:(w,a) for j,(w,a,when) in book.active.items() if w in ws}
        assert expected=={j:(w,a) for j,w,a in holds}
        for j in expected:del book.active[j]
        for w,value in wallet:
            bal[w]=value;book.held[w]=0;book.count[w]=0
        for j,w,a in holds:
            book.active[j]=(w,a,auth_at[j])
            book.held[w]+=a;book.count[w]+=1
        assert book.total==sum(book.held)
        for w in ws:book.check_wallet(w)
    if QUORUM_MODE:
        args=""")
    rep("""        if PERSIST_MODE:
            protocol=DurablePilot(*args,initial=initial,owners=owners,
                                  snapshot=lambda:(bal,fees,ops),recover=PERSIST_MODE==2)
        else:protocol=QuorumPilot(*args)""",
        """        if RECOVERY_MODE:
            protocol=RecoveryPilot(*args,initial=initial,owners=owners,
                snapshot=lambda:(bal,fees,ops),recover=False,
                clock=lambda:t,restore=restore_owner,mode=RECOVERY_MODE)
        elif PERSIST_MODE:
            protocol=DurablePilot(*args,initial=initial,owners=owners,
                                  snapshot=lambda:(bal,fees,ops),recover=PERSIST_MODE==2)
        else:protocol=QuorumPilot(*args)""")
    rep("    for t in range(horizon+MAX_DRAIN+1):\n        # Lease boundary", """    for t in range(horizon+MAX_DRAIN+1):
        if RECOVERY_MODE:protocol.tick(t)
        # Lease boundary""")
    rep("if protocol is None or (not active and not transit and all(not q for q in cpuq)):break",
        "if protocol is None or (not active and not transit and all(not q for q in cpuq) and (not RECOVERY_MODE or protocol.ready_to_finish())):break")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"recovery_results.csv")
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
        sim.MAX_DRAIN=18000;stage.FLUSH_TICKS=40
        charge=round(.50*base_cpu*scale/10)
        for seed,profile in itertools.product(args.seeds,args.profiles):
            reference=None
            for mode in args.modes:
                sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
                sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=mode
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                assert result["source_quorums"]==result["offered"]
                assert result["destination_quorums"]==result["acknowledged"]==result["success"]
                assert result["original_edges_preserved"]==268
                assert result["protocol_cpu_units"]==result["protocol_messages"]*.25
                assert result["durable_balance_match"]
                assert result["atomic_postings"]==result["outbox_rows"]==2*result["success"]
                assert sum(result[c+"_route_messages"] for c in ("user","system","block"))==result["network_messages"]
                assert sum(result[c+"_served_hops"] for c in ("user","system","block"))==round(result["hop_kb_tx"]*result["offered"])
                state=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
                if reference is None:reference=state
                assert state==reference
                if mode:
                    assert result["transport_rows"]==result["transport_acked"]
                    assert result["actor_restarts"]>0
                if mode==2:
                    assert result["retry_messages"]>0 and result["dropped_sends"]>0
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","recovery_mode","ticks","offered","success","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","hop_kb_tx","network_messages","blocks","final_tick","legacy_outstanding","growth_activated","protocol_messages","durable_writes","protocol_cpu_units","state_hash","repeat_verified","runtime_s","atomic_postings","durable_balance_match")+REC
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated recovery configurations",flush=True)
if __name__=="__main__":main()
