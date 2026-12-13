"""I4b1: retained-state full physical resource pause at a real node.

Offline CPU has zero budget and incident edges are ineligible for all
M1 classes. In-flight frames already charged before the fault enter
retained CPU/transport buffers, not executing callbacks while offline.
No fault information is exposed to routing or financial validation.
"""
from collections import Counter
from h3_i3a2a_endpoint_cpu import CAP
from h3_i3a1_m1_wire import SUBTICKS
from h3_i3b2_shared_user_wire import UserCPU
from h3_i3c3c2_open_route_wire import OpenRouteWire
from h3_i2c2b_address_wire import Notice
import h3_i3c3b_negotiated_wire as native

# Fixed matched physical traces. Member 1 is not the fixture service
# alias/authority; branch 20 is an actual SYSTEM transit node.
TRACES={"none":None,"transit":(20,1,180),"endpoint":(1,6,226)}

def assert_offline_ports(tx,rx,offline):
    # Native arrays cover IDs 0..max(active-edge endpoint), not the
    # whole roster. An omitted trailing ID has exactly zero service.
    assert len(tx)==len(rx)
    assert all(n>=0 for n in offline)
    assert all((tx[n] if n<len(tx) else 0)==0 and
               (rx[n] if n<len(rx) else 0)==0 for n in offline)

class PauseCPU(UserCPU):
    def __init__(self):
        super().__init__()
        self.offline=set()
        self.node_used=Counter()
    def add(self,n,kind,cost,fn):
        def execute():
            assert n not in self.offline,("offline CPU callback",n,kind)
            fn()
        return super().add(n,kind,cost,execute)
    def tick(self,t,subticks=SUBTICKS):
        # Original EndpointCPU native FIFO, rotation and partial debit.
        # Only the physically paused node has zero budget.
        for sub in range(subticks):
            order=sorted(self.q)
            if order:
                offset=(t*subticks+sub)%len(order)
                order=order[offset:]+order[:offset]
            self.stats["cpu_native_ticks"]+=1
            self.stats["physical_offline_cpu_slots"]+=len(self.offline)
            for n in order:
                q=self.q[n]
                if n in self.offline:
                    self.stats["physical_offline_cpu_backlog_slots"]+=int(bool(q))
                    continue
                budget=CAP
                while budget and q:
                    job=q[0];used=min(budget,job[1])
                    budget-=used;job[1]-=used
                    self.node_used[n]+=used
                    self.stats["cpu_used_msu"]+=used
                    self.stats["cpu_used_"+job[0]+"_msu"]+=used
                    if job[1]==0:
                        kind,_,fn=q.popleft()
                        self.stats["cpu_completed"]+=1
                        self.stats["cpu_completed_"+kind]+=1
                        fn()
                    else:self.stats["cpu_partial_slots"]+=1
                self.stats["cpu_max_node_slot_msu"]=max(self.stats["cpu_max_node_slot_msu"],CAP-budget)
                assert 0<=budget<=CAP
                if q:self.stats["cpu_backlog_node_slots"]+=1

class PhysicalPauseWire(OpenRouteWire):
    def __init__(self,*args,physical_fault="none",**kwargs):
        super().__init__(*args,**kwargs)
        self.trace=TRACES[physical_fault]
        self.repaired_during=set()
        self.delivered_during=set()

    def begin_tick(self,t):
        self.cpu.offline.clear()
        if self.trace:
            n,start,end=self.trace
            if start<=t<end:self.cpu.offline.add(n)

    def cap(self,a,b,t):
        if a in self.cpu.offline or b in self.cpu.offline:
            e=(a,b)
            self.stats["physical_blocked_edge_ticks"]+=1
            self.stats["physical_blocked_queued_edge_ticks"]+=int(bool(
                self.queues[e] or self.user_queue[e] or self.block_queue[e] or self.regional_queue[e]))
            return 0
        return super().cap(a,b,t)

    def repair_node(self,n):
        # Observe the existing local repair implementation, not a new
        # routing decision or knowledge of the fault at the relay.
        audit=20 in self.cpu.offline
        before={p.serial:p for p in self.queues[n,20]} if audit else {}
        super().repair_node(n)
        if audit and before:
            for p in self.queues[n,21]:
                if p.serial in before:
                    q=before[p.serial]
                    assert (p.src,p.dst,p.frame,p.visited,p.serial,p.generation,p.target)==(
                        q.src,q.dst,q.frame,q.visited,q.serial,q.generation,q.target)
                    self.repaired_during.add(p.serial)

    def arrive(self,p,a,b):
        before=self.stats["relay_delivered"]
        super().arrive(p,a,b)
        if (20 in self.cpu.offline and not isinstance(p,Notice)
            and p.serial in self.repaired_during and self.stats["relay_delivered"]>before):
            assert b==p.target and p.branch==21 and p.serial not in self.delivered_during
            self.delivered_during.add(p.serial)

    def tick(self,t):
        self.begin_tick(t)
        before={n:self.cpu.node_used[n] for n in self.cpu.offline}
        original=native.serve_classes
        def checked(queues,order,node_cap,edge_cap,tick,send):
            assert all(a not in self.cpu.offline and b not in self.cpu.offline for a,b in order)
            def checked_send(e,p,c):
                assert not self.cpu.offline.intersection(e)
                if self.cpu.offline:self.stats["physical_online_frames_during"]+=1
                return send(e,p,c)
            tx,rx,ec,served,borrowed=original(queues,order,node_cap,edge_cap,tick,checked_send)
            assert_offline_ports(tx,rx,self.cpu.offline)
            if self.cpu.offline:self.stats["physical_native_port_checks"]+=1
            return tx,rx,ec,served,borrowed
        native.serve_classes=checked
        try:ready=super().tick(t)
        finally:native.serve_classes=original
        for n,v in before.items():
            assert self.cpu.node_used[n]==v,("offline CPU debit",n,t)
        if self.cpu.offline:self.stats["physical_offline_ticks"]+=1
        self.stats["physical_repaired_during"]=len(self.repaired_during)
        self.stats["physical_repair_delivered_during"]=len(self.delivered_during)
        return ready

def pause_controls():
    cpu=PauseCPU();calls=[]
    cpu.add(20,"wire_ingress",CAP+1,lambda:calls.append(20))
    cpu.add(21,"wire_ingress",CAP,lambda:calls.append(21))
    cpu.offline.add(20)
    cpu.tick(0,1)
    assert calls==[21] and cpu.node_used[20]==0 and cpu.q[20][0][1]==CAP+1
    cpu.offline.clear()
    cpu.tick(1,1);assert calls==[21] and cpu.node_used[20]==CAP
    cpu.tick(2,1);assert calls==[21,20]
    assert cpu.report()["physical_offline_cpu_slots"]==1
    print("I4B1_PHYSICAL_CPU_CONTROL_PASS",flush=True)
    # Native scheduler regression: offline high ID absent from the returned
    # arrays; low ID represented by zero; served ID must still be rejected.
    from collections import deque
    from h3_i3a1_m1_wire import SYSTEM
    class Queue:
        def __init__(self):self.q=deque([b"x"])
        def has(self,c):return c==SYSTEM and bool(self.q)
        def pop(self,c):
            assert c==SYSTEM
            return self.q.popleft()
    e=(1,2);sent=[]
    tx,rx,ec,served,_=native.serve_classes({e:Queue()},[e],4,2,0,
                                            lambda e,p,c:sent.append((e,p,c)))
    assert sent==[(e,b"x",SYSTEM)] and len(tx)==len(rx)==3
    assert_offline_ports(tx,rx,{0,20})
    tx0,rx0,_,_,_=native.serve_classes({},[],4,2,0,lambda *a:None)
    assert_offline_ports(tx0,rx0,{20})
    for n in (1,2):
        try:assert_offline_ports(tx,rx,{n})
        except AssertionError:pass
        else:raise AssertionError(("nonzero offline port not rejected",n))
    print("I4B1_PORT_INDEX_CONTROL_PASS",flush=True)
