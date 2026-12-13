"""I3c2a: stateless signed-request replay verification on an actual neighbor.

A wallet keeps all state/authority. Only already durably admitted exact
request bytes are eligible; a helper does original stateless proof checking.
A signed result is bound to the task and input digest; the owner checks its
own durable exact-byte record before counting a duplicate. Invalid results
fall back to the original local verifier. No delegation of financial decisions.
Helper SYSTEM packets share original M1 ports/edges and native FIFO CPU.
"""
from collections import Counter,defaultdict
import heapq
from h3_i3b2_shared_user_wire import UserWire,ThreeFIFO,USER_SEND,USER_INGRESS
from h3_i3b3_serialized_stage import SerializedStage,BLOCK_RECEIVE
from h3_i3a2b_physical_wire import INGRESS,BINDING,MAINTENANCE,OBSERVE
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP,EDGE_CAP,PACKET_BYTES,serve_classes,USER,SYSTEM,BLOCK
from h3_i2c2_relay_wire import MEMBERS,BRANCHES
from h3_i2c2b_address_wire import Notice,REPEAT,AUTHORITY,SERVICE

from dataclasses import dataclass
import hashlib,hmac
from h3_wallet_replica import encode,decode
from h3_i3c1_local_dispersion import DispersionWire
from run_h3_l2_integrated_i2c1 import i1,old

DOMAIN="UCSN-I3c2a-helper-v1"
SEND=2000
WORK=4000
RETURN=2000

def key(n):
    # Deterministic research credentials, not production key management.
    return hashlib.sha256(encode([DOMAIN,"fixture-key",n])).digest()

def seal(body):
    return encode(dict(body=body,sig=hmac.digest(key(body["src"]),encode(body),"sha256").hex()))

def open_frame(raw,a,b):
    try:
        x=decode(raw);v=x["body"]
        if set(x)!={"body","sig"} or v["domain"]!=DOMAIN or v["src"]!=a or v["dst"]!=b:return None
        if not hmac.compare_digest(x["sig"],hmac.digest(key(a),encode(v),"sha256").hex()):return None
        if seal(v)!=raw:return None
        return v
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):return None

def sha(raw):return hashlib.sha256(raw).hexdigest()

def verify_request(raw):
    try:return i1.batch.verify(decode(raw)) is not None
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):return False

def task(n,h,j,raw):
    return dict(domain=DOMAIN,src=n,dst=h,kind="task",job=j,input=raw.hex(),digest=sha(raw))

def result(n,h,j,digest,valid):
    return dict(domain=DOMAIN,src=h,dst=n,kind="result",job=j,digest=digest,valid=valid)

def valid_result(raw,n,h,j,original):
    v=open_frame(raw,h,n)
    return v==result(n,h,j,sha(original),True) if v is not None else False

@dataclass(frozen=True)
class HelperFrame:
    frame:bytes

class HelperWire(DispersionWire):
    def __init__(self,*args,helper=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.helper=helper
        assert not helper or self.dispersion
        self.helper_jobs={};self.helper_done=set();self.helper_worked=set()
        self.helper_flight=[];self.helper_serial=0
        self.helper_expected_bytes=0
        self.helper_by_owner=Counter()
        self.helper_peers={}
        if helper:
            excluded=set(old.MEMBERS)|set(BRANCHES)|{10+n for n in old.MEMBERS}|{30}
            for n in old.MEMBERS:
                candidates=sorted(h for h in self.block_stage.graph.neighbors(n)
                    if h not in excluded and (n,h) not in self.edges and (h,n) not in self.edges)
                assert candidates,("no local helper edge",n)
                self.helper_peers[n]=candidates
    def durable_duplicate(self,n,raw):
        return any(body==raw for _,_,body in self.nodes[n].user_rows())
    def arrive_user(self,p,a,b):
        if not self.helper or p.index+1!=len(p.path)-1 or not self.durable_duplicate(b,p.raw):
            return super().arrive_user(p,a,b)
        assert self.user_sent[p.serial]==(p.raw,p.path) and p.serial not in self.user_delivered
        assert p.path[p.index:p.index+2]==(a,b)
        # A fixed finite research toggle: select the first eligible replay
        # and every fourth subsequent replay; backlog is measured locally.
        self.helper_by_owner[b]+=1
        if self.helper_by_owner[b]%4!=1:
            return super().arrive_user(p,a,b)
        h=self.helper_peers[b][p.serial%len(self.helper_peers[b])]
        assert p.serial not in self.helper_jobs
        self.helper_jobs[p.serial]=(b,h,p.raw)
        self.stats["helper_jobs"]+=1
        self.stats["helper_local_backlog_at_offer"]+=len(self.cpu.q[b])
        self.cpu.add(b,"helper_send",SEND,lambda:self.send_helper(task(b,h,p.serial,p.raw)))
    def send_helper(self,v):
        raw=seal(v);a,b=v["src"],v["dst"]
        assert (a,b) in self.block_edges and (a,b) not in self.edges
        assert 0<len(raw)<=PACKET_BYTES
        self.helper_expected_bytes+=len(raw)
        self.queues[a,b].append(HelperFrame(raw))
    def dispatch_helper(self,e,p,t):
        self.stats["helper_served_frames"]+=1
        self.stats["helper_hop_bytes"]+=len(p.frame)
        self.helper_serial+=1
        heapq.heappush(self.helper_flight,(t+1,self.helper_serial,e,p.frame))
    def receive_helper(self,e,raw):
        a,b=e;v=open_frame(raw,a,b)
        assert v is not None
        j=v["job"]
        if v["kind"]=="task":
            request=bytes.fromhex(v["input"])
            assert v==task(a,b,j,request) and j not in self.helper_worked
            # This callback sees only transported bytes and fixture public
            # validation rules, not owner DB, certified order or wallet state.
            valid=verify_request(request)
            self.helper_worked.add(j)
            self.stats["helper_verified"]+=1
            reply=result(a,b,j,sha(request),valid)
            # One authenticated mismatched-result control for the first job
            # at each owner. The owner's independent fallback must handle it.
            if self.helper_by_owner[a]>=1 and not any(owner==a for owner in self.helper_bad_owners):
                self.helper_bad_owners.add(a)
                reply["digest"]="0"*64
                self.stats["helper_injected_wrong_result"]+=1
            self.send_helper(reply)
        else:
            assert v["kind"]=="result" and j in self.helper_jobs and j not in self.helper_done
            n,h,original=self.helper_jobs[j]
            assert (a,b)==(h,n)
            if valid_result(raw,n,h,j,original) and self.durable_duplicate(n,original):
                verdict="duplicate";self.stats["helper_valid_results"]+=1
            else:
                verdict=self.nodes[n].admit_user(original)
                self.stats["helper_fallback"]+=1
            assert verdict=="duplicate"
            self.stats["user_duplicate"]+=1
            self.user_delivered.add(j);self.helper_done.add(j)
            self.stats["user_arrivals"]+=1
            self.stats["user_arrival_bytes"]+=len(original)
    def schedule_blocks(self,t):
        if not hasattr(self,"helper_bad_owners"):self.helper_bad_owners=set()
        while self.helper_flight and self.helper_flight[0][0]<=t:
            _,_,e,raw=heapq.heappop(self.helper_flight)
            # Determine charge by the local endpoint role; parse only within
            # paid callback. The selected helpers are not wallet replicas.
            is_owner=e[1] in old.MEMBERS
            self.cpu.add(e[1],"helper_return" if is_owner else "helper_work",RETURN if is_owner else WORK,
                         lambda e=e,raw=raw:self.receive_helper(e,raw))
        super().schedule_blocks(t)
    def pending(self):
        return super().pending() or bool(self.helper_flight) or set(self.helper_jobs)!=self.helper_done
    def report_helper(self,cpu):
        s=self.stats
        if not self.helper:
            assert not self.helper_jobs and not s["helper_served_frames"]
            return
        n=len(self.helper_jobs)
        assert n>0 and set(self.helper_jobs)==self.helper_done==self.helper_worked
        assert n==s["helper_jobs"]==s["helper_verified"]
        assert s["helper_valid_results"]>0
        assert s["helper_fallback"]==s["helper_injected_wrong_result"]==len(old.MEMBERS)
        assert n==s["helper_valid_results"]+s["helper_fallback"]
        assert s["helper_served_frames"]==s["helper_native_service"]==2*n
        assert s["helper_hop_bytes"]==self.helper_expected_bytes
        for k,cost in (("send",SEND),("work",WORK),("return",RETURN)):
            assert cpu["cpu_completed_helper_"+k]==n
            assert cpu["cpu_used_helper_"+k+"_msu"]==n*cost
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
    raw=encode(i1.batch.PROOFS[0]);assert verify_request(raw)
    v=task(0,40,1,raw)
    assert open_frame(seal(v),0,40)==v
    assert open_frame(seal(v),1,40) is None
    bad=decode(seal(v));bad["sig"]="0"*64
    assert open_frame(encode(bad),0,40) is None
    assert valid_result(seal(result(0,40,1,sha(raw),True)),0,40,1,raw)
    for wrong in (result(0,40,2,sha(raw),True),result(0,40,1,"0"*64,True),result(0,40,1,sha(raw),False)):
        assert not valid_result(seal(wrong),0,40,1,raw)
    print("I3C2A_HELPER_CONTROLS_PASS",flush=True)
