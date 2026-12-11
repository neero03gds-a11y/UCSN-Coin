#!/usr/bin/env python3
"""H3.3b.2 actual T04.1 workload integration, first no-fault common test.
The old engine monetary arrays become checked projections of certified
replica callbacks. No old QuorumPilot/DurablePilot monetary decision is used.
"""
import argparse,importlib,json,tempfile
from pathlib import Path
from run_structural_factorial import build as build_shared
from run_three_modes import patch
from run_three_system_parity import identity,PARITY

def build(work):
    engine,sim,stage,base_cpu,scale=build_shared(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("QUORUM_MODE=0","""QUORUM_MODE=0
from h3_shared_wallets import SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE
""")
    rep("from three_modes import Modes, ClassQueue, serve_classes, packet_class, LocalMaps, NAMES",
        """from three_modes import Modes, ClassQueue, serve_classes, packet_class as old_packet_class, LocalMaps, NAMES
def packet_class(pkt,intents,phase_base):
    return 1 if pkt[1]==H3_PHASE else old_packet_class(pkt,intents,phase_base)""")
    # Causal eligibility, not available-funds admission. Insufficient
    # balance defers inside the source wallet scheduler until may_reject.
    rep("eligible=txs[pred][1]==w and auth[pred] is not None and book.available(w)>=a+f+u",
        "eligible=txs[pred][1]==w and auth[pred] is not None")
    rep("        if phase>=PHASE_BASE:chain.receive(j,phase,t);return",
        """        if phase==H3_PHASE:
            add_cpu(protocol.target(j),j,H3_RECEIVE,QUORUM_CHARGE)
            return
        if phase>=PHASE_BASE:chain.receive(j,phase,t);return""")
    start=source.index("    def stage_finish(n,j,kind):")
    end=source.index("    def protocol_debit(j):",start)
    assert "protocol.persist_hold" in source[start:end]
    source=source[:start]+"""    def may_reject(j):
        pred=prev[j][0]
        return pred<0 or done[pred]
    def finish_role(n,j,kind):
        bit=1<<(kind-3)
        assert not role_done[j]&bit
        role_done[j]|=bit
        if dests[j][0]!=dests[j][1] or role_done[j]==3:send(n,txs[j][6],j,1)
    def certified_authorization(j,ok):
        born,w,d,a,f,u,_=txs[j]
        assert auth[j] is None and not role_done[j]&1
        assert role_started[j]&1
        auth[j]=ok;auth_at[j]=t;auth_lats.append(t-born)
        if ok:
            # Projection/check only: the replica already certified the hold.
            assert book.reserve(j,w,a+f+u,t)
        else:
            assert may_reject(j)
            assert book.available(w)<a+f+u
        if multi and j in sender_next:ready(sender_next[j])
        finish_role(dests[j][0],j,3)
    def stage_finish(n,j,kind):
        if kind==3:
            assert auth[j] is None and not role_done[j]&1
            protocol.admit(j)
        else:finish_role(n,j,kind)
"""+source[end:]
    start=source.index("    if QUORUM_MODE:\n        args=")
    end=source.index("    def diagnostic():",start)
    assert "protocol=DurablePilot" in source[start:end]
    source=source[:start]+"""    assert QUORUM_MODE==1 and PERSIST_MODE==1 and RECOVERY_MODE==0 and multi and holding and not fault
    protocol=SharedWallets(initial,owners,GROUPS,REG,txs,send,add_cpu,
                           may_reject,certified_authorization,protocol_debit,protocol_finish,
                           lambda:(bal,fees,ops,outcomes))
"""+source[end:]
    rep("        if RECOVERY_MODE:protocol.tick(t)","        protocol.tick(t,QUORUM_CHARGE)")
    rep("(not RECOVERY_MODE or protocol.ready_to_finish())","protocol.ready_to_finish()")
    rep("if kind>=110:protocol_cpu+=used","if kind in (H3_PUMP,H3_RECEIVE):protocol_cpu+=used")
    rep("                    elif kind>=110:protocol.step(j,kind-100)",
        """                    elif kind==H3_PUMP:protocol.pump(j,t)
                    elif kind==H3_RECEIVE:protocol.receive(j,t)
                    elif kind>=110:raise AssertionError("legacy protocol reached")""")
    rep("assert protocol_cpu==protocol.stats['protocol_messages']*QUORUM_CHARGE",
        "assert protocol_cpu==(protocol.stats['protocol_messages']+protocol.pumps)*QUORUM_CHARGE")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ticks",type=int,default=4)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert 2<=a.ticks<=60
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=0;sim.TIME_WEIGHT=.5
        sim.SCOPE_MODE="off"
        sim.ROUTE_CHARGE=20;sim.TRAIN_CHARGE=50;sim.GROWTH_CHARGE=800
        sim.SYSTEM_CHARGE=20;sim.BLOCK_CHARGE=1;sim.HELPER_CHARGE=20
        initial,txs,rate=sim.workload(a.seed,"corridor")
        initial,txs,intents=sim.mixed_workload(a.seed,initial,txs)
        g,_,_=sim.topology(a.seed,"fcc")
        ih=identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        expected=sim.digest(*sim.reference(initial,txs))
        for ledger,opened in (("r2",False),("dag2",False),("r2",True),("dag2",True)):
            sim.OVERLAY_MODE=2 if opened else 0
            sim.OPEN_MODE=2 if opened else 0
            sim.COST_MODE=1 if opened else 0
            r=engine(a.seed,"fcc","corridor",ledger,round(.5*base_cpu*scale/10),audit=ledger=="r2")
            assert r["oracle_match"] and r["durable_balance_match"] and r["final_held_units"]==0
            assert r["state_hash"]==expected and r["offered"]==len(txs)==r["completed"]
            assert r["source_quorums"]==r["offered"]
            assert r["destination_quorums"]==r["acknowledged"]==r["success"]
            assert r["protocol_rejected"]==r["rejected"]
            assert r["h3_certified_slots"]==r["offered"]+2*r["success"]
            assert r["h3_certified_postings"]==2*r["success"]
            assert r["protocol_cpu_units"]==(r["protocol_messages"]+r["h3_pumps"])*.25
            assert r["original_edges_preserved"]==268
            assert r["growth_final_edges"]==268+r["growth_activated"]-r["cost_growth_retired"]
            assert r["exact_audit_count"]==(r["blocks"] if ledger=="r2" else 0)
            assert r["h3_workload"] and r["h3_max_frame"]<=1000
            assert r["h3_received"]==r["protocol_messages"]
            assert r["h3_remote_bytes"]+r["h3_local_bytes"]==r["protocol_wire_bytes"]
            assert r["route_neural_updates"]==r["inferences"]==0
            assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
            assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
            assert r["overlay_route_jobs"]==r["user_route_messages"]
            assert r["overlay_system_jobs"]==r["system_route_messages"]
            assert r["overlay_block_jobs"]==r["block_route_messages"]
            r.update(candidate=ledger+("_open" if opened else ""),input_hash=ih,ticks=a.ticks)
            rows.append(r);print(json.dumps(r),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        assert len({tuple(r[k] for k in PARITY) for r in rows})==1
    print("PASS",len(rows),"actual H3.3b.2 workload configurations",flush=True)
if __name__=="__main__":main()
