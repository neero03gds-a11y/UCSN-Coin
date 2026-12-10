#!/usr/bin/env python3
"""Integrated T05 fixed-owner quorum certificate pilot on the approved M1.
Reuse I01/I05/T04.1/P9/M1 without modifying the archived engine sources.
This is not a crash-safe replicated balance state machine or final consensus.
"""
import argparse,csv,importlib,itertools,json,tempfile
from pathlib import Path
from run_three_modes import build as build_m1,patch

HERE=Path(__file__).resolve().parent
METRICS=("protocol_messages","protocol_wire_bytes","remote_protocol_messages",
         "durable_writes","durable_duplicates","source_quorums","destination_quorums",
         "acknowledged","rejected","injected_duplicates","duplicate_proofs","peak_inflight_units")

def build(work):
    engine,sim,stage,base_cpu,scale=build_m1(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("THREE_MODE=0","THREE_MODE=0\nQUORUM_MODE=0\nQUORUM_CHARGE=250\nfrom quorum_pilot import QuorumPilot")
    rep("    baseline_cpu=Counter();class_served=Counter();class_borrowed=Counter()",
        """    baseline_cpu=Counter();class_served=Counter();class_borrowed=Counter()
    protocol=None;protocol_cpu=0;protocol_results={}
    initial_total=sum(initial);legacy_snapshot=None;diagnostic_cut=horizon+2500
    assert not QUORUM_MODE or (multi and not fault and THREE_MODE==1)""")
    rep("        out.update(three_mode=THREE_MODE,**mode_router.report())",
        """        out.update(three_mode=THREE_MODE,**mode_router.report())
        out.update(quorum_mode=QUORUM_MODE,protocol_cpu_units=protocol_cpu/CPU_SCALE,
                   **protocol_results,**legacy_snapshot,final_tick=t)""")
    rep("        if phase>=PHASE_BASE:chain.receive(j,phase,t);return",
        """        if phase>=PHASE_BASE:chain.receive(j,phase,t);return
        if phase>=10:
            assert protocol is not None
            add_cpu(protocol.receiver(j,phase),j,100+phase,QUORUM_CHARGE)
            return""")
    rep("    def commit(j):\n        nonlocal completed,success,fees,ops,vol,failed_late",
        """    def protocol_debit(j):
        nonlocal fees,ops
        born,w,d,a,f,u,_=txs[j];k=a+f+u
        assert auth[j] and not done[j] and not deps[j] and j in book.active
        assert book.active[j][:2]==(w,k)
        release(j,'settled');hold_lats.append(t-auth_at[j])
        bal[w]-=k;fees+=f;ops+=u
        book.check_wallet(w)
    def protocol_finish(j,ok):
        nonlocal completed,success,vol
        born,w,d,a,f,u,_=txs[j]
        assert not done[j] and not deps[j] and auth[j]==ok
        assert j not in book.active
        if ok:bal[d]+=a;vol+=a
        book.check_wallet(w);book.check_wallet(d)
        outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born);completion_ticks[j]=t
        if ok:
            success+=1
            if chain:chain.settled(j,t)
        for c in children.pop(j,[]):deps[c]-=1;assert deps[c]>=0;ready(c)
    def commit(j):
        nonlocal completed,success,fees,ops,vol,failed_late
        if protocol is not None:
            if j in protocol.pending:return
            assert started[j] and not done[j] and not deps[j] and not inputs[j]
            assert role_done[j]==3 and receipts[j]==0 and auth[j] is not None
            protocol.begin(j,auth[j])
            return""")
    rep("    for t in range(horizon+MAX_DRAIN+1):",
        """    if QUORUM_MODE:
        protocol=QuorumPilot(seed,GROUPS,REG,txs,dests,send,protocol_debit,
                             lambda j:protocol_finish(j,True),
                             lambda j:protocol_finish(j,False),QUORUM_MODE==2)
    for t in range(horizon+MAX_DRAIN+1):""")
    rep("        if t>=horizon and completed==total and pending is None and (not chain or chain.finished()):break",
        """        if t>=horizon and completed==total and pending is None and (not chain or chain.finished()):
            if protocol is None or (not active and not transit and all(not q for q in cpuq)):break""")
    rep("                if kind==5:ledger_cpu+=used",
        """                if kind==5:ledger_cpu+=used
                if kind>=110:protocol_cpu+=used""")
    rep("                    if kind==5:ledger_ready.add(n)",
        """                    if kind==5:ledger_ready.add(n)
                    elif kind>=110:protocol.step(j,kind-100)""")
    rep("    for t in range(horizon+MAX_DRAIN+1):","""    def diagnostic():
        return dict(legacy_completed=completed,legacy_outstanding=total-completed,
                    legacy_protocol_started=len(protocol.pending) if protocol else 0,
                    legacy_source_quorums=protocol.stats['source_quorums'] if protocol else 0,
                    legacy_destination_quorums=protocol.stats['destination_quorums'] if protocol else 0,
                    legacy_acknowledged=protocol.stats['acknowledged'] if protocol else 0,
                    legacy_inflight_units=protocol.inflight if protocol else 0,
                    legacy_network_queue=sum(qout),legacy_cpu_tasks=sum(map(len,cpuq)),
                    legacy_block_pending=sum(map(len,chain.pending)),
                    legacy_blocks_unpropagated=len(chain.blocks)-chain.initial-len(chain.all_time))
    for t in range(horizon+MAX_DRAIN+1):""")
    rep("        snapshots.append(({e:len(queues[e]) for e in active}",
        """        if protocol is not None:
            assert sum(bal)+fees+ops+protocol.inflight==initial_total
        if t==diagnostic_cut:legacy_snapshot=diagnostic()
        snapshots.append(({e:len(queues[e]) for e in active}""")
    rep("    assert completed==total and all(done)", """    if legacy_snapshot is None:legacy_snapshot=diagnostic()
    if completed!=total or active or transit or any(cpuq):
        print('DRAIN_DIAGNOSTIC',dict(t=t,**diagnostic()),flush=True)
    assert completed==total and all(done)""")
    rep("cpu_used==16*total*CPU_SCALE+ledger_cpu and",
        "cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu and")
    rep("    ledger_metrics=chain.metrics(horizon,t,success) if chain else dict(ledger=\"none\")",
        """    if protocol is not None:
        assert protocol_cpu==protocol.stats['protocol_messages']*QUORUM_CHARGE
        protocol_results=protocol.report()
        assert protocol_results['destination_quorums']==success
        assert protocol_results['rejected']==total-success
    else:
        protocol_results={k:0 for k in ("protocol_messages","protocol_wire_bytes","remote_protocol_messages",
            "durable_writes","durable_duplicates","source_quorums","destination_quorums",
            "acknowledged","rejected","injected_duplicates","duplicate_proofs","peak_inflight_units")}
    # "rejected" is already an inherited result field.
    protocol_results['protocol_rejected']=protocol_results.pop('rejected')
    ledger_metrics=chain.metrics(horizon,t,success) if chain else dict(ledger="none")""")
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"quorum_results.csv")
    p.add_argument("--seeds",type=int,nargs="+",default=[401])
    p.add_argument("--profiles",nargs="+",default=["local75","hotspot","corridor"])
    p.add_argument("--ticks",type=int,default=180)
    p.add_argument("--repeat",action="store_true")
    p.add_argument("--max-drain",type=int,default=2500)
    p.add_argument("--modes",type=int,nargs="+",default=[0,1,2])
    args=p.parse_args()
    assert 0<args.ticks<=180 and args.max_drain>=2500
    assert set(args.modes)<={0,1,2} and args.modes[0]==0
    args.out.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=args.ticks
        sim.MAX_DRAIN=args.max_drain
        stage.FLUSH_TICKS=40
        charge=round(.50*base_cpu*scale/10)
        for seed,profile in itertools.product(args.seeds,args.profiles):
            reference=None
            for mode in args.modes:
                sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=mode
                result=engine(seed,"fcc",profile,"r2",charge,audit=True)
                assert result["oracle_match"] and result["final_held_units"]==0
                assert result["exact_audit_count"]==result["blocks"]
                state=tuple(result[k] for k in ("state_hash","success","commission_units","ops_units","initial_supply_units","final_wallet_units"))
                if reference is None:reference=state
                assert state==reference
                assert sum(result[c+"_route_messages"] for c in ("user","system","block"))==result["network_messages"]
                assert sum(result[c+"_served_hops"] for c in ("user","system","block"))==round(result["hop_kb_tx"]*result["offered"])
                assert result["block_chosen_hops"]==result["block_route_messages"]
                if mode:
                    assert result["source_quorums"]==result["offered"]
                    assert result["destination_quorums"]==result["acknowledged"]==result["success"]
                    assert result["protocol_rejected"]==result["offered"]-result["success"]
                    assert result["protocol_cpu_units"]==result["protocol_messages"]*.25
                if mode==2:assert result["injected_duplicates"]>0
                if args.repeat:
                    again=engine(seed,"fcc",profile,"r2",charge,audit=True)
                    exclude={"runtime_s","selection_cpu_ms_block","baseline_route_cpu_ns","user_route_cpu_ns","system_route_cpu_ns","block_route_cpu_ns"}
                    assert {k:v for k,v in result.items() if k not in exclude}=={k:v for k,v in again.items() if k not in exclude}
                result["repeat_verified"]=args.repeat;result["ticks"]=args.ticks
                rows.append(result)
                with args.out.open("w",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                fields=("seed","profile","quorum_mode","offered","success","system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","system_on_time","system_requests","hop_kb_tx","network_messages","blocks","cpu_units","protocol_cpu_units","cpu_util_cut","protocol_messages","remote_protocol_messages","protocol_wire_bytes","durable_writes","durable_duplicates","source_quorums","destination_quorums","acknowledged","protocol_rejected","injected_duplicates","duplicate_proofs","peak_inflight_units","legacy_completed","legacy_outstanding","legacy_protocol_started","legacy_source_quorums","legacy_destination_quorums","legacy_acknowledged","legacy_inflight_units","legacy_network_queue","legacy_cpu_tasks","legacy_block_pending","legacy_blocks_unpropagated","final_tick","state_hash","repeat_verified")
                print(json.dumps({k:result[k] for k in fields}),flush=True)
    print("PASS",len(rows),"integrated T05 quorum configurations",flush=True)
if __name__=="__main__":main()
