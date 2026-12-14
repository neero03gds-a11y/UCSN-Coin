#!/usr/bin/env python3
"""I4b2b3b: all 720 actual wallet executions on shared retained physical M1.
Reuse verified I4b2b3a signed ingress, independent original block policies,
prior authenticated batch chains and exact monetary oracle. Full live wallet
execution, not live batch transport, original native clock/intent or fault parity.
Preserve the prefix runner and all original controls unchanged.
"""
import argparse,collections,hashlib,json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import networkx as nx
import run_h3_l2_integrated_i4b2b2 as scaled
from h3_i4b2b_workload import SEED
from h3_i3b2_user_admission import UserNode
from h3_i3b2_shared_user_wire import UserPacket,USER_INGRESS
from h3_i3b3_serialized_stage import SerializedStage
from h3_i4b1_physical_pause_port_safe import PhysicalPauseWire,PauseCPU
from h3_i3a2a_endpoint_cpu import POLL,RECEIVE
from h3_i3a1_m1_wire import PACKET_BYTES
from h3_transfer_proofs import request_proof
from h3_i4a_actor_fence import ActorFence
from h3_l2_canonical import decision_ref
from h3_l2_replica import verify_certificate
from h3_wallet_replica import encode,decode,digest
from h3_message_adapter import fragment
i1,old=scaled.i1,scaled.old
LIMIT=720

class ScaledUserNode(scaled.Node):
    admit_user=UserNode.admit_user
    user_rows=UserNode.user_rows
    def __init__(self,n,path,batch_state,stats,w):
        super().__init__(n,path,batch_state,stats,w)
        self.db.execute("CREATE TABLE IF NOT EXISTS user_gate(j INTEGER PRIMARY KEY,ref TEXT UNIQUE,body BLOB NOT NULL)")
        self.db.commit()
        self.original_planned=self.local.planned
        self.local.planned=self.planned
        # All monetary updates occur in Local.process (start only opens a round).
        # Track each processed wallet independently of the announcement dirty set.
        self.audit_dirty=set(self.local.wallets)
        original_process=self.local.process
        def process(m):
            wallet=m["cert"]["wallet"] if m.get("kind")=="wallet_cert" else m["wallet"]
            out=original_process(m)
            self.audit_dirty.add(wallet)
            return out
        self.local.process=process
    def planned(self):
        plan=self.original_planned()
        if self.local.cursor()>=LIMIT:return None
        if plan is not None and self.db.execute("SELECT 1 FROM user_gate WHERE j=?",(plan[1]["tx"],)).fetchone() is None:
            self.stats["user_planner_wait"]+=1
            return None
        return plan

class ScaledStage(SerializedStage):
    def __init__(self,*args):
        super().__init__(*args);self.seen=collections.Counter()
    def observe(self,n,local):
        end=local.cursor();start=self.seen[n]
        assert start<=end<=LIMIT
        if end>start:
            view=SimpleNamespace(order=local.order[start:end],v=local.v,
                wallets=local.wallets,find_cert=local.find_cert,store=local.store)
            super().observe(n,view)
            self.seen[n]=end

class ScaledWire(PhysicalPauseWire):
    def install_workload(self,w):
        graph=self.block_stage.graph
        assert sorted(tuple(sorted(e)) for e in graph.edges)==w["edges"]
        plan=[];offers=[]
        def offer(t,j,body,kind):
            meta=w["metadata"][j];raw=encode(body)
            assert 0<len(raw)<=PACKET_BYTES
            for d in old.MEMBERS:
                path=tuple(nx.shortest_path(graph,meta["origin"],d))
                assert path[0]==meta["origin"] and path[-1]==d and len(path)==len(set(path))
                serial=len(plan)+1
                plan.append((t,serial,UserPacket(serial,raw,path)))
                offers.append([j,t,meta["origin"],d,meta["intent"],kind,digest(raw.hex())])
        for j in sorted(w["requests"]):
            offer(w["metadata"][j]["born"],j,w["proofs"][j],"original")
        for t in (180,400):
            offer(t,0,w["proofs"][0],"replay")
        offer(181,0,dict(w["proofs"][0],signature="0"*64),"bad_signature")
        r=dict(w["requests"][0],amount=w["requests"][0]["amount"]+1)
        offer(182,0,decode(request_proof(w["owners"][r["source"]],r)),"bad_amount")
        self.user_due=collections.deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_expected=len(plan);self.offer_hash=digest(offers)
        self.local_expected=sum(len(p.path)==1 for _,_,p in plan)
        assert self.user_expected==2172
    def submit_user(self,p):
        if len(p.path)>1:return super().submit_user(p)
        n=p.path[0]
        assert p.index==0 and p.serial not in self.user_sent
        self.user_sent[p.serial]=(p.raw,p.path)
        self.stats["user_origin_frames"]+=1;self.stats["user_origin_bytes"]+=len(p.raw)
        def local():
            assert p.serial not in self.user_delivered
            result=self.nodes[n].admit_user(p.raw)
            assert result in ("accepted","duplicate","invalid")
            self.stats["user_"+result]+=1
            self.stats["user_arrivals"]+=1;self.stats["user_arrival_bytes"]+=len(p.raw)
            self.stats["user_local_arrivals"]+=1;self.user_delivered.add(p.serial)
        self.cpu.add(n,"user_local_ingress",USER_INGRESS,local)
    def check_user(self,cpu):
        super().check_user(cpu)
        assert self.stats["user_local_arrivals"]==self.local_expected==cpu["cpu_completed_user_local_ingress"]
        assert cpu["cpu_used_user_local_ingress_msu"]==USER_INGRESS*self.local_expected

def prefix_oracle(w,order):
    balances=w["initial"][:];fees=collections.Counter();ops=collections.Counter()
    terminals=collections.defaultdict(dict);credits=collections.defaultdict(dict);ok=[]
    for j in order:
        r=w["requests"][j];s,d,a,f,u=(r[k] for k in ("source","destination","amount","fee","ops"))
        good=balances[s]>=a+f+u
        terminals[s][str(j)]="debit" if good else "reject"
        if good:
            balances[s]-=a+f+u;balances[d]+=a;fees[s]+=f;ops[s]+=u
            credits[d][str(j)]=a;ok.append(j)
    assert sum(balances)+sum(fees.values())+sum(ops.values())==sum(w["initial"])
    return balances,fees,ops,terminals,credits,ok

def run(w,local_batch,order,path,ledger,witness):
    stats=collections.Counter();nodes={n:ScaledUserNode(n,path,x,stats,w) for n,x in local_batch.items()}
    f=scaled.i2c.Frames(stats);cpu=PauseCPU()
    wire=ScaledWire("neighbor","branch_pause",SEED,stats,cpu,ledger,nodes,path,
        dispersion=True,helper=False,adaptive=False,regional=False,negotiated=False,retry=False,loss=False,
        open_routes=False,physical_fault="none")
    wire.install_workload(w);wire.block_stage.close()
    bp=path/"scaled_blocks";bp.mkdir()
    prefix=order[:LIMIT];v=scaled.verifier(w)
    active_wallets={w["requests"][j][k] for j in prefix for k in ("source","destination")}
    expected=[(j,w["refs"][j],encode(w["proofs"][j])) for j in sorted(w["requests"])]
    def verify(body):return v.request(encode(body).decode())
    with patch.object(i1.batch,"REQUESTS",w["requests"]),patch.object(i1.batch,"verify",verify),patch.object(old,"ROSTER",w["roster"]),patch.object(old,"OWNERS",w["owners"]):
        wire.block_stage=ScaledStage(wire,ledger,SEED,bp)
        guard=ActorFence(old.MEMBERS,stats);t=0
        def send(msgs):
            for m in msgs:
                for z in fragment(m):wire.submit(m["src"],m["dst"],z,t)
        def audit(node,full=False):
            wallets=active_wallets if full else node.audit_dirty.copy()
            for j in wallets:
                x=node.local.wallets[j].state()
                for key in ("holds","terminal","credits"):
                    for k in x[key]:
                        assert node.db.execute("SELECT 1 FROM user_gate WHERE j=?",(int(k),)).fetchone() is not None
                stats["user_wallet_audits"]+=1
            node.audit_dirty.difference_update(wallets)
            stats["user_execution_audits"]+=1
        def poll(n):
            node=nodes[n];send(node.event(lambda:node.work(t)))
            audit(node);wire.block_stage.observe(n,node.local)
        def receive(s,d,z):
            m=f.receive(s,d,z,t)
            if m is None:return
            node=nodes[d];send(node.event(lambda:node.delivery.receive(m)));audit(node)
        try:
            for node in nodes.values():
                assert not node.user_rows()
                assert node.event(lambda:node.local.planned()) is None
            for t in range(400000):
                f.expire(t)
                for n in sorted(nodes):
                    if not cpu.has(n,"poll"):
                        cpu.add(n,"poll",POLL,guard.callback(n,"poll",lambda n=n:poll(n)))
                for s,d,z,physical in wire.tick(t):
                    stats["frame_events"]+=1
                    cpu.add(physical,"receive",RECEIVE,guard.callback(d,"receive",lambda s=s,d=d,z=z:receive(s,d,z)))
                if t%1000==0:
                    print("I4B2B3B_PROGRESS",ledger,t,[x.local.cursor() for x in nodes.values()],stats["user_arrivals"],flush=True)
                if all(x.local.cursor()==LIMIT for x in nodes.values()) and not wire.pending() and not cpu.pending() and not f.buffers and not any(x.delivery.pending() for x in nodes.values()):break
            else:raise AssertionError(("scaled physical full timeout",ledger,dict(stats)))
            assert not guard.paused and not any(guard.pending_receive.values())
            assert stats["frame_invalid"]==stats["proof_invalid"]==0
            assert stats["get_processed"]>0 and stats["object_verified"]>0 and stats["inv_resolved"]>0
            assert stats["user_planner_wait"]>0
            states=[x.local.states() for x in nodes.values()]
            assert all(x==states[0] for x in states)
            s=states[0];bal,fee,ops,terminal,credits,ok=prefix_oracle(w,prefix)
            for j,x in s.items():
                assert (x["balance"],x["fee"],x["ops"],x["terminal"],x["credits"],x["holds"])==(bal[j],fee[j],ops[j],terminal[j],credits[j],{})
            slots=sum(x["height"] for x in s.values());assert slots==LIMIT+2*len(ok)==2018
            outcomes=[s[r["source"]]["terminal"][str(j)]=="debit" for j,r in w["requests"].items()]
            projection=([x["balance"] for x in s.values()],outcomes,sum(x["fee"] for x in s.values()),
                        sum(x["ops"] for x in s.values()),sum(sum(x["credits"].values()) for x in s.values()))
            assert projection==w["reference"] and hashlib.sha256(repr(projection).encode()).hexdigest()==scaled.STATE
            assert len(ok)==649 and sum(outcomes)==649 and LIMIT-len(ok)==71
            assert sum(projection[0])+projection[2]+projection[3]==sum(w["initial"])==1483760000
            assert digest(s)=="c98d7b5c4328ec8509821234771bacebfea55772bb498f3a6bbcbc60cac61965"
            for node in nodes.values():audit(node,full=True)
            refs=[]
            with witness.open("w") as out:
                for j,x in s.items():
                    for h in range(1,x["height"]+1):
                        cs={n:node.local.wallets[j].certificate(h) for n,node in nodes.items()};ds=[]
                        for n,c in cs.items():
                            l=nodes[n].local;r=l.wallets[j];pre=r.state()
                            assert c is not None and c["slot"]==h and c["wallet"]==j
                            assert verify_certificate(c,old.MEMBERS,old.KEYS) and l.v.valid_decision(c)
                            ds.append(decision_ref(c));assert not r.catch_up(c)
                            bad=dict(c,responses=[c["responses"][0]]*2)
                            assert not verify_certificate(bad,old.MEMBERS,old.KEYS) and not r.catch_up(bad)
                            assert r.state()==pre;stats["certificate_witnesses"]+=1
                            stats["replay_checks"]+=1;stats["negative_certificate"]+=1
                        assert len(set(ds))==1;refs.append(ds[0])
                        out.write(json.dumps(dict(wallet=j,slot=h,ref=ds[0],certs=cs),sort_keys=True)+"\n")
            assert len(refs)==len(set(refs))==slots and stats["certificate_witnesses"]==3*slots==6054
            assert stats["replay_checks"]==stats["negative_certificate"]==6054
            assert digest(refs)=="0856fec436452539f27925cfa9f1eff9d9ab083f44fe8083d43aa6949306c109"
            for n in nodes:
                node=nodes[n];assert node.user_rows()==expected
                counts=node.counts();stats.update(node.delivery.stats);node.close()
                nodes[n]=ScaledUserNode(n,path,local_batch[n],stats,w)
                node=nodes[n];assert node.local.cursor()==LIMIT and node.local.states()==s
                assert node.user_rows()==expected and node.counts()==counts and not node.delivery.pending()
                audit(node,full=True)
                stats["user_durable_reopens"]+=1
            assert stats["wire_frames"]==stats["relay_delivered"]+stats["lost_frames"]+stats["stale_address_drops"]
            assert stats["control_frames"]==stats["control_delivered"]
            stats.update(cpu.report());stats.update(wire.check_coverage(stats))
            wire.report_dispersion(stats);wire.report_helper(stats);wire.check_user(stats)
            assert stats["user_accepted"]==2160 and stats["user_duplicate"]==6 and stats["user_invalid"]==6
            assert stats["frame_events"]==stats["cpu_completed_receive"]
            block=wire.block_stage.report(prefix,ok,t,stats)
            for n,node in nodes.items():
                for j in ok:
                    c=node.local.find_cert(w["requests"][j]["destination"],j,"credit")
                    assert c is not None and node.local.v.valid_decision(c)
                    assert decision_ref(c)==wire.block_stage.admit_refs[j]
            assert stats["block_served_hops"]==stats["block_native_service"]==block["ledger_messages"]==block["ledger_hop_packets"]
            assert stats["block_hop_bytes"]==block["serialized_wire_origin_bytes"]*(block["block_all_peers"]-1)
            assert stats["shared_served_frames"]==stats["m1_served_frames"]+stats["block_served_hops"]+stats["user_served_hops"]
            assert stats["shared_served_bytes"]==stats["m1_served_bytes"]+stats["block_hop_bytes"]+stats["user_hop_bytes"]
            # Archive exact serialized block envelopes independently of compact metrics.
            payloads=wire.block_stage.ledger.payloads
            assert len(payloads)==block["blocks"] and sum(len(x) for x in (b.tx for b in wire.block_stage.ledger.blocks[wire.block_stage.ledger.initial:]))==len(ok)
            block_hash=hashlib.sha256()
            with witness.with_name(ledger+"-blocks.jsonl").open("wb") as out:
                for k,raw in sorted(payloads.items()):
                    assert decode(raw)["k"]==k
                    line=raw+b"\n";out.write(line);block_hash.update(line)
            return dict(input_hash=scaled.INPUT,order_hash=scaled.ORDER,offer_hash=wire.offer_hash,
                prefix_order=prefix,actual_state_hash=digest(s),certificate_refs_hash=digest(refs),
                oracle_state_hash=scaled.STATE,block_envelopes_sha256=block_hash.hexdigest(),
                requested=720,executed=LIMIT,success=len(ok),reject=LIMIT-len(ok),slots=slots,
                balance=sum(bal),fee=sum(fee.values()),ops=sum(ops.values()),volume=projection[4],ticks=t,**stats,**block)
        finally:
            wire.block_stage.close()
            for node in nodes.values():node.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--prior",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--witness-dir",type=Path,required=True);a=p.parse_args()
    w=scaled.generate();local_batch,order=scaled.evidence(w,a.prior)
    a.witness_dir.mkdir(parents=True,exist_ok=True);rows=[]
    with a.out.open("w") as out:
        for ledger in ("r2","dag2"):
            with tempfile.TemporaryDirectory() as tmp:
                r=run(w,local_batch,order,Path(tmp),ledger,a.witness_dir/(ledger+".jsonl"))
            rows.append(r);out.write(json.dumps(r,sort_keys=True)+"\n");out.flush()
            print("I4B2B3B_ROW",json.dumps(r,sort_keys=True),flush=True)
    for k in ("input_hash","order_hash","offer_hash","prefix_order","actual_state_hash","certificate_refs_hash","oracle_state_hash","success","reject","slots","balance","fee","ops","volume"):
        assert rows[0][k]==rows[1][k],k
    print("I4B2B3B_PASS",len(rows),sum(x["user_accepted"] for x in rows),sum(x["slots"] for x in rows),flush=True)

if __name__=="__main__":main()
