"""I3c3b: authenticated regional link negotiation over stable shared M1.

Retains I3c3a USER shortcuts and local cost gate. Four signed messages per
generation traverse original FCC paths, never the proposed shortcut.
Distinct SYSTEM subqueue prevents financial address repair from interpreting
control bytes as wallet packets; same native SYSTEM/USER/BLOCK service.
No control packet loss/retry or real radio setup in this gate.
"""
from collections import Counter,defaultdict,deque
from dataclasses import dataclass,replace
import heapq
import networkx as nx
from h3_i3c3a_regional_wire import RegionalWire,SETUP,RETIRE
from h3_i3c2a_address_safe_helper import AddressSafeFIFO
from h3_i3c2a_stateless_helper import HelperFrame,DOMAIN,seal,open_frame
from h3_i3a2b_physical_wire import INGRESS,BINDING,MAINTENANCE,OBSERVE
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE

RELAY=4000
ACK=2000

def body(e,g,kind):
    s,d=e
    assert kind in ("regional_open","regional_open_ack","regional_retire","regional_retire_ack")
    a,b=(d,s) if kind.endswith("_ack") else (s,d)
    return dict(domain=DOMAIN,src=a,dst=b,kind=kind,edge=list(e),generation=g)

def authenticated(raw,a,b):
    v=open_frame(raw,a,b)
    if v is None:return None
    try:
        e=tuple(v["edge"]);g=v["generation"];kind=v["kind"]
        if len(e)!=2 or e[0]==e[1] or type(g)!=int or g<=0:return None
        return v if v==body(e,g,kind) else None
    except (ValueError,TypeError,KeyError,AssertionError):return None

def remote_accept(last,active,e,g,kind):
    # Destination-local generation/phase rules; old or duplicate requests
    # cannot reopen or close another generation.
    if kind=="regional_open" and e not in active and g==last.get(e,0)+1:
        last[e]=g;active[e]=g;return True
    if kind=="regional_retire" and active.get(e)==g:
        del active[e];return True
    return False

@dataclass(frozen=True)
class RegionalFrame:
    frame:bytes
    path:tuple
    index:int=0

class RegionalFIFO(AddressSafeFIFO):
    def has(self,c):
        return super().has(c) or (c==SYSTEM and bool(self.wire.regional_queue[self.edge]))
    def pop(self,c):
        if c==SYSTEM and not super().has(c):
            return self.wire.regional_queue[self.edge].popleft()
        return super().pop(c)

class NegotiatedWire(RegionalWire):
    def __init__(self,*args,negotiated=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.negotiated=negotiated
        assert not negotiated or self.regional
        self.regional_queue=defaultdict(deque)
        self.regional_flight=[];self.regional_serial=0
        self.generation=Counter()
        self.remote_generation={};self.remote_active={}
        self.control_sent=set();self.control_received=set()
        self.expected_control_hops=0;self.expected_control_bytes=0

    def send_control(self,e,g,kind):
        v=body(e,g,kind);raw=seal(v)
        a,b=v["src"],v["dst"]
        path=tuple(nx.shortest_path(self.block_stage.graph,a,b))
        assert len(path)>2 and len(path)==len(set(path))
        assert all(x in self.original_block_edges for x in zip(path,path[1:]))
        assert 0<len(raw)<=PACKET_BYTES
        tag=(e,g,kind);assert tag not in self.control_sent
        self.control_sent.add(tag)
        self.expected_control_hops+=len(path)-1
        self.expected_control_bytes+=len(raw)*(len(path)-1)
        self.stats["regional_control_origin"]+=1
        self.stats["regional_control_origin_bytes"]+=len(raw)
        self.regional_queue[path[:2]].append(RegionalFrame(raw,path))

    def start_open(self,e):
        if not self.negotiated:return super().start_open(e)
        assert self.links[e]=="opening"
        self.generation[e]+=1
        self.send_control(e,self.generation[e],"regional_open")

    def start_retire(self,e):
        if not self.negotiated:return super().start_retire(e)
        assert self.links[e]=="draining" and not self.reserved[e]
        self.send_control(e,self.generation[e],"regional_retire")

    def dispatch_regional(self,e,p,t):
        assert self.negotiated and e==p.path[p.index:p.index+2] and e in self.original_block_edges
        self.stats["regional_control_hops"]+=1
        self.stats["regional_control_hop_bytes"]+=len(p.frame)
        self.regional_serial+=1
        heapq.heappush(self.regional_flight,(t+1,self.regional_serial,e,p))

    def receive_control(self,e,p):
        assert e==p.path[p.index:p.index+2]
        q=replace(p,index=p.index+1)
        if q.index<len(q.path)-1:
            self.regional_queue[q.path[q.index:q.index+2]].append(q)
            return
        a,b=q.path[0],q.path[-1];v=authenticated(q.frame,a,b)
        assert v is not None
        link=tuple(v["edge"]);g=v["generation"];kind=v["kind"]
        tag=(link,g,kind)
        assert tag in self.control_sent and tag not in self.control_received
        self.control_received.add(tag);self.stats["regional_control_delivered"]+=1
        if kind in ("regional_open","regional_retire"):
            assert b==link[1] and remote_accept(self.remote_generation,self.remote_active,link,g,kind)
            self.cpu.add(b,"regional_ack_send",ACK,lambda:self.send_control(link,g,kind+"_ack"))
        else:
            assert b==link[0] and self.generation[link]==g
            if kind=="regional_open_ack":
                self.complete_open(link)
            else:
                self.complete_retire(link)

    def schedule_blocks(self,t):
        while self.regional_flight and self.regional_flight[0][0]<=t:
            _,_,e,p=heapq.heappop(self.regional_flight)
            # Charge every relay and final delivery; classify by signed
            # envelope only for cost scheduling, verify in paid callback.
            kind="regional_control_relay";cost=RELAY
            if p.index+1==len(p.path)-1:
                from h3_wallet_replica import decode
                k=decode(p.frame)["body"]["kind"]
                if k=="regional_open":kind="regional_setup_rx";cost=SETUP
                elif k=="regional_retire":kind="regional_retire_rx";cost=RETIRE
                else:kind="regional_ack_receive";cost=ACK
            self.cpu.add(e[1],kind,cost,lambda e=e,p=p:self.receive_control(e,p))
        super().schedule_blocks(t)

    def pending(self):
        return super().pending() or bool(self.regional_flight) or any(self.regional_queue.values())

    def check_user(self,cpu):
        super().check_user(cpu)
        s=self.stats
        if not self.negotiated:
            assert not self.control_sent and not s["regional_control_hops"]
            return
        n=s["regional_opened"]
        assert not self.remote_active and dict(self.generation)==self.remote_generation
        assert len(self.control_sent)==len(self.control_received)==4*n
        assert self.control_sent==self.control_received
        assert s["regional_control_origin"]==s["regional_control_delivered"]==4*n
        assert s["regional_control_hops"]==s["regional_control_native_service"]==self.expected_control_hops
        assert s["regional_control_hop_bytes"]==self.expected_control_bytes
        for k,count,cost in (("ack_send",2*n,ACK),("ack_receive",2*n,ACK),
                ("control_relay",self.expected_control_hops-4*n,RELAY)):
            assert cpu.get("cpu_completed_regional_"+k,0)==count
            assert cpu.get("cpu_used_regional_"+k+"_msu",0)==count*cost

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
            if cap and (q or bq or uq or self.regional_queue[e]):active.append(e)
        views={e:RegionalFIFO(self.queues[e],self.block_queue[e],self.user_queue[e],self,e) for e in active}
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
            self.stats["m1_native_ticks"]+=1
            order=[e for e in active if any(views[e].has(c) for c in (USER,SYSTEM,BLOCK))]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
            before_helper=self.stats['helper_served_frames']
            before_regional=self.stats['regional_control_hops']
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
            regional_count=self.stats["regional_control_hops"]-before_regional
            assert helper_count+regional_count<=served[SYSTEM]
            self.stats["regional_control_native_service"]+=regional_count
            self.stats["helper_native_service"]+=helper_count
            self.stats["m1_native_service"]+=served[SYSTEM]-helper_count-regional_count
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


def negotiation_controls():
    from h3_wallet_replica import encode,decode
    e=(40,0);v=body(e,1,"regional_open");raw=seal(v)
    assert authenticated(raw,40,0)==v
    assert authenticated(raw,0,40) is None
    bad=decode(raw);bad["sig"]="0"*64
    assert authenticated(encode(bad),40,0) is None
    wrong=dict(v,generation=0);assert authenticated(seal(wrong),40,0) is None
    last={};active={}
    assert remote_accept(last,active,e,1,"regional_open")
    assert not remote_accept(last,active,e,1,"regional_open")
    assert not remote_accept(last,active,e,2,"regional_retire")
    assert remote_accept(last,active,e,1,"regional_retire")
    assert not remote_accept(last,active,e,1,"regional_open")
    assert remote_accept(last,active,e,2,"regional_open")
    assert not remote_accept(last,active,e,1,"regional_retire")
    assert remote_accept(last,active,e,2,"regional_retire")
    print("I3C3B_NEGOTIATION_CONTROL_PASS",flush=True)
