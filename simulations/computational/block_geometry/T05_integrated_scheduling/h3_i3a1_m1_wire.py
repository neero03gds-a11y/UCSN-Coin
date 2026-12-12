"""I3a1: actual I2 traffic on the original M1 class/port/edge service.
Scoped adapter: existing I2 logical clock, fixture topology and CPU proxies
remain; no shared CPU, concurrent block/user traffic or full I3 claim.
The twelve-subtick conversion is a research fixture, not wall-clock timing.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import heapq
import sys
from three_modes import serve_classes,USER,SYSTEM,BLOCK
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated"/"engine"))
from t01_multipath import NODE_CAP,EDGE_CAP,PACKET_BYTES
from h3_i2c2_relay_wire import BRANCHES
from h3_i2c2b_address_wire import AddressWire,Notice,REPEAT,AUTHORITY,SERVICE,NEW
SUBTICKS=12
assert (NODE_CAP,EDGE_CAP,PACKET_BYTES)==(4,2,1000)

class SystemFIFO:
    """Zero-copy view of the existing immutable packet FIFO in M1 class 1."""
    def __init__(self,q):self.q=q
    def has(self,c):return c==SYSTEM and bool(self.q)
    def pop(self,c):
        assert c==SYSTEM
        return self.q.popleft()

class M1Wire(AddressWire):
    def tick(self,t):
        if t in REPEAT:self.announce()
        ready,self.local=self.local,[]
        while self.flight and self.flight[0][0]<=t:
            _,_,p,a,b=heapq.heappop(self.flight)
            if isinstance(p,Notice):
                assert a==AUTHORITY and b==p.target
                self.install(b,p.body);self.stats["control_delivered"]+=1
                continue
            assert p.visited[-1]==a and b not in p.visited
            p=replace(p,visited=p.visited+(b,))
            # New physical endpoint is not a new signer. Direct origin is
            # simulator-proven; no fabricated remote telemetry or ping.
            if self.mode=="neighbor" and b in self.mon and a in self.mon[b].obs.peers:
                self.mon[b].hear(a,t);self.stats["observations"]+=1;self.stats["monitor_cpu"]+=1
            if b==p.target:
                assert p.visited==(p.src,10+p.src,p.branch,b)
                if p.dst==SERVICE:
                    local=self.binding[b].current[SERVICE]
                    if (p.generation,p.target)!=(local.generation,local.leader):
                        self.stats["stale_address_drops"]+=1;continue
                self.stats["relay_delivered"]+=1
                self.stats["new_address_delivered"]+=int(b==NEW)
                ready.append((p.src,p.dst,p.frame))
            elif b==10+p.src:
                branch=self.select(p,b,t)
                self.queues[b,branch].append(replace(p,branch=branch))
            else:
                assert b==p.branch and p.visited==(p.src,10+p.src,b)
                p=self.update_target(p,b)
                self.queues[b,p.target].append(p)
        self.redirect_unsent();self.repair(t)
        # Reuse the original M1 three-class packet scheduler, not a byte
        # counter that permits multiple short frames in one physical slot.
        # All genuine I2 envelopes and binding notices are SYSTEM traffic.
        # Twelve native 4-port/2-edge ticks per legacy I2 tick preserve the
        # nominal 48/24 maximum 1000-byte frame capacity of this fixture.
        active=[];queued={};used=Counter()
        for a,b in sorted(self.edges):
            q=self.queues[a,b];queued[a,b]=bool(q)
            cap=self.cap(a,b,t)
            if b==SERVICE and a in BRANCHES and 10<=t<80:cap=0
            if cap and q:active.append((a,b))
        views={e:SystemFIFO(self.queues[e]) for e in active}
        def dispatch(e,p,c):
            a,b=e
            assert c==SYSTEM
            size=self.size(p);assert 0<size<=PACKET_BYTES
            used[e]+=size
            self.stats["m1_served_frames"]+=1
            self.stats["m1_served_bytes"]+=size
            if isinstance(p,Notice):
                self.stats["control_hop_bytes"]+=size
            else:
                assert p.visited[-1]==a and b not in p.visited
                self.stats["hop_bytes"]+=size;self.stats["hops"]+=1
                if self.scenario in ("fragment_loss","multi_slot_heal") and self.rng.random()<.01:
                    self.stats["lost_frames"]+=1;return
            self.flight_serial+=1
            heapq.heappush(self.flight,(t+self.rng.randint(1,3),self.flight_serial,p,a,b))
        for sub in range(SUBTICKS):
            self.stats["m1_native_ticks"]+=1
            order=[e for e in active if views[e].has(SYSTEM)]
            if not order:continue
            tx,rx,ec,served,borrowed=serve_classes(views,order,NODE_CAP,EDGE_CAP,t*SUBTICKS+sub,dispatch)
            assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
            assert max(ec.values(),default=0)<=EDGE_CAP
            assert sum(tx)==sum(rx)==sum(ec.values())==served[SYSTEM]
            assert served[USER]==served[BLOCK]==0
            self.stats["m1_native_service"]+=served[SYSTEM]
            self.stats["m1_borrowed_system"]+=borrowed[SYSTEM]
            self.stats["m1_max_port_tx"]=max(self.stats["m1_max_port_tx"],max(tx,default=0))
            self.stats["m1_max_port_rx"]=max(self.stats["m1_max_port_rx"],max(rx,default=0))
            self.stats["m1_max_edge"]=max(self.stats["m1_max_edge"],max(ec.values(),default=0))
        incoming=Counter();outgoing=Counter()
        for (a,b),size in used.items():
            assert size<=EDGE_CAP*PACKET_BYTES*SUBTICKS
            incoming[b]+=size;outgoing[a]+=size
        assert all(v<=NODE_CAP*PACKET_BYTES*SUBTICKS for v in incoming.values())
        assert all(v<=NODE_CAP*PACKET_BYTES*SUBTICKS for v in outgoing.values())
        for a,b in sorted(self.edges):
            if self.mode=="neighbor" and a in self.mon and b in self.mon[a].obs.peers:
                self.mon[a].service(b,t,queued[a,b],used[a,b])
        assert self.stats["m1_served_frames"]==self.stats["m1_native_service"]==self.stats["hops"]+self.stats["control_delivered"]+sum(isinstance(item[2],Notice) for item in self.flight)
        assert self.stats["m1_served_bytes"]==self.stats["hop_bytes"]+self.stats["control_hop_bytes"]
        return ready

