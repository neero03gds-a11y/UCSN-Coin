#!/usr/bin/env python3
"""I3a2b actual physical wire and wallet callbacks share FIFO CPU.
Coarse tick and provisional costs remain research fixtures.
"""
import argparse,collections,json,tempfile
from pathlib import Path
from run_h3_l2_integrated_i2c1 import Node,Frames,frame_controls,i1,old,DOMAIN
from h3_wallet_replica import digest
from h3_message_adapter import fragment
from h3_i2c2_relay_wire import controls
from run_h3_l2_integrated_i2b import Crash
from h3_i3a1_m1_wire import M1Wire,SUBTICKS,NODE_CAP,EDGE_CAP
from h3_i3a2a_endpoint_cpu import POLL,RECEIVE,CAP
from h3_i3a2b_physical_cpu import PhysicalCPU,controls as cpu_controls
from h3_i3a2b_physical_wire import controls as wire_controls
from h3_i3a2b_causal_redirect import CheckedWire as PhysicalWire,controls as causal_controls
import h3_i2c2b_address_wire as address

def run(path,scenario,seed,mode):
    b=i1.batch.Fixture(path,seed,"normal")
    try:
        br=b.run();local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally:b.close()
    stats=collections.Counter()
    nodes={n:Node(n,path,x,stats) for n,x in local_batch.items()}
    f=Frames(stats);cpu=PhysicalCPU();wire=PhysicalWire(mode,scenario,seed,stats,cpu);t=0
    paused=None;paused_once=False;pause_height=0;injected=False
    def send(msgs):
        for m in msgs:
            src,dst=m["src"],m["dst"]
            if src!=dst:
                stats["wire_messages"]+=1
                if m.get("kind")=="data" and m["body"].get("protocol")==DOMAIN:
                    stats["wire_"+m["body"]["kind"]]+=1
            for z in fragment(m):wire.submit(src,dst,z,t)
    def reopen(n):
        nodes[n]=Node(n,path,local_batch[n],stats);stats["reopens"]+=1
    def height(n):
        return sum(x["height"] for x in nodes[n].local.states().values())
    def poll(n):
        nonlocal injected
        node=nodes[n]
        if scenario=="atomic_rollback" and not injected and t>=10:
            before=node.snapshot();saved_stats=stats.copy()
            saved_delivery=node.delivery.stats.copy()
            def aborted():
                out=node.work(t)
                if out:raise Crash("after work before atomic commit")
                return out
            try:out=node.event(aborted)
            except Crash:
                assert node.snapshot()==before
                stats.clear();stats.update(saved_stats);stats.update(saved_delivery)
                node.close();reopen(n);f.clear_node(n);cpu.clear_endpoint(n)
                assert nodes[n].snapshot()==before
                stats["rollbacks"]+=1;injected=True
                return
            send(out)
        else:send(node.event(lambda:node.work(t)))
    def receive(s,d,z):
        assert d in nodes
        m=f.receive(s,d,z,t)
        if m is None:return
        node=nodes[d]
        send(node.event(lambda:node.delivery.receive(m)))
    try:
        for t in range(12000):
            f.expire(t)
            if scenario=="multi_slot_heal" and t==20:
                paused=old.MEMBERS[0];paused_once=True;pause_height=height(paused)
                stats.update(nodes[paused].delivery.stats);nodes[paused].close()
                del nodes[paused];f.clear_node(paused);cpu.clear_endpoint(paused)
            if paused is not None and t>=200 and min(height(n) for n in nodes)>=pause_height+3:
                stats["slots_while_paused"]=min(height(n) for n in nodes)-pause_height
                reopen(paused);paused=None
            for n in sorted(nodes):
                if not cpu.has(n,"poll"):
                    cpu.add(n,"poll",POLL,lambda n=n:poll(n))
            for s,d,z,physical in wire.tick(t):
                stats["frame_events"]+=1;assert stats["frame_events"]<1000000
                if d==paused:stats["paused_drops"]+=1;continue
                cpu.add(physical,"receive",RECEIVE,lambda s=s,d=d,z=z:receive(s,d,z))
            if paused is None and all(x.local.planned() is None for x in nodes.values()) and not wire.pending() and not cpu.pending() and not f.buffers and not any(x.delivery.pending() for x in nodes.values()):break
        else:raise AssertionError(("I2c1 timeout",scenario,seed,dict(stats)))
        assert stats["frame_invalid"]==stats["proof_invalid"]==0
        assert stats["get_processed"]>0 and stats["object_verified"]>0 and stats["inv_resolved"]>0
        if scenario in ("fragment_loss","multi_slot_heal"):assert stats["lost_frames"]>0
        if scenario=="multi_slot_heal":assert paused_once and stats["slots_while_paused"]>=3 and stats["paused_drops"]>0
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
            saved=nodes[n].snapshot();stats.update(nodes[n].delivery.stats)
            nodes[n].close();reopen(n)
            assert nodes[n].snapshot()==saved and nodes[n].local.planned() is None and not nodes[n].delivery.pending()
        if scenario in ("fragment_loss","multi_slot_heal") or (mode=="fixed" and scenario=="branch_pause"):assert stats["retries"]>0
        assert stats["wire_frames"]==stats["relay_delivered"]+stats["lost_frames"]+stats["stale_address_drops"]
        assert stats["binding_updates"]==4 and stats["address_retargets"]>0 and stats["new_address_delivered"]>0
        assert stats["control_frames"]==stats["control_delivered"] and stats["control_bytes"]==stats["control_hop_bytes"]
        if scenario=="atomic_rollback":assert injected and stats["rollbacks"]==1
        assert stats["hop_bytes"]>=stats["wire_bytes"]
        if mode=="fixed":assert stats["suffix_repairs"]==stats["relay_switches"]==stats["monitor_cpu"]==0
        if mode=="neighbor" and scenario=="branch_pause":assert stats["suffix_repairs"]>0
        stats.update(cpu.report())
        assert stats['cpu_completed_poll']>0 and stats['cpu_completed_receive']>0
        assert stats['cpu_completed_wire_ingress']==stats['hops']-stats['lost_frames']
        assert stats['cpu_completed_binding']==stats['control_delivered']
        assert stats['cpu_completed_announce']==len(address.REPEAT)
        stats.update(wire.check_coverage(stats))
        if mode=='neighbor':assert stats['cpu_completed_repair']>0 and stats['cpu_completed_observe']>0
        assert stats['frame_events']==stats['cpu_completed_receive']+stats['cpu_canceled_receive']+stats['paused_drops']
        assert stats['cpu_native_ticks']==(t+1)*SUBTICKS
        assert stats['m1_served_frames']==stats['hops']+stats['control_frames']
        assert stats['m1_served_bytes']==stats['hop_bytes']+stats['control_bytes']
        return dict(mode=mode,scenario=scenario,seed=seed,order=order,input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),finance_ticks=t,unique_messages=counts[0],**stats)
    finally:
        for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    cpu_controls();wire_controls();causal_controls();frame_controls();controls()
    previous=address.AddressWire
    try:
        address.AddressWire=M1Wire
        address.address_controls()
    finally:address.AddressWire=previous
    rows=[]
    for scenario in ("normal","branch_pause","fragment_loss","multi_slot_heal","atomic_rollback"):
        for seed in range(2):
            for mode in ("fixed","neighbor"):
                with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed,mode)
                assert r["input_hash"]=="fd049f0558c3fb1d414e7ce20ddf4a92f5525361ef720a02609e7973220dedd3"
                assert r["state_hash"]=="bcc3b0b084206c1eb1a675a2493e9521dbd8b00b66f513e70f026af76e4a9afc"
                assert r["cpu_max_node_slot_msu"]<=CAP
                assert r["m1_max_port_tx"]<=NODE_CAP and r["m1_max_port_rx"]<=NODE_CAP and r["m1_max_edge"]<=EDGE_CAP
                rows.append(r);print("I3A2B_ROW",json.dumps(r,sort_keys=True),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==20 and sum(r["slots"] for r in rows)==280
    assert sum(r.get("rollbacks",0) for r in rows)==4
    assert sum(r.get("slots_while_paused",0) for r in rows)>=12
    assert sum(r.get("address_suffix_repairs",0) for r in rows)>0
    assert sum(r["address_audit_required"] for r in rows)>0
    assert sum(r["address_audit_new_at_ingress"] for r in rows)>0
    assert any(r["address_audit_required"]==0 and r["address_audit_redirect_callbacks"]==0 for r in rows)
    assert sum(r["address_audit_required"] for r in rows)==sum(r["address_audit_redirected"] for r in rows)
    assert sum(r.get("cpu_backlog_node_slots",0) for r in rows)>0
    print("I3A2B_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
