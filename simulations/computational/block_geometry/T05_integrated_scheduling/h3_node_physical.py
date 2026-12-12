#!/usr/bin/env python3
"""H3.3c.2c.2: integrate retained-state physical pause into shared M1.
Same resource ceilings, original ledger selectors and service takeover
policy in both cohorts. In-flight packets and queued work are retained,
not reconstructed. No lossy crash, rerouting or autonomous election.
The global causal engine/client survives; offline ingress is buffered.
"""
import argparse, importlib, json, tempfile
from pathlib import Path
from collections import Counter
from h3_shared_wallets import SharedWallets, PHASE, PUMP, RECEIVE
from h3_takeover_scheduler import ClientJournal, TakeoverScheduler
from h3_wallet_replica import decode
from h3_role_routes import RolePlans, verify as verify_role_routes
from physical_pause import PhysicalPause
from run_h3_shared_wallets import build as build_h0
from run_three_modes import patch
from run_three_system_parity import identity, PARITY

FAULT=False
DOWN,UP=80,1600

class PhysicalNodeServices(SharedWallets):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        # Exogenous reproducible selection from immutable placement only:
        # largest number of primary wallet services, lowest node on ties.
        count=Counter(ns[0] for ns in self.members.values())
        self.node=min(count,key=lambda n:(-count[n],n))
        self.affected=tuple(w for w,ns in self.members.items() if self.node in ns)
        self.switches={w:next(n for n in self.members[w] if n!=self.node)
                       for w in self.affected if self.members[w][0]==self.node}
        assert len(self.switches)>=2
        self.journal={w:ClientJournal() for w in self.affected}
        self.controllers={}
        for w in self.affected:
            for n in self.members[w]:
                self.controllers[w,n]=TakeoverScheduler(self.e[w,n],self.b[w,n],
                    lambda kind,j,proof,w=w:self.notify(w,kind,j,proof),self.journal[w])
            self.s[w]=self.controllers[w,self.members[w][0]]
            self.s[w].activate()
        self.observed={w:-1 for w in self.affected}
        self.fault=FAULT
        self.pause=PhysicalPause(self.node,DOWN,UP,enabled=self.fault)
        self.offline=False
        self.switched=False
        self.recovered=False
        self.pump_leaders={}
        self.dropped=0
        self.dropped_bytes=0
        self.dropped_wallets=Counter()
        self.stale_pumps=0
        self.during=Counter()
        self.switch_floors={}
        self.fault_trace=[]
        self.cpu_start_ticks=[]
        self.cpu_queue_at_down=None
        # Observational diagnostics only. Never feed these into a decision.
        self.diag_wallets={w:Counter() for w in self.switches}
        self.diag_boundaries=[]
        self.diag_frames={}
        self.diag_clock=-1
        self.role_plans=RolePlans()
        self.role_redirects=Counter()

    def plan_inputs(self,j,original):
        wallets=self.txs[j][1:3]
        targets,routes=self.role_plans.bind(j,original,wallets,lambda w:self.s[w].r.node)
        for k,w in enumerate(wallets):
            if targets[k]!=original[k]:
                assert w in self.switches and targets[k]==self.switches[w]
                self.role_redirects[w]+=1
                self.diag(w,'role_dispatch_redirected')
        return routes

    def role_targets(self,j,original):
        return self.role_plans.get(j,original)

    def source_leader(self,j):
        return self.s[self.txs[j][1]].r.node

    def diag(self,w,event):
        if self.fault and self.offline and w in self.diag_wallets:
            self.diag_wallets[w][event]+=1

    def admit(self,j):
        self.diag(self.txs[j][1],"admit")
        return super().admit(j)

    def begin(self,j,ok):
        self.diag(self.txs[j][1],"begin_ok" if ok else "begin_reject")
        return super().begin(j,ok)

    def trace_boundary(self,t,role_started,role_done,dests,auth,done,prev,cpuq,queues):
        # Read-only snapshots at the two external fault boundaries.
        # Pending H3 frames retain their genuine endpoint and wire identity.
        # No probe transactions or synthetic CPU work are introduced.
        wallets={}
        related={j for j,row in enumerate(self.txs)
                 if row[1] in self.switches or row[2] in self.switches}
        def packet_meta(pkt):
            j,phase,path,h=pkt
            if phase==PHASE:
                f=self.diag_frames.get(j)
                if f is None:return None
                return dict(id=j,phase=phase,wire=f,path=path,hop=h)
            if j in related and phase<PHASE:
                return dict(id=j,phase=phase,path=path,hop=h)
            return None
        for w in sorted(self.switches):
            s=self.s[w]
            round_info=None
            if s.active is not None:
                slot,b,_=s.active
                state=s.e.load(slot,b)
                if state is not None:
                    round_info=dict(slot=slot,ballot=b,phase=state["phase"],
                         promises=len(state["promises"]),votes=len(state["votes"]),
                         acks=len(state["acks"]))
            tx=[]
            for j in sorted(related):
                row=self.txs[j]
                if w not in row[1:3]:continue
                pred=prev[j][0]
                tx.append(dict(tx=j,source=row[1],destination=row[2],
                    origin=row[6],role_nodes=dests[j],physical_role_nodes=self.role_targets(j,dests[j]),role_started=role_started[j],
                    role_done=role_done[j],authorized=auth[j],completed=bool(done[j]),
                    predecessor=pred,predecessor_done=pred<0 or bool(done[pred]),
                    admitted=j in s.requests,hold_result=j in s.results,
                    debit_result=j in s.debit_results))
            wallets[str(w)]=dict(leader=s.r.node,enabled=s.enabled,
                active_wallet=w in self.active,pump_scheduled=w in self.scheduled,
                scheduled_leader=self.pump_leaders.get(w),
                pending_admission=list(s.auth),pending_settlement=list(s.debits),
                cursor=self.journal[w].cursor,local_height=s.r.state()["height"],
                round=round_info,transactions=tx,
                during_counts=dict(self.diag_wallets[w]))
        blocked=[]
        for edge,q in queues.items():
            if self.node not in edge:continue
            for lane in q.q:
                for item in lane:
                    meta=packet_meta(item[0])
                    if meta is not None:blocked.append(dict(edge=edge,packet=meta))
        deferred_transit=[]
        for edge,pkt in self.pause.transit:
            meta=packet_meta(pkt)
            if meta is not None:deferred_transit.append(dict(edge=edge,packet=meta))
        deferred_sends=[list(x) for x in self.pause.sends
                        if (x[3]==PHASE and x[2] in self.diag_frames) or
                           (x[3]<PHASE and x[2] in related)]
        # Keep a bounded sample plus exact counts; these are debug data only.
        event=dict(tick=t,node=self.node,wallets=wallets,
                   offline_cpu_queue_count=len(cpuq[self.node]),
                   offline_cpu_queue_sample=[repr(x)[:300] for x in list(cpuq[self.node])[:10]],
                   blocked_relevant_frames=len(blocked),blocked_sample=blocked[:30],
                   deferred_relevant_transit=len(deferred_transit),transit_sample=deferred_transit[:20],
                   deferred_relevant_sends=len(deferred_sends),send_sample=deferred_sends[:20])
        self.diag_boundaries.append(event)
        print("PHYSICAL_LIVENESS_BOUNDARY",json.dumps(event,sort_keys=True),flush=True)

    def emit(self,p):
        w=p.get("wallet")
        if w in self.observed and p.get("kind") in ("prepare","accept","commit"):
            self.observed[w]=max(self.observed[w],p["ballot"])
        before=self.seq
        super().emit(p)
        target=p.get("destination_wallet",p.get("wallet"))
        related=set(x for x in (target,p.get("source_wallet")) if x in self.diag_wallets)
        if self.fault and related:
            for w in related:
                self.diag(w,"emit_"+p["kind"])
                self.diag(w,"emitted_frames_"+p["kind"]) if self.seq>before else None
                if self.offline:self.diag_wallets[w]["wire_frames"]+=self.seq-before
            for j in range(before,self.seq):
                self.diag_frames[j]=dict(source=p["src"],destination=p["dst"],
                    wallet=target,source_wallet=p.get("source_wallet"),kind=p["kind"])

    def notify(self,w,kind,j,proof):
        if w not in self.journal:
            return super().notify(w,kind,j,proof)
        s=self.s[w]
        assert s.enabled and (not self.offline or s.r.node!=self.node)
        c=self.v.certified(proof,kind)
        assert c is not None and self.v(c) and c["wallet"]==w and c["tx"]==j
        assert s.r.certificate(decode(proof)["slot"])[1]==c
        self.events[kind,j]+=1
        assert self.events[kind,j]==1
        if self.offline:self.during[w]+=1
        _,src,dst,a,f,u,_=self.txs[j]
        if kind in ("hold","reject"):
            assert w==src and j not in self.decisions
            ok=kind=="hold"
            self.decisions[j]=(ok,proof)
            self.stats["source_quorums"]+=1
            if not ok:self.stats["rejected"]+=1
            self.authorize(j,ok)
        elif kind=="debit":
            assert w==src and self.pending[j] and self.events["hold",j]==1
            self.inflight+=a
            self.peak=max(self.peak,self.inflight)
            self.debit(j)
        else:
            assert kind=="credit" and w==dst and self.pending[j] and self.events["debit",j]==1
            self.inflight-=a
            assert self.inflight>=0
            self.stats["destination_quorums"]+=1
            self.finish(j,True)

    def receive(self,j,t):
        k,f,key=self.frames.pop(j)
        self.diag_frames.pop(j,None)
        self.diag(k[0],"receive_frame")
        self.flight.remove(key)
        self.received+=1
        # Every wallet service at this node is unavailable, including
        # follower services. Network transit and receiver CPU already charged.
        assert self.pause.available(k[1]), 'offline replica receive'
        p=self.a[k].feed(f,t)
        if p is None:return
        self.diag(k[0],"receive_"+p["kind"])
        if "source_wallet" in p:
            out=self.b[k].receive(p)
        elif k[0] in self.journal:
            out=self.controllers[k].receive(p)
        else:
            out=self.e[k].receive(p)
        if k[1]==self.s[k[0]].r.node:self.active.add(k[0])
        for q in out:self.emit(q)

    def tick(self,t,charge):
        self.diag_clock=t
        if self.fault and t>=DOWN and not self.switched:
            self.offline=True
            for w,new in sorted(self.switches.items()):
                self.s[w].deactivate()
                self.switch_floors[w]=self.observed[w]
                self.s[w]=self.controllers[w,new]
                self.s[w].activate(self.switch_floors[w])
            self.active.update(self.affected)
            self.switched=True
            self.fault_trace.append([t,"wallet_services_down",self.node,
                                     [[w,n] for w,n in sorted(self.switches.items())]])
        if self.fault and t>=UP and not self.recovered:
            self.offline=False
            self.recovered=True
            self.active.update(self.affected)
            self.fault_trace.append([t,"wallet_services_up",self.node])
        if t%40:return
        if self.offline:
            for w in self.switches:
                if w in self.active:
                    self.diag(w,"active_poll_boundary")
                    if w in self.scheduled:
                        self.diag(w,"scheduled_skip")
                        if self.pump_leaders[w]!=self.s[w].r.node:
                            self.diag(w,"stale_leader_scheduled_skip")
        for w in sorted(self.active-self.scheduled):
            self.scheduled.add(w)
            n=self.s[w].r.node
            assert not self.offline or n!=self.node
            self.pump_leaders[w]=n
            self.diag(w,"pump_scheduled")
            self.submit(n,w,PUMP,charge)

    def pump(self,w,t):
        self.scheduled.remove(w)
        self.pumps+=1
        n=self.pump_leaders.pop(w)
        s=self.s[w]
        self.diag(w,"pump_executed")
        if n!=s.r.node or (self.offline and n==self.node):
            self.stale_pumps+=1
            self.diag(w,"stale_pump_executed")
            return
        if s.auth:self.diag(w,"pump_with_admission")
        if s.debits:self.diag(w,"pump_with_settlement")
        if s.active is not None:self.diag(w,"pump_with_round")
        for j in list(s.auth):
            if self.may_reject(j):s.enable_reject(j)
        for p in s.poll():self.emit(p)
        if s.idle():self.active.discard(w)

    def ready_to_finish(self):
        return (not self.fault or self.recovered) and super().ready_to_finish()

    def report(self):
        assert not self.pump_leaders
        assert set(self.role_plans.targets)==set(range(len(self.txs)))
        physical=self.pause.report()
        if self.fault:
            # Print before any validation can stop the arm; not a result row.
            print("PHYSICAL_LIVENESS_COUNTS",json.dumps(
                  {str(w):dict(c) for w,c in self.diag_wallets.items()},sort_keys=True),flush=True)
            print("PHYSICAL_CPU_DIAGNOSTIC",json.dumps(dict(node=self.node,
                  trace=self.pause.trace,physical=physical,
                  progressed=sum(self.during[w]>0 for w in self.switches),
                  during=dict(self.during),role_redirects=dict(self.role_redirects)),sort_keys=True),flush=True)
        assert self.dropped==self.dropped_bytes==0
        # Report-only ordering, after all work drains. Membership used by
        # verifiers/replicas remains unchanged. Active bridge is audited
        # once per wallet, not a sum of redundant follower receipts.
        actual=self.members
        self.members=dict(actual)
        for w in self.affected:
            s=self.s[w];leader=s.r.node
            assert s.idle() and len(self.journal[w].notified)==self.journal[w].cursor
            self.members[w]=(leader,)+tuple(n for n in actual[w] if n!=leader)
            assert leader==(self.switches[w] if self.fault and w in self.switches else actual[w][0])
        progressed=sum(self.during[w]>0 for w in self.switches)
        if self.fault:
            assert self.switched and self.recovered and not self.offline
            assert self.pause.trace==[[DOWN,'physical_down',self.node],[UP,'physical_up',self.node]]
            assert physical['offline_ticks']==UP-DOWN
            assert self.cpu_queue_at_down is not None and self.cpu_queue_at_down>0
            assert physical['diag_cpu_budget_offline']==physical['diag_actual_cpu_used_offline']==0
            assert physical['blocked_edge_ticks']>0
            assert physical.get('blocked_cpu_task_ticks',0)>0
            assert progressed>=1
            assert self.role_redirects
        else:
            assert not self.dropped and not self.during and not self.role_redirects
        result=super().report()
        result.update(h3_physical=physical,h3_physical_fault=self.fault,
                      h3_cpu_start_ticks=self.cpu_start_ticks,
                      h3_cpu_queue_at_down=self.cpu_queue_at_down,
                      h3_role_redirects=dict(self.role_redirects),
                      h3_role_redirected_count=sum(self.role_redirects.values()))
        result.update(h3_service_fault=self.fault,h3_fault_trace=self.fault_trace,
            h3_fault_node=self.node,h3_affected_wallets=list(self.affected),
            h3_expected_switches=len(self.switches),h3_switched_wallets=len(self.switch_floors),
            h3_switch_floors=self.switch_floors,
            h3_service_dropped_frames=self.dropped,h3_service_dropped_bytes=self.dropped_bytes,
            h3_dropped_by_wallet=dict(self.dropped_wallets),
            h3_delivered_frames=self.received-self.dropped,h3_stale_pumps=self.stale_pumps,
            h3_callbacks_during_outage=sum(self.during.values()),
            h3_callbacks_by_wallet=dict(self.during),
            h3_progress_switched_wallets=progressed,
            h3_target_slots=sum(j.cursor for j in self.journal.values()))
        return result

def build(work):
    engine,sim,stage,base_cpu,scale=build_h0(work)
    file=work/"engine/integrated_sim.py"
    source=file.read_text()
    def rep(a,b):
        nonlocal source
        source=patch(source,a,b)
    rep("from h3_shared_wallets import SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE",
        "from h3_node_physical import PhysicalNodeServices as SharedWallets,PHASE as H3_PHASE,PUMP as H3_PUMP,RECEIVE as H3_RECEIVE")
    # Keep logical role grouping, receipt/input counts and dependency masks
    # unchanged. Bind a physical address only at first actual dispatch.
    # This repair does not migrate packets already sent before the outage.
    rep("            so,ro=dests[j]\n            for k,n in enumerate((so,ro)):",
        "            so,ro=protocol.role_targets(j,dests[j])\n            for k,n in enumerate((so,ro)):")
    rep("            so,ro=dests[j]\n            for d in sorted(set(dests[j])):send(n,d,j,3 if d==so else 4)",
        "            for d,phase in protocol.plan_inputs(j,dests[j]):send(n,d,j,phase)")
    # Certified authorization response originates at the actual coordinator
    # that applied the certificate, never the paused original owner.
    rep("        finish_role(dests[j][0],j,3)",
        "        finish_role(protocol.source_leader(j),j,3)")
    # All actual send initiation (including local delivery) is gated.
    # A logical callback can request a send for an offline owner; the
    # external buffer retains it until the source can actually dispatch.
    rep("    def send(s,d,j,phase):\n",
        """    def send(s,d,j,phase):
        protocol.pause.send(s,d,j,phase,send_available)
    def send_available(s,d,j,phase):
        assert protocol.pause.available(s)
""")
    rep("    def send_now(s,d,j,phase):\n        nonlocal sent,detours,alternate_routes,no_disjoint",
        """    def send_now(s,d,j,phase):
        nonlocal sent,detours,alternate_routes,no_disjoint
        assert protocol.pause.available(s)""")
    rep("    for t in range(horizon+MAX_DRAIN+1):\n        protocol.tick(t,QUORUM_CHARGE)",
        """    pause=protocol.pause
    # All arrivals are before the interruption in this first fixture;
    # helper/admission control is still global, not an outage-aware client.
    assert horizon<=pause.down and pause.node!=0
    def deliver_transit(e,pkt):
        nonlocal delivered
        if e is None:
            if COST_MODE in (1,2):mode_router.delivered(pkt,t)
            delivered+=1;receive(pkt[0],pkt[1])
        else:enqueue(e,pkt)
    for t in range(horizon+MAX_DRAIN+1):
        # Observe real pending work at the tick boundary, before any fault,
        # transit, new task, or CPU action. H0 uses no artificial work.
        if not pause.enabled and t>=horizon and cpuq[pause.node]:
            protocol.cpu_start_ticks.append(t)
        if pause.enabled and t==pause.down:
            protocol.cpu_queue_at_down=len(cpuq[pause.node])
            print('PHYSICAL_START_QUEUE',t,pause.node,protocol.cpu_queue_at_down,flush=True)
            assert protocol.cpu_queue_at_down>0, 'matched fault fixture did not exercise queued work'
        if pause.enabled and t in (pause.down,pause.up):
            protocol.trace_boundary(t,role_started,role_done,dests,auth,done,prev,cpuq,queues)
        pause.advance(t)
        protocol.tick(t,QUORUM_CHARGE)
        assert pause.offline==protocol.offline
        pause.release(send_available,deliver_transit)
        if pause.offline:pause.stats['offline_ticks']+=1""")
    rep("""        for e,pkt in old_transit:
            if e is None:
                if COST_MODE in (1,2):mode_router.delivered(pkt,t)
                delivered+=1;receive(pkt[0],pkt[1])
            else:enqueue(e,pkt)""",
        """        for e,pkt in old_transit:
            pause.arrive(e,pkt,deliver_transit)""")
    rep("protocol.ready_to_finish()):break",
        "protocol.ready_to_finish() and pause.drained()):break")
    rep("            n=(k+t)%N;budget=CPU",
        """            n=(k+t)%N;budget=pause.cpu_budget(n,CPU)
            if pause.enabled and n==pause.node:
                qlen=len(cpuq[n])
                period='pre' if t<pause.down else 'offline' if pause.offline else 'post'
                pause.stats['diag_cpu_visits_'+period]+=1
                pause.stats['diag_cpu_queue_nonempty_'+period]+=bool(qlen)
                pause.stats['diag_cpu_queue_max_'+period]=max(pause.stats['diag_cpu_queue_max_'+period],qlen)
                if t in (pause.down-1,pause.down,pause.up-1,pause.up):
                    pause.stats['diag_cpu_queue_at_'+str(t)]=qlen
                if pause.offline:
                    pause.stats['diag_nominal_cpu_unavailable']+=CPU
                    pause.stats['diag_cpu_budget_offline']+=budget
            if not pause.available(n):
                assert budget==0
                pause.stats['blocked_cpu_task_ticks']+=bool(cpuq[n])
                continue""")
    # Ledger proposal cannot bypass the gate even at zero charge.
    rep("                chain.propose(t,completed==total)",
        """                chain.max_pending=max(chain.max_pending,sum(map(len,chain.pending)))
                for n in range(N):
                    if pause.ledger_allowed(n) and chain.eligible(n,t,completed==total):
                        chain.propose_node(n,t)""")
    rep("                    if n in ledger_ready:",
        """                    if not pause.ledger_allowed(n):
                        pause.stats['blocked_ledger_ticks']+=bool(chain.pending[n] or n in ledger_ready)
                        continue
                    if n in ledger_ready:""")
    rep("            cpu_hist[n]=(1-ALPHA)*cpu_hist[n]+ALPHA*(CPU-spare[n])/CPU\n            if t<horizon:cpu_busy[n]+=CPU-spare[n]",
        """            used_here=pause.cpu_budget(n,CPU)-spare[n]
            assert 0<=used_here<=CPU
            if not pause.available(n):assert used_here==0
            if pause.enabled and n==pause.node:
                period='pre' if t<pause.down else 'offline' if pause.offline else 'post'
                pause.stats['diag_actual_cpu_used_'+period]+=used_here
            cpu_hist[n]=(1-ALPHA)*cpu_hist[n]+ALPHA*used_here/CPU
            if t<horizon:cpu_busy[n]+=used_here""")
    rep("tx,rx,ec,served,borrowed=serve_classes(queues,order,NODE_CAP,EDGE_CAP,t,dispatch_hop)",
        "tx,rx,ec,served,borrowed=pause.serve(queues,order,NODE_CAP,EDGE_CAP,t,dispatch_hop)")
    compile(source,str(file),"exec");file.write_text(source)
    importlib.invalidate_caches()
    sim=importlib.reload(sim)
    import run_budget
    run_budget.run=sim.run
    return engine,sim,stage,base_cpu,scale

def main():
    verify_role_routes()
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ticks",type=int,default=2)
    p.add_argument("--seed",type=int,default=402)
    a=p.parse_args()
    assert 2<=a.ticks<=4
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        engine,sim,stage,base_cpu,scale=build(Path(tmp))
        import h3_node_physical as adapter
        sim.TICKS=sim.old.TICKS=a.ticks
        sim.MAX_DRAIN=36000;stage.FLUSH_TICKS=40
        sim.SYSTEM_SLOTS=1;sim.SYSTEM_PATHS=0;sim.THREE_MODE=1;sim.QUORUM_MODE=1
        sim.GROWTH_MODE=8;sim.PERSIST_MODE=1;sim.RECOVERY_MODE=0;sim.TIME_WEIGHT=.5
        sim.SCOPE_MODE="off"
        sim.ROUTE_CHARGE=20;sim.TRAIN_CHARGE=50;sim.GROWTH_CHARGE=800
        sim.SYSTEM_CHARGE=20;sim.BLOCK_CHARGE=1;sim.HELPER_CHARGE=20
        initial,txs,rate=sim.workload(a.seed,"corridor")
        initial,txs,intents=sim.mixed_workload(a.seed,initial,txs)
        g,_,_=sim.topology(a.seed,"fcc")
        ih=identity((initial,txs,intents,rate,sorted(sim.ue(*e) for e in g.edges)))
        expected=sim.digest(*sim.reference(initial,txs))
        duration=UP-DOWN
        for fault in (False,True):
            if fault:
                # Freeze a single exogenous trace from common H0 coverage,
                # not from a fault-arm result or performance score.
                common=set.intersection(*(set(r['h3_cpu_start_ticks']) for r in rows))
                print('PHYSICAL_COMMON_CPU_BOUNDARIES',json.dumps(sorted(common)),flush=True)
                assert common, 'BLOCKED: no shared H0 tick-start queued CPU work; no fault run'
                # Freeze exactly the earlier failing trace; no search for a pass.
                assert 2 in common, 'previous failing boundary no longer reproduced'
                adapter.DOWN=2
                adapter.UP=1522
                assert adapter.UP-adapter.DOWN==duration
                print('PHYSICAL_FIXED_TRACE',adapter.DOWN,adapter.UP,flush=True)
            adapter.FAULT=fault
            group=[]
            for ledger,opened in (("r2",False),("dag2",False),("r2",True),("dag2",True)):
                sim.OVERLAY_MODE=2 if opened else 0
                sim.OPEN_MODE=2 if opened else 0
                sim.COST_MODE=1 if opened else 0
                r=engine(a.seed,"fcc","corridor",ledger,round(.5*base_cpu*scale/10),audit=ledger=="r2")
                assert r["oracle_match"] and r["durable_balance_match"] and r["final_held_units"]==0
                assert r["state_hash"]==expected and r["offered"]==len(txs)==r["completed"]
                assert r["source_quorums"]==r["offered"]
                assert r["destination_quorums"]==r["acknowledged"]==r["success"]
                assert r["protocol_rejected"]==r["rejected"]
                assert r["h3_certified_slots"]==r["offered"]+2*r["success"]
                assert r["h3_certified_postings"]==2*r["success"]
                assert r["protocol_cpu_units"]==(r["protocol_messages"]+r["h3_pumps"])*.25
                assert r["original_edges_preserved"]==268
                assert r["growth_final_edges"]==268+r["growth_activated"]-r["cost_growth_retired"]
                assert r["exact_audit_count"]==(r["blocks"] if ledger=="r2" else 0)
                assert r["h3_max_frame"]<=1000 and r["h3_received"]==r["protocol_messages"]
                assert r["h3_delivered_frames"]+r["h3_service_dropped_frames"]==r["protocol_messages"]
                assert r["h3_remote_bytes"]+r["h3_local_bytes"]==r["protocol_wire_bytes"]
                assert r["route_neural_updates"]==r["inferences"]==0
                assert sum(r[c+"_route_messages"] for c in ("user","system","block"))==r["network_messages"]
                assert sum(r[c+"_served_hops"] for c in ("user","system","block"))==round(r["hop_kb_tx"]*r["offered"])
                assert r["overlay_route_jobs"]==r["user_route_messages"]
                assert r["overlay_system_jobs"]==r["system_route_messages"]
                assert r["overlay_block_jobs"]==r["block_route_messages"]
                assert r["h3_service_fault"]==fault
                if fault:
                    assert r["h3_switched_wallets"]==r["h3_expected_switches"] and r["h3_switched_wallets"]>=2
                    assert r["h3_progress_switched_wallets"]>=1
                    assert r['h3_role_redirected_count']>0
                    assert r["h3_service_dropped_frames"]==0 and r["h3_callbacks_during_outage"]>0
                    assert r["h3_physical"]["offline_ticks"]==duration
                    assert r['h3_cpu_queue_at_down']>0
                    assert r['h3_physical']['diag_cpu_budget_offline']==r['h3_physical']['diag_actual_cpu_used_offline']==0
                    assert r["h3_physical"]["blocked_edge_ticks"]>0
                    assert r["h3_physical"]["blocked_cpu_task_ticks"]>0
                else:
                    assert not r["h3_fault_trace"] and not r["h3_service_dropped_frames"]
                    assert not r["h3_physical"]["physical_trace"]
                    assert r['h3_role_redirected_count']==0
                r.update(candidate=ledger+("_open" if opened else ""),input_hash=ih,ticks=a.ticks)
                group.append(r);rows.append(r)
                print(json.dumps(r),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
            assert len({tuple(r[k] for k in PARITY) for r in group})==1
            assert all(r["h3_fault_trace"]==group[0]["h3_fault_trace"] for r in group)
        assert len(rows)==8 and len({r["input_hash"] for r in rows})==1
        assert len({r["state_hash"] for r in rows})==1
    print("PASS",len(rows),"H3 shared physical retained-state pause configurations",flush=True)

if __name__=="__main__":main()
