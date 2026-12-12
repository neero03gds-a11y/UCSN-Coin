#!/usr/bin/env python3
"""H3.3c.2c.3c.2b: fixed-destination relay repair in shared M1.

Only H3 certification frames, with immutable actual recipient, are
eligible in this slice. No user/ledger packet changes, generation change,
new packet, or global outage knowledge in routing. Use the existing
passive neighbor scan, a separately charged job in the same CPU FIFO,
and actual ClassQueue/reservation mutation. Initial graph is a static
routing hint, not a live availability oracle. At most one successful
repair per frame; original route length + two hops is the trial budget.
"""
import importlib,json,time
from collections import Counter
import networkx as nx
import h3_neighbor_passive as passive
import h3_node_physical as physical
from h3_node_physical import PHASE,PUMP,RECEIVE
from h3_neighbor_passive import MONITOR,MON_CHARGE,TTL
from h3_local_neighbor_policy import Bindings,Envelope,Neighbors,LocalPolicy
from h3_relay_queue import redirect_queued
from run_three_modes import patch

build_passive=passive.build

class DetourServices(passive.PassiveMonitorServices):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.relay_pending=set()
        self.relay_stats=Counter()
        self.relay_events=[]
        self.relay_frames=set()
        self.relay_arrivals={}
        self.relay_host_ns=0
        self.fixed_bindings=Bindings(lambda b:False)

    def init_monitor(self,g):
        super().init_monitor(g)
        self.relay_graph=nx.Graph()
        self.relay_graph.add_nodes_from(sorted(g))
        self.relay_graph.add_edges_from(sorted(tuple(sorted(e)) for e in g.edges))

    def observe_wire(self,pkt,t):
        super().observe_wire(pkt,t)
        j,phase,path,h=pkt
        if phase==PHASE and j in self.relay_frames and h==len(path):
            assert j not in self.relay_arrivals
            self.relay_arrivals[j]=t

    def eligible(self,queues,edge,t):
        q=queues.get(edge)
        if not q:return None
        for item in q.q[1]:
            (j,phase,path,h),enqueued=item
            if (phase==PHASE and j not in self.relay_frames and
                    path[-1][1]!=edge[1] and t-enqueued>=TTL):
                return item
        return None

    def monitor_work(self,serial,n,t,queues,active,qout,qin,reserved):
        job=self.mon_jobs[serial]
        if job[0]!="relay":
            super().monitor_work(serial,n,t,queues)
            if job==("scan",):
                for edge in sorted(k for k in self.mon_suspect if k[0]==n):
                    if edge not in self.relay_pending and self.eligible(queues,edge,t):
                        self.relay_pending.add(edge)
                        self.relay_stats["scheduled"]+=1
                        self.mon_submit(n,("relay",edge))
            return
        self.mon_jobs.pop(serial)
        self.mon_stats["cpu_completed"]+=1
        self.relay_stats["completed"]+=1
        edge=job[1]
        assert edge[0]==n and self.pause.available(n)
        self.relay_pending.remove(edge)
        item=self.eligible(queues,edge,t)
        if edge not in self.mon_suspect or item is None:
            self.relay_stats["no_longer_eligible"]+=1
            return
        start=time.process_time_ns()
        try:
            self.repair(n,t,queues,active,qout,qin,reserved,edge,item)
        finally:self.relay_host_ns+=time.process_time_ns()-start

    def repair(self,n,t,queues,active,qout,qin,reserved,edge,item):
        (j,phase,path,h),enqueued=item
        assert phase==PHASE and path[h]==edge
        target=path[-1][1]
        prefix=path[:h]
        visited=(path[0][0],)+tuple(e[1] for e in prefix)
        budget=len(path)-h+2
        suspects={peer for a,peer in self.mon_suspect if a==n}
        if target in suspects:
            self.relay_stats["no_candidate"]+=1
            return
        # Copy observations for decision-time freshness checks: the live
        # monitor clock advances at observation arrival, not at decision.
        original=self.mon_neighbors[n]
        obs=Neighbors(n,original.peers,original.ttl)
        obs.last=dict(original.last)
        policy=LocalPolicy(obs)
        env=Envelope(j,phase,j,str(j),0,target,visited,budget)
        # One cached static-topology estimate per fresh local neighbor.
        # Exclude visited nodes and locally suspected neighbors from the
        # suffix. No remote queue, future fault, or global live status.
        permitted=set(self.relay_graph)-set(visited)-suspects
        view=self.relay_graph.subgraph(permitted)
        candidates=[]
        for peer in sorted(original.peers & permitted):
            heard=obs.last.get(peer)
            if heard is None or t-heard.heard>=TTL:continue
            try:nodes=(n,)+tuple(nx.shortest_path(view,peer,target))
            except (nx.NetworkXNoPath,nx.NodeNotFound):continue
            suffix=tuple(zip(nodes,nodes[1:]))
            if len(suffix)<=budget:
                candidates.append((suffix,len(suffix)-1))
        self.relay_stats["candidate_paths"]+=len(candidates)
        changed=redirect_queued(queues=queues,active=active,qout=qout,qin=qin,
            reserved=reserved,edge=edge,item=item,env=env,
            bindings=self.fixed_bindings,policy=policy,candidates=candidates,
            suspects=suspects,t=t)
        if changed is None:
            self.relay_stats["no_candidate"]+=1
            return
        updated,newpkt=changed
        assert updated==env and newpkt[:2]==(j,phase)
        newpath=newpkt[2]
        assert newpkt[3]==h and newpath[:h]==prefix
        assert newpath[-1][1]==target and len(newpath)-h<=budget
        assert not any(a in suspects or b in suspects for a,b in newpath[h:])
        self.relay_frames.add(j)
        self.relay_stats["redirected"]+=1
        self.relay_stats["hop_delta"]+=len(newpath)-len(path)
        self.relay_stats["discarded_queue_wait_ticks"]+=t-enqueued
        self.relay_events.append([t,j,n,edge[1],target,h,list(path),list(newpath)])

    def report(self):
        assert not self.relay_pending
        assert self.relay_stats["scheduled"]==self.relay_stats["completed"]
        assert self.relay_stats["completed"]==(self.relay_stats["no_longer_eligible"]+
            self.relay_stats["no_candidate"]+self.relay_stats["redirected"])
        assert self.relay_stats["redirected"]==len(self.relay_frames)==len(self.relay_events)
        assert self.mon_stats["cpu_completed"]==(self.mon_stats["samples_processed"]+
            self.mon_stats["scans"]+self.relay_stats["completed"])
        assert set(self.relay_arrivals)<=self.relay_frames
        # Evaluation only, never used to choose a route.
        during=[j for j,t in self.relay_arrivals.items()
                if self.fault and physical.DOWN<=t<physical.UP]
        print("RELAY_DIAGNOSTIC",json.dumps(dict(stats=dict(self.relay_stats),
            arrivals=self.relay_arrivals,events=self.relay_events,during=during),
            sort_keys=True),flush=True)
        if self.fault:
            assert self.relay_frames, "no actual fixed-destination relay repair exercised"
            assert during, "no repaired frame arrived during physical pause"
        result=super().report()
        result.update(h3_fixed_relay=True,h3_relay_stats=dict(self.relay_stats),
            h3_relay_events=self.relay_events,h3_relay_arrivals=self.relay_arrivals,
            h3_relay_arrivals_during=len(during),
            h3_relay_cpu_units=MON_CHARGE*self.relay_stats["completed"]/1000,
            h3_relay_host_ns=self.relay_host_ns,h3_relay_extra_frames=0,
            h3_relay_extra_hop_delta=self.relay_stats["hop_delta"])
        return result

def build(work):
    passive.PassiveMonitorServices=DetourServices
    engine,sim,stage,base_cpu,scale=build_passive(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    source=patch(source,
        "from h3_neighbor_passive import PassiveMonitorServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE,MONITOR as H3_MONITOR",
        "from h3_relay_integrated import DetourServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE,MONITOR as H3_MONITOR")
    source=patch(source,
        "protocol.monitor_work(j,n,t,queues)",
        "protocol.monitor_work(j,n,t,queues,active,qout,qin,reserved)")
    # System frames do not enter USER scope/sample feedback. Preserve the
    # originally chosen hop counter and reconcile it to actual hop service;
    # normal gate/edge history is fed by every actual repaired hop.
    source=patch(source,
        "out.update(three_mode=THREE_MODE,**mode_router.report())",
        """out.update(three_mode=THREE_MODE,**mode_router.report())
        assert class_served[1]==out["system_chosen_hops"]+protocol.relay_stats["hop_delta"]
        assert class_served[0]==out["user_chosen_hops"]
        assert class_served[2]==out["block_chosen_hops"]""")
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

if __name__=="__main__":
    # Import the canonical module BEFORE the builder rebinds the passive
    # adapter. Otherwise the generated engine imports this file again and
    # the second DetourServices class inherits the first DetourServices.
    import h3_relay_integrated as adapter
    physical.build=adapter.build
    physical.main()
