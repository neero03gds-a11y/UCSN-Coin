#!/usr/bin/env python3
"""H3.3c.2c.3b.1: actual M1 CPU pump tickets, retained-state control.

Preserve the verified original physical-pause adapter and fault trace.
One CPU job has an immutable ticket (wallet, generation, node, serial).
The old queued job remains charged and drains, but no longer owns the
replacement's scheduling flag. No role retransmission or neighbor wire
traffic in this slice. Local helper/routing tests remain focused only.
"""
import importlib
from pathlib import Path
import h3_node_physical as physical
from h3_node_physical import PHASE,PUMP,RECEIVE
from h3_local_neighbor_policy import Pumps
from run_three_modes import patch

build_physical=physical.build

class TicketNodeServices(physical.PhysicalNodeServices):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.tickets=Pumps()
        for w in self.s:
            self.tickets.activate(w,0,self.s[w].r.node)
        self.pending_at_switch=[]
        self.h0_pump_boundaries=[]
        self.max_pending_tickets=0
        self.replacement_pumps_during=0
        self.stale_completed_nodes=[]

    def observe_pump_boundary(self,t,horizon):
        # A ticket in pending is still in the actual engine CPU queue.
        # Observation only; it does not affect fault timing or scheduling.
        if not self.fault and t>=horizon:
            old=[p for p in self.tickets.pending.values()
                 if p.wallet in self.switches and p.node==self.node]
            if old:
                self.h0_pump_boundaries.append([t,len(old)])

    def tick(self,t,charge):
        self.diag_clock=t
        if self.fault and t>=physical.DOWN and not self.switched:
            self.offline=True
            for w,new in sorted(self.switches.items()):
                old=self.tickets.active.get(w)
                if old is not None:
                    assert old.node==self.node
                    self.pending_at_switch.append([w,old.serial,old.node])
                self.s[w].deactivate()
                self.switch_floors[w]=self.observed[w]
                self.s[w]=self.controllers[w,new]
                self.s[w].activate(self.switch_floors[w])
                # Invalidate only the old scheduling ownership. Its actual
                # pending CPU ticket and already incurred work remain.
                self.tickets.activate(w,self.tickets.current[w][0]+1,new)
                self.scheduled.discard(w)
                self.pump_leaders.pop(w,None)
            self.active.update(self.affected)
            self.switched=True
            self.fault_trace.append([t,"wallet_services_down",self.node,
                                     [[w,n] for w,n in sorted(self.switches.items())]])
        if self.fault and t>=physical.UP and not self.recovered:
            self.offline=False
            self.recovered=True
            self.active.update(self.affected)
            self.fault_trace.append([t,"wallet_services_up",self.node])
        assert self.scheduled==set(self.tickets.active)
        assert set(self.pump_leaders)==self.scheduled
        if t%40:return
        for w in sorted(self.active-self.scheduled):
            p=self.tickets.schedule(w)
            assert p is not None and p.node==self.s[w].r.node
            assert not self.offline or p.node!=self.node
            self.scheduled.add(w)
            self.pump_leaders[w]=p.node
            self.diag(w,"pump_scheduled")
            # Serial, not wallet ID, travels through the real M1 CPU queue.
            self.submit(p.node,p.serial,PUMP,charge)
        self.max_pending_tickets=max(self.max_pending_tickets,len(self.tickets.pending))

    def pump(self,serial,t,node):
        p=self.tickets.pending[serial]
        w=p.wallet
        self.pumps+=1  # every actual completed M1 job, including old ones
        self.diag(w,"pump_executed")
        valid=self.tickets.complete(p,node)
        if not valid:
            self.stale_pumps+=1
            self.stale_completed_nodes.append([p.wallet,p.serial,node,t])
            self.diag(w,"stale_pump_executed")
            # No removal of another ticket's ownership or wallet work.
            assert self.scheduled==set(self.tickets.active)
            return
        assert p.node==self.s[w].r.node
        assert self.pause.available(node)
        self.scheduled.remove(w)
        assert self.pump_leaders.pop(w)==node
        if self.offline and w in self.switches:self.replacement_pumps_during+=1
        s=self.s[w]
        if s.auth:self.diag(w,"pump_with_admission")
        if s.debits:self.diag(w,"pump_with_settlement")
        if s.active is not None:self.diag(w,"pump_with_round")
        for j in list(s.auth):
            if self.may_reject(j):s.enable_reject(j)
        for msg in s.poll():self.emit(msg)
        if s.idle():self.active.discard(w)

    def ready_to_finish(self):
        return not self.tickets.pending and super().ready_to_finish()

    def report(self):
        assert not self.tickets.pending and not self.tickets.active
        assert self.tickets.stats["scheduled"]==self.tickets.stats["completed_charged"]==self.pumps
        assert self.tickets.stats["stale"]==self.stale_pumps==len(self.stale_completed_nodes)
        # Each superseded in-flight CPU ticket must eventually be charged
        # and complete as stale; it may never invoke a wallet callback.
        assert sorted(x[1] for x in self.pending_at_switch)==sorted(x[1] for x in self.stale_completed_nodes)
        if self.fault:assert self.replacement_pumps_during>0
        else:assert not self.pending_at_switch and not self.stale_pumps
        result=super().report()
        result.update(h3_ticket_scheduler=True,h3_ticket_stats=dict(self.tickets.stats),
            h3_ticket_pending_at_switch=self.pending_at_switch,
            h3_ticket_stale_completed=self.stale_completed_nodes,
            h3_ticket_replacement_pumps_during=self.replacement_pumps_during,
            h3_ticket_peak_pending=self.max_pending_tickets,
            h3_ticket_h0_pump_boundaries=self.h0_pump_boundaries)
        return result

def build(work):
    engine,sim,stage,base_cpu,scale=build_physical(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    source=patch(source,
        "from h3_node_physical import PhysicalNodeServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE",
        "from h3_pump_integrated import TicketNodeServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE")
    source=patch(source,"elif kind==H3_PUMP:protocol.pump(j,t)",
        "elif kind==H3_PUMP:protocol.pump(j,t,n)")
    source=patch(source,"        pause.advance(t)\n        protocol.tick(t,QUORUM_CHARGE)",
        "        protocol.observe_pump_boundary(t,horizon)\n        pause.advance(t)\n        protocol.tick(t,QUORUM_CHARGE)")
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

if __name__=="__main__":
    # Use the unchanged verified eight-arm runner, invariant checks,
    # input hashes and fixed early-outage trace. Its globals remain in
    # h3_node_physical, the same module the subclass references.
    physical.build=build
    physical.main()
