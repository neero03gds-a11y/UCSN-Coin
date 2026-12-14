#!/usr/bin/env python3
"""I4b2b3c1: original native release clock and intent-class ingress on the
existing full physical wallet + independent serialized-block runner.

All 720 original requests, 24 per native slot 0..29, three replica offers
each. Original packet_class selects SYSTEM for system intent, USER otherwise.
Paid request enqueue/relay readiness is fenced at the actual native CPU slot.
Existing logical L2 clocks and control/block coarse transport stay unchanged.
Existing protocol SYSTEM FIFO takes precedence over the separate signed
SYSTEM-request FIFO; this is an explicit staged adapter, not yet unified
same-class arbitration, live batch agreement, or scaled fault parity.
"""
import collections,heapq
from unittest.mock import patch
import run_h3_l2_integrated_i4b2b3b as prior
from h3_i3b2_shared_user_wire import UserPacket,USER_SEND
from h3_i3c3b_negotiated_wire import (RegionalFIFO,RegionalFrame,HelperFrame,
    Notice,REPEAT,AUTHORITY,SERVICE,MEMBERS,BRANCHES,INGRESS,BINDING,
    MAINTENANCE,OBSERVE,SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,
    serve_classes,USER,SYSTEM,BLOCK)
from three_modes import packet_class
from collections import Counter,defaultdict,deque

class NativeCPU(prior.PauseCPU):
    def __init__(self):
        super().__init__()
        self.native_now=-1
        self.native_release=lambda t:None

    def tick(self,t,subticks=SUBTICKS):
        assert subticks==SUBTICKS
        for sub in range(subticks):
            self.native_now=t*SUBTICKS+sub
            self.native_release(self.native_now)
            # Same original FIFO, cap and native rotation; no extra CPU.
            super().tick(self.native_now,1)

class NativeIntentFIFO(RegionalFIFO):
    def request_index(self,c):
        return next((i for i,p in enumerate(self.user)
                     if self.wire.intent_class[p.serial]==c),None)

    def request_ready(self,c):
        i=self.request_index(c)
        return i is not None and self.wire.native_ready[self.user[i].serial]<=self.wire.native_dispatch_tick

    def has(self,c):
        if c==USER:return self.request_ready(c)
        if c==SYSTEM:return super().has(c) or self.request_ready(c)
        return super().has(c)

    def pop(self,c):
        if c==BLOCK or (c==SYSTEM and super().has(c)):
            return super().pop(c)
        assert self.request_ready(c)
        i=self.request_index(c)
        self.user.rotate(-i)
        p=self.user.popleft()
        self.user.rotate(i)
        assert self.wire.intent_class[p.serial]==c
        return p

class NativeIntentWire(prior.ScaledWire):
    def install_workload(self,w):
        super().install_workload(w)
        self.intent_class={}
        self.native_ready={}
        self.native_dispatch_tick=-1
        plan=[]
        self.native_expected_hops=Counter()
        self.native_expected_bytes=Counter()
        self.native_expected_offers=Counter()
        self.native_original_classes=Counter()
        original_times=Counter()
        for t,serial,p in self.user_due:
            original=serial<=2160
            j=(serial-1)//3 if original else 0
            c=packet_class((j,0,(),0),w["intents"],1)
            assert c in (USER,SYSTEM)
            assert (c==SYSTEM)==(w["metadata"][j]["intent"]=="system")
            self.intent_class[serial]=c
            born=t if original else t*SUBTICKS
            if original:
                assert t==w["metadata"][j]["born"] and p.path[0]==w["metadata"][j]["origin"]
                original_times[born]+=1
                self.native_original_classes[c]+=1
            plan.append((born,serial,p))
            self.native_expected_offers[c]+=1
            self.native_expected_hops[c]+=len(p.path)-1
            self.native_expected_bytes[c]+=len(p.raw)*(len(p.path)-1)
        assert original_times==Counter({t:72 for t in range(30)})
        assert self.native_original_classes==Counter({USER:1731,SYSTEM:429})
        self.native_due=deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_due.clear()
        self.planned_releases=[self.release_record(t,p) for t,_,p in self.native_due]
        self.actual_releases=[]
        self.offer_hash=prior.digest(self.planned_releases)
        self.cpu.native_release=self.release

    def release_record(self,t,p):
        return [t,p.serial,p.path[0],p.path[-1],self.intent_class[p.serial],prior.digest(p.raw.hex())]

    def release(self,t):
        while self.native_due and self.native_due[0][0]<=t:
            born,_,p=self.native_due.popleft()
            assert born==t
            self.actual_releases.append(self.release_record(t,p))
            self.cpu.add(p.path[0],"user_send",USER_SEND,lambda p=p:self.submit_user(p))

    def submit_user(self,p):
        assert p.serial not in self.native_ready
        self.native_ready[p.serial]=self.cpu.native_now
        return super().submit_user(p)

    def arrive_user(self,p,a,b):
        assert self.cpu.native_now>=self.native_ready[p.serial]
        self.native_ready[p.serial]=self.cpu.native_now
        return super().arrive_user(p,a,b)

    def pending(self):
        return bool(self.native_due) or super().pending()

    def check_user(self,cpu):
        super().check_user(cpu)
        assert self.actual_releases==self.planned_releases
        assert prior.digest(self.actual_releases)==self.offer_hash
        assert len(self.actual_releases)==2172
        for c,tag in ((USER,"user"),(SYSTEM,"system")):
            assert self.stats["native_"+tag+"_request_hops"]==self.native_expected_hops[c]
            assert self.stats["native_"+tag+"_request_bytes"]==self.native_expected_bytes[c]
            self.stats["native_"+tag+"_offers"]=self.native_expected_offers[c]
            self.stats["native_"+tag+"_original_offers"]=self.native_original_classes[c]
        assert self.stats["native_user_request_hops"]+self.stats["native_system_request_hops"]==self.stats["user_served_hops"]
        self.stats["native_release_count"]=len(self.actual_releases)
        self.stats["native_original_release_slots"]=30

    def tick(self,t):
        self.begin_tick(t)
        assert not self.cpu.offline and self.trace is None
        self.now=t
        if t in REPEAT:
            self.cpu.add(AUTHORITY,"announce",BINDING,self.announce)
        local,self.local=self.local,[]
        self.ready.extend((s,d,z,d) for s,d,z in local)
        while self.flight and self.flight[0][0]<=t:
            _,_,p,a,b=heapq.heappop(self.flight)
            kind="binding" if isinstance(p,Notice) else "wire_ingress"
            self.control_cpu_pending+=int(kind=="binding")
            self.cpu.add(b,kind,BINDING if kind=="binding" else INGRESS,
                         lambda p=p,a=a,b=b:self.arrive(p,a,b))
        for n in BRANCHES:
            if self.queues[n,SERVICE] and not self.cpu.has(n,"redirect"):
                self.cpu.add(n,"redirect",MAINTENANCE,lambda n=n:self.redirect_node(n))
        if self.mode=="neighbor":
            for s in MEMBERS:
                n=10+s
                if any(self.queues[n,b] for b in BRANCHES):self.schedule_repair(n)
        self.schedule_blocks(t)
        self.cpu.tick(t)
        active=[];queued={};used=Counter();shared_used=Counter()
        for a,b in sorted(self.edges|self.block_edges):
            e=(a,b);q=self.queues[e];bq=self.block_queue[e];uq=self.user_queue[e]
            queued[e]=bool(q)
            cap=self.cap(a,b,t)
            if b==SERVICE and a in BRANCHES and 10<=t<80:cap=0
            if cap and (q or bq or uq or self.regional_queue[e]):active.append(e)
        views={e:NativeIntentFIFO(self.queues[e],self.block_queue[e],self.user_queue[e],self,e) for e in active}
        self.stats["address_dispatch_held_ticks"]+=sum(v.blocked() for v in views.values())
        def dispatch(e,p,c):
            a,b=e
            assert c in (USER,SYSTEM,BLOCK)
            is_request=isinstance(p,UserPacket)
            size=len(p.raw) if is_request else len(p) if c==BLOCK else self.size(p)
            assert 0<size<=PACKET_BYTES
            shared_used[e]+=size
            slot_tx[a].add(c);slot_rx[b].add(c);slot_edge[e].add(c)
            self.stats['shared_served_frames']+=1
            self.stats['shared_served_bytes']+=size
            if is_request:
                assert c==self.intent_class[p.serial]
                assert self.native_ready[p.serial]<=self.native_dispatch_tick
                tag="system" if c==SYSTEM else "user"
                self.stats["native_"+tag+"_request_hops"]+=1
                self.stats["native_"+tag+"_request_bytes"]+=size
                assert p.path[p.index:p.index+2]==(a,b)
                self.stats['user_served_hops']+=1
                self.stats['user_hop_bytes']+=size
                self.user_hop_serial+=1
                heapq.heappush(self.user_flight,(t+1,self.user_hop_serial,p,a,b))
                return
            if c==BLOCK:
                self.stats['block_served_hops']+=1
                self.stats['block_hop_bytes']+=size
                self.block_stage.ledger.hop_packets+=1
                self.block_serial+=1
                heapq.heappush(self.block_flight,(t+1,self.block_serial,p,b))
                return
            if isinstance(p,RegionalFrame):
                self.dispatch_regional(e,p,t)
                return
            if isinstance(p,HelperFrame):
                self.dispatch_helper(e,p,t)
                return
            self.check_departure(e,p)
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
            self.native_dispatch_tick=t*SUBTICKS+sub
            self.stats["m1_native_ticks"]+=1
            order=[e for e in active if any(views[e].has(c) for c in (USER,SYSTEM,BLOCK))]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
            before_helper=self.stats['helper_served_frames']
            before_regional=self.stats['regional_control_hops']
            before_intent_system=self.stats["native_system_request_hops"]
            tx,rx,ec,served,borrowed=serve_classes(views,order,NODE_CAP,EDGE_CAP,t*SUBTICKS+sub,dispatch)
            assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
            assert max(ec.values(),default=0)<=EDGE_CAP
            assert sum(tx)==sum(rx)==sum(ec.values())==sum(served.values())
            system_requests=self.stats['native_system_request_hops']-before_intent_system
            self.stats['user_native_service']+=served[USER]+system_requests
            self.stats['user_borrowed_slots']+=borrowed[USER]
            self.stats['shared_native_service']+=sum(served.values())
            self.stats['block_native_service']+=served[BLOCK]
            self.stats['block_borrowed_slots']+=borrowed[BLOCK]
            self.stats['mixed_port_tx_slots']+=sum(SYSTEM in v and BLOCK in v for v in slot_tx.values())
            self.stats['mixed_port_rx_slots']+=sum(SYSTEM in v and BLOCK in v for v in slot_rx.values())
            self.stats['mixed_edge_slots']+=sum(SYSTEM in v and BLOCK in v for v in slot_edge.values())
            for k,values in (('tx',slot_tx.values()),('rx',slot_rx.values()),('edge',slot_edge.values())):
                for name,pair in (('user_system',{USER,SYSTEM}),('user_block',{USER,BLOCK}),('all_three',{USER,SYSTEM,BLOCK})):
                    self.stats[name+'_'+k+'_slots']+=sum(pair<=v for v in values)
            helper_count=self.stats["helper_served_frames"]-before_helper
            regional_count=self.stats["regional_control_hops"]-before_regional
            assert helper_count+regional_count+system_requests<=served[SYSTEM]
            self.stats["regional_control_native_service"]+=regional_count
            self.stats["helper_native_service"]+=helper_count
            self.stats["m1_native_service"]+=served[SYSTEM]-helper_count-regional_count-system_requests
            self.stats["m1_borrowed_system"]+=borrowed[SYSTEM]
            self.stats["m1_max_port_tx"]=max(self.stats["m1_max_port_tx"],max(tx,default=0))
            self.stats["m1_max_port_rx"]=max(self.stats["m1_max_port_rx"],max(rx,default=0))
            self.stats["m1_max_edge"]=max(self.stats["m1_max_edge"],max(ec.values(),default=0))
        incoming=Counter();outgoing=Counter()
        for (a,b),size in shared_used.items():
            assert size<=EDGE_CAP*PACKET_BYTES*SUBTICKS
            incoming[b]+=size;outgoing[a]+=size
        assert all(v<=NODE_CAP*PACKET_BYTES*SUBTICKS for v in incoming.values())
        assert all(v<=NODE_CAP*PACKET_BYTES*SUBTICKS for v in outgoing.values())
        for a,b in sorted(self.edges):
            if self.mode=="neighbor" and a in self.mon and b in self.mon[a].obs.peers:
                if queued[a,b] or used[a,b] or self.mon[a].stall[b]:
                    self.cpu.add(a,"observe",OBSERVE,lambda a=a,b=b,t=t,q=queued[a,b],u=used[a,b]:self.mon[a].service(b,t,q,u))
        assert self.stats["m1_served_frames"]==self.stats["m1_native_service"]==self.stats["hops"]+self.stats["control_delivered"]+self.control_cpu_pending+sum(isinstance(item[2],Notice) for item in self.flight)
        assert self.stats["m1_served_bytes"]==self.stats["hop_bytes"]+self.stats["control_hop_bytes"]
        assert self.stats['shared_served_frames']==self.stats['shared_native_service']==self.stats['m1_served_frames']+self.stats['block_served_hops']+self.stats['user_served_hops']+self.stats['helper_served_frames']+self.stats['regional_control_hops']
        assert self.stats['shared_served_bytes']==self.stats['m1_served_bytes']+self.stats['block_hop_bytes']+self.stats['user_hop_bytes']+self.stats['helper_hop_bytes']+self.stats['regional_control_hop_bytes']
        ready,self.ready=self.ready,[]
        return ready


def fifo_controls():
    from types import SimpleNamespace
    ps=[UserPacket(i,b"x",(0,1)) for i in (1,2,3,4)]
    wire=SimpleNamespace(intent_class={1:USER,2:SYSTEM,3:USER,4:SYSTEM},
                         native_ready={1:2,2:0,3:0,4:0},
                         native_dispatch_tick=0,regional_queue=defaultdict(deque))
    q=NativeIntentFIFO(deque(),deque(),deque(ps),wire,(0,1))
    assert not q.has(USER) and q.has(SYSTEM)
    assert q.pop(SYSTEM).serial==2 and q.pop(SYSTEM).serial==4
    wire.native_dispatch_tick=2
    assert q.pop(USER).serial==1 and q.pop(USER).serial==3
    assert not q.has(USER) and not q.has(SYSTEM)
    print("I4B2B3C1_NATIVE_FIFO_CONTROL_PASS",flush=True)

if __name__=="__main__":
    fifo_controls()
    # The unmodified prior runner executes the full wallet engine and both
    # original block policies; only its physical clock/class adapter changes.
    with patch.object(prior,"PauseCPU",NativeCPU),patch.object(prior,"ScaledWire",NativeIntentWire):
        prior.main()
