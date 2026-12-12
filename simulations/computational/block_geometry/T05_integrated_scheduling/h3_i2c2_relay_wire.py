"""I2c2a: relay queues carrying the actual signed I2c1 frames.

Reuse the L2.2b BranchMonitor; no global fault information in route choice.
A fixed replica address is not retargeted to a different signer. The prior
certified service-generation controls remain separate regression tests.
This is a three-hop research transport, not the full shared M1 engine.
"""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, replace
import heapq, math, random
from run_h3_l2_neighbor_transport import BranchMonitor, STALL

EDGE=24000
PORT=48000
MEMBERS=(0,1,2)
BRANCHES=(20,21)

@dataclass(frozen=True)
class Packet:
    src:int
    dst:int
    frame:bytes
    visited:tuple
    branch:int
    serial:int

class RelayWire:
    def __init__(self,mode,scenario,seed,stats):
        assert mode in ("fixed","neighbor")
        self.mode=mode;self.scenario=scenario;self.stats=stats
        self.rng=random.Random(seed+8100)
        self.queues=defaultdict(deque);self.flight=[];self.local=[]
        self.serial=0;self.flight_serial=0
        graph=defaultdict(set)
        self.edges=set()
        for s in MEMBERS:
            r=10+s
            self.edges.add((s,r))
            for b in BRANCHES:
                self.edges.add((r,b))
                for d in MEMBERS:self.edges.add((b,d))
        for a,b in self.edges:graph[a].add(b);graph[b].add(a)
        self.mon={n:BranchMonitor(n,ns) for n,ns in graph.items()}
        self.stats["monitor_cpu"]=0
        self.stats["hop_bytes"]=0
        self.stats["relay_switches"]=0
        self.stats["suffix_repairs"]=0
        self.stats["observations"]=0
    def pending(self):
        return bool(self.flight or self.local or any(self.queues.values()))
    def depth(self,a,b):
        return math.ceil(sum(len(p.frame) for p in self.queues[a,b])/EDGE)
    def score(self,a,b,t):
        self.stats["monitor_cpu"]+=1
        return self.mon[a].score(b,t,self.depth(a,b))
    def submit(self,s,d,frame,t):
        assert s in MEMBERS and d in MEMBERS and 0<len(frame)<=1000
        if s==d:
            self.local.append((s,d,frame));return
        copies=2 if self.scenario in ("fragment_loss","multi_slot_heal") and self.rng.random()<.10 else 1
        for _ in range(copies):
            self.serial+=1
            self.stats["wire_frames"]+=1;self.stats["wire_bytes"]+=len(frame)
            self.queues[s,10+s].append(Packet(s,d,frame,(s,),20,self.serial))
    def cap(self,a,b,t):
        # Fault is applied only by the physical service routine, never
        # exposed as a routing/monitor input.
        if self.scenario=="branch_pause" and b==20 and 1<=t<180:return 0
        return EDGE
    def select(self,p,n,t):
        if self.mode=="fixed":return p.branch
        scores={b:self.score(n,b,t) for b in BRANCHES}
        r=p.branch;best=min(BRANCHES,key=lambda b:(scores[b],b!=r,b))
        if (scores[r][0] or scores[r][1]) and best!=r:
            self.stats["relay_switches"]+=1
            return best
        return r
    def repair(self,t):
        if self.mode!="neighbor":return
        for s in MEMBERS:
            n=10+s
            for b in BRANCHES:
                q=self.queues[n,b]
                if not q or self.mon[n].stall[b]<STALL:continue
                other=21 if b==20 else 20
                if self.score(n,other,t)>=self.score(n,b,t):continue
                # Only unsent whole frames. Already transmitted prefix
                # remains immutable and charged. No in-flight cancellation.
                while q:
                    p=q.popleft()
                    assert p.visited==(p.src,n) and p.branch==b
                    before=p.visited
                    new=replace(p,branch=other)
                    assert new.visited==before and new.src==p.src and new.dst==p.dst and new.frame==p.frame and new.serial==p.serial
                    self.queues[n,other].append(new)
                    self.stats["suffix_repairs"]+=1
    def tick(self,t):
        ready,self.local=self.local,[]
        while self.flight and self.flight[0][0]<=t:
            _,_,p,a,b=heapq.heappop(self.flight)
            assert p.visited[-1]==a and b not in p.visited
            p=replace(p,visited=p.visited+(b,))
            # Simulator-proven direct hop arrival, not a cryptographic
            # link layer. End-to-end signature validation is still I2c1.
            if self.mode=="neighbor":
                self.mon[b].hear(a,t)
                self.stats["observations"]+=1;self.stats["monitor_cpu"]+=1
            if b==p.dst:
                assert p.visited==(p.src,10+p.src,p.branch,p.dst)
                self.stats["relay_delivered"]+=1
                ready.append((p.src,p.dst,p.frame))
            elif b==10+p.src:
                branch=self.select(p,b,t)
                self.queues[b,branch].append(replace(p,branch=branch))
            else:
                assert b==p.branch and p.visited==(p.src,10+p.src,b)
                self.queues[b,p.dst].append(p)
        self.repair(t)
        incoming=Counter();outgoing=Counter()
        for a,b in sorted(self.edges):
            q=self.queues[a,b];queued=bool(q);used=0
            cap=self.cap(a,b,t)
            budget=min(cap,PORT-incoming[b],PORT-outgoing[a])
            while q and len(q[0].frame)<=budget:
                p=q.popleft();size=len(p.frame)
                assert p.visited[-1]==a and b not in p.visited
                budget-=size;used+=size
                incoming[b]+=size;outgoing[a]+=size
                self.stats["hop_bytes"]+=size;self.stats["hops"]+=1
                if self.scenario in ("fragment_loss","multi_slot_heal") and self.rng.random()<.01:
                    self.stats["lost_frames"]+=1;continue
                self.flight_serial+=1
                heapq.heappush(self.flight,(t+self.rng.randint(1,3),self.flight_serial,p,a,b))
            assert used<=cap
            if self.mode=="neighbor":self.mon[a].service(b,t,queued,used)
        assert all(x<=PORT for x in incoming.values()) and all(x<=PORT for x in outgoing.values())
        return ready

def controls():
    st=Counter();w=RelayWire("neighbor","branch_pause",0,st)
    w.submit(0,1,b"x"*500,0)
    out=[]
    for t in range(220):
        out+=w.tick(t)
        if not w.pending():break
    assert out==[(0,1,b"x"*500)]
    assert st["suffix_repairs"]==1 and st["hop_bytes"]==1500 and st["hops"]==3
    assert st["observations"]==3 and st["monitor_cpu"]>0
    print("I2C2A_RELAY_CONTROL",dict(st),flush=True)
