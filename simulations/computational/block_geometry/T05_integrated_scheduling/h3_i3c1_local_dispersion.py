"""I3c1: local SYSTEM frame dispersion on existing two relay branches.

No extra links, duplicate sends, financial delegation or fault oracle.
Reuse original passive BranchMonitor score and unsent suffix repair.
Charge each new local choice as a FIFO CPU job; audit actual departures.
"""
from collections import Counter
from h3_i3a2b_causal_redirect import CheckedWire
from h3_i3b3_serialized_wire import SerializedWire
from h3_i3a2b_physical_wire import MAINTENANCE
from h3_i2c2b_address_wire import Notice
from h3_i2c2_relay_wire import BRANCHES, MEMBERS
from h3_i3a2b_physical_cpu import PhysicalCPU
from h3_l2_replica import signed
from h3_message_adapter import fragment
from run_h3_l2_integrated_i2c1 import old

CHOICE_COST=MAINTENANCE

def identity(p):
    return p.src,p.dst,p.frame,p.visited,p.serial,p.generation,p.target

def branch_choice(scores,queued,serial):
    # Existing hard/soft pressure and stall take priority. Actual local
    # bytes resolve coarse-depth ties, then deterministic serial parity.
    preferred=BRANCHES[serial%len(BRANCHES)]
    return min(BRANCHES,key=lambda b:(scores[b][:3],queued[b],
                                      scores[b][3:],b!=preferred,b))

class DispersionMixin:
    def __init__(self,*args,dispersion=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.dispersion=dispersion
        assert not dispersion or self.mode=="neighbor"
        self.dispersion_choices={}
        self.dispersion_departures={}
    def arrive(self,p,a,b):
        if self.dispersion and not isinstance(p,Notice) and b==10+p.src:
            # The physical ingress job has already been charged. Route
            # selection is additional work on the same physical relay FIFO.
            self.cpu.add(b,"dispersion_select",CHOICE_COST,
                         lambda p=p,a=a,b=b:self.finish_choice(p,a,b))
        else:
            super().arrive(p,a,b)
    def finish_choice(self,p,a,b):
        super().arrive(p,a,b)
    def select(self,p,n,t):
        if not self.dispersion:
            return super().select(p,n,t)
        assert p.visited==(p.src,n) and n==10+p.src
        assert p.serial not in self.dispersion_choices
        scores={b:self.score(n,b,t) for b in BRANCHES}
        queued={b:sum(self.size(z) for z in self.queues[n,b]) for b in BRANCHES}
        choice=branch_choice(scores,queued,p.serial)
        assert not scores[choice][0] or all(scores[b][0] for b in BRANCHES)
        assert (n,choice) in self.edges and choice not in p.visited
        # The previous policy is a comparator, not another transmission.
        best=min(BRANCHES,key=lambda b:(scores[b],b!=p.branch,b))
        previous=best if scores[p.branch][0] or scores[p.branch][1] else p.branch
        self.stats["dispersion_changed"]+=int(choice!=previous)
        self.stats["dispersion_hard_avoided"]+=int(any(scores[b][0] for b in BRANCHES) and not scores[choice][0])
        self.stats["dispersion_choices"]+=1
        self.stats["dispersion_choice_"+str(choice)]+=1
        self.dispersion_choices[p.serial]=(identity(p),choice)
        return choice
    def check_departure(self,e,p):
        super().check_departure(e,p)
        n,b=e
        if not self.dispersion or isinstance(p,Notice) or n!=10+p.src or b not in BRANCHES:
            return
        assert p.serial in self.dispersion_choices and p.serial not in self.dispersion_departures
        ident,chosen=self.dispersion_choices[p.serial]
        assert identity(p)==ident and p.branch==b
        self.dispersion_departures[p.serial]=b
        self.stats["dispersion_departure_"+str(b)]+=1
        self.stats["dispersion_changed_after_choice"]+=int(chosen!=b)
    def report_dispersion(self,cpu_stats):
        s=self.stats
        if not self.dispersion:
            assert not self.dispersion_choices and not self.dispersion_departures
            assert not cpu_stats.get("cpu_completed_dispersion_select",0)
            return
        assert not self.pending() and not self.cpu.pending()
        count=len(self.dispersion_choices)
        assert set(self.dispersion_choices)==set(self.dispersion_departures)
        assert count==s["dispersion_choices"]==sum(s["dispersion_departure_"+str(b)] for b in BRANCHES)
        assert count==sum(s["dispersion_choice_"+str(b)] for b in BRANCHES)
        assert count==cpu_stats.get("cpu_completed_dispersion_select",0)==cpu_stats.get("cpu_enqueued_dispersion_select",0)
        assert cpu_stats.get("cpu_used_dispersion_select_msu",0)==count*CHOICE_COST
        assert s["dispersion_changed_after_choice"]<=s["suffix_repairs"]
        # No losses in this gate; three charged hops per remote frame.
        assert s["hops"]==3*count==3*s["wire_frames"]
        s["dispersion_audited"]=count

class DispersionWire(DispersionMixin,SerializedWire):
    pass

class ControlWire(DispersionMixin,CheckedWire):
    pass

def controls():
    healthy=(False,False,0,0,1)
    stalled=(True,True,12,0,1)
    assert branch_choice({20:stalled,21:healthy},{20:0,21:1000},0)==21
    assert branch_choice({20:healthy,21:healthy},{20:1000,21:0},0)==21
    assert branch_choice({20:healthy,21:healthy},{20:0,21:0},0)==20
    assert branch_choice({20:healthy,21:healthy},{20:0,21:0},1)==21
    for scenario in ("normal","branch_pause"):
        stats=Counter();cpu=PhysicalCPU()
        wire=ControlWire("neighbor",scenario,0,stats,cpu,dispersion=True)
        sent=[]
        for j in range(12):
            m=signed(old.KEYS,0,dict(src=0,dst=1,kind="dispersion_control",payload=str(j)))
            z,=fragment(m);sent.append(z);wire.submit(0,1,z,0)
        out=[]
        for t in range(300):
            out+=wire.tick(t)
        c=cpu.report();wire.check_coverage(c);wire.report_dispersion(c)
        assert Counter(z for s,d,z,n in out)==Counter(sent)
        assert all((s,d,n)==(0,1,1) for s,d,z,n in out)
        assert stats["hop_bytes"]==3*sum(map(len,sent))
        assert stats["dispersion_audited"]==12
        if scenario=="normal":
            assert all(stats["dispersion_departure_"+str(b)]>0 for b in BRANCHES)
            assert stats["dispersion_changed"]>0
        else:
            assert stats["dispersion_departure_21"]==12
            assert stats["suffix_repairs"]>0
        print("I3C1_DISPERSION_CONTROL",scenario,dict(stats),flush=True)
