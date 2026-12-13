#!/usr/bin/env python3
"""Read-only-behavior diagnosis of blocked I3a2b; no production fix.
Instrument actual calls, retain original runner and assertion, and expose
positive queued-old-address and negative already-updated-address controls.
"""
from collections import Counter
import json,linecache,tempfile
from pathlib import Path
import run_h3_l2_integrated_i3a2b as original
from h3_i3a2b_physical_wire import PhysicalWire,MAINTENANCE
from h3_i3a2b_physical_cpu import PhysicalCPU
from h3_i2c2b_address_wire import Notice,SERVICE,NEW,BRANCHES
from h3_l2_replica import signed
from h3_message_adapter import fragment
from run_h3_l2_integrated_i2c1 import Frames,old

class AuditWire(PhysicalWire):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.audit=Counter();self.binding_events=[];self.in_redirect=False
        self.old_admissions=set();self.old_retargeted=set()
    def install(self,n,body):
        before=self.binding[n].current[SERVICE].generation
        result=super().install(n,body)
        after=self.binding[n].current[SERVICE].generation
        if after!=before:
            self.binding_events.append([self.now,n,before,after,len(self.queues[n,SERVICE]) if n in BRANCHES else 0])
        return result
    def update_target(self,p,n):
        new=super().update_target(p,n)
        if p.dst==SERVICE and n in BRANCHES:
            if self.in_redirect:
                self.audit["redirect_examined"]+=1
                if new.target!=p.target:
                    assert p.serial in self.old_admissions
                    self.old_retargeted.add(p.serial)
                    self.audit["redirect_changed"]+=1
            else:
                self.audit["service_branch_ingress"]+=1
                if new.target!=p.target:self.audit["ingress_changed"]+=1
                if new.target==SERVICE:
                    self.audit["old_queue_admission"]+=1
                    assert p.serial not in self.old_admissions
                    self.old_admissions.add(p.serial)
                elif new.target==NEW:self.audit["new_queue_admission"]+=1
                else:raise AssertionError("unexpected physical target")
            assert (new.frame,new.src,new.dst,new.visited,new.serial)==(p.frame,p.src,p.dst,p.visited,p.serial)
        return new
    def redirect_node(self,n):
        self.audit["redirect_callbacks"]+=1
        self.in_redirect=True
        try:return super().redirect_node(n)
        finally:self.in_redirect=False
    def evidence(self):
        return dict(audit=dict(self.audit),binding_events=self.binding_events,
                    unique_old_admissions=len(self.old_admissions),
                    unique_old_retargeted=len(self.old_retargeted),
                    pending=self.pending(),cpu_pending=self.cpu.pending())

def control(scenario,at,expect_old):
    st=Counter();cpu=PhysicalCPU();wire=AuditWire("fixed",scenario,0,st,cpu)
    message=signed(old.KEYS,1,dict(src=1,dst=SERVICE,kind="address_diagnostic",payload="x"))
    z,=fragment(message);out=[]
    for t in range(260):
        if t==at:wire.submit(1,SERVICE,z,t)
        out+=wire.tick(t)
    c=cpu.report();ev=wire.evidence()
    print("I3A2B_DIAG_CONTROL",json.dumps(dict(scenario=scenario,at=at,expected_old=expect_old,evidence=ev,stats=dict(st),cpu=c),sort_keys=True),flush=True)
    assert out==[(1,SERVICE,z,NEW)]
    assert Frames(Counter()).receive(1,SERVICE,z,260)==message
    assert st["hops"]==3 and st["hop_bytes"]==3*len(z)
    assert st["binding_updates"]==4 and st["control_delivered"]==15
    assert st["address_retargets"]==1 and st["new_address_delivered"]==1
    assert not ev["pending"] and not ev["cpu_pending"]
    assert c.get("cpu_completed_redirect",0)==wire.audit["redirect_callbacks"]
    assert c.get("cpu_used_redirect_msu",0)==wire.audit["redirect_callbacks"]*MAINTENANCE
    if expect_old:
        assert wire.audit["old_queue_admission"]==1 and wire.audit["redirect_changed"]==1
        assert wire.audit["ingress_changed"]==0 and st["address_suffix_repairs"]==1
        assert c["cpu_completed_redirect"]>0
    else:
        assert wire.audit["old_queue_admission"]==wire.audit["redirect_callbacks"]==0
        assert wire.audit["ingress_changed"]==1 and st["address_suffix_repairs"]==0

def reproduce():
    before=original.PhysicalWire;original.PhysicalWire=AuditWire
    try:
        with tempfile.TemporaryDirectory() as tmp:
            try:original.run(Path(tmp),"branch_pause",0,"fixed")
            except AssertionError as error:
                tb=error.__traceback__
                while tb.tb_next:tb=tb.tb_next
                line=linecache.getline(tb.tb_frame.f_code.co_filename,tb.tb_lineno).strip()
                loc=tb.tb_frame.f_locals
                assert tb.tb_frame.f_code is original.run.__code__,(line,str(error))
                assert line=="assert stats['cpu_completed_redirect']>0",line
                wire=loc["wire"];st=loc["stats"];ev=wire.evidence()
                from h3_wallet_replica import digest
                result=dict(scenario="branch_pause",seed=0,mode="fixed",assertion=line,
                            evidence=ev,stats=dict(st),input_hash=loc["br"]["input_hash"],
                            state_hash=digest(loc["s"]),slots=loc["slots"])
                print("I3A2B_DIAG_REPRO",json.dumps(result,sort_keys=True),flush=True)
                # The original assertion has NOT been bypassed: its exception
                # is the observed result. Test the causal explanation only.
                assert result["input_hash"]=="fd049f0558c3fb1d414e7ce20ddf4a92f5525361ef720a02609e7973220dedd3"
                assert result["state_hash"]=="bcc3b0b084206c1eb1a675a2493e9521dbd8b00b66f513e70f026af76e4a9afc"
                assert result["slots"]==14
                assert st["cpu_completed_redirect"]==0
                assert wire.audit["old_queue_admission"]==wire.audit["redirect_callbacks"]==0
                assert wire.audit["service_branch_ingress"]==wire.audit["new_queue_admission"]==wire.audit["ingress_changed"]>0
                assert st["address_suffix_repairs"]==0 and st["address_retargets"]==wire.audit["ingress_changed"]
                assert not ev["pending"] and not ev["cpu_pending"]
            else:raise AssertionError("original blocked case unexpectedly passed")
    finally:original.PhysicalWire=before

if __name__=="__main__":
    control("normal",12,True)
    control("branch_pause",0,False)
    reproduce()
    print("I3A2B_DIAG_PASS 2 controls and 1 reproduced assertion; NOT integrated gate pass",flush=True)
