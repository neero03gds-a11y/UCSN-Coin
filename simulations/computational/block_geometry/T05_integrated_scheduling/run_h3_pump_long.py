#!/usr/bin/env python3
"""Long matched H3 ticket regression; no modification to verified smoke.

Increase offered workload from 48 to 720 at the same seed and capacity.
Choose one fixed outage boundary using H0 queue coverage only, never fault
outcomes. Prefer common genuine pending old pump work; otherwise use the
first common nonempty CPU queue boundary and explicitly report missing
overlap coverage. Preserve original physical/financial checks.
"""
import argparse,json,tempfile
from pathlib import Path
import h3_node_physical as physical
import h3_pump_integrated as ticket
from run_three_system_parity import identity,PARITY

class ObservedTickets(ticket.TicketNodeServices):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.overlap_pumps=0
        self.overlap_wallets=set()
        self.overlap_callbacks=0
        self.overlap_callback_wallets=set()

    def old_pending(self,w):
        return any(p.wallet==w and p.generation<self.tickets.current[w][0]
                   for p in self.tickets.pending.values())

    def pump(self,serial,t,node):
        p=self.tickets.pending[serial]
        if (p.generation,p.node)==self.tickets.current[p.wallet] and self.old_pending(p.wallet):
            self.overlap_pumps+=1
            self.overlap_wallets.add(p.wallet)
        return super().pump(serial,t,node)

    def notify(self,w,kind,j,proof):
        if self.old_pending(w):
            self.overlap_callbacks+=1
            self.overlap_callback_wallets.add(w)
        return super().notify(w,kind,j,proof)

    def report(self):
        r=super().report()
        r.update(h3_overlap_pumps=self.overlap_pumps,
                 h3_overlap_wallets=sorted(self.overlap_wallets),
                 h3_overlap_callbacks=self.overlap_callbacks,
                 h3_overlap_callback_wallets=sorted(self.overlap_callback_wallets))
        return r

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ticks",type=int,default=30)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert a.ticks==30 and a.seed==402
    ticket.TicketNodeServices=ObservedTickets
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=ticket.build(Path(tmp))
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=0;sim.TIME_WEIGHT=.5
        sim.SCOPE_MODE="off"
        sim.ROUTE_CHARGE=20;sim.TRAIN_CHARGE=50;sim.GROWTH_CHARGE=800
        sim.SYSTEM_CHARGE=20;sim.BLOCK_CHARGE=1;sim.HELPER_CHARGE=20
        initial,txs,rate=sim.workload(a.seed,"corridor")
        initial,txs,intents=sim.mixed_workload(a.seed,initial,txs)
        assert len(txs)==720
        g,_,_=sim.topology(a.seed,"fcc")
        ih=identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        expected=sim.digest(*sim.reference(initial,txs))
        duration=1520
        physical.DOWN=80;physical.UP=1600
        coverage=False
        for fault in (False,True):
            if fault:
                common_cpu=set.intersection(*(set(r["h3_cpu_start_ticks"]) for r in rows))
                common_pump=set.intersection(*(set(t for t,n in r["h3_ticket_h0_pump_boundaries"] if n>0) for r in rows))
                eligible=common_cpu&common_pump
                coverage=bool(eligible)
                print("LONG_H0_COVERAGE",json.dumps(dict(common_cpu_count=len(common_cpu),
                     common_pump_count=len(common_pump),overlap_boundaries=sorted(eligible))),flush=True)
                assert common_cpu, "BLOCKED: no common genuine queued CPU boundary"
                physical.DOWN=min(eligible if coverage else common_cpu)
                physical.UP=physical.DOWN+duration
                print("LONG_FIXED_TRACE",physical.DOWN,physical.UP,"overlap_expected",coverage,flush=True)
            physical.FAULT=fault
            group=[]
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
                assert r["initial_supply_units"]==r["final_wallet_units"]+r["commission_units"]+r["ops_units"]
                assert r["h3_certified_slots"]==r["offered"]+2*r["success"]
                assert r["h3_certified_postings"]==2*r["success"]
                assert r["protocol_cpu_units"]==(r["protocol_messages"]+r["h3_pumps"])*.25
                assert r["h3_ticket_stats"]["scheduled"]==r["h3_ticket_stats"]["completed_charged"]==r["h3_pumps"]
                assert r["original_edges_preserved"]==268
                assert r["growth_final_edges"]==268+r["growth_activated"]-r["cost_growth_retired"]
                assert r["exact_audit_count"]==(r["blocks"] if ledger=="r2" else 0)
                assert r["h3_max_frame"]<=1000 and r["h3_received"]==r["protocol_messages"]
                assert r["h3_delivered_frames"]+r["h3_service_dropped_frames"]==r["protocol_messages"]
                assert r["h3_remote_bytes"]+r["h3_local_bytes"]==r["protocol_wire_bytes"]
                assert r["route_neural_updates"]==r["inferences"]==0
                assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
                assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
                assert r["overlay_route_jobs"]==r["user_route_messages"]
                assert r["overlay_system_jobs"]==r["system_route_messages"]
                assert r["overlay_block_jobs"]==r["block_route_messages"]
                assert r["h3_service_fault"]==fault
                if fault:
                    assert r["h3_switched_wallets"]==r["h3_expected_switches"] and r["h3_switched_wallets"]>=2
                    assert r["h3_progress_switched_wallets"]>=1
                    assert r["h3_role_redirected_count"]>0
                    assert r["h3_service_dropped_frames"]==0 and r["h3_callbacks_during_outage"]>0
                    assert r["h3_physical"]["offline_ticks"]==duration
                    assert r["h3_cpu_queue_at_down"]>0
                    assert r["h3_physical"]["diag_cpu_budget_offline"]==r["h3_physical"]["diag_actual_cpu_used_offline"]==0
                    assert r["h3_physical"]["blocked_edge_ticks"]>0 and r["h3_physical"]["blocked_cpu_task_ticks"]>0
                else:
                    assert not r["h3_fault_trace"] and not r["h3_service_dropped_frames"]
                    assert not r["h3_physical"]["physical_trace"]
                    assert r["h3_role_redirected_count"]==0
                r.update(candidate=ledger+("_open" if opened else ""),input_hash=ih,ticks=a.ticks,
                         overlap_expected=bool(fault and coverage))
                group.append(r);rows.append(r)
                print(json.dumps(r),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
                if fault and coverage:
                    assert r["h3_ticket_pending_at_switch"], "H0 overlap not reproduced"
                    assert r["h3_overlap_pumps"]>0, "replacement pump did not progress with old queued work"
                    assert r["h3_overlap_callbacks"]>0, "no same-wallet certified callback while old work remained pending"
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert all(r["h3_fault_trace"]==group[0]["h3_fault_trace"] for r in group)
        assert len(rows)==8 and len({r["input_hash"] for r in rows})==1
        assert len({r["state_hash"] for r in rows})==1
    print("PASS",len(rows),"long H3 ticket regression; overlap_expected",coverage,flush=True)

if __name__=="__main__":main()
