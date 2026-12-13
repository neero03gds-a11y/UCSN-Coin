"""I3c3c1: bounded retry and idempotent regional negotiation.

Loss is injected at the final native hop of the first frame of each
control kind, after service is charged. Source retry uses its own timer
and physical CPU; destination re-ACKs only the same valid generation.
No physical node crash, durable restart, or broader routing claim.
"""
from collections import Counter
from dataclasses import replace
import networkx as nx
from h3_i3c3b_negotiated_wire import (NegotiatedWire,RegionalFrame,
    body,authenticated,remote_accept,seal,ACK,RELAY,SETUP,RETIRE,PACKET_BYTES)
from h3_i3b2_shared_user_wire import UserWire
from h3_wallet_replica import decode

RETRY_INTERVAL=64
MAX_ATTEMPTS=16
KINDS=("regional_open","regional_open_ack","regional_retire","regional_retire_ack")

def accept_or_repeat(last,active,e,g,kind):
    if remote_accept(last,active,e,g,kind):
        return "new"
    if last.get(e)==g:
        if kind=="regional_open" and active.get(e)==g:
            return "repeat"
        if kind=="regional_retire" and e not in active:
            return "repeat"
    return "stale"

class RetryWire(NegotiatedWire):
    def __init__(self,*args,retry=False,loss=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.retry=retry;self.loss=loss
        assert not retry or self.negotiated
        assert not loss or retry
        self.waiting={};self.retry_queued=set()
        self.attempts=Counter();self.deliveries=Counter();self.drops=Counter()
        self.dropped_kinds=set()

    def send_control(self,e,g,kind):
        if not self.retry:
            return super().send_control(e,g,kind)
        v=body(e,g,kind);raw=seal(v)
        a,b=v["src"],v["dst"]
        path=tuple(nx.shortest_path(self.block_stage.graph,a,b))
        assert len(path)>2 and len(path)==len(set(path))
        assert all(x in self.original_block_edges for x in zip(path,path[1:]))
        assert 0<len(raw)<=PACKET_BYTES
        tag=(e,g,kind)
        self.control_sent.add(tag)
        self.attempts[tag]+=1
        assert self.attempts[tag]<=MAX_ATTEMPTS,("retry exhausted",tag)
        self.expected_control_hops+=len(path)-1
        self.expected_control_bytes+=len(raw)*(len(path)-1)
        self.stats["regional_control_origin"]+=1
        self.stats["regional_control_origin_bytes"]+=len(raw)
        self.regional_queue[path[:2]].append(RegionalFrame(raw,path))

    def begin(self,e,g,kind):
        assert e not in self.waiting
        self.waiting[e]=(g,kind,self.now+RETRY_INTERVAL)
        self.send_control(e,g,kind)

    def start_open(self,e):
        if not self.retry:return super().start_open(e)
        assert self.links[e]=="opening"
        self.generation[e]+=1
        self.begin(e,self.generation[e],"regional_open")

    def start_retire(self,e):
        if not self.retry:return super().start_retire(e)
        assert self.links[e]=="draining" and not self.reserved[e]
        self.begin(e,self.generation[e],"regional_retire")

    def retry_control(self,e,g,kind):
        tag=(e,g,kind);assert tag in self.retry_queued
        self.retry_queued.remove(tag)
        pending=self.waiting.get(e)
        if pending is None or pending[:2]!=(g,kind):
            self.stats["regional_retry_skipped"]+=1
            return
        self.send_control(e,g,kind)
        self.waiting[e]=(g,kind,self.now+RETRY_INTERVAL)
        self.stats["regional_retry_sent"]+=1

    def schedule_blocks(self,t):
        if self.retry:
            for e,(g,kind,deadline) in sorted(self.waiting.items()):
                tag=(e,g,kind)
                if t>=deadline and tag not in self.retry_queued:
                    self.retry_queued.add(tag)
                    self.stats["regional_retry_scheduled"]+=1
                    self.cpu.add(e[0],"regional_retry_tx",SETUP,
                        lambda e=e,g=g,kind=kind:self.retry_control(e,g,kind))
        super().schedule_blocks(t)

    def dispatch_regional(self,e,p,t):
        if self.loss and p.index+1==len(p.path)-1:
            v=decode(p.frame)["body"]
            kind=v["kind"];tag=(tuple(v["edge"]),v["generation"],kind)
            if kind not in self.dropped_kinds:
                assert e==p.path[p.index:p.index+2] and e in self.original_block_edges
                self.dropped_kinds.add(kind);self.drops[tag]+=1
                self.stats["regional_control_hops"]+=1
                self.stats["regional_control_hop_bytes"]+=len(p.frame)
                self.stats["regional_control_dropped"]+=1
                self.stats["regional_dropped_"+kind]+=1
                return
        return super().dispatch_regional(e,p,t)

    def receive_control(self,e,p):
        if not self.retry:return super().receive_control(e,p)
        assert e==p.path[p.index:p.index+2]
        q=replace(p,index=p.index+1)
        if q.index<len(q.path)-1:
            self.regional_queue[q.path[q.index:q.index+2]].append(q)
            return
        a,b=q.path[0],q.path[-1];v=authenticated(q.frame,a,b)
        assert v is not None
        link=tuple(v["edge"]);g=v["generation"];kind=v["kind"]
        tag=(link,g,kind)
        assert tag in self.control_sent
        self.deliveries[tag]+=1
        assert self.deliveries[tag]<=self.attempts[tag]
        self.control_received.add(tag)
        self.stats["regional_control_delivered"]+=1
        if not kind.endswith("_ack"):
            assert b==link[1]
            verdict=accept_or_repeat(self.remote_generation,self.remote_active,link,g,kind)
            self.stats["regional_request_"+verdict]+=1
            if verdict!="stale":
                self.cpu.add(b,"regional_ack_send",ACK,
                    lambda:self.send_control(link,g,kind+"_ack"))
            return
        assert b==link[0]
        pending=self.waiting.get(link)
        if pending is None or pending[:2]!=(g,kind[:-4]):
            self.stats["regional_ack_ignored"]+=1
            return
        assert self.generation[link]==g
        del self.waiting[link]
        self.stats["regional_ack_accepted"]+=1
        if kind=="regional_open_ack":self.complete_open(link)
        else:self.complete_retire(link)

    def pending(self):
        return super().pending() or bool(self.waiting or self.retry_queued)

    def check_user(self,cpu):
        if not self.retry:return super().check_user(cpu)
        # Reuse original USER invariant checks; negotiation counts now
        # explicitly include actual duplicate/lost frame attempts.
        UserWire.check_user(self,cpu)
        s=self.stats;n=s["regional_opened"]
        assert not self.links and not self.reserved
        assert set(self.block_edges)==self.original_block_edges
        assert set(self.edges)==self.original_system_edges
        assert s["user_expected_hops"]+s["regional_saved_hops"]==self.regional_original_hops
        assert s["user_expected_hop_bytes"]+s["regional_saved_bytes"]==self.regional_original_bytes
        s["regional_original_hops"]=self.regional_original_hops
        s["regional_original_bytes"]=self.regional_original_bytes
        assert s["regional_open_requested"]==n==s["regional_retire_requested"]==s["regional_retired"]
        assert s["regional_delivered"]==s["regional_used"]
        assert not self.remote_active and dict(self.generation)==self.remote_generation
        assert not self.waiting and not self.retry_queued
        assert len(self.control_sent)==len(self.control_received)==4*n
        assert self.control_sent==self.control_received
        assert self.attempts==self.deliveries+self.drops
        assert s["regional_control_origin"]==sum(self.attempts.values())
        assert s["regional_control_delivered"]==sum(self.deliveries.values())
        assert s["regional_control_dropped"]==sum(self.drops.values())
        assert s["regional_control_origin"]==s["regional_control_delivered"]+s["regional_control_dropped"]
        assert s["regional_control_hops"]==s["regional_control_native_service"]==self.expected_control_hops
        assert s["regional_control_hop_bytes"]==self.expected_control_bytes
        assert s["regional_request_new"]==s["regional_ack_accepted"]==2*n
        assert s["regional_retry_scheduled"]==s["regional_retry_sent"]+s["regional_retry_skipped"]
        assert s["regional_retry_sent"]==sum(c for (_,_,k),c in self.attempts.items() if not k.endswith("_ack"))-2*n
        assert s["regional_control_delivered"]==sum(s["regional_request_"+k] for k in ("new","repeat","stale"))+s["regional_ack_accepted"]+s["regional_ack_ignored"]
        rx=lambda k:sum(c for (_,_,kind),c in self.deliveries.items() if kind==k)
        ack_tx=sum(c for (_,_,kind),c in self.attempts.items() if kind.endswith("_ack"))
        for k,count,cost in (("setup_tx",n,SETUP),("retire_tx",n,RETIRE),
            ("setup_rx",rx("regional_open"),SETUP),("retire_rx",rx("regional_retire"),RETIRE),
            ("ack_send",ack_tx,ACK),("ack_receive",rx("regional_open_ack")+rx("regional_retire_ack"),ACK),
            ("control_relay",self.expected_control_hops-s["regional_control_origin"],RELAY),
            ("retry_tx",s["regional_retry_scheduled"],SETUP)):
            assert cpu.get("cpu_completed_regional_"+k,0)==count,(k,count)
            assert cpu.get("cpu_used_regional_"+k+"_msu",0)==count*cost
        if self.loss:
            assert self.dropped_kinds==set(KINDS) and s["regional_control_dropped"]==4
            assert s["regional_retry_sent"]>=4 and s["regional_request_repeat"]>=2
        else:
            assert not self.dropped_kinds and not s["regional_control_dropped"]

def retry_controls():
    e=(40,0);last={};active={}
    assert accept_or_repeat(last,active,e,1,"regional_open")=="new"
    assert accept_or_repeat(last,active,e,1,"regional_open")=="repeat"
    assert accept_or_repeat(last,active,e,2,"regional_retire")=="stale"
    assert accept_or_repeat(last,active,e,1,"regional_retire")=="new"
    assert accept_or_repeat(last,active,e,1,"regional_retire")=="repeat"
    assert accept_or_repeat(last,active,e,1,"regional_open")=="stale"
    assert accept_or_repeat(last,active,e,2,"regional_open")=="new"
    assert accept_or_repeat(last,active,e,1,"regional_retire")=="stale"
    assert active[e]==2
    print("I3C3C1_RETRY_CONTROL_PASS",flush=True)
