"""I3b2: actual owner-signed USER request bytes on the shared M1 service.

Reuse original I3b1 block and financial mechanisms and native scheduler.
User requests travel deterministic FCC shortest paths in this first gate.
Retained queues, one coarse tick/hop; no USER loss/retry protocol yet.
"""
from collections import Counter,defaultdict,deque
from dataclasses import dataclass,replace
import heapq
import networkx as nx
from h3_i3b1_shared_block_wire import MixedWire,MixedCPU,MixedFIFO
from h3_i3a2b_physical_wire import INGRESS,BINDING,MAINTENANCE,OBSERVE
from h3_i3a2a_endpoint_cpu import SCALE
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE
from h3_wallet_replica import encode,decode as json_decode
from h3_transfer_proofs import request_proof
from run_h3_l2_integrated_i2c1 import i1,old

USER_SEND=4*SCALE
USER_INGRESS=4*SCALE

@dataclass(frozen=True)
class UserPacket:
    serial:int
    raw:bytes
    path:tuple
    index:int=0

class UserCPU(MixedCPU):
    def add(self,n,kind,cost,fn):
        def cls(k):
            return "user" if k.startswith("user_") else "block" if k.startswith("block_") else "system"
        current=cls(kind);previous={cls(k) for k,_,_ in self.q[n]}
        if current=="user" and "system" in previous or current=="system" and "user" in previous:
            self.stats["user_system_cpu_admissions"]+=1
        if current=="user" and "block" in previous or current=="block" and "user" in previous:
            self.stats["user_block_cpu_admissions"]+=1
        if previous|{current}=={"user","block","system"}:
            self.stats["all_three_cpu_admissions"]+=1
        return super().add(n,kind,cost,fn)

class ThreeFIFO(MixedFIFO):
    def __init__(self,system,block,user):
        super().__init__(system,block);self.user=user
    def has(self,c):
        return bool(self.user) if c==USER else super().has(c)
    def pop(self,c):
        return self.user.popleft() if c==USER else super().pop(c)

class UserWire(MixedWire):
    def __init__(self,mode,scenario,seed,stats,cpu,ledger,nodes):
        super().__init__(mode,scenario,seed,stats,cpu,ledger)
        self.nodes=nodes;self.user_queue=defaultdict(deque)
        self.user_flight=[];self.user_hop_serial=0
        self.user_sent={};self.user_delivered=set()
        plan=[]
        graph=self.block_stage.graph
        # The signed requests are the original input objects, not generated
        # payments. Replays are deterministic finite research load, not
        # a claim of client ACK-based retry or a production traffic pattern.
        def offer(t,j,body):
            r=i1.batch.REQUESTS[j];source=40+r["source"];raw=encode(body)
            assert 0<len(raw)<=PACKET_BYTES
            for d in old.MEMBERS:
                path=tuple(nx.shortest_path(graph,source,d))
                assert len(path)==len(set(path)) and len(path)>1
                serial=len(plan)+1
                plan.append((t,serial,UserPacket(serial,raw,path)))
        for j in sorted(i1.batch.REQUESTS):
            offer(50*j,j,i1.batch.PROOFS[j])
        for t in range(10,751,10):
            j=min(t//50,max(i1.batch.REQUESTS))
            offer(t,j,i1.batch.PROOFS[j])
        # Transport two real negative proof families to each replica.
        bad=dict(i1.batch.PROOFS[0],signature="0"*64)
        offer(15,0,bad)
        changed=dict(i1.batch.REQUESTS[0],fee=i1.batch.REQUESTS[0]["fee"]+1)
        offer(25,0,json_decode(request_proof(old.OWNERS[changed["source"]],changed)))
        self.user_due=deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_expected=len(plan)
    def submit_user(self,p):
        assert p.index==0 and p.serial not in self.user_sent
        self.user_sent[p.serial]=(p.raw,p.path)
        self.stats["user_origin_frames"]+=1
        self.stats["user_origin_bytes"]+=len(p.raw)
        self.stats["user_expected_hops"]+=len(p.path)-1
        self.stats["user_expected_hop_bytes"]+=len(p.raw)*(len(p.path)-1)
        self.user_queue[p.path[:2]].append(p)
    def arrive_user(self,p,a,b):
        assert p.path[p.index:p.index+2]==(a,b)
        assert self.user_sent[p.serial]==(p.raw,p.path) and p.serial not in self.user_delivered
        p=replace(p,index=p.index+1)
        if p.index==len(p.path)-1:
            assert b in self.nodes
            result=self.nodes[b].admit_user(p.raw)
            assert result in ("accepted","duplicate","invalid")
            self.stats["user_"+result]+=1
            self.user_delivered.add(p.serial)
            self.stats["user_arrivals"]+=1
            self.stats["user_arrival_bytes"]+=len(p.raw)
        else:
            assert p.path[p.index]==b
            self.user_queue[p.path[p.index:p.index+2]].append(p)
    def schedule_blocks(self,t):
        super().schedule_blocks(t)
        while self.user_due and self.user_due[0][0]<=t:
            _,_,p=self.user_due.popleft()
            self.cpu.add(p.path[0],"user_send",USER_SEND,lambda p=p:self.submit_user(p))
        while self.user_flight and self.user_flight[0][0]<=t:
            _,_,p,a,b=heapq.heappop(self.user_flight)
            self.cpu.add(b,"user_ingress",USER_INGRESS,lambda p=p,a=a,b=b:self.arrive_user(p,a,b))
    def pending(self):
        return super().pending() or bool(self.user_due or self.user_flight) or any(self.user_queue.values())
    def check_user(self,cpu):
        s=self.stats
        assert not self.pending() and not self.cpu.pending()
        assert len(self.user_sent)==len(self.user_delivered)==self.user_expected==s["user_origin_frames"]==s["user_arrivals"]
        assert set(self.user_sent)==self.user_delivered
        assert s["user_origin_bytes"]==s["user_arrival_bytes"]
        assert s["user_expected_hops"]==s["user_served_hops"]==s["user_native_service"]==cpu["cpu_completed_user_ingress"]
        assert s["user_expected_hop_bytes"]==s["user_hop_bytes"]
        assert s["user_accepted"]==len(old.MEMBERS)*len(i1.batch.REQUESTS)
        assert s["user_invalid"]==2*len(old.MEMBERS)
        assert s["user_duplicate"]>0
        assert s["user_arrivals"]==s["user_accepted"]+s["user_invalid"]+s["user_duplicate"]
        assert cpu["cpu_completed_user_send"]==s["user_origin_frames"]
        assert cpu["cpu_used_user_send_msu"]==USER_SEND*s["user_origin_frames"]
        assert cpu["cpu_used_user_ingress_msu"]==USER_INGRESS*s["user_served_hops"]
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
        views={e:ThreeFIFO(self.queues[e],self.block_queue[e],self.user_queue[e]) for e in active}
        def dispatch(e,p,c):
            a,b=e
            assert c in (USER,SYSTEM,BLOCK)
            size=len(p.raw) if c==USER else p[2] if c==BLOCK else self.size(p)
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
            order=[e for e in active if any(views[e].has(c) for c in (USER,SYSTEM,BLOCK))]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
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
        assert self.stats['shared_served_frames']==self.stats['shared_native_service']==self.stats['m1_served_frames']+self.stats['block_served_hops']+self.stats['user_served_hops']
        assert self.stats['shared_served_bytes']==self.stats['m1_served_bytes']+self.stats['block_hop_bytes']+self.stats['user_hop_bytes']
        ready,self.ready=self.ready,[]
        return ready
