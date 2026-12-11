#!/usr/bin/env python3
"""H3.3c.2a: first shared M1 coordinator-service interruption smoke.

One selected source wallet uses the verified takeover scheduler in both H0
and fault cohorts; all other wallets retain the verified H0 scheduler.
Physical nodes, other wallets and routes remain online. A deterministic
external driver interrupts the old wallet replica service, not a physical
node, and selects the replacement. No autonomous election or H5 claim.
All emitted frames (including dropped service deliveries) and stale pump
jobs consume the original shared M1 resources. No remote state reads.
"""
import argparse, importlib, json, tempfile
from pathlib import Path
from h3_shared_wallets import SharedWallets, PHASE, PUMP, RECEIVE
from h3_takeover_scheduler import ClientJournal, TakeoverScheduler
from h3_wallet_replica import decode
from run_h3_shared_wallets import build as build_h0
from run_three_modes import patch
from run_three_system_parity import identity, PARITY

FAULT = False
DOWN, UP = 80, 1600

class SharedTakeover(SharedWallets):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.w = self.txs[0][1]
        ns=self.members[self.w]
        self.old,self.new=ns[:2]
        self.journal=ClientJournal()
        self.controllers={n:TakeoverScheduler(self.e[self.w,n],self.b[self.w,n],
                 lambda kind,j,proof:self.notify(self.w,kind,j,proof),self.journal)
                 for n in ns}
        self.s[self.w]=self.controllers[self.old]
        self.s[self.w].activate()
        self.observed=-1
        self.fault=FAULT
        self.offline=False
        self.switched=False
        self.recovered=False
        self.clock=0
        self.pump_leaders={}
        self.dropped=0
        self.dropped_bytes=0
        self.stale_pumps=0
        self.during=0
        self.switch_floor=None
        self.fault_trace=[]

    def emit(self,p):
        if p.get("wallet")==self.w and p.get("kind") in ("prepare","accept","commit"):
            self.observed=max(self.observed,p["ballot"])
        super().emit(p)

    def notify(self,w,kind,j,proof):
        if w!=self.w:
            return super().notify(w,kind,j,proof)
        # Parent callback's static-leader assertion is replaced by the
        # exact local certificate at the currently active endpoint.
        s=self.s[w]
        assert s.enabled and (not self.offline or s.r.node!=self.old)
        c=self.v.certified(proof,kind)
        assert c is not None and self.v(c) and c["wallet"]==w and c["tx"]==j
        assert s.r.certificate(decode(proof)["slot"])[1]==c
        self.events[kind,j]+=1
        assert self.events[kind,j]==1
        if self.offline:self.during+=1
        _,src,dst,a,f,u,_=self.txs[j]
        if kind in ("hold","reject"):
            assert w==src and j not in self.decisions
            ok=kind=="hold"
            self.decisions[j]=(ok,proof)
            self.stats["source_quorums"]+=1
            if not ok:self.stats["rejected"]+=1
            self.authorize(j,ok)
        elif kind=="debit":
            assert w==src and self.pending[j] and self.events["hold",j]==1
            self.inflight+=a
            self.peak=max(self.peak,self.inflight)
            self.debit(j)
        else:
            assert kind=="credit" and w==dst and self.pending[j] and self.events["debit",j]==1
            self.inflight-=a
            assert self.inflight>=0
            self.stats["destination_quorums"]+=1
            self.finish(j,True)

    def receive(self,j,t):
        k,f,key=self.frames.pop(j)
        self.flight.remove(key)
        self.received+=1
        if self.offline and k==(self.w,self.old):
            self.dropped+=1
            self.dropped_bytes+=len(f)
            return
        p=self.a[k].feed(f,t)
        if p is None:return
        if "source_wallet" in p:
            out=self.b[k].receive(p)
        elif k[0]==self.w:
            out=self.controllers[k[1]].receive(p)
        else:
            out=self.e[k].receive(p)
        if k[1]==self.s[k[0]].r.node:self.active.add(k[0])
        for q in out:self.emit(q)

    def tick(self,t,charge):
        self.clock=t
        if self.fault and t>=DOWN and not self.switched:
            self.s[self.w].deactivate()
            self.offline=True
            self.switch_floor=self.observed
            self.s[self.w]=self.controllers[self.new]
            self.s[self.w].activate(self.switch_floor)
            self.active.add(self.w)
            self.switched=True
            self.fault_trace.append([t,"service_down",self.w,self.old,self.new])
        if self.fault and t>=UP and not self.recovered:
            self.offline=False
            self.recovered=True
            self.active.add(self.w)
            self.fault_trace.append([t,"service_up",self.w,self.old,self.new])
        if t%40:return
        for w in sorted(self.active-self.scheduled):
            self.scheduled.add(w)
            n=self.s[w].r.node
            self.pump_leaders[w]=n
            self.submit(n,w,PUMP,charge)

    def pump(self,w,t):
        self.scheduled.remove(w)
        self.pumps+=1
        n=self.pump_leaders.pop(w)
        s=self.s[w]
        if n!=s.r.node or (w==self.w and self.offline and n==self.old):
            # Charged queued work is discarded, never moved for free.
            self.stale_pumps+=1
            return
        for j in list(s.auth):
            if self.may_reject(j):s.enable_reject(j)
        for p in s.poll():self.emit(p)
        if s.idle():self.active.discard(w)

    def ready_to_finish(self):
        return (not self.fault or self.recovered) and super().ready_to_finish()

    def report(self):
        # Reconciliation reads all replicas only after the workload drains.
        # The base H0 report expects the active bridge first; this is a
        # report-only view, never a membership or certificate-order change.
        actual=self.members
        leader=self.s[self.w].r.node
        self.members=dict(actual)
        self.members[self.w]=(leader,)+tuple(n for n in actual[self.w] if n!=leader)
        if self.fault:
            assert self.switched and self.recovered and not self.offline
            assert self.dropped>0 and self.during>0
        assert not self.pump_leaders
        s=self.s[self.w]
        assert s.idle() and len(self.journal.notified)==self.journal.cursor
        result=super().report()
        result.update(h3_service_fault=self.fault,h3_fault_trace=self.fault_trace,
            h3_fault_wallet=self.w,h3_fault_old=self.old,h3_fault_new=self.new,
            h3_active_leader=leader,h3_observed_floor=self.switch_floor,
            h3_service_dropped_frames=self.dropped,h3_service_dropped_bytes=self.dropped_bytes,
            h3_delivered_frames=self.received-self.dropped,h3_stale_pumps=self.stale_pumps,
            h3_callbacks_during_outage=self.during,h3_target_slots=self.journal.cursor)
        return result

def build(work):
    engine,sim,stage,base_cpu,scale=build_h0(work)
    file=work/"engine/integrated_sim.py"
    source=patch(file.read_text(),
        "from h3_shared_wallets import SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE",
        "from h3_shared_takeover import SharedTakeover as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE")
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ticks",type=int,default=2)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert 2<=a.ticks<=4
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import h3_shared_takeover as adapter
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
        for fault in (False,True):
            adapter.FAULT=fault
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
                assert r["h3_certified_slots"]==r["offered"]+2*r["success"]
                assert r["h3_certified_postings"]==2*r["success"]
                assert r["protocol_cpu_units"]==(r["protocol_messages"]+r["h3_pumps"])*.25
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
                    assert r["h3_active_leader"]==r["h3_fault_new"]
                    assert r["h3_service_dropped_frames"]>0 and r["h3_callbacks_during_outage"]>0
                else:
                    assert not r["h3_fault_trace"] and not r["h3_service_dropped_frames"]
                r.update(candidate=ledger+("_open" if opened else ""),input_hash=ih,ticks=a.ticks)
                group.append(r);rows.append(r)
                print(json.dumps(r),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert all(r["h3_fault_trace"]==group[0]["h3_fault_trace"] for r in group)
        assert len(rows)==8 and len({r["input_hash"] for r in rows})==1
        assert len({r["state_hash"] for r in rows})==1
    print("PASS",len(rows),"H3 shared coordinator-service smoke configurations",flush=True)

if __name__=="__main__":main()
