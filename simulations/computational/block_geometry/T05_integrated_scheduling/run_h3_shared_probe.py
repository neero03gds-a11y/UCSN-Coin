#!/usr/bin/env python3
"""H3.3a actual certified envelope traffic on shared deterministic M1.

This first integration slice uses separate diagnostic wallets. Original
workload still uses H0-H2 authorization. Do not claim integrated H3
financial authorization, failure takeover, or protocol throughput.
"""
import argparse,importlib,json,tempfile
from pathlib import Path
from run_structural_factorial import build as build_shared,measured_cost
from run_three_modes import patch
from run_three_system_parity import identity,PARITY
from h3_shared_probe import PHASE,PUMP,RECEIVE

def build(work):
    engine,sim,stage,base_cpu,scale=build_shared(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("QUORUM_MODE=0","""QUORUM_MODE=0
from h3_shared_probe import SharedProbe,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE
H3_CHARGE=250
""")
    rep("from three_modes import Modes, ClassQueue, serve_classes, packet_class, LocalMaps, NAMES",
        """from three_modes import Modes, ClassQueue, serve_classes, packet_class as old_packet_class, LocalMaps, NAMES
def packet_class(pkt,intents,phase_base):
    return 1 if pkt[1]==H3_PHASE else old_packet_class(pkt,intents,phase_base)""")
    rep("    protocol=None;protocol_cpu=0;protocol_results={}",
        "    protocol=None;protocol_cpu=0;protocol_results={}\n    h3_cpu=0")
    rep("        if phase>=PHASE_BASE:chain.receive(j,phase,t);return",
        """        if phase==H3_PHASE:
            add_cpu(probe.target(j),j,H3_RECEIVE,H3_CHARGE)
            return
        if phase>=PHASE_BASE:chain.receive(j,phase,t);return""")
    rep("    for t in range(horizon+MAX_DRAIN+1):\n        if RECOVERY_MODE:protocol.tick(t)",
        """    probe=SharedProbe([GROUPS[r] for r in range(8)],send,add_cpu,total)
    for t in range(horizon+MAX_DRAIN+1):
        probe.tick(t,H3_CHARGE)
        if RECOVERY_MODE:protocol.tick(t)""")
    rep("and (not RECOVERY_MODE or protocol.ready_to_finish())):break",
        "and (not RECOVERY_MODE or protocol.ready_to_finish()) and probe.ready()):break")
    rep("                if kind>=110:protocol_cpu+=used",
        """                if kind>=110:protocol_cpu+=used
                if kind in (H3_PUMP,H3_RECEIVE):h3_cpu+=used""")
    rep("                    elif kind>=110:protocol.step(j,kind-100)",
        """                    elif kind==H3_PUMP:probe.pump(j,t)
                    elif kind==H3_RECEIVE:probe.receive(j,t)
                    elif kind>=110:protocol.step(j,kind-100)""")
    rep("cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu+overlay_cpu and",
        "cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu+overlay_cpu+h3_cpu and")
    rep("        out.update(persist_mode=PERSIST_MODE,recovery_mode=RECOVERY_MODE)",
        """        assert probe.ready()
        if probe.complete_at is None:probe.complete_at=t
        out.update(probe.report())
        assert h3_cpu==(out["h3_probe_pumps"]+out["h3_probe_frames"])*H3_CHARGE
        out.update(h3_probe_cpu_units=h3_cpu/CPU_SCALE)
        out.update(persist_mode=PERSIST_MODE,recovery_mode=RECOVERY_MODE)""")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ticks",type=int,default=10)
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
        for ledger,opened in (("r2",False),("dag2",False),("r2",True),("dag2",True)):
            sim.OVERLAY_MODE=2 if opened else 0
            sim.OPEN_MODE=2 if opened else 0
            sim.COST_MODE=1 if opened else 0
            r=engine(a.seed,"fcc","corridor",ledger,round(.5*base_cpu*scale/10),audit=ledger=="r2")
            assert r["oracle_match"] and r["durable_balance_match"] and r["final_held_units"]==0
            assert r["original_edges_preserved"]==268
            assert r["growth_final_edges"]==268+r["growth_activated"]-r["cost_growth_retired"]
            assert r["exact_audit_count"]==(r["blocks"] if ledger=="r2" else 0)
            assert r["h3_probe_conserved"] and r["h3_probe_max_frame"]<=1000
            assert r["route_neural_updates"]==r["inferences"]==0
            assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
            assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
            r.update(candidate=ledger+("_open" if opened else ""),input_hash=ih,ticks=a.ticks,
                     h3_probe_only=True)
            rows.append(r);print(json.dumps(r),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
        assert len({tuple(r[k] for k in PARITY) for r in rows})==1
    print("PASS",len(rows),"shared M1 H3.3a diagnostic configurations",flush=True)
if __name__=="__main__":main()
