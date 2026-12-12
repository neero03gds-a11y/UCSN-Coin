"""I2c2b: authenticated physical address generations for actual I2 frames.
Logical replica identity/signature never changes. A fixture two-member signed
address authorization is NOT autonomous leader election or production PKI.
Binding announcements use the same charged FIFO edges/ports as data. Each
branch and endpoint independently verifies/installs its own binding.
"""
from collections import Counter,deque
from dataclasses import dataclass,replace
import heapq
from h3_i2c2_relay_wire import RelayWire,Packet,MEMBERS,BRANCHES,EDGE,PORT
from h3_local_neighbor_policy import Binding,Bindings
from h3_l2_replica import signed,valid_wire
from h3_wallet_replica import encode,decode
from run_h3_l2_integrated_i2c1 import old

DOMAIN="UCSN-I2-address-fixture-v1"
SERVICE=0
NEW=30
CHANGE=25
AUTHORITY=0
REPEAT=(CHANGE,CHANGE+15,CHANGE+30,CHANGE+45,CHANGE+60)
PEERS=(*BRANCHES,SERVICE,NEW)

def certificate(g,target):
    # Pre-authorized deterministic fixture, not a consensus algorithm.
    return encode([signed(old.KEYS,n,dict(src=n,dst=SERVICE,
        protocol=DOMAIN,service=SERVICE,generation=g,target=target))
        for n in MEMBERS[:2]])

def verify(b):
    try:
        if b.service!=SERVICE or (b.generation,b.leader) not in ((0,SERVICE),(1,NEW)):return False
        votes=decode(b.proof)
        return (len(votes)==2 and len({v["src"] for v in votes})==2
            and all(set(v)=={"src","dst","protocol","service","generation","target","sig"}
            and (v["dst"],v["protocol"],v["service"],v["generation"],v["target"])==
            (SERVICE,DOMAIN,b.service,b.generation,b.leader)
            and valid_wire(old.KEYS,MEMBERS,v) for v in votes))
    except (ValueError,TypeError,KeyError,AttributeError):return False

def binding(g):
    target=SERVICE if g==0 else NEW
    return Binding(SERVICE,g,target,certificate(g,target))

@dataclass(frozen=True)
class AddressPacket(Packet):
    generation:int=0
    target:int=-1

@dataclass(frozen=True)
class Notice:
    target:int
    body:bytes

class AddressWire(RelayWire):
    def __init__(self,mode,scenario,seed,stats):
        super().__init__(mode,scenario,seed,stats)
        self.binding={n:Bindings(verify) for n in PEERS}
        for b in self.binding.values():assert b.accept(binding(0))
        self.edges.update((b,NEW) for b in BRANCHES)
        # Announcements are direct physical control links from authority;
        # use existing shared ingress/egress limits and same FIFO queues.
        self.edges.update((AUTHORITY,n) for n in PEERS if n!=AUTHORITY)
        self.control_sent=0
    def install(self,n,body):
        try:
            g,leader,proof=decode(body)
            b=Binding(SERVICE,g,leader,encode(proof))
            oldb=self.binding[n].current[SERVICE]
            if not self.binding[n].accept(b):
                self.stats["binding_rejected"]+=1;return False
            self.stats["binding_updates"]+=int(b.generation>oldb.generation)
            self.stats["binding_replays"]+=int(b==oldb)
            return True
        except (ValueError,TypeError,KeyError,AttributeError):
            self.stats["binding_rejected"]+=1;return False
    def announce(self):
        b=binding(1);body=encode([b.generation,b.leader,decode(b.proof)])
        assert len(body)<=1000
        for n in PEERS:
            if n==AUTHORITY:
                self.install(n,body);continue
            self.queues[AUTHORITY,n].append(Notice(n,body))
            self.stats["control_frames"]+=1;self.stats["control_bytes"]+=len(body)
    def submit(self,s,d,frame,t):
        super().submit(s,d,frame,t)
        # Base source queue may contain earlier packets, preserve order.
        if s!=d:
            q=self.queues[s,10+s]
            for i,p in enumerate(q):
                if type(p) is Packet:
                    q[i]=AddressPacket(p.src,p.dst,p.frame,p.visited,p.branch,p.serial,0,d)
    @staticmethod
    def size(p):return len(p.body) if isinstance(p,Notice) else len(p.frame)
    def update_target(self,p,n):
        if p.dst!=SERVICE:return p
        b=self.binding[n].current[SERVICE]
        if b.generation<=p.generation:return p
        q=replace(p,generation=b.generation,target=b.leader)
        assert (q.src,q.dst,q.frame,q.visited,q.serial,q.branch)==(p.src,p.dst,p.frame,p.visited,p.serial,p.branch)
        self.stats["address_retargets"]+=1
        return q
    def redirect_unsent(self):
        for n in BRANCHES:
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
        incoming=Counter();outgoing=Counter()
        for a,b in sorted(self.edges):
            q=self.queues[a,b];queued=bool(q);used=0
            cap=self.cap(a,b,t)
            # Controlled old-address bottleneck, enabling queued suffix
            # retarget after locally received newer address authorization.
            if b==SERVICE and a in BRANCHES and 10<=t<80:cap=0
            budget=min(cap,PORT-incoming[b],PORT-outgoing[a])
            while q and self.size(q[0])<=budget:
                p=q.popleft();size=self.size(p)
                if not isinstance(p,Notice):assert p.visited[-1]==a and b not in p.visited
                budget-=size;used+=size;incoming[b]+=size;outgoing[a]+=size
                if isinstance(p,Notice):
                    self.stats["control_hop_bytes"]+=size
                else:
                    self.stats["hop_bytes"]+=size;self.stats["hops"]+=1
                    if self.scenario in ("fragment_loss","multi_slot_heal") and self.rng.random()<.01:
                        self.stats["lost_frames"]+=1;continue
                self.flight_serial+=1
                heapq.heappush(self.flight,(t+self.rng.randint(1,3),self.flight_serial,p,a,b))
            assert used<=cap
            if self.mode=="neighbor" and a in self.mon and b in self.mon[a].obs.peers:
                self.mon[a].service(b,t,queued,used)
        assert all(x<=PORT for x in incoming.values()) and all(x<=PORT for x in outgoing.values())
        return ready

def address_controls():
    st=Counter();w=AddressWire("neighbor","normal",0,st)
    b=binding(1)
    bad=encode([1,NEW,[decode(b.proof)[0]]])
    assert not w.install(20,bad)
    assert w.binding[20].current[SERVICE]==binding(0)
    # Valid certificate with changed address or duplicate signer is invalid.
    assert not w.install(20,encode([1,31,decode(b.proof)]))
    assert not w.install(20,encode([1,NEW,[decode(b.proof)[0]]*2]))
    out=[]
    for t in range(100):
        if t==12:w.submit(1,SERVICE,b"x"*500,t)
        out+=w.tick(t)
    assert out==[(1,SERVICE,b"x"*500)]
    assert st["address_suffix_repairs"]==1 and st["hop_bytes"]==1500
    assert st["new_address_delivered"]==1 and st["binding_updates"]==4
    assert st["control_frames"]==st["control_delivered"]
    assert st["control_hop_bytes"]==st["control_bytes"]
    assert not w.install(20,encode([0,SERVICE,decode(binding(0).proof)]))
    assert st["binding_rejected"]==4
    # Independently delayed branch authorization: old endpoint already has
    # the new binding while the branch still uses generation zero. An actual
    # signed frame must be dropped, then the identical frame can be retried.
    from h3_message_adapter import fragment
    from run_h3_l2_integrated_i2c1 import Frames
    st2=Counter();v=AddressWire("neighbor","normal",1,st2)
    assert v.install(SERVICE,encode([1,NEW,decode(b.proof)]))
    m=signed(old.KEYS,1,dict(src=1,dst=SERVICE,kind="address_control",payload="x"))
    z,=fragment(m);v.submit(1,SERVICE,z,0)
    out=[]
    for t in range(120):
        if t==90:v.submit(1,SERVICE,z,t)
        out+=v.tick(t)
    assert st2["stale_address_drops"]==1 and st2["new_address_delivered"]==1
    assert out==[(1,SERVICE,z)] and Frames(st2).receive(1,SERVICE,z,120)==m
    assert st2["hop_bytes"]==6*len(z)
    print("I2C2B_ADDRESS_CONTROL",dict(st),dict(st2),flush=True)
