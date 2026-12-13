"""I3a2b actual wire jobs on shared physical CPU.
Reuse I3a1 M1 packet service and original local routing rules. A coarse
tick queues due ingress and maintenance, serves shared CPU, then serves
ports/edges; service observations enter FIFO for the next tick.
"""
from collections import Counter,deque
from dataclasses import replace
import heapq
from h3_i3a1_m1_wire import M1Wire,SystemFIFO,SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES,STALL
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE,NEW
from h3_i3a2b_physical_cpu import PhysicalCPU,SCALE

INGRESS=4*SCALE
BINDING=4*SCALE
MAINTENANCE=2*SCALE
OBSERVE=SCALE

class PhysicalWire(M1Wire):
    def __init__(self,mode,scenario,seed,stats,cpu):
        super().__init__(mode,scenario,seed,stats)
        self.cpu=cpu;self.now=0;self.ready=[];self.control_cpu_pending=0
    def arrive(self,p,a,b):
        t=self.now
        if isinstance(p,Notice):
            assert a==AUTHORITY and b==p.target
            self.install(b,p.body);self.stats["control_delivered"]+=1
            self.control_cpu_pending-=1
            return
        assert p.visited[-1]==a and b not in p.visited
        p=replace(p,visited=p.visited+(b,))
        if self.mode=="neighbor" and b in self.mon and a in self.mon[b].obs.peers:
            self.mon[b].hear(a,t);self.stats["observations"]+=1;self.stats["monitor_cpu"]+=1
        if b==p.target:
            assert p.visited==(p.src,10+p.src,p.branch,b)
            if p.dst==SERVICE:
                local=self.binding[b].current[SERVICE]
                if (p.generation,p.target)!=(local.generation,local.leader):
                    self.stats["stale_address_drops"]+=1;return
            self.stats["relay_delivered"]+=1
            self.stats["new_address_delivered"]+=int(b==NEW)
            self.ready.append((p.src,p.dst,p.frame,b))
        elif b==10+p.src:
            branch=self.select(p,b,t)
            self.queues[b,branch].append(replace(p,branch=branch))
            # Ingress can create and drain a relay queue within this tick.
            # Admit its local repair scan now, on the same physical FIFO.
            if self.mode=="neighbor":self.schedule_repair(b)
        else:
            assert b==p.branch and p.visited==(p.src,10+p.src,b)
            p=self.update_target(p,b)
            self.queues[b,p.target].append(p)
    def redirect_node(self,n):
        # Original I2c2b per-branch unsent suffix policy.
        q=self.queues[n,SERVICE];keep=deque()
        while q:
            p=q.popleft()
            assert p.visited==(p.src,10+p.src,n)
            new=self.update_target(p,n)
            if new.target!=p.target:
                self.queues[n,new.target].append(new)
                self.stats["address_suffix_repairs"]+=1
            else:keep.append(p)
        self.queues[n,SERVICE]=keep
    def schedule_repair(self,n):
        if not self.cpu.has(n,"repair"):
            self.cpu.add(n,"repair",MAINTENANCE,lambda n=n:self.repair_node(n))
    def repair_node(self,n):
        # Original I2c2a per-source rule; no fault oracle.
        for b in BRANCHES:
            q=self.queues[n,b]
            if not q or self.mon[n].stall[b]<STALL:continue
            other=21 if b==20 else 20
            if self.score(n,other,self.now)>=self.score(n,b,self.now):continue
            while q:
                p=q.popleft()
                assert p.visited==(p.src,n) and p.branch==b
                new=replace(p,branch=other)
                assert (new.visited,new.src,new.dst,new.frame,new.serial)==(p.visited,p.src,p.dst,p.frame,p.serial)
                self.queues[n,other].append(new)
                self.stats["suffix_repairs"]+=1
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
        self.cpu.tick(t)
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
                if queued[a,b] or used[a,b] or self.mon[a].stall[b]:
                    self.cpu.add(a,"observe",OBSERVE,lambda a=a,b=b,t=t,q=queued[a,b],u=used[a,b]:self.mon[a].service(b,t,q,u))
        assert self.stats["m1_served_frames"]==self.stats["m1_native_service"]==self.stats["hops"]+self.stats["control_delivered"]+self.control_cpu_pending+sum(isinstance(item[2],Notice) for item in self.flight)
        assert self.stats["m1_served_bytes"]==self.stats["hop_bytes"]+self.stats["control_hop_bytes"]
        ready,self.ready=self.ready,[]
        return ready

def controls():
    st=Counter();cpu=PhysicalCPU();w=PhysicalWire("neighbor","branch_pause",0,st,cpu)
    w.submit(0,1,b"x"*500,0)
    out=[]
    for t in range(220):
        out+=w.tick(t)
    assert out==[(0,1,b"x"*500,1)]
    assert st["suffix_repairs"]==1 and st["hop_bytes"]==1500 and st["hops"]==3
    assert st["control_delivered"]==15 and st["binding_updates"]==4
    s=cpu.report()
    assert s["cpu_completed_wire_ingress"]==3 and s["cpu_completed_binding"]==15 and s["cpu_completed_announce"]==5
    assert s["cpu_completed_repair"]>0 and s["cpu_completed_observe"]>0
    print("I3A2B_WIRE_CONTROL",dict(st),s,flush=True)
    # No-stall control: a newly populated queue may drain the same tick.
    # A paid local scan is still executed; no unnecessary route change.
    normal=Counter();ncpu=PhysicalCPU();nw=PhysicalWire("neighbor","normal",0,normal,ncpu)
    nw.submit(0,1,b"x"*500,0)
    out=[]
    for t in range(220):out+=nw.tick(t)
    assert out==[(0,1,b"x"*500,1)]
    ns=ncpu.report()
    assert ns["cpu_completed_repair"]>0 and ns["cpu_completed_observe"]>0
    assert ns["cpu_used_repair_msu"]==ns["cpu_completed_repair"]*MAINTENANCE
    assert normal["suffix_repairs"]==0 and normal["hops"]==3 and normal["hop_bytes"]==1500
    print("I3A2B_NORMAL_INGRESS_CONTROL",dict(normal),ns,flush=True)
