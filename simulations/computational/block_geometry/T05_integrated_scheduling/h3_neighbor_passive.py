#!/usr/bin/env python3
"""H3 passive direct-neighbor observation in the actual shared M1 engine.

Observe genuine one-hop arrivals and local outbound queues only. No
periodic ping, additional packet, remote CPU observation or global outage
oracle used for suspicion. All observation/scan jobs use existing CPU FIFO.
The simulator identifies link endpoints; this is not authenticated physical
link-layer telemetry. No route changes, leader election or monetary action.
"""
import importlib
from collections import Counter
import h3_node_physical as physical
from h3_node_physical import PHASE,PUMP,RECEIVE
import h3_pump_integrated as ticket
from h3_local_neighbor_policy import Neighbors
from run_three_modes import patch

build_tickets=ticket.build
MONITOR=107
MON_CHARGE=20
SAMPLE=40
TTL=120

class PassiveMonitorServices(ticket.TicketNodeServices):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.mon_neighbors={}
        self.mon_sampled={}
        self.mon_seq=Counter()
        self.mon_jobs={}
        self.mon_serial=0
        self.mon_scans=set()
        self.mon_stats=Counter()
        self.mon_cpu=0
        self.mon_suspect={}
        self.mon_events=[]
        self.mon_rx_count=Counter()

    def init_monitor(self,g):
        assert not self.mon_neighbors
        self.mon_neighbors={n:Neighbors(n,set(g[n]),ttl=TTL) for n in sorted(g)}
        self.mon_stats["direct_links"]=sum(len(v.peers) for v in self.mon_neighbors.values())

    def mon_submit(self,n,job):
        self.mon_serial+=1
        self.mon_jobs[self.mon_serial]=job
        self.mon_stats["cpu_jobs"]+=1
        self.submit(n,self.mon_serial,MONITOR,MON_CHARGE)

    def observe_wire(self,pkt,t):
        # Called only for an actual new hop arrival, not a held arrival
        # released on recovery. The existing physical transport supplies
        # the simulated direct sender and receiver.
        _,_,path,h=pkt
        assert 1<=h<=len(path)
        s,d=path[h-1]
        self.mon_stats["actual_hop_arrivals"]+=1
        if s not in self.mon_neighbors[d].peers:
            # This smoke observes the immutable initial direct links.
            self.mon_stats["untracked_hop_arrivals"]+=1
            return
        k=d,s
        if t-self.mon_sampled.get(k,-SAMPLE)<SAMPLE:
            self.mon_stats["sample_suppressed"]+=1
            return
        self.mon_sampled[k]=t
        self.mon_seq[k]+=1
        self.mon_submit(d,("rx",s,self.mon_seq[k],t))

    def monitor_tick(self,t,queues,active):
        if t%SAMPLE:return
        # Only a node with actual queued outgoing work is scanned.
        # The physical availability guard controls CPU task scheduling,
        # not inferred neighbor state; the scan has no outage oracle.
        for n in sorted({s for s,d in active if queues[s,d]}):
            if n not in self.mon_scans and self.pause.available(n):
                self.mon_scans.add(n)
                self.mon_submit(n,("scan",))

    def monitor_work(self,serial,n,t,queues):
        job=self.mon_jobs.pop(serial)
        self.mon_stats["cpu_completed"]+=1
        assert self.pause.available(n)
        if job[0]=="rx":
            _,peer,seq,arrived=job
            # A sampled actual arrival has a local observation sequence.
            # Remote queue and CPU fields are unknown and NOT used.
            assert self.mon_neighbors[n].hear(peer,seq,arrived,0,0,0,authenticated=True)
            self.mon_rx_count[n,peer]+=1
            self.mon_stats["samples_processed"]+=1
            k=n,peer
            if k in self.mon_suspect and arrived>=self.mon_suspect[k]:
                self.mon_events.append([t,"heard_again",n,peer,arrived])
                del self.mon_suspect[k]
                self.mon_stats["heard_again"]+=1
            return
        assert job==("scan",)
        self.mon_scans.remove(n)
        self.mon_stats["scans"]+=1
        for peer in sorted(self.mon_neighbors[n].peers):
            q=queues.get((n,peer))
            if not q:continue
            oldest=min(lane[0][1] for lane in q.q if lane)
            last=self.mon_neighbors[n].last.get(peer)
            if t-oldest<TTL or (last is not None and t-last.heard<TTL):
                continue
            k=n,peer
            if k not in self.mon_suspect:
                self.mon_suspect[k]=t
                self.mon_events.append([t,"suspect",n,peer,
                                        None if last is None else last.heard])
                self.mon_stats["suspicions"]+=1

    def ready_to_finish(self):
        return not self.mon_jobs and super().ready_to_finish()

    def report(self):
        assert not self.mon_jobs and not self.mon_scans
        assert self.mon_stats["cpu_jobs"]==self.mon_stats["cpu_completed"]
        assert self.mon_cpu==MON_CHARGE*self.mon_stats["cpu_completed"]
        assert self.mon_stats["samples_processed"]==sum(self.mon_rx_count.values())
        assert self.mon_stats["actual_hop_arrivals"]==(
            self.mon_stats["samples_processed"]+self.mon_stats["sample_suppressed"]+
            self.mon_stats["untracked_hop_arrivals"])
        assert self.mon_stats["samples_processed"]>0
        # Fault truth is used ONLY here for evaluation, never detection.
        hit=[e for e in self.mon_events if e[1]=="suspect" and e[3]==self.node
             and physical.DOWN<=e[0]<physical.UP] if self.fault else []
        recovered=[e for e in self.mon_events if e[1]=="heard_again" and e[3]==self.node
                   and e[0]>=physical.UP] if self.fault else []
        print("PASSIVE_MONITOR_DIAGNOSTIC",__import__("json").dumps(dict(
            stats=dict(self.mon_stats),cpu_milliunits=self.mon_cpu,
            target_suspicions=hit,target_heard_again=recovered),sort_keys=True),flush=True)
        if self.fault:
            assert hit, "passive monitoring did not exercise actual offline-neighbor suspicion"
            assert recovered, "no actual post-recovery neighbor traffic observed"
        result=super().report()
        result.update(h3_passive_monitor=True,h3_monitor_stats=dict(self.mon_stats),
            h3_monitor_cpu_units=self.mon_cpu/1000,h3_monitor_extra_frames=0,
            h3_monitor_extra_bytes=0,h3_monitor_sample_ticks=SAMPLE,
            h3_monitor_ttl_ticks=TTL,h3_monitor_events=self.mon_events,
            h3_monitor_target_suspicions=hit,h3_monitor_target_heard_again=recovered,
            h3_monitor_observed_pairs=len(self.mon_rx_count))
        return result

def build(work):
    ticket.TicketNodeServices=PassiveMonitorServices
    engine,sim,stage,base_cpu,scale=build_tickets(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("from h3_pump_integrated import TicketNodeServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE",
        "from h3_neighbor_passive import PassiveMonitorServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE,MONITOR as H3_MONITOR")
    rep("    pause=protocol.pause\n",
        "    pause=protocol.pause\n    protocol.init_monitor(g)\n")
    rep("        if pause.offline:pause.stats['offline_ticks']+=1",
        "        if pause.offline:pause.stats['offline_ticks']+=1\n        protocol.monitor_tick(t,queues,active)")
    rep("            pause.arrive(e,pkt,deliver_transit)",
        "            if pause.arrive(e,pkt,deliver_transit):protocol.observe_wire(pkt,t)")
    rep("if kind in (H3_PUMP,H3_RECEIVE):protocol_cpu+=used",
        "if kind in (H3_PUMP,H3_RECEIVE):protocol_cpu+=used\n                if kind==H3_MONITOR:protocol.mon_cpu+=used")
    rep("elif kind==H3_PUMP:protocol.pump(j,t,n)",
        "elif kind==H3_MONITOR:protocol.monitor_work(j,n,t,queues)\n                    elif kind==H3_PUMP:protocol.pump(j,t,n)")
    rep("cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu+overlay_cpu and",
        "cpu_used==16*total*CPU_SCALE+ledger_cpu+protocol_cpu+overlay_cpu+protocol.mon_cpu and")
    compile(source,str(file),"exec")
    file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

if __name__=="__main__":
    physical.build=build
    physical.main()
