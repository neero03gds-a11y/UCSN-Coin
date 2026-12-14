#!/usr/bin/env python3
"""I4b2b1: original 720-input adapter and actual bounded L2 batch agreement.

This gate certifies all distinct requests using the existing persisted R/A/B
batch state machine. Cohorts are released serially after prior cohort drain;
this is NOT concurrent open admission, wallet execution, M1, or a full H3 pass.
"""
import argparse,collections,heapq,json,random,tempfile
from pathlib import Path
from unittest.mock import patch
from h3_wallet_replica import encode,digest
from h3_message_adapter import fragment
import h3_l2_batch_agreement as batch
from h3_i4b2b_workload import generate,groups,oracle,wallet_order,validate_requests,manifest,verifier,INPUT,STATE
import run_h3_l2_wallet as old
from run_h3_l2_integrated_i2c1 import Frames

def run(w,seed,path,output):
    rng=random.Random(seed)
    v=verifier(w)
    def verify(body):
        try:return v.request(encode(body).decode())
        except (ValueError,TypeError,KeyError,AttributeError):return None
    plan=groups(w,batch.CAP)
    ref_to_j={ref:j for j,ref in w["refs"].items()}
    assert batch.CAP==3 and len(plan)>=240
    stats=collections.Counter()
    frames=Frames(stats)
    q=[];serial=0;t=0
    nodes={}
    order=[];prev=batch.GENESIS
    def open_node(n):
        return batch.Node(n,path/f"batch{n}.sqlite",old.MEMBERS,old.KEYS,verify)
    def send(messages):
        nonlocal serial
        for m in messages:
            assert m["src"] in old.MEMBERS and m["dst"] in old.MEMBERS
            fs=fragment(m)
            assert 0<len(fs)<=64
            stats["messages"]+=1
            stats["max_fragments"]=max(stats["max_fragments"],len(fs))
            for z in fs:
                assert len(z)<=1000
                serial+=1
                stats["frames"]+=1
                stats["wire_bytes"]+=len(z)
                stats["max_frame"]=max(stats["max_frame"],len(z))
                delay=0 if m["src"]==m["dst"] else rng.randint(1,5)
                heapq.heappush(q,(t+delay,serial,m["src"],m["dst"],z))
    def deliver():
        while q and q[0][0]<=t:
            _,_,s,d,z=heapq.heappop(q)
            stats["delivered_frames"]+=1
            m=frames.receive(s,d,z,t)
            if m is not None:send(nodes[d].receive(m))
    def state(n):return nodes[n].load()
    def check_replay(n,proof):
        before=state(n)
        assert nodes[n].ingest(proof)==[]
        assert state(n)==before
        stats["request_replays"]+=1
    with patch.object(batch,"EPOCHS",len(plan)):
        try:
            nodes={n:open_node(n) for n in old.MEMBERS}
            with output.open("w") as evidence:
                for epoch,cohort in enumerate(plan,1):
                    assert not q and not frames.buffers
                    assert all(state(n)["epoch"]==epoch-1 for n in nodes)
                    assert all(not state(n)["pending"] and not state(n)["deferred"] for n in nodes)
                    # Original birth metadata remains unchanged; release of a
                    # cohort waits for all its births and previous certified
                    # cohort. This deliberately does not model original burst.
                    t=max(t+1,20+50*(epoch-1)+2,max(w["metadata"][j]["born"] for j in cohort))
                    for j in cohort:
                        for n in old.MEMBERS:
                            send(nodes[n].ingest(w["proofs"][j]))
                    # Actual gossip is delivered before starting the round.
                    while q:
                        t=max(t,q[0][0]);deliver();frames.expire(t)
                    expected=sorted(w["refs"][j] for j in cohort)
                    assert not frames.buffers
                    assert all(sorted(state(n)["pending"])==expected for n in nodes)
                    start=t
                    for n in nodes:send(nodes[n].tick(t))
                    while True:
                        deliver();frames.expire(t)
                        states={n:state(n) for n in nodes}
                        if all(x["epoch"]==epoch for x in states.values()) and not q:
                            break
                        # Only existing uncommitted rounds may be ticked;
                        # never pre-start a future empty cohort.
                        for n,x in states.items():
                            if x["epoch"]<epoch and x["deferred"]:send(nodes[n].tick(t))
                        t+=1
                        assert t-start<=2000,("batch timeout",epoch)
                    assert not frames.buffers
                    for n,x in states.items():
                        assert x["epoch"]==epoch and not x["pending"] and not x["deferred"]
                        c=x["certs"][str(epoch)]
                        assert batch.verify_cert(c,old.MEMBERS,old.KEYS,verify)
                        assert c["prev"]==prev and batch.batch_ids(c["value"],verify)==expected
                        assert not batch.verify_cert(dict(c,prev="0"*64),old.MEMBERS,old.KEYS,verify)
                        assert not batch.verify_cert(dict(c,responses=[c["responses"][0]]*2),old.MEMBERS,old.KEYS,verify)
                        stats["negative_cert"]+=2
                    root=batch.batch_root(prev,epoch,states[old.MEMBERS[0]]["certs"][str(epoch)]["value"],verify)
                    assert all(x["root"]==root for x in states.values())
                    assert all(x["done"]==states[old.MEMBERS[0]]["done"] for x in states.values())
                    js=[ref_to_j[r] for r in expected];order.extend(js)
                    assert len(order)==len(set(order))
                    for n in old.MEMBERS:
                        check_replay(n,w["proofs"][cohort[0]])
                    # Archive complete authentic certificates for all three
                    # replicas, not synthesized hashes or witness placeholders.
                    evidence.write(json.dumps(dict(epoch=epoch,ids=js,root=root,
                        certs={n:states[n]["certs"][str(epoch)] for n in nodes}),sort_keys=True)+"\n")
                    prev=root
                    stats["certified_batches"]+=1
                    if epoch%50==0:
                        print("I4B2B1_PROGRESS",json.dumps(dict(seed=seed,epochs=epoch,requests=len(order),tick=t)),flush=True)
            assert len(order)==720 and sorted(order)==list(range(720))
            assert wallet_order(w,order)==wallet_order(w,list(range(720)))
            ref=oracle(w,order)
            assert ref["expected_slots"]==2018
            for n in list(nodes):
                before=state(n)
                assert before["epoch"]==len(plan) and before["root"]==prev
                assert before["done"]==[w["refs"][j] for j in order]
                nodes[n].close();nodes[n]=open_node(n)
                assert state(n)==before
                stats["durable_reopens"]+=1
            assert not q and not frames.buffers
            assert stats["frames"]==stats["delivered_frames"]
            assert stats["messages"]==stats["assembled"]
            assert stats["frame_invalid"]==stats["expired_partial"]==stats["buffer_capacity_drop"]==0
            assert stats["certified_batches"]==len(plan)
            return dict(seed=seed,input_hash=INPUT,oracle_state_hash=STATE,requests=len(order),
                        batch_root=prev,order=order,order_hash=digest(order),
                        expected_success=sum(ref["outcomes"]),expected_reject=720-sum(ref["outcomes"]),
                        expected_financial_slots=ref["expected_slots"],wallets=len(w["initial"]),
                        touched_wallets=sum(bool(x) for x in wallet_order(w,order)),drain=t,
                        **stats)
        finally:
            for n in nodes.values():n.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--certificates",type=Path,required=True)
    a=p.parse_args()
    w=generate()
    negatives=validate_requests(w)
    assert negatives==1440
    a.manifest.write_bytes(encode(manifest(w))+b"\n")
    with tempfile.TemporaryDirectory() as tmp:
        row=run(w,402,Path(tmp),a.certificates)
    row["negative_request"]=negatives
    a.out.write_text(json.dumps(row,sort_keys=True)+"\n")
    print("I4B2B1_ROW",json.dumps(row,sort_keys=True),flush=True)
    print("I4B2B1_PASS",row["requests"],"distinct certified requests",row["certified_batches"],"batches; wallet execution pending",flush=True)
if __name__=="__main__":main()
