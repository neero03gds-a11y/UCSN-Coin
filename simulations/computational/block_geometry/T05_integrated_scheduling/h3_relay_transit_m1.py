#!/usr/bin/env python3
"""H3 full M1 targeted transit exposure, not a natural-routing benchmark.

Keep the original physical runner, financial assertions and early trace.
A fixture path is imposed for real PHASE certification frames with healthy
endpoints, in BOTH H0 and fault arms, independent of clock/fault status.
No synthetic frame, alternate ledger, or routing oracle in relay decisions.
"""
import importlib
import json
import time
from collections import Counter
import networkx as nx
import h3_node_physical as physical
import h3_relay_integrated as relay
from h3_relay_integrated import PHASE,PUMP,RECEIVE,MONITOR,TTL
from run_three_modes import patch

TRANSIT_NODE=8

class TransitServices(relay.DetourServices):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        assert self.node==TRANSIT_NODE, "fixed seed/placement changed"
        self.transit_paths={}
        self.fixture_frames={}
        self.fixture_hop_delta=0
        self.fixture_setup_ns=0
        self.fixture_lookup_ns=0
        self.eligibility=Counter()

    def init_monitor(self,g):
        super().init_monitor(g)
        # Exogenous scenario setup only; this map is never consulted by
        # the relay policy. Fixed stable graph and healthy endpoint pairs.
        start=time.process_time_ns()
        try:
            graph=self.relay_graph
            n=TRANSIT_NODE
            for s in sorted(graph[n]):
                tail_view=graph.subgraph(set(graph)-{s})
                alt_view=graph.subgraph(set(graph)-{n})
                for d in sorted(set(graph)-{s,n}):
                    try:
                        tail=nx.shortest_path(tail_view,n,d)
                        alt=nx.shortest_path(alt_view,s,d)
                        shortest=nx.shortest_path_length(graph,s,d)
                    except (nx.NetworkXNoPath,nx.NodeNotFound):
                        continue
                    nodes=[s]+tail
                    p=tuple(zip(nodes,nodes[1:]))
                    if len(p)<=shortest+2 and len(alt)-1<=len(p)+2:
                        self.transit_paths[s,d]=p
            assert self.transit_paths
        finally:
            self.fixture_setup_ns=time.process_time_ns()-start

    def fixture_path(self,s,d,j,phase,original):
        if phase!=PHASE:return original
        start=time.process_time_ns()
        try:
            p=self.transit_paths.get((s,d))
            if p is None:return original
            assert j not in self.fixture_frames
            assert p[0]==(s,TRANSIT_NODE) and p[-1][1]==d
            assert s!=TRANSIT_NODE!=d
            assert len({s,*[b for a,b in p]})==len(p)+1
            self.fixture_frames[j]=p
            self.fixture_hop_delta+=len(p)-len(original)
            return p
        finally:self.fixture_lookup_ns+=time.process_time_ns()-start

    def eligible(self,queues,edge,t):
        q=queues.get(edge)
        if q:
            for (j,phase,path,h),enqueued in q.q[1]:
                if phase!=PHASE:reason="non_cert"
                elif j in self.relay_frames:reason="already_repaired"
                elif path[-1][1]==edge[1]:reason="final_recipient"
                elif t-enqueued<TTL:reason="too_young"
                else:reason="eligible_transit"
                self.eligibility[reason]+=1
        return super().eligible(queues,edge,t)

    def report(self):
        actual=[event for event in self.relay_events
                if event[1] in self.fixture_frames and event[3]==TRANSIT_NODE]
        during=[e for e in actual
                if physical.DOWN<=self.relay_arrivals.get(e[1],-1)<physical.UP]
        info=dict(fixture_pairs=len(self.transit_paths),fixture_frames=len(self.fixture_frames),
                  fixture_hop_delta=self.fixture_hop_delta,eligibility=dict(self.eligibility),
                  fixture_repairs=actual,fixture_arrivals_during=len(during),
                  fixture_setup_host_ns=self.fixture_setup_ns,
                  fixture_lookup_host_ns=self.fixture_lookup_ns)
        print("TRANSIT_M1_DIAGNOSTIC",json.dumps(info,sort_keys=True),flush=True)
        assert self.fixture_frames, "no genuine certification frame used fixture route"
        if self.fault:
            assert self.eligibility["eligible_transit"], "no eligible transit queue"
            assert during, "no fixture certification frame repaired and delivered during pause"
        result=super().report()
        result.update({"h3_transit_"+k:v for k,v in info.items()})
        return result

def build(work):
    engine,sim,stage,base_cpu,scale=relay.build(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    source=patch(source,
        "from h3_relay_integrated import DetourServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE,MONITOR as H3_MONITOR",
        "from h3_relay_transit_m1 import TransitServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE,MONITOR as H3_MONITOR")
    # Apply fixture before original reservation/enqueue and hop service.
    # Router metrics remain its actual initial selection; separately
    # reconcile the exogenous fixture delta and later relay delta.
    original="p=mode_router.pick(s,d,g,paths,route_cost,t,cls,j,phase,THREE_MODE==3)"
    source=patch(source,original,original+"\n            p=protocol.fixture_path(s,d,j,phase,p)")
    source=patch(source,
        'assert class_served[1]==out["system_chosen_hops"]+protocol.relay_stats["hop_delta"]',
        'assert class_served[1]==out["system_chosen_hops"]+protocol.fixture_hop_delta+protocol.relay_stats["hop_delta"]')
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

if __name__=="__main__":
    # Canonical adapter imported before the upstream builder rebinds
    # the passive monitor class (avoid the prior double-import bug).
    import h3_relay_transit_m1 as adapter
    physical.build=adapter.build
    physical.main()
