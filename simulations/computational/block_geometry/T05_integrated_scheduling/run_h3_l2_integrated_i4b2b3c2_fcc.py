#!/usr/bin/env python3
"""I4b2b3c2 repair stage A: actual FCC carrier for legacy logical relay legs.

Reuse the exact native ingress, common M1 quotas, UnifiedSystemFIFO and old
logical address/relay callbacks. A logical leg is NOT a physical edge:
each real FCC hop uses a shared slot and paid receiving CPU. Retain the
legacy logical queues until first-hop departure so unsent address/branch
repair still owns them. A physical transit carrier never replays its prefix.

Scoped stage: original fixed FCC topology, helper/regional/loss/physical
fault off. Legacy branch-pause and logical observations are still fixture
semantics, not direct physical-neighbor fault parity. No mid-leg physical
reroute claim. The targeted control uses original signed ingress plus
separate signed L2 probes, not a full historical wallet/block execution.
"""
import argparse, heapq, json, tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from unittest.mock import patch

import networkx as nx
import run_h3_l2_integrated_i4b2b3c2 as c2
import run_h3_l2_integrated_i4b2b3c1 as c1
from run_h3_l2_integrated_i4b2b3c1 import (
    UserPacket, RegionalFrame, HelperFrame, Notice, REPEAT, AUTHORITY,
    SERVICE, MEMBERS, BRANCHES, INGRESS, BINDING, MAINTENANCE, OBSERVE,
    SUBTICKS, NODE_CAP, EDGE_CAP, PACKET_BYTES, serve_classes, USER, SYSTEM, BLOCK)
from h3_i2c2b_address_wire import NEW
from h3_i3a2a_endpoint_cpu import POLL, RECEIVE
from h3_message_adapter import fragment
from h3_wallet_replica import encode, digest

prior=c1.prior
scaled=prior.scaled
old=scaled.old
i1=scaled.i1

@dataclass(frozen=True)
class Carrier:
    payload: object
    path: tuple
    index: int=0

class FccFIFO(c2.UnifiedSystemFIFO):
    def blocked(self):
        return bool(self.system and self.wire.carrier_blocked(self.system[0]))

class FccMappedWire(c2.UnifiedWire):
    def install_workload(self,w):
        super().install_workload(w)
        assert not any((self.helper,self.adaptive,self.regional,self.negotiated,
                        self.retry,self.loss,self.open_routes,self.trace))
        graph=self.block_stage.graph
        self.fcc_edges=frozenset((a,b) for u,v in graph.edges for a,b in ((u,v),(v,u)))
        assert len(graph)==64 and len(self.fcc_edges)==536
        assert set(self.block_edges)==self.fcc_edges
        self.logical_paths={e:tuple(nx.shortest_path(graph,*e)) for e in sorted(self.edges)}
        assert len(self.logical_paths)==20 and not self.fcc_edges.intersection(self.edges)
        assert all(p[0]==e[0] and p[-1]==e[1] and len(p)==len(set(p)) and
                   all(x in self.fcc_edges for x in zip(p,p[1:]))
                   for e,p in self.logical_paths.items())
        self.fcc_transit=defaultdict(lambda:c2.StampedQueue(self.enqueue_stamp))
        self.stats["fcc_directed_edges"]=len(self.fcc_edges)
        self.stats["logical_directed_edges"]=len(self.logical_paths)
        self.stats["legacy_physical_overlap"]=len(self.fcc_edges.intersection(self.edges))

    def pending(self):
        return super().pending() or any(self.fcc_transit.values())

    def size(self,p):
        return super().size(p.payload if isinstance(p,Carrier) else p)

    def physical_views(self):
        # A first-hop view is only a reference to a still-owned logical
        # queue item. No duplication of its payload, CPU or dispatch.
        # Rebuild after paid maintenance, preserving each surviving stamp.
        entries=defaultdict(list)
        for e,q in self.queues.items():
            if not q:continue
            path=self.logical_paths[e]
            for i,p in enumerate(q):
                entries[path[:2]].append((q.stamp(i),Carrier(p,path)))
        for e,q in self.fcc_transit.items():
            for i,p in enumerate(q):
                entries[e].append((q.stamp(i),p))
        result=defaultdict(lambda:c2.StampedQueue(self.enqueue_stamp))
        for e,items in entries.items():
            assert e in self.fcc_edges
            items.sort(key=lambda x:x[0])
            assert len({stamp[0] for stamp,_ in items})==len(items)
            for stamp,p in items:
                result[e].restore(p,stamp)
        return result

    def carrier_blocked(self,p):
        assert isinstance(p,Carrier)
        if p.index:return False
        a,b=p.path[0],p.path[-1]
        q=self.queues[a,b]
        # All first-hop views of one logical queue preserve original order.
        assert q and q[0] is p.payload
        if not self.cap(a,b,self.now) or (a in BRANCHES and b==SERVICE and 10<=self.now<80):
            return True
        item=p.payload
        if isinstance(item,Notice) or a not in BRANCHES or b not in (SERVICE,NEW) or item.dst!=SERVICE:
            return False
        local=self.binding[a].current[SERVICE]
        return (item.generation,item.target,b)!=(local.generation,local.leader,local.leader)

    def dispatch_fcc(self,e,p,t,logical_used):
        assert isinstance(p,Carrier) and e in self.fcc_edges
        assert p.path[p.index:p.index+2]==e
        item=p.payload;logical=(p.path[0],p.path[-1]);size=self.size(p)
        if p.index==0:
            assert not self.carrier_blocked(p)
            assert self.queues[logical].popleft() is item
            logical_used[logical]+=size
            self.check_departure(logical,item)
            if isinstance(item,Notice):
                self.stats["control_hop_bytes"]+=size
            else:
                assert item.visited[-1]==logical[0] and logical[1] not in item.visited
                self.stats["hops"]+=1;self.stats["hop_bytes"]+=size
            self.stats["fcc_logical_legs"]+=1
            self.stats["fcc_expected_hops"]+=len(p.path)-1
            self.stats["fcc_expected_bytes"]+=size*(len(p.path)-1)
        else:
            assert self.fcc_transit[e].popleft() is p
        kind="control" if isinstance(item,Notice) else "data"
        self.stats["fcc_"+kind+"_hops"]+=1
        self.stats["fcc_"+kind+"_bytes"]+=size
        self.stats["m1_served_frames"]+=1;self.stats["m1_served_bytes"]+=size
        self.flight_serial+=1
        heapq.heappush(self.flight,(t+self.rng.randint(1,3),self.flight_serial,p,*e))

    def arrive_fcc(self,p,a,b):
        assert (a,b) in self.fcc_edges and p.path[p.index:p.index+2]==(a,b)
        q=replace(p,index=p.index+1)
        self.stats["fcc_paid_arrivals"]+=1
        if q.index==len(q.path)-1:
            self.stats["fcc_completed_legs"]+=1
            # This is delivery of a LOGICAL leg, not a direct physical hear.
            self.arrive(q.payload,q.path[0],q.path[-1])
        else:
            self.fcc_transit[q.path[q.index:q.index+2]].append(q)

    def check_user(self,cpu):
        super().check_user(cpu)
        s=self.stats
        assert not any(self.fcc_transit.values()) and not self.flight
        assert s["fcc_expected_hops"]==s["fcc_paid_arrivals"]==s["m1_served_frames"]
        assert s["fcc_expected_bytes"]==s["m1_served_bytes"]
        assert s["fcc_logical_legs"]==s["fcc_completed_legs"]==s["hops"]+s["control_frames"]
        assert s["fcc_paid_arrivals"]==cpu["cpu_completed_fcc_relay"]+cpu["cpu_completed_wire_ingress"]+cpu["cpu_completed_binding"]
        assert cpu["cpu_used_fcc_relay_msu"]==cpu["cpu_completed_fcc_relay"]*INGRESS
        assert s["fcc_expected_hops"]>s["fcc_logical_legs"]

    def tick(self,t):
        self.begin_tick(t)
        assert not self.cpu.offline and self.trace is None
        self.now=t
        if t in REPEAT:
            self.cpu.add(AUTHORITY,"announce",BINDING,self.announce)
        local,self.local=self.local,[]
        self.ready.extend((s,d,z,d) for s,d,z in local)
        while self.flight and self.flight[0][0]<=t:
            _,_,p,a,b=heapq.heappop(self.flight)
            final=p.index+1==len(p.path)-1
            kind=("binding" if isinstance(p.payload,Notice) else "wire_ingress") if final else "fcc_relay"
            self.control_cpu_pending+=int(kind=="binding")
            self.cpu.add(b,kind,BINDING if kind=="binding" else INGRESS,
                         lambda p=p,a=a,b=b:self.arrive_fcc(p,a,b))
        for n in BRANCHES:
            if self.queues[n,SERVICE] and not self.cpu.has(n,"redirect"):
                self.cpu.add(n,"redirect",MAINTENANCE,lambda n=n:self.redirect_node(n))
        if self.mode=="neighbor":
            for s in MEMBERS:
                n=10+s
                if any(self.queues[n,b] for b in BRANCHES):self.schedule_repair(n)
        self.schedule_blocks(t)
        self.cpu.tick(t)
        active=[];queued={e:bool(self.queues[e]) for e in self.edges};used=Counter();shared_used=Counter()
        # The old relay edges are logical only. Every actual dispatch below
        # belongs to the unchanged, bidirectional FCC registry.
        protocol=self.physical_views()
        assert set(self.block_edges)==self.fcc_edges
        for e in sorted(self.fcc_edges):
            q=protocol[e];bq=self.block_queue[e];uq=self.user_queue[e]
            if q or bq or uq or self.regional_queue[e]:active.append(e)
        views={e:FccFIFO(protocol[e],self.block_queue[e],self.user_queue[e],self,e) for e in active}
        self.stats["address_dispatch_held_ticks"]+=sum(v.blocked() for v in views.values())
        def dispatch(e,p,c):
            a,b=e
            assert c in (USER,SYSTEM,BLOCK)
            is_request=isinstance(p,UserPacket)
            size=len(p.raw) if is_request else len(p) if c==BLOCK else self.size(p)
            assert 0<size<=PACKET_BYTES
            shared_used[e]+=size
            slot_tx[a].add(c);slot_rx[b].add(c);slot_edge[e].add(c)
            self.stats['shared_served_frames']+=1
            self.stats['shared_served_bytes']+=size
            if is_request:
                assert c==self.intent_class[p.serial]
                assert self.native_ready[p.serial]<=self.native_dispatch_tick
                tag="system" if c==SYSTEM else "user"
                self.stats["native_"+tag+"_request_hops"]+=1
                self.stats["native_"+tag+"_request_bytes"]+=size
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
            self.dispatch_fcc(e,p,t,used)
        for sub in range(SUBTICKS):
            self.native_dispatch_tick=t*SUBTICKS+sub
            self.stats["m1_native_ticks"]+=1
            order=[e for e in active if any(views[e].has(c) for c in (USER,SYSTEM,BLOCK))]
            if not order:continue
            slot_tx=defaultdict(set);slot_rx=defaultdict(set);slot_edge=defaultdict(set)
            before_helper=self.stats['helper_served_frames']
            before_regional=self.stats['regional_control_hops']
            before_intent_system=self.stats["native_system_request_hops"]
            tx,rx,ec,served,borrowed=serve_classes(views,order,NODE_CAP,EDGE_CAP,t*SUBTICKS+sub,dispatch)
            assert max(tx,default=0)<=NODE_CAP and max(rx,default=0)<=NODE_CAP
            assert max(ec.values(),default=0)<=EDGE_CAP
            assert sum(tx)==sum(rx)==sum(ec.values())==sum(served.values())
            system_requests=self.stats['native_system_request_hops']-before_intent_system
            self.stats['user_native_service']+=served[USER]+system_requests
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
            assert helper_count+regional_count+system_requests<=served[SYSTEM]
            self.stats["regional_control_native_service"]+=regional_count
            self.stats["helper_native_service"]+=helper_count
            self.stats["m1_native_service"]+=served[SYSTEM]-helper_count-regional_count-system_requests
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
        assert self.stats["m1_served_frames"]==self.stats["m1_native_service"]==self.stats["fcc_data_hops"]+self.stats["fcc_control_hops"]
        assert self.stats["m1_served_bytes"]==self.stats["fcc_data_bytes"]+self.stats["fcc_control_bytes"]
        assert self.stats['shared_served_frames']==self.stats['shared_native_service']==self.stats['m1_served_frames']+self.stats['block_served_hops']+self.stats['user_served_hops']+self.stats['helper_served_frames']+self.stats['regional_control_hops']
        assert self.stats['shared_served_bytes']==self.stats['m1_served_bytes']+self.stats['block_hop_bytes']+self.stats['user_hop_bytes']+self.stats['helper_hop_bytes']+self.stats['regional_control_hop_bytes']
        ready,self.ready=self.ready,[]
        return ready


def control(w,local_batch,path,ledger):
    stats=Counter()
    nodes={n:prior.ScaledUserNode(n,path,x,stats,w) for n,x in local_batch.items()}
    cpu=c1.NativeCPU()
    wire=FccMappedWire("neighbor","branch_pause",prior.SEED,stats,cpu,ledger,nodes,path,
        dispersion=True,helper=False,adaptive=False,regional=False,negotiated=False,
        retry=False,loss=False,open_routes=False,physical_fault="none")
    wire.install_workload(w)
    initial={n:digest(node.local.states()) for n,node in nodes.items()}
    f=scaled.i2c.Frames(stats)
    v=scaled.verifier(w)
    def verify(body):return v.request(encode(body).decode())
    expected=[];received=[]
    def probe(s,d,j,t):
        m=nodes[s].packet(d,"get",w["refs"][j])
        expected.append(encode(m))
        for z in fragment(m):
            cpu.add(s,"fcc_probe_send",POLL,lambda s=s,d=d,z=z,t=t:wire.submit(s,d,z,t))
    def receive(s,d,z,t):
        m=f.receive(s,d,z,t)
        if m is not None:received.append(encode(m))
    try:
        with patch.object(i1.batch,"REQUESTS",w["requests"]),patch.object(i1.batch,"verify",verify):
            for t in range(5000):
                # Dedicated physical contention stimulus, separate from the
                # unchanged native 720-request manifest. No wallet mutation.
                if t==0:
                    for s in old.MEMBERS:
                        for d in (1,2):
                            if s!=d:
                                for j in range(24):probe(s,d,j,t)
                if t==200:probe(1,SERVICE,719,t)
                f.expire(t)
                for s,d,z,physical in wire.tick(t):
                    cpu.add(physical,"receive",RECEIVE,lambda s=s,d=d,z=z,t=t:receive(s,d,z,t))
                if t>=400 and not wire.pending() and not cpu.pending() and not f.buffers:break
            else:raise AssertionError(("FCC control timeout",ledger,dict(stats)))
            assert Counter(received)==Counter(expected) and not stats["frame_invalid"]
            assert stats["new_address_delivered"]>0
            stats.update(cpu.report());stats.update(wire.check_coverage(stats))
            wire.report_dispersion(stats);wire.report_helper(stats);wire.check_user(stats)
            assert stats["user_accepted"]==2160 and stats["user_invalid"]==6 and stats["user_duplicate"]==6
            assert stats["fifo_mixed_request_first"]+stats["fifo_mixed_protocol_first"]>0
            assert stats["control_frames"]==stats["control_delivered"]
            assert stats["wire_frames"]==stats["relay_delivered"] and not stats["stale_address_drops"]
            assert stats["m1_max_port_tx"]<=NODE_CAP and stats["m1_max_port_rx"]<=NODE_CAP and stats["m1_max_edge"]<=EDGE_CAP
            expected_rows=[(j,w["refs"][j],encode(w["proofs"][j])) for j in sorted(w["requests"])]
            for n,node in nodes.items():
                assert node.user_rows()==expected_rows
                assert digest(node.local.states())==initial[n] and node.local.cursor()==0
            return dict(ledger=ledger,input_hash=scaled.INPUT,offer_hash=wire.offer_hash,
                        admitted_hash=digest([[j,r,raw.hex()] for j,r,raw in expected_rows]),
                        signed_probe_hash=digest(sorted(x.hex() for x in received)),
                        wallet_unchanged=True,probes=len(received),ticks=t,**stats)
    finally:
        wire.block_stage.close()
        for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    c1.fifo_controls();c2.fifo_controls()
    w=scaled.generate();local_batch,_=scaled.evidence(w,a.prior)
    rows=[]
    with a.out.open("w") as out:
        for ledger in ("r2","dag2"):
            with tempfile.TemporaryDirectory() as tmp:
                row=control(w,local_batch,Path(tmp),ledger)
            rows.append(row)
            out.write(json.dumps(row,sort_keys=True)+"\n");out.flush()
            print("I4B2B3C2_FCC_CONTROL_ROW",json.dumps(row,sort_keys=True),flush=True)
    for k in ("input_hash","offer_hash","admitted_hash","signed_probe_hash","wallet_unchanged","probes"):
        assert rows[0][k]==rows[1][k],k
    print("I4B2B3C2_FCC_CONTROL_PASS",len(rows),sum(x["fifo_mixed_choices"] for x in rows),flush=True)

if __name__=="__main__":main()
