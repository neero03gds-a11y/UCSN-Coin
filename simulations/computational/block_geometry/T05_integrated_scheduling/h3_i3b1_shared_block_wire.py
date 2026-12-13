"""I3b1: original block-tree traffic and I2 SYSTEM frames share one M1
port/edge service and physical CPU FIFO. Existing I3a2b address obligations
remain active. No USER traffic, no adaptive regional topology yet.
"""
from collections import Counter,defaultdict,deque
from dataclasses import replace
import heapq
from h3_i3a2b_causal_redirect import CheckedWire
from h3_i3a2b_physical_wire import INGRESS,BINDING,MAINTENANCE,OBSERVE
from h3_i3a2a_endpoint_cpu import SCALE
from h3_i3a2b_physical_cpu import PhysicalCPU
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE
from h3_i3b1_certified_blocks import BlockStage,BLOCK_RECEIVE,decode

class MixedCPU(PhysicalCPU):
    def add(self,n,kind,cost,fn):
        block=kind.startswith("block_")
        if any(other.startswith("block_")!=block for other,_,_ in self.q[n]):
            self.stats["mixed_cpu_queue_admissions"]+=1
        return super().add(n,kind,cost,fn)

class MixedFIFO:
    def __init__(self,system,block):
        self.system=system;self.block=block
    def has(self,c):
        return bool(self.system if c==SYSTEM else self.block if c==BLOCK else ())
    def pop(self,c):
        assert c in (SYSTEM,BLOCK)
        return (self.system if c==SYSTEM else self.block).popleft()

class MixedWire(CheckedWire):
    def __init__(self,mode,scenario,seed,stats,cpu,ledger):
        super().__init__(mode,scenario,seed,stats,cpu)
        self.block_queue=defaultdict(deque)
        self.block_flight=[];self.block_serial=0
        self.block_stage=BlockStage(self,ledger,seed)
        self.block_edges={(a,b) for u,v in self.block_stage.graph.edges for a,b in ((u,v),(v,u))}
    def submit_block(self,s,d,k,phase,size):
        assert (s,d) in self.block_edges and decode(phase)[0]==d
        self.block_queue[s,d].append((k,phase,size))
    def schedule_blocks(self,t):
        while self.block_flight and self.block_flight[0][0]<=t:
            _,_,k,phase,n=heapq.heappop(self.block_flight)
            self.cpu.add(n,"block_receive",BLOCK_RECEIVE,lambda k=k,phase=phase:self.block_stage.receive(k,phase))
        self.block_stage.schedule(t)
    def pending(self):
        return super().pending() or bool(self.block_flight) or any(self.block_queue.values()) or self.block_stage.pending()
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
            e=(a,b);q=self.queues[e];bq=self.block_queue[e]
            queued[e]=bool(q)
            cap=self.cap(a,b,t)
            if b==SERVICE and a in BRANCHES and 10<=t<80:cap=0
            if cap and (q or bq):active.append(e)
        views={e:MixedFIFO(self.queues[e],self.block_queue[e]) for e in active}
        def dispatch(e,p,c):
            a,b=e
            assert c in (SYSTEM,BLOCK)
            size=p[2] if c==BLOCK else self.size(p)
            assert 0<size<=PACKET_BYTES
            shared_used[e]+=size
            slot_tx[a].add(c);slot_rx[b].add(c);slot_edge[e].add(c)
            self.stats['shared_served_frames']+=1
            self.stats['shared_served_bytes']+=size
            if c==BLOCK:
                k,phase,_=p
                self.stats['block_served_hops']+=1
                self.stats['block_hop_bytes']+=size
                self.block_stage.ledger.hop_packets+=1
                self.block_serial+=1
                heapq.heappush(self.block_flight,(t+1,self.block_serial,k,phase,b))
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
            order=[e for e in active if views[e].has(SYSTEM) or views[e].has(BLOCK)]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
            tx,rx,ec,served,borrowed=serve_classes(views,order,NODE_CAP,EDGE_CAP,t*SUBTICKS+sub,dispatch)
            assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
            assert max(ec.values(),default=0)<=EDGE_CAP
            assert sum(tx)==sum(rx)==sum(ec.values())==sum(served.values())
            assert served[USER]==0
            self.stats['shared_native_service']+=sum(served.values())
            self.stats['block_native_service']+=served[BLOCK]
            self.stats['block_borrowed_slots']+=borrowed[BLOCK]
            self.stats['mixed_port_tx_slots']+=sum(len(v)==2 for v in slot_tx.values())
            self.stats['mixed_port_rx_slots']+=sum(len(v)==2 for v in slot_rx.values())
            self.stats['mixed_edge_slots']+=sum(len(v)==2 for v in slot_edge.values())
            self.stats["m1_native_service"]+=served[SYSTEM]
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
        assert self.stats['shared_served_frames']==self.stats['shared_native_service']==self.stats['m1_served_frames']+self.stats['block_served_hops']
        assert self.stats['shared_served_bytes']==self.stats['m1_served_bytes']+self.stats['block_hop_bytes']
        ready,self.ready=self.ready,[]
        return ready
