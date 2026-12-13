"""Single I3c2a correction: verified local binding gates SYSTEM departure.

The original helper and paid CPU redirect mechanisms are unchanged.
A stale head stays in its queue until the original redirect CPU callback
retargets it. USER/BLOCK on the same physical edge remain eligible.
"""
from collections import Counter,defaultdict,deque
from dataclasses import replace
from types import SimpleNamespace
import heapq
from h3_i3c2a_stateless_helper import HelperWire,HelperFrame,ThreeFIFO
from h3_i3a2b_physical_wire import INGRESS,BINDING,MAINTENANCE,OBSERVE
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE,NEW,AddressPacket,binding,verify
from h3_local_neighbor_policy import Bindings

class AddressSafeFIFO(ThreeFIFO):
    def __init__(self,system,block,user,wire,edge):
        super().__init__(system,block,user)
        self.wire=wire;self.edge=edge
    def blocked(self):
        a,b=self.edge
        if not self.system or a not in BRANCHES or b not in (SERVICE,NEW):
            return False
        p=self.system[0]
        if isinstance(p,(Notice,HelperFrame)) or p.dst!=SERVICE:
            return False
        local=self.wire.binding[a].current[SERVICE]
        return (p.generation,p.target,b)!=(local.generation,local.leader,local.leader)
    def has(self,c):
        if c==SYSTEM and self.blocked():
            return False
        return super().has(c)

class SafeHelperWire(HelperWire):
    def tick(self,t):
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
            if cap and (q or bq or uq):active.append(e)
        views={e:AddressSafeFIFO(self.queues[e],self.block_queue[e],self.user_queue[e],self,e) for e in active}
        self.stats["address_dispatch_held_ticks"]+=sum(v.blocked() for v in views.values())
        def dispatch(e,p,c):
            a,b=e
            assert c in (USER,SYSTEM,BLOCK)
            size=len(p.raw) if c==USER else len(p) if c==BLOCK else self.size(p)
            assert 0<size<=PACKET_BYTES
            shared_used[e]+=size
            slot_tx[a].add(c);slot_rx[b].add(c);slot_edge[e].add(c)
            self.stats['shared_served_frames']+=1
            self.stats['shared_served_bytes']+=size
            if c==USER:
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
            self.stats["m1_native_ticks"]+=1
            order=[e for e in active if any(views[e].has(c) for c in (USER,SYSTEM,BLOCK))]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
            before_helper=self.stats['helper_served_frames']
            tx,rx,ec,served,borrowed=serve_classes(views,order,NODE_CAP,EDGE_CAP,t*SUBTICKS+sub,dispatch)
            assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
            assert max(ec.values(),default=0)<=EDGE_CAP
            assert sum(tx)==sum(rx)==sum(ec.values())==sum(served.values())
            self.stats['user_native_service']+=served[USER]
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
            assert helper_count<=served[SYSTEM]
            self.stats["helper_native_service"]+=helper_count
            self.stats["m1_native_service"]+=served[SYSTEM]-helper_count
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
        assert self.stats['shared_served_frames']==self.stats['shared_native_service']==self.stats['m1_served_frames']+self.stats['block_served_hops']+self.stats['user_served_hops']+self.stats['helper_served_frames']
        assert self.stats['shared_served_bytes']==self.stats['m1_served_bytes']+self.stats['block_hop_bytes']+self.stats['user_hop_bytes']+self.stats['helper_hop_bytes']
        ready,self.ready=self.ready,[]
        return ready

def controls():
    # The native shared scheduler must not consume stale SYSTEM service,
    # bytes or port capacity. The original signed binding verifier is used.
    n=BRANCHES[0];e=(n,SERVICE)
    local=Bindings(verify);assert local.accept(binding(0))
    wire=SimpleNamespace(binding={n:local})
    old=AddressPacket(1,SERVICE,b"x",(1,11,n),n,392,0,SERVICE)
    sent=[]
    def send(edge,p,c):sent.append((edge,p,c))
    q=deque([old]);view=AddressSafeFIFO(q,deque(),deque(),wire,e)
    _,_,_,served,_=serve_classes({e:view},[e],NODE_CAP,EDGE_CAP,0,send)
    assert served[SYSTEM]==1 and sent==[(e,old,SYSTEM)] and not q
    assert local.accept(binding(1))
    q.append(old);sent.clear()
    view=AddressSafeFIFO(q,deque([b"block"]),deque([b"user"]),wire,e)
    assert view.blocked()
    tx,rx,ec,served,_=serve_classes({e:view},[e],NODE_CAP,EDGE_CAP,1,send)
    assert list(q)==[old] and served[SYSTEM]==0
    assert served[USER]==served[BLOCK]==1 and sum(tx)==sum(rx)==ec[e]==2
    assert all(c!=SYSTEM for _,_,c in sent)
    # Model the completed suffix repair, not a bypass of its CPU charge.
    # Actual paid repair and preservation of original path/bytes are
    # asserted by the full inherited causal audit and failing-case rerun.
    p=q.popleft();new=replace(p,generation=1,target=NEW);e2=(n,NEW)
    assert (new.frame,new.visited,new.serial)==(old.frame,old.visited,old.serial)
    q2=deque([new]);sent.clear()
    view=AddressSafeFIFO(q2,deque(),deque(),wire,e2)
    assert not view.blocked()
    _,_,_,served,_=serve_classes({e2:view},[e2],NODE_CAP,EDGE_CAP,2,send)
    assert served[SYSTEM]==1 and sent==[(e2,new,SYSTEM)] and not q2
    print("I3C2A_ADDRESS_ELIGIBILITY_CONTROL_PASS",flush=True)
