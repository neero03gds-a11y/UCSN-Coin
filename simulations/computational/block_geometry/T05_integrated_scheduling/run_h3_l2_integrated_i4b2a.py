#!/usr/bin/env python3
"""I4b2a: matched late physical endpoint pause using actual queued work in no-fault controls.
Reuse I4b1 port-safe physical scheduler; retain identical fault trace per seed.
This is the six-request fixture, not the historical 720-request workload.
"""
import argparse,collections,json,tempfile
from pathlib import Path
from run_h3_l2_integrated_i2c1 import Frames,frame_controls,i1,old,DOMAIN
from h3_i3b2_user_admission import UserNode,expected_rows
from h3_wallet_replica import digest
from h3_message_adapter import fragment
from h3_i2c2_relay_wire import controls
from run_h3_l2_integrated_i2b import Crash
from h3_i3a1_m1_wire import M1Wire,SUBTICKS,NODE_CAP,EDGE_CAP
from h3_i3a2a_endpoint_cpu import POLL,RECEIVE,CAP
from h3_i3a2b_physical_cpu import PhysicalCPU,controls as cpu_controls
from h3_i3a2b_physical_wire import controls as wire_controls
from h3_i3a2b_causal_redirect import controls as causal_controls
from h3_i3b2_shared_user_wire import UserCPU
from h3_i3c1_local_dispersion import controls as dispersion_controls
from h3_i3c2a_stateless_helper import controls as helper_controls
from h3_i3c2a_address_safe_helper import controls as address_eligibility_controls
from h3_i3c2b_adaptive_helper import adaptive_controls
from h3_i3c3a_regional_wire import regional_controls
from h3_i3c3b_negotiated_wire import negotiation_controls
from h3_i3c3c1_retry_wire import retry_controls,KINDS
from h3_i3c3c2_open_route_wire import open_controls
from h3_i4b1_physical_pause_port_safe import PhysicalPauseWire as HelperWire,PauseCPU,TRACES,pause_controls
from h3_l2_canonical import decision_ref
from h3_i4a_actor_fence import ActorFence,fence_controls
import h3_i2c2b_address_wire as address

def run(path,scenario,seed,mode,ledger,fault,trace):
    assert scenario=="branch_pause"
    assert fault in ("none","late_endpoint")
    assert (trace is None)==(fault=="none")
    if trace is not None:assert trace[0]==1 and trace[2]-trace[1]==220
    b=i1.batch.Fixture(path,seed,"normal")
    try:
        br=b.run();local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally:b.close()
    stats=collections.Counter()
    nodes={n:UserNode(n,path,x,stats) for n,x in local_batch.items()}
    for node in nodes.values():
        assert node.original_planned() is not None and node.local.planned() is None
        assert not node.user_rows()
    f=Frames(stats);cpu=PauseCPU();wire=HelperWire("neighbor",scenario,seed,stats,cpu,ledger,nodes,path,dispersion=True,helper=True,adaptive=True,regional=True,negotiated=True,retry=True,loss=mode.endswith("_loss"),open_routes=mode.startswith("open_"),physical_fault="none");t=0
    wire.trace=trace
    guard=ActorFence(old.MEMBERS,stats)
    target,start,end=trace if trace else (1,-1,-1)
    peer_start=None;frozen=None
    exposure=[]
    def send(msgs):
        for m in msgs:
            src,dst=m["src"],m["dst"]
            if src!=dst:
                stats["wire_messages"]+=1
                if m.get("kind")=="data" and m["body"].get("protocol")==DOMAIN:
                    stats["wire_"+m["body"]["kind"]]+=1
            for z in fragment(m):wire.submit(src,dst,z,t)
    def reopen(n):
        nodes[n]=UserNode(n,path,local_batch[n],stats);stats["reopens"]+=1
    def height(n):
        return sum(x["height"] for x in nodes[n].local.states().values())
    def check_user_execution(node):
        # Observational audit: no hold, debit, rejection or credit may be
        # present on a replica before its own signed USER admission.
        admitted={str(j) for j,_,_ in node.user_rows()}
        for state in node.local.states().values():
            assert set(state["holds"])|set(state["terminal"])|set(state["credits"])<=admitted
        stats["user_execution_audits"]+=1
    def poll(n):
        node=nodes[n]
        send(node.event(lambda:node.work(t)))
        check_user_execution(node)
        wire.block_stage.observe(n,node.local)
    def receive(s,d,z):
        assert d in nodes
        m=f.receive(s,d,z,t)
        if m is None:return
        node=nodes[d]
        send(node.event(lambda:node.delivery.receive(m)))
        check_user_execution(node)
    try:
        for t in range(12000):
            f.expire(t)
            # Audit only actual local queued receive work, not future fault results.
            eligible=(3<=height(target)<=10 and min(height(n) for n in nodes if n!=target)<=11
                      and guard.pending_receive[target]>0 and bool(cpu.q[target]))
            if trace is None and eligible:exposure.append(t)
            if trace and t==start:
                assert eligible,("matched late queued work absent",seed,mode,ledger,t,height(target))
                stats["physical_late_start_height"]=height(target)
                stats["physical_late_pending_receive"]=guard.pending_receive[target]
                stats["physical_late_pending_cpu"]=len(cpu.q[target])
                peer_start=min(height(n) for n in nodes if n!=target)
                if target in nodes:
                    frozen=(digest(nodes[target].local.states()),nodes[target].user_rows())
                stats["physical_pause_start"]=t
            if trace and t==end:
                stats["physical_peer_slots"]=min(height(n) for n in nodes if n!=target)-peer_start
                stats["physical_pause_end"]=t
                if frozen is not None:
                    assert frozen==(digest(nodes[target].local.states()),nodes[target].user_rows())
            for n in sorted(nodes):
                if not cpu.has(n,"poll"):
                    cpu.add(n,"poll",POLL,guard.callback(n,"poll",lambda n=n:poll(n)))
            for s,d,z,physical in wire.tick(t):
                stats["frame_events"]+=1;assert stats["frame_events"]<1000000
                cpu.add(physical,"receive",RECEIVE,guard.callback(d,"receive",lambda s=s,d=d,z=z:receive(s,d,z)))
            if trace and start<=t<end and frozen is not None:
                assert frozen==(digest(nodes[target].local.states()),nodes[target].user_rows())
                stats["physical_frozen_endpoint_checks"]+=1
            if (not trace or t>=end) and all(x.local.planned() is None for x in nodes.values()) and not wire.pending() and not cpu.pending() and not f.buffers and not any(x.delivery.pending() for x in nodes.values()):break
        else:raise AssertionError(("I2c1 timeout",scenario,seed,dict(stats)))
        assert stats["frame_invalid"]==stats["proof_invalid"]==0
        assert stats["get_processed"]>0 and stats["object_verified"]>0 and stats["inv_resolved"]>0
        if scenario in ("fragment_loss","multi_slot_heal"):assert stats["lost_frames"]>0
        assert not guard.paused and not any(guard.pending_receive.values())
        if trace:
            assert stats["physical_offline_ticks"]==end-start
            assert stats["physical_blocked_queued_edge_ticks"]>0
            assert stats["physical_online_frames_during"]>0 and stats["physical_native_port_checks"]>0
            assert stats["physical_peer_slots"]>=1
            assert cpu.stats["physical_offline_cpu_slots"]==(end-start)*SUBTICKS
            assert 3<=stats["physical_late_start_height"]<=10
            assert stats["physical_late_pending_cpu"]>=stats["physical_late_pending_receive"]>0
            assert stats["physical_peer_slots"]>=3
            assert stats["physical_frozen_endpoint_checks"]==end-start
            assert cpu.stats["physical_offline_cpu_backlog_slots"]>0
        else:
            assert not stats["physical_offline_ticks"] and not cpu.stats["physical_offline_cpu_slots"]
        assert not stats["h3_stale_receive"] and not stats["h3_stale_poll"]
        states=[x.local.states() for x in nodes.values()];assert all(x==states[0] for x in states)
        s=states[0];order=br["order"];bal,fee,ops,ok,reject=i1.oracle(order)
        for w,x in s.items():
            assert x["balance"]==bal[w] and x["fee"]==fee[w] and x["ops"]==ops[w] and not x["holds"]
            assert x["terminal"]=={str(j):("debit" if j in ok else "reject") for j in order if i1.batch.REQUESTS[j]["source"]==w}
            assert x["credits"]=={str(j):i1.batch.REQUESTS[j]["amount"] for j in ok if i1.batch.REQUESTS[j]["destination"]==w}
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==sum(old.INITIAL.values())
        slots=sum(x["height"] for x in s.values());assert slots==3*len(ok)+len(reject)
        counts=[sum(v) for v in zip(*(x.counts() for x in nodes.values()))]
        assert len(set(counts))==1,counts
        for n in list(nodes):
            assert nodes[n].user_rows()==expected_rows()
            check_user_execution(nodes[n])
            saved=nodes[n].snapshot();stats.update(nodes[n].delivery.stats)
            nodes[n].close();reopen(n)
            assert nodes[n].snapshot()==saved and nodes[n].local.planned() is None and not nodes[n].delivery.pending()
            assert nodes[n].user_rows()==expected_rows()
            stats["user_durable_reopens"]+=1
        # Retained transport may drain without retransmission; prior retry controls stay in force.
        assert stats["wire_frames"]==stats["relay_delivered"]+stats["lost_frames"]+stats["stale_address_drops"]
        assert stats["binding_updates"]==4 and stats["address_retargets"]>0 and stats["new_address_delivered"]>0
        assert stats["control_frames"]==stats["control_delivered"] and stats["control_bytes"]==stats["control_hop_bytes"]
        assert stats["hop_bytes"]>=stats["wire_bytes"]
        if mode=="fixed":assert stats["suffix_repairs"]==stats["relay_switches"]==stats["monitor_cpu"]==0
        if mode=="neighbor" and scenario=="branch_pause":assert stats["suffix_repairs"]>0
        stats.update(cpu.report())
        assert stats['cpu_completed_poll']>0 and stats['cpu_completed_receive']>0
        assert stats['cpu_completed_wire_ingress']==stats['hops']-stats['lost_frames']
        assert stats['cpu_completed_binding']==stats['control_delivered']
        assert stats['cpu_completed_announce']==len(address.REPEAT)
        stats.update(wire.check_coverage(stats))
        wire.report_dispersion(stats)
        wire.report_helper(stats)
        wire.check_user(stats)
        assert stats["user_planner_wait"]>0 and stats["user_durable_reopens"]==len(old.MEMBERS)
        if mode in ('retry_clean','retry_loss','open_clean','open_loss'):assert stats['cpu_completed_repair']>0 and stats['cpu_completed_observe']>0
        assert stats['frame_events']==stats['cpu_completed_receive']+stats['cpu_canceled_receive']+stats['paused_drops']
        assert stats['cpu_native_ticks']==(t+1)*SUBTICKS
        assert stats['m1_served_frames']==stats['hops']+stats['control_frames']
        assert stats['m1_served_bytes']==stats['hop_bytes']+stats['control_bytes']
        block_metrics=wire.block_stage.report(order,ok,t,stats)
        for n,node in nodes.items():
            for j in ok:
                c=node.local.find_cert(i1.batch.REQUESTS[j]['destination'],j,'credit')
                assert c is not None and node.local.v.valid_decision(c)
                assert decision_ref(c)==wire.block_stage.admit_refs[j]
        assert stats['block_served_hops']==stats['block_native_service']==block_metrics['ledger_messages']==block_metrics['ledger_hop_packets']
        assert stats['block_hop_bytes']==block_metrics['serialized_wire_origin_bytes']*(block_metrics['block_all_peers']-1)
        assert stats['shared_served_frames']==stats['m1_served_frames']+stats['block_served_hops']+stats['user_served_hops']+stats['helper_served_frames']+stats['regional_control_hops']
        assert stats['shared_served_bytes']==stats['m1_served_bytes']+stats['block_hop_bytes']+stats['user_hop_bytes']+stats['helper_hop_bytes']+stats['regional_control_hop_bytes']
        return dict(mode=mode,scenario=scenario,fault=fault,seed=seed,physical_trace=trace,late_eligible_ticks=exposure,order=order,input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),finance_ticks=t,unique_messages=counts[0],**stats,**block_metrics)
    finally:
        wire.block_stage.close()
        for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    cpu_controls();wire_controls();causal_controls();frame_controls();controls();dispersion_controls();helper_controls();address_eligibility_controls();adaptive_controls();regional_controls();negotiation_controls();retry_controls();open_controls();fence_controls();pause_controls()
    previous=address.AddressWire
    try:
        address.AddressWire=M1Wire
        address.address_controls()
    finally:address.AddressWire=previous
    rows=[]
    for fault in ("none","late_endpoint"):
        scenario="branch_pause"
        for seed in range(2):
            trace=None
            if fault!="none":
                controls_for_seed=[r for r in rows if r["seed"]==seed and r["fault"]=="none"]
                assert len(controls_for_seed)==4
                eligible=set.intersection(*(set(r["late_eligible_ticks"]) for r in controls_for_seed))
                assert eligible,("BLOCKED: no common genuine late queued receive",seed)
                start=min(eligible);trace=(1,start,start+220)
                print("I4B2A_FIXED_TRACE",json.dumps(dict(seed=seed,trace=trace,common_count=len(eligible))),flush=True)
            for mode in ("retry_loss","open_loss"):
                pair=[]
                for ledger in ("r2","dag2"):
                    with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed,mode,ledger,fault,trace)
                    assert r["input_hash"]=="fd049f0558c3fb1d414e7ce20ddf4a92f5525361ef720a02609e7973220dedd3"
                    assert r["state_hash"]=="bcc3b0b084206c1eb1a675a2493e9521dbd8b00b66f513e70f026af76e4a9afc"
                    assert r["cpu_max_node_slot_msu"]<=CAP
                    assert r["m1_max_port_tx"]<=NODE_CAP and r["m1_max_port_rx"]<=NODE_CAP and r["m1_max_edge"]<=EDGE_CAP
                    assert r["blocks"]>0 and r["block_served_hops"]>0
                    pair.append(r);rows.append(r)
                    print("I4B2A_ROW",json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
                    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
                for k in ("input_hash","state_hash","order","slots","success","reject","certified_credit_refs","block_all_peers"):
                    assert pair[0][k]==pair[1][k],(scenario,seed,mode,k)
    assert len(rows)==16 and sum(r["slots"] for r in rows)==224
    assert all(r["physical_offline_ticks"]>0 and r["physical_online_frames_during"]>0 for r in rows if r["fault"]!="none")
    assert all(r["physical_peer_slots"]>=3 and r["physical_late_pending_receive"]>0 for r in rows if r["fault"]=="late_endpoint")
    for seed in range(2):
        faults=[r for r in rows if r["seed"]==seed and r["fault"]=="late_endpoint"]
        assert len(faults)==4 and len({tuple(r["physical_trace"]) for r in faults})==1
    assert all(r["address_audit_required"]==r["address_audit_redirected"] for r in rows)
    for scenario in ("branch_pause",):
        for seed in range(2):
            same=[r for r in rows if r["scenario"]==scenario and r["seed"]==seed]
            for k in ("input_hash","state_hash","order","slots","success","reject","certified_credit_refs","block_all_peers"):
                assert all(r[k]==same[0][k] for r in same),(scenario,seed,k)
    for ledger in ("r2","dag2"):
        cohort=[r for r in rows if r["ledger"]==ledger]
        assert len(cohort)==8
        dispersed=cohort
        adaptive=cohort
        baseline=[r for r in cohort if r["mode"].startswith("retry_")]
        opened=[r for r in cohort if r["mode"].startswith("open_")]
        clean=[r for r in cohort if r["mode"].endswith("_clean")]
        loss=[r for r in cohort if r["mode"].endswith("_loss")]
        assert len(baseline)==len(opened)==4 and not clean and len(loss)==8
        assert all(r.get("regional_control_dropped",0)==0 for r in clean)
        assert all(r.get("open_route_decisions",0)==0 for r in baseline)
        assert all(r["open_route_decisions"]==r["user_origin_frames"] and r["open_route_changed"]>0 and r["open_route_stable_changed"]>0 for r in opened)
        assert all(r["open_route_multihop_shortcut"]==r["open_route_multihop_delivered"]>0 for r in opened)
        assert sum(r["open_route_pruned"] for r in opened)>0
        assert all(r["regional_control_origin"]==r["regional_control_delivered"]+r.get("regional_control_dropped",0) and r["regional_control_hops"]==r["regional_control_native_service"]>0 and r["regional_control_hop_bytes"]>0 for r in cohort)
        assert all(r["regional_opened"]==r["regional_retired"]>0 and r["regional_used"]==r["regional_delivered"]>0 and r["regional_saved_hops"]>0 for r in cohort)
        assert all(r["regional_control_dropped"]==4 and r["regional_retry_sent"]>=4 and r["regional_request_repeat"]>=2 for r in loss)
        assert all(r["regional_dropped_"+kind]==1 for r in loss for kind in KINDS)
        assert all(r["regional_ack_accepted"]==r["regional_request_new"]==2*r["regional_opened"] for r in clean+loss)
        assert all(r["adaptive_eligible"]>0 and r["helper_jobs"]>0 and r["adaptive_local"]>0 for r in adaptive)
        for k in ("helper_valid_results","helper_dropped_task","helper_delayed_result","helper_timeout_completed","helper_late_ignored","helper_bad_result"):
            assert sum(r.get(k,0) for r in adaptive)>0,(ledger,k)
        for r in cohort:
            matched=[x for x in cohort if x["scenario"]==r["scenario"] and x["seed"]==r["seed"]]
            for k in ("user_origin_frames","user_origin_bytes","regional_original_hops","regional_original_bytes","user_accepted","user_duplicate","user_invalid"):
                assert all(x[k]==r[k] for x in matched),(ledger,k)
        assert all(r["dispersion_audited"]==r["wire_frames"]>0 for r in dispersed)
        assert sum(r["dispersion_changed"] for r in dispersed)>0
        for b in (20,21):assert sum(r.get("dispersion_departure_"+str(b),0) for r in dispersed)>0
        assert sum(r.get("mixed_cpu_queue_admissions",0) for r in cohort)>0
        assert sum(r.get("mixed_port_tx_slots",0)+r.get("mixed_port_rx_slots",0) for r in cohort)>0
        assert sum(r.get("address_suffix_repairs",0) for r in cohort)>0
        assert sum(r.get("suffix_repairs",0) for r in cohort)>0
        assert sum(r["exact_audit_count"] for r in cohort)==(sum(r["blocks"] for r in cohort) if ledger=="r2" else 0)
        assert sum(r.get("user_system_cpu_admissions",0) for r in cohort)>0
        assert sum(r.get("user_system_tx_slots",0)+r.get("user_system_rx_slots",0) for r in cohort)>0
        assert sum(r.get("user_block_cpu_admissions",0)+r.get("user_block_tx_slots",0)+r.get("user_block_rx_slots",0) for r in cohort)>0
        assert sum(r["serialized_durable_reopen"] for r in cohort)==8*64
        assert sum(r["serialized_local_accept"] for r in cohort)==sum(r["blocks"] for r in cohort)*64
    print("I4B2A_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
