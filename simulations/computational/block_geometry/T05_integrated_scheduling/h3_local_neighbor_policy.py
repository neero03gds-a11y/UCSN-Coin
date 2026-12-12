"""H3.3c.2c.3a: deterministic LOCAL neighbor policy and generation guards.

A node has observations of directly connected neighbors only. Measurements
are in integer model ticks/work units. Remote tail estimates are cached
hints, not live global state. Timeout means suspected unavailable, not proof
of crash. Service bindings require an independent verifier supplied by the
consensus layer; this module never elects a leader or authorizes funds.
Focused research component: no M1 integration, wire/CPU calibration or
durability claim yet.
"""
from dataclasses import dataclass, replace
from collections import Counter

def nonnegative(x):
    return type(x) is int and x >= 0

def positive(x):
    return nonnegative(x) and x > 0

@dataclass(frozen=True)
class Observation:
    seq: int
    heard: int
    link_wait: int
    cpu_wait: int
    free_work: int

class Neighbors:
    def __init__(self,node,peers,ttl):
        assert positive(ttl)
        self.node=node
        self.peers=frozenset(peers)
        assert node not in self.peers
        self.ttl=ttl
        self.last={}
        self.clock=-1
    def advance(self,t):
        assert nonnegative(t) and t>=self.clock
        self.clock=t
    def hear(self,peer,seq,t,link_wait,cpu_wait,free_work,*,authenticated):
        # The transport must authenticate the DIRECT sender. heard is the
        # receiver's local clock, never a remote claimed timestamp.
        self.advance(t)
        if not authenticated or peer not in self.peers:
            return False
        if not all(nonnegative(x) for x in (seq,link_wait,cpu_wait,free_work)):
            return False
        old=self.last.get(peer)
        if old is not None and seq<=old.seq:
            return False  # replay cannot renew reachability
        self.last[peer]=Observation(seq,t,link_wait,cpu_wait,free_work)
        return True
    def live(self,peer,t):
        self.advance(t)
        x=self.last.get(peer)
        return x if x is not None and t-x.heard<self.ttl else None

@dataclass(frozen=True)
class Binding:
    service: int
    generation: int
    leader: int
    proof: bytes

class Bindings:
    def __init__(self,verify):
        self.verify=verify
        self.current={}
    def accept(self,b):
        if not isinstance(b,Binding) or not all(nonnegative(x) for x in
            (b.service,b.generation,b.leader)):
            return False
        if not self.verify(b):
            return False
        old=self.current.get(b.service)
        if old is not None and b.generation<=old.generation:
            return b==old
        self.current[b.service]=b
        return True

@dataclass(frozen=True)
class Envelope:
    # group identifies the ORIGINAL logical role group, not a physical node.
    # body_digest binds immutable request contents; no financial verdict.
    tx: int
    group: int
    service: int
    body_digest: str
    generation: int
    target: int
    visited: tuple
    hops_left: int
    @property
    def identity(self):
        return (self.tx,self.group,self.service)
    def forward(self,node):
        assert positive(self.hops_left) and node not in self.visited
        return replace(self,visited=self.visited+(node,),hops_left=self.hops_left-1)

def retarget(env,bindings):
    """Use a verified newer address; never change payload, identity, path
    history or hop budget. No failure observation can authorize a leader."""
    b=bindings.current.get(env.service)
    if b is None or b.generation<=env.generation:
        return env
    return replace(env,generation=b.generation,target=b.leader)

@dataclass(frozen=True)
class RouteHint:
    peer: int
    target: int
    tail_ticks: int
    tail_hops: int

class LocalPolicy:
    def __init__(self,neighbors,*,hop_price=1,time_price=1,margin=2):
        assert positive(hop_price) and positive(time_price) and nonnegative(margin)
        self.neighbors=neighbors
        self.hop_price=hop_price
        self.time_price=time_price
        self.margin=margin
    def choose(self,env,hints,t,preferred=None):
        """One local next-hop choice or HOLD (None).
        Hint tail includes work AFTER the first hop; cached, potentially
        imperfect. Never choose a visited or suspected-unavailable peer.
        An available preferred hop is retained unless savings beat margin.
        """
        scored={}
        if not positive(env.hops_left):
            return None
        for h in hints:
            if h.target!=env.target or h.peer in env.visited:
                continue
            if not all(nonnegative(x) for x in (h.tail_ticks,h.tail_hops)):
                continue
            if 1+h.tail_hops>env.hops_left:
                continue
            obs=self.neighbors.live(h.peer,t)
            if obs is None:
                continue
            score=self.time_price*(1+obs.link_wait+h.tail_ticks)+self.hop_price*(1+h.tail_hops)
            scored[h.peer]=min(scored.get(h.peer,score),score)
        if not scored:
            return None
        best=min(scored,key=lambda n:(scored[n],n))
        if preferred in scored and scored[preferred]-scored[best]<=self.margin:
            return preferred
        return best
    def helper(self,kind,work,local_wait,t,transfer_ticks,verify_ticks):
        """Select a DIRECT helper only for stateless preparatory work.
        No balance, hold, debit, credit, quorum, or block decision is delegated.
        Inputs are modeled estimates; helper execution and its result must
        still be charged and independently validated in future integration.
        """
        assert all(nonnegative(x) for x in (work,local_wait,transfer_ticks,verify_ticks))
        if kind not in ("decode","format","proof_prepare","signature_precheck"):
            return None
        baseline=self.time_price*(local_wait+work)
        scores={}
        for n in sorted(self.neighbors.peers):
            obs=self.neighbors.live(n,t)
            if obs is None or obs.free_work<work:
                continue
            score=self.time_price*(obs.link_wait+transfer_ticks+obs.cpu_wait+work+verify_ticks)+2*self.hop_price
            if baseline-score>self.margin:
                scores[n]=score
        return min(scores,key=lambda n:(scores[n],n)) if scores else None

class Ingress:
    """Surviving CLIENT journal for logical input delivery, not ledger state.
    One logical request can be admitted once despite re-delivery across
    generations. The actual certified monetary callback is a separate layer.
    """
    def __init__(self):
        self.payloads={}
        self.admitted={}
    def receive(self,env,node,bindings):
        b=bindings.current.get(env.service)
        if b is None or (env.generation,env.target)!=(b.generation,b.leader) or node!=b.leader:
            return "stale"
        key=env.identity
        old=self.payloads.get(key)
        if old is not None and old!=env.body_digest:
            return "conflict"
        self.payloads[key]=env.body_digest
        if key in self.admitted:
            return "duplicate"
        self.admitted[key]=env.generation
        return "admit"

@dataclass(frozen=True)
class PumpTicket:
    wallet: int
    generation: int
    node: int
    serial: int

class Pumps:
    """Outstanding work identified by ticket, not a single per-wallet flag.
    A charged stale job may eventually finish; it cannot clear a new job or
    invoke a new leader's callback. All completed work remains accounted.
    """
    def __init__(self):
        self.current={}
        self.pending={}
        self.active={}
        self.serial=0
        self.stats=Counter()
    def activate(self,w,g,n):
        old=self.current.get(w)
        assert old is None or g>old[0]
        self.current[w]=(g,n)
        self.active.pop(w,None)
    def schedule(self,w):
        if w in self.active:return None
        g,n=self.current[w]
        self.serial+=1
        p=PumpTicket(w,g,n,self.serial)
        self.pending[p.serial]=p
        self.active[w]=p
        self.stats["scheduled"]+=1
        return p
    def complete(self,p,node):
        assert self.pending.get(p.serial)==p and node==p.node
        del self.pending[p.serial]
        self.stats["completed_charged"]+=1
        if self.current[p.wallet]!=(p.generation,p.node) or self.active.get(p.wallet)!=p:
            self.stats["stale"]+=1
            return False
        del self.active[p.wallet]
        return True
