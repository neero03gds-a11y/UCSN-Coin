#!/usr/bin/env python3
"""I4b2b3c3: paid direct physical observations and retained-prefix repair.

Scope: targeted signed transport control, not full wallet/block execution.
R2-P9 v1 and DAG-2 share one implementation. R2-P9 v2 uses the explicitly
separate physical edge registry and the original direct relay repair.
Stable topology is an immutable route hint; actual outage is applied only
by physical service, never passed to the selection policy. No ping traffic.
Direct hop identity is simulator-proven, NOT a new cryptographic link layer.
The inherited logical address/branch fixture, fixed USER paths, and coarse
internal clock remain staged; this is not full fault or resource-matched
performance parity. No change to previous files, monetary rules or selectors.
"""
import argparse, json, tempfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import networkx as nx

import run_h3_l2_integrated_i4b2b3c2_fcc as fcc
import run_h3_l2_integrated_i4b2b3c2 as c2
import run_h3_l2_integrated_i4b2b3c1 as c1
from run_h3_l2_neighbor_transport import BranchMonitor, STALL
from run_h3_l2_integrated_i4b2b3c2_fcc import (
    prior,scaled,old,i1,UserPacket,Notice,fragment,encode,digest,
    POLL,RECEIVE,OBSERVE,MAINTENANCE,SUBTICKS,NODE_CAP,EDGE_CAP,
    PACKET_BYTES,USER,SYSTEM,BLOCK,SERVICE)

class PhysicalObservationMixin:
    def install_workload(self,w):
        super().install_workload(w)
        self.physical_edges=frozenset(self.fcc_edges if hasattr(self,"fcc_edges")
                                      else self.edges|self.block_edges)
        neighbors=defaultdict(set)
        for a,b in self.physical_edges:
            neighbors[a].add(b);neighbors[b].add(a)
        self.phys_mon={n:BranchMonitor(n,ns) for n,ns in neighbors.items()}
        self.phys_sample_pending=set()
        self.phys_stalled=set()
        self.phys_heard=Counter()
        self.phys_used=Counter()
        self.phys_observed_edges=set()
        self.stats["physical_registry_directed_edges"]=len(self.physical_edges)
        self.stats["physical_registry_edge_slots"]=len(self.physical_edges)*EDGE_CAP
        self.stats["physical_shared_node_ports"]=NODE_CAP
        self.stats["physical_link_packet_bytes"]=PACKET_BYTES

    def physical_hear(self,a,b):
        assert (a,b) in self.physical_edges
        def paid_hear():
            # Direct physical identity established by the actual ingress
            # callback, not the end-to-end logical origin.
            self.phys_mon[b].hear(a,self.now)
            self.phys_heard[a,b]+=1
            self.stats["physical_paid_hear"]+=1
        self.cpu.add(b,"physical_hear",OBSERVE,paid_hear)

    def arrive_user(self,p,a,b):
        self.physical_hear(a,b)
        return super().arrive_user(p,a,b)

    def physical_available(self,e,t):
        return True

    def observe_sample(self,e,t,queued,used):
        a,b=e
        assert e in self.physical_edges and e in self.phys_sample_pending
        self.phys_sample_pending.remove(e)
        self.phys_mon[a].service(b,t,queued,used)
        self.phys_observed_edges.add(e)
        self.stats["physical_paid_samples"]+=1
        stall=self.phys_mon[a].stall[b]
        if stall:
            self.phys_stalled.add(e)
        else:
            self.phys_stalled.discard(e)
        if stall>=STALL:self.on_physical_pressure(e)

    def on_physical_pressure(self,e):
        pass

    def tick(self,t):
        # Wrap the actual native service call, not an independently
        # simulated link. All classes continue to compete for the same
        # node/edge budgets. Faults only remove eligibility here.
        module=fcc if hasattr(self,"fcc_edges") else c1
        original=module.serve_classes
        queued=set();used=Counter()
        def tracked(queues,order,node_cap,edge_cap,slot,send):
            assert all(e in self.physical_edges for e in order)
            queued.update(order)
            permitted=[e for e in order if self.physical_available(e,t)]
            self.stats["physical_fault_eligible_slot_blocks"]+=len(order)-len(permitted)
            def observed(e,p,c):
                assert e in self.physical_edges and self.physical_available(e,t)
                size=len(p.raw) if isinstance(p,UserPacket) else len(p) if c==BLOCK else self.size(p)
                used[e]+=size
                self.phys_used[e]+=1
                return send(e,p,c)
            return original(queues,permitted,node_cap,edge_cap,slot,observed)
        with patch.object(module,"serve_classes",tracked):
            result=super().tick(t)
        # Paid local sampling only on actual eligible/served queues or
        # outstanding stall evidence; no periodic wire traffic.
        for e in sorted(queued|set(used)|self.phys_stalled):
            if e in self.phys_sample_pending:continue
            self.phys_sample_pending.add(e)
            self.cpu.add(e[0],"physical_observe",OBSERVE,
                lambda e=e,t=t,q=e in queued,u=used[e]:self.observe_sample(e,t,q,u))
        return result

    def report_physical(self,cpu):
        s=self.stats
        assert not self.phys_sample_pending and not self.phys_stalled
        assert set(self.phys_heard)<=self.physical_edges
        assert self.phys_observed_edges<=self.physical_edges
        assert sum(self.phys_used.values())==s["shared_served_frames"]
        # The target has no BLOCK or helper activity. Every actual remote
        # protocol/request ingress must have one paid physical hear.
        assert not s["block_served_hops"] and not s["helper_served_frames"]
        assert sum(self.phys_heard.values())==s["m1_served_frames"]+s["user_served_hops"]
        assert s["physical_paid_hear"]==cpu["cpu_completed_physical_hear"]==sum(self.phys_heard.values())
        assert s["physical_paid_samples"]==cpu["cpu_completed_physical_observe"]
        assert cpu["cpu_used_physical_hear_msu"]==s["physical_paid_hear"]*OBSERVE
        assert cpu["cpu_used_physical_observe_msu"]==s["physical_paid_samples"]*OBSERVE
        assert s["physical_paid_hear"]>0 and s["physical_paid_samples"]>0
        s["physical_distinct_heard_edges"]=len(self.phys_heard)
        s["physical_distinct_observed_edges"]=len(self.phys_observed_edges)

class SharedPhysicalWire(PhysicalObservationMixin,fcc.FccMappedWire):
    def install_workload(self,w):
        super().install_workload(w)
        assert len(self.physical_edges)==536
        self.stable_graph=self.block_stage.graph.copy()
        # Fixed trace on an actual second hop of the 0->10 logical leg.
        # Neither the local monitor nor suffix selection reads this trace.
        path=self.logical_paths[0,10]
        assert len(path)>2 and tuple(path[:3])==(0,1,2)
        self.fault_edge=tuple(path[1:3])
        self.fault_start=0;self.fault_end=300
        self.repair_pending=set()
        self.history={}
        self.stats["physical_fault_from"],self.stats["physical_fault_to"]=self.fault_edge
        self.stats["physical_fault_start"]=self.fault_start
        self.stats["physical_fault_end"]=self.fault_end

    def physical_available(self,e,t):
        return not (e==self.fault_edge and self.fault_start<=t<self.fault_end)

    @staticmethod
    def leg_key(p):
        return (("notice",id(p.payload)) if isinstance(p.payload,Notice)
                else ("data",p.payload.serial,p.path[0],p.path[-1]))

    def dispatch_fcc(self,e,p,t,logical_used):
        k=self.leg_key(p)
        if p.index==0:
            assert k not in self.history
            self.history[k]=[p.path[0]]
            self.stats["physical_initial_planned_hops"]+=len(p.path)-1
            self.stats["physical_initial_planned_bytes"]+=self.size(p)*(len(p.path)-1)
        prefix=self.history[k]
        assert tuple(prefix)==p.path[:p.index+1] and e==p.path[p.index:p.index+2]
        prefix.append(e[1])
        super().dispatch_fcc(e,p,t,logical_used)

    def arrive_fcc(self,p,a,b):
        self.physical_hear(a,b)
        if p.index+1==len(p.path)-1:
            prefix=self.history.pop(self.leg_key(p))
            assert tuple(prefix)==p.path and len(prefix)==len(set(prefix))
            self.stats["physical_completed_trace_hops"]+=len(prefix)-1
            self.stats["physical_completed_trace_bytes"]+=(len(prefix)-1)*self.size(p)
        super().arrive_fcc(p,a,b)

    def on_physical_pressure(self,e):
        if not self.fcc_transit.get(e) or e in self.repair_pending:return
        self.repair_pending.add(e)
        self.cpu.add(e[0],"physical_suffix_repair",MAINTENANCE,
                     lambda e=e:self.repair_physical(e))

    def alternate_suffix(self,p,e):
        # Only the current relay's paid local stall/queue observations and
        # immutable topology hints. No remote queue/outage oracle. Never
        # revisit a charged prefix node or select the pressured first hop.
        n,b=e;prefix=p.path[:p.index+1];target=p.path[-1]
        assert prefix[-1]==n and p.index>0
        if self.phys_mon[n].stall[b]<STALL:return None
        candidates=[]
        remaining=self.stable_graph.copy()
        remaining.remove_nodes_from(prefix)
        for neighbor in sorted(self.stable_graph[n]):
            if neighbor==b or neighbor in prefix:continue
            if self.phys_mon[n].stall[neighbor]>=STALL:continue
            try:tail=tuple(nx.shortest_path(remaining,neighbor,target))
            except (nx.NetworkXNoPath,nx.NodeNotFound):continue
            candidate=prefix+tail
            if len(candidate)>64 or len(candidate)!=len(set(candidate)):continue
            local_depth=len(self.fcc_transit.get((n,neighbor),()))
            score=(len(tail)+local_depth,self.phys_mon[n].stall[neighbor],neighbor,candidate)
            candidates.append(score)
        return min(candidates)[-1] if candidates else None

    def repair_physical(self,e):
        assert e in self.repair_pending
        self.repair_pending.remove(e)
        q=self.fcc_transit[e]
        if not q or self.phys_mon[e[0]].stall[e[1]]<STALL:return
        # Move only already-arrived, unsent transit carriers. Retained
        # packets preserve their original stamps; moved packets are stamped
        # at actual paid enqueue on their new physical directed edge.
        for _ in range(len(q)):
            stamp=q.stamp();p=q.popleft()
            newpath=self.alternate_suffix(p,e)
            if newpath is None:
                q.restore(p,stamp);continue
            prefix=p.path[:p.index+1]
            assert tuple(self.history[self.leg_key(p)])==prefix
            assert newpath[:p.index+1]==prefix and newpath[-1]==p.path[-1]
            assert all(x in self.physical_edges for x in zip(newpath,newpath[1:]))
            new=replace(p,path=newpath)
            assert new.payload is p.payload and new.index==p.index
            delta=len(newpath)-len(p.path);size=self.size(p)
            self.stats["fcc_expected_hops"]+=delta
            self.stats["fcc_expected_bytes"]+=delta*size
            self.stats["physical_suffix_hop_delta"]+=delta
            self.stats["physical_suffix_byte_delta"]+=delta*size
            self.stats["physical_suffix_repairs"]+=1
            self.stats["physical_preserved_prefix_hops"]+=p.index
            self.stats["physical_preserved_prefix_bytes"]+=p.index*size
            self.stats["physical_fault_edge_repairs"]+=int(e==self.fault_edge)
            self.fcc_transit[newpath[p.index:p.index+2]].append(new)

    def report_physical(self,cpu):
        super().report_physical(cpu);s=self.stats
        assert not self.history and not self.repair_pending
        assert s["physical_fault_eligible_slot_blocks"]>0 and s["physical_fault_edge_repairs"]>0
        assert s["physical_suffix_repairs"]>0 and s["physical_preserved_prefix_hops"]>=s["physical_suffix_repairs"]
        assert s["physical_initial_planned_hops"]+s["physical_suffix_hop_delta"]==s["fcc_expected_hops"]==s["physical_completed_trace_hops"]
        assert s["physical_initial_planned_bytes"]+s["physical_suffix_byte_delta"]==s["fcc_expected_bytes"]==s["physical_completed_trace_bytes"]
        assert cpu["cpu_completed_physical_suffix_repair"]>0
        assert cpu["cpu_used_physical_suffix_repair_msu"]==cpu["cpu_completed_physical_suffix_repair"]*MAINTENANCE

class SeparatePhysicalWire(PhysicalObservationMixin,c2.UnifiedWire):
    def install_workload(self,w):
        super().install_workload(w)
        assert len(self.block_edges)==536 and len(self.edges)==20
        assert not set(self.edges)&set(self.block_edges)
        assert len(self.physical_edges)==556
        self.stats["physical_extra_directed_edges"]=20
        self.stats["physical_extra_edge_slots"]=20*EDGE_CAP

    def arrive(self,p,a,b):
        self.physical_hear(a,b)
        return super().arrive(p,a,b)

    def check_user(self,cpu):
        # No structurally impossible same-edge overlap requirement for
        # separate planes. Retain the same stamped FIFO and paid readiness
        # per actual edge, and every prior native admission invariant.
        c1.NativeIntentWire.check_user(self,cpu)
        s=self.stats
        assert s["fifo_request_departures"]==s["native_system_request_hops"]
        assert s["fifo_protocol_departures"]==s["m1_served_frames"]+s["helper_served_frames"]
        assert s["fifo_regional_departures"]==s["regional_control_hops"]
        assert s["fifo_system_departures"]==s["fifo_request_departures"]+s["fifo_protocol_departures"]+s["fifo_regional_departures"]
        assert s["fifo_mixed_choices"]==0
        for name in ("queues","user_queue","regional_queue"):
            assert all(isinstance(q,c2.StampedQueue) and not q and not q.stamps for q in getattr(self,name).values())

    def report_physical(self,cpu):
        super().report_physical(cpu);s=self.stats
        assert s["suffix_repairs"]>0 and s["physical_extra_edge_slots"]==40
        assert sum(v for e,v in self.phys_used.items() if e in self.edges)==s["m1_served_frames"]
        assert sum(v for e,v in self.phys_used.items() if e in self.block_edges)==s["user_served_hops"]
        # The inherited branch_pause is a physical failure in this
        # separate-plane fixture. Extra edge capacity is explicit; this
        # is NOT a matched-total-resource performance comparison.

def control(w,local_batch,path,ledger,variant):
    stats=Counter()
    nodes={n:prior.ScaledUserNode(n,path,x,stats,w) for n,x in local_batch.items()}
    cpu=c1.NativeCPU()
    wire=(SeparatePhysicalWire if variant=="r2_v2" else SharedPhysicalWire)("neighbor","branch_pause",prior.SEED,stats,cpu,ledger,nodes,path,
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
        with patch.object(i1.batch,"REQUESTS",w["requests"]),patch.object(i1.batch,"verify",verify),patch.object(c1,"NativeIntentFIFO",c2.UnifiedSystemFIFO):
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
            wire.report_physical(stats)
            if variant!="r2_v2":
                assert stats["fifo_mixed_choices"]>0
            else:
                assert not stats["fifo_mixed_choices"]
            assert stats["control_frames"]==stats["control_delivered"]
            assert stats["wire_frames"]==stats["relay_delivered"] and not stats["stale_address_drops"]
            assert stats["m1_max_port_tx"]<=NODE_CAP and stats["m1_max_port_rx"]<=NODE_CAP and stats["m1_max_edge"]<=EDGE_CAP
            expected_rows=[(j,w["refs"][j],encode(w["proofs"][j])) for j in sorted(w["requests"])]
            for n,node in nodes.items():
                assert node.user_rows()==expected_rows
                assert digest(node.local.states())==initial[n] and node.local.cursor()==0
            return dict(variant=variant,ledger=ledger,input_hash=scaled.INPUT,offer_hash=wire.offer_hash,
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
        for variant,ledger in (("r2_v1","r2"),("r2_v2","r2"),("dag2","dag2")):
            with tempfile.TemporaryDirectory() as tmp:
                row=control(w,local_batch,Path(tmp),ledger,variant)
            rows.append(row);out.write(json.dumps(row,sort_keys=True)+"\n");out.flush()
            print("I4B2B3C3_PHYSICAL_ROW",json.dumps(row,sort_keys=True),flush=True)
    for k in ("input_hash","offer_hash","admitted_hash","signed_probe_hash","wallet_unchanged","probes"):
        assert all(r[k]==rows[0][k] for r in rows),k
    # Same shared transport implementation and workload on both selectors.
    for k in ("physical_registry_directed_edges","physical_suffix_repairs","physical_fault_edge_repairs","physical_completed_trace_hops","physical_completed_trace_bytes","physical_paid_hear","physical_paid_samples","fifo_mixed_choices"):
        assert rows[0][k]==rows[2][k],k
    print("I4B2B3C3_PHYSICAL_PASS",len(rows),sum(r.get("physical_suffix_repairs",0) for r in rows),flush=True)

if __name__=="__main__":main()
