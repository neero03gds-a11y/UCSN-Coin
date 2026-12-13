"""I3a2b causal address-redirect audit, without changing physical behavior.

The original runner's unconditional redirect-count requirement is not a
correct coverage obligation when every packet enters after a binding update.
Audit every actual service-branch ingress and final-hop departure, including
packets lost on that hop. No route, CPU, timing or monetary policy changes.
"""
from collections import Counter
import json
import h3_i3a2b_physical_wire as physical
from diagnose_i3a2b_redirect import AuditWire
from h3_i3a2b_physical_cpu import PhysicalCPU
from h3_i2c2b_address_wire import Notice,SERVICE,NEW,BRANCHES
from h3_l2_replica import signed
from h3_message_adapter import fragment
from run_h3_l2_integrated_i2c1 import Frames,old

def identity(p):
    return p.src,p.dst,p.frame,p.visited,p.serial,p.branch

class CheckedWire(AuditWire):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.admissions={}
        self.departures={}
        self.required_at_binding=set()

    def install(self,n,body):
        before=self.binding[n].current[SERVICE].generation
        result=super().install(n,body)
        after=self.binding[n].current[SERVICE].generation
        if after!=before and n in BRANCHES:
            # Snapshot actual unsent obligations at the instant a locally
            # verified new binding becomes effective, not a fault oracle.
            for p in self.queues[n,SERVICE]:
                assert p.serial in self.old_admissions and p.serial not in self.departures
                self.required_at_binding.add(p.serial)
        return result

    def update_target(self,p,n):
        new=super().update_target(p,n)
        if p.dst!=SERVICE or n not in BRANCHES:return new
        b=self.binding[n].current[SERVICE]
        assert (new.generation,new.target)==(b.generation,b.leader)
        assert identity(new)==identity(p)
        if self.in_redirect:
            assert p.serial in self.admissions and p.serial not in self.departures
            assert self.admissions[p.serial]==(identity(p),SERVICE,0)
        else:
            assert p.serial not in self.admissions
            self.admissions[p.serial]=(identity(new),new.target,new.generation)
        return new

    def check_departure(self,e,p):
        n,d=e
        if isinstance(p,Notice) or n not in BRANCHES or p.dst!=SERVICE:return
        assert p.serial in self.admissions and p.serial not in self.departures
        ident,initial_target,initial_gen=self.admissions[p.serial]
        assert identity(p)==ident
        local=self.binding[n].current[SERVICE]
        assert (p.generation,p.target,d)==(local.generation,local.leader,local.leader),(
            "stale service departure after local binding update",p.serial,e,p.generation,local.generation)
        if initial_target==SERVICE and d==NEW:
            assert p.serial in self.old_retargeted
        else:
            assert (d,p.generation)==(initial_target,initial_gen)
            assert p.serial not in self.old_retargeted
        self.departures[p.serial]=d

    def tick(self,t):
        # Observe actual M1 dispatch before the original callback charges
        # bytes, samples loss and schedules flight. Restore the original
        # function even on assertion failure; the runner is single-threaded.
        original=physical.serve_classes
        def checked(queues,order,node_cap,edge_cap,tick,send):
            def send_checked(e,p,c):
                self.check_departure(e,p)
                return send(e,p,c)
            return original(queues,order,node_cap,edge_cap,tick,send_checked)
        physical.serve_classes=checked
        try:return super().tick(t)
        finally:physical.serve_classes=original

    def check_coverage(self,cpu_stats):
        assert not self.pending() and not self.cpu.pending()
        a=self.audit;s=self.stats
        old_sent={serial for serial,target in self.departures.items() if target==SERVICE}
        new_sent={serial for serial,target in self.departures.items() if target==NEW}
        old=self.old_admissions;changed=self.old_retargeted
        new_at_ingress=set(self.admissions)-old
        assert set(self.admissions)==set(self.departures)
        assert not old_sent & changed and old==old_sent|changed
        assert not new_at_ingress & changed and new_sent==new_at_ingress|changed
        assert self.required_at_binding==changed
        assert len(old)==a["old_queue_admission"]
        assert len(new_at_ingress)==a["new_queue_admission"]==a["ingress_changed"]
        assert len(self.admissions)==a["service_branch_ingress"]
        assert len(changed)==a["redirect_changed"]==s["address_suffix_repairs"]
        assert s["address_retargets"]==a["ingress_changed"]+a["redirect_changed"]
        assert cpu_stats.get("cpu_completed_redirect",0)==a["redirect_callbacks"]
        assert cpu_stats.get("cpu_enqueued_redirect",0)==a["redirect_callbacks"]
        assert cpu_stats.get("cpu_used_redirect_msu",0)==a["redirect_callbacks"]*physical.MAINTENANCE
        assert not changed or a["redirect_callbacks"]>0
        return dict(address_audit_ingress=len(self.admissions),address_audit_old_admitted=len(old),
                    address_audit_new_at_ingress=len(new_at_ingress),address_audit_old_sent=len(old_sent),
                    address_audit_new_sent=len(new_sent),address_audit_required=len(self.required_at_binding),
                    address_audit_redirected=len(changed),address_audit_redirect_callbacks=a["redirect_callbacks"],
                    address_audit_old_queue_at_binding=sum(event[-1] for event in self.binding_events if event[1] in BRANCHES))

def controls():
    for scenario,at,target,expected in (
        ("normal",12,NEW,(1,0,0,1)),
        ("branch_pause",0,NEW,(0,1,0,0)),
        ("normal",0,SERVICE,(1,0,1,0))):
        st=Counter();cpu=PhysicalCPU();wire=CheckedWire("fixed",scenario,0,st,cpu)
        m=signed(old.KEYS,1,dict(src=1,dst=SERVICE,kind="address_diagnostic",payload="x"))
        z,=fragment(m);out=[]
        for t in range(260):
            if t==at:wire.submit(1,SERVICE,z,t)
            out+=wire.tick(t)
        c=cpu.report();r=wire.check_coverage(c)
        assert out==[(1,SERVICE,z,target)]
        assert Frames(Counter()).receive(1,SERVICE,z,260)==m
        assert st["hops"]==3 and st["hop_bytes"]==3*len(z)
        assert st["binding_updates"]==4 and st["control_delivered"]==15
        actual=tuple(r[k] for k in ("address_audit_old_admitted","address_audit_new_at_ingress",
                                     "address_audit_old_sent","address_audit_redirected"))
        assert actual==expected,(scenario,at,actual,expected)
        print("I3A2B_CAUSAL_CONTROL",json.dumps(dict(scenario=scenario,at=at,target=target,**r),sort_keys=True),flush=True)

    # Mutation control: omit an actually required redirect; the new audit
    # must reject the old physical departure after generation changed.
    class MissingRedirect(CheckedWire):
        def redirect_node(self,n):
            pass
    st=Counter();cpu=PhysicalCPU();wire=MissingRedirect("fixed","normal",0,st,cpu)
    m=signed(old.KEYS,1,dict(src=1,dst=SERVICE,kind="address_diagnostic",payload="x"))
    z,=fragment(m)
    try:
        for t in range(260):
            if t==12:wire.submit(1,SERVICE,z,t)
            wire.tick(t)
    except AssertionError as e:
        assert e.args and isinstance(e.args[0],tuple) and e.args[0][0]=="stale service departure after local binding update",e
        print("I3A2B_CAUSAL_MUTATION_REJECTED",repr(e.args[0]),flush=True)
    else:raise AssertionError("missing required redirect was not detected")
