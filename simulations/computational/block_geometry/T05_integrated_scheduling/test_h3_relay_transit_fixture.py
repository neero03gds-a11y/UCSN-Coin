#!/usr/bin/env python3
"""Predeclared transit outage fixture; real relay/monitor/queue/physical gate.
Synthetic frame inputs only, no ledger or financial consensus claim.
"""
import json
import unittest
from collections import Counter, defaultdict, deque
import networkx as nx
from h3_relay_integrated import DetourServices, PHASE, MON_CHARGE, MONITOR, TTL
from h3_local_neighbor_policy import Bindings
from physical_pause import PhysicalPause
from three_modes import ClassQueue

DOWN, UP = 10, 300
# Fixed topology, fixed workload; no search for a favorable fault timestamp.
GRAPH = ((0,1),(1,2),(2,4),(1,3),(3,4))
INPUT = ((9,1,((0,1),(1,2),(2,4))),
         (10,2,((1,2),)),
         (120,3,((3,1),)))

class Fixture(DetourServices):
    def __init__(self, fault):
        # Isolate real adapter methods from unrelated wallet initialization.
        self.pause=PhysicalPause(2,DOWN,UP,enabled=fault)
        self.mon_neighbors={};self.mon_sampled={};self.mon_seq=Counter()
        self.mon_jobs={};self.mon_serial=0;self.mon_scans=set()
        self.mon_stats=Counter();self.mon_cpu=0;self.mon_suspect={}
        self.mon_events=[];self.mon_rx_count=Counter()
        self.relay_pending=set();self.relay_stats=Counter();self.relay_events=[]
        self.relay_frames=set();self.relay_arrivals={};self.relay_host_ns=0
        self.fixed_bindings=Bindings(lambda b:False)
        self.cpu=defaultdict(deque);self.eligibility=Counter()
        self.init_monitor(nx.Graph(GRAPH))

    def submit(self,n,serial,kind,charge):
        assert kind==MONITOR and charge==MON_CHARGE
        self.cpu[n].append((serial,charge))

    def eligible(self,queues,edge,t):
        q=queues.get(edge)
        if q:
            for (j,phase,path,h),enqueued in q.q[1]:
                if phase!=PHASE: reason="non_cert"
                elif j in self.relay_frames: reason="already_repaired"
                elif path[-1][1]==edge[1]: reason="final_recipient"
                elif t-enqueued<TTL: reason="too_young"
                else: reason="eligible_transit"
                self.eligibility[reason]+=1
        return super().eligible(queues,edge,t)

def run(fault):
    f=Fixture(fault)
    queues=defaultdict(lambda:ClassQueue(lambda p:1 if p[1]==PHASE else 0))
    active=set();qout=[0]*5;qin=[0]*5;reserved=Counter()
    arrivals={};spent=Counter();transit=[];cpu_ticks=0
    def enqueue(e,p,t):
        assert e==p[2][p[3]]
        queues[e].append((p,t));active.add(e)
        qout[e[0]]+=1;qin[e[1]]+=1
    for t in range(310):
        f.pause.advance(t)
        def receive(e,p):
            if e is None:
                assert p[0] not in arrivals
                arrivals[p[0]]=t
            else:enqueue(e,p,t)
        f.pause.release(lambda *a: (_ for _ in ()).throw(AssertionError("unexpected deferred source")),receive)
        f.monitor_tick(t,queues,active)
        old,transit=transit,[]
        for e,p in old:
            if f.pause.arrive(e,p,receive):f.observe_wire(p,t)
        for when,j,path in INPUT:
            if when==t:
                reserved.update(path)
                enqueue(path[0],(j,PHASE,path,0),t)
        for n in range(5):
            if f.cpu[n] and f.pause.cpu_budget(n,MON_CHARGE):
                serial,charge=f.cpu[n].popleft()
                f.mon_cpu+=charge;cpu_ticks+=1
                f.monitor_work(serial,n,t,queues,active,qout,qin,reserved)
        def dispatch(e,item,c):
            p,_=item;j,phase,path,h=p
            assert c==1 and e==path[h] and reserved[e]>0
            spent[e]+=1;reserved[e]-=1
            qout[e[0]]-=1;qin[e[1]]-=1
            if not queues[e]:active.remove(e)
            h+=1
            transit.append((path[h] if h<len(path) else None,(j,phase,path,h)))
        tx,rx,ec,served,_=f.pause.serve(queues,sorted(active),4,2,t,dispatch)
        assert all(v<=4 for v in tx+rx) and all(v<=2 for v in ec.values())
        assert sum(ec.values())==sum(served.values())
    assert set(arrivals)=={1,2,3} and not transit and not active
    assert not any(qout+qin) and not any(reserved.values())
    assert not f.mon_jobs and not f.mon_scans and not f.relay_pending
    assert not any(f.cpu.values()) and f.pause.drained()
    assert f.mon_cpu==MON_CHARGE*cpu_ticks
    assert f.mon_stats["cpu_jobs"]==f.mon_stats["cpu_completed"]==cpu_ticks
    assert f.relay_stats["scheduled"]==f.relay_stats["completed"]
    assert sum(spent.values())==sum(len(p) for _,_,p in INPUT)+f.relay_stats["hop_delta"]
    assert spent[(0,1)]==1
    if fault:
        assert f.relay_frames=={1} and len(f.relay_events)==1
        assert DOWN<=arrivals[1]<UP and arrivals[2]>=UP
        assert f.relay_arrivals=={1:arrivals[1]}
        assert f.eligibility["eligible_transit"] and f.eligibility["final_recipient"]
        assert spent[(1,3)]==spent[(3,4)]==1 and spent[(2,4)]==0
        assert f.pause.stats["blocked_edge_ticks"]>0
    else:
        assert not f.relay_frames and not f.relay_stats["completed"]
        assert arrivals[1]<UP and arrivals[2]<UP
        assert spent[(1,2)]==2 and spent[(2,4)]==1
    return dict(fault=fault,arrivals=arrivals,hop_count=sum(spent.values()),
        cpu_milliunits=f.mon_cpu,relay_cpu_milliunits=MON_CHARGE*f.relay_stats["completed"],
        eligibility=dict(f.eligibility),relay_stats=dict(f.relay_stats),
        relay_events=f.relay_events,physical=f.pause.report(),
        extra_monitor_frames=0)

class TransitFixtureTests(unittest.TestCase):
    def test_matched_transit_and_final_recipient(self):
        for fault in (False,True):
            print("TRANSIT_FIXTURE",json.dumps(run(fault),sort_keys=True),flush=True)

if __name__=="__main__":
    unittest.main(verbosity=2)
