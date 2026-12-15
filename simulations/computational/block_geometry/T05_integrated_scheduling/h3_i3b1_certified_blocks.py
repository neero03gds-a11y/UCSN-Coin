"""I3b1: original R2-P9 / DAG2 construction on committed I2 credit proofs.

Original I01 Ledger, I05 proposal extraction and P9 audit; only recording
of already certified transfers, not block consensus. The inherited ledger
uses global immutable block metadata and modeled payload fragments, not
independent serialized block replicas. This adapter does not change money.
"""
import hashlib,math,sys,time
from pathlib import Path
from h3_i3a2a_endpoint_cpu import SCALE
from h3_lab_config import SUBTICKS
from t01_multipath import PACKET_BYTES
from h3_l2_canonical import decision_ref,request_ref
import h3_lab_config as old
ROOT=Path(__file__).resolve().parent.parent
for p in (ROOT/"I02_cpu_selection",ROOT/"I04_1_exact_P9"):
    sys.path.insert(0,str(p))
from ledger_stage import Ledger,MAX_TX,FLUSH_TICKS,STRIDE,phase_for,decode,new_mask,make_block
from t01_multipath import N,TICK_MS,topology
from exact_rank import LightBitmapIndex,select_light
from fast_selection import BucketIndex,select as select_i02

ADMIT=4*SCALE
BLOCK_RECEIVE=4*SCALE
SELECTION={"r2":400,"dag2":240} # prior illustrative I05 charges, not measured hardware

class CertifiedLedger(Ledger):
    def __init__(self,mode,seed,base,records,send):
        super().__init__(mode,seed,base,records,send)
        self.indices={};self.audit_indices={};self.exact_audits=0
        self.selection_hash=hashlib.sha256()
    def select(self,n,t):
        if self.mode=="r2":
            if n not in self.indices:self.indices[n]=LightBitmapIndex()
            if n not in self.audit_indices:self.audit_indices[n]=BucketIndex()
            before=self.rng[n].getstate()
            chosen=select_light(self,n,t,self.indices[n])
            after=self.rng[n].getstate()
            self.rng[n].setstate(before)
            expected=select_i02(self,n,t,self.audit_indices[n])
            assert expected==chosen and self.rng[n].getstate()==after
            self.exact_audits+=1
        else:chosen=super().select(n,t)
        self.selection_hash.update(repr((n,t,chosen)).encode())
        return chosen
    def eligible(self,n,t):
        q=self.pending[n]
        return bool(q and (len(q)>=MAX_TX or t-self.success_times[q[0]]>=FLUSH_TICKS))
    def propose_node(self,n,t):
        # Same extraction as I05 build_budget.py: original I01 body,
        # executed after the scheduled shared CPU debit.
        q=self.pending[n]
        assert q
        start=time.process_time();chosen=self.select(n,t);self.selection_cpu+=time.process_time()-start
        if chosen is None:return False
        coord,parents,geom,temp=chosen;tx=tuple(q.popleft() for _ in range(min(MAX_TX,len(q))))
        # Bind the original transaction records to the inherited hash constructor.
        nonce=int.from_bytes(hashlib.sha256(repr((self.seed,n,t,tuple(self.txs[j] for j in tx),tx)).encode()).digest(),'big')
        b=make_block(self.blocks,t*TICK_MS/1000,coord,parents,tx,nonce);new_mask(self.blocks,self.masks,parents,b.id);self.blocks.append(b)
        self.roots[b.id]=n;self.nonces[b.id]=nonce;self.born[b.id]=t;self.geo[b.id]=geom;self.temp[b.id]=temp
        for j in tx:assert j not in self.first;self.first[j]=t
        self.full[n].add(b.id);self._accept(n,b.id,t)
        count=math.ceil(b.size/PACKET_BYTES);assert count<STRIDE
        self.block_fragments+=count
        for child in self.source_trees[n][n]:
            for frag in range(count):self.send(n,child,b.id,phase_for(child,frag))
        return True

class BlockStage:
    def __init__(self,wire,mode,seed):
        self.wire=wire;self.cpu=wire.cpu;self.mode=mode
        from run_h3_l2_integrated_i2c1 import i1
        self.records=[None]*len(i1.batch.REQUESTS)
        self.admit_pending=set()
        self.graph,_,_=topology(seed,"fcc")
        assert set(self.graph)==set(range(N))
        self.ledger=CertifiedLedger(mode,seed,self.graph,self.records,self.send)
        self.admit_refs={}
    def send(self,s,d,k,phase):
        # The original stable-tree edge carries each modeled payload
        # fragment on the common physical M1 packet slots.
        n,frag=decode(phase);assert n==d and self.graph.has_edge(s,d)
        b=self.ledger.blocks[k]
        size=min(PACKET_BYTES,b.size-frag*PACKET_BYTES)
        assert 0<size<=PACKET_BYTES
        self.ledger.block_messages+=1
        self.wire.submit_block(s,d,k,phase,size)
    def observe(self,n,local):
        # Called after a successful durable wallet event, not an oracle.
        # Producer assignment is a deterministic research fixture. Each
        # producer reads only its own certified order and wallet state.
        for ref in local.order:
            r=local.v.request(ref);assert r is not None and request_ref(r)==ref
            j=r["tx"]
            if j%len(old.MEMBERS)!=n or self.records[j] is not None or j in self.admit_pending:continue
            if str(j) not in local.wallets[r["destination"]].state()["credits"]:continue
            c=local.find_cert(r["destination"],j,"credit")
            assert c is not None
            self.admit_pending.add(j)
            def admit(j=j,r=r,c=c,local=local,n=n,ref=ref):
                assert j in self.admit_pending and self.records[j] is None
                assert local.v.request(ref)==r and local.v.valid_decision(c)
                assert c["command"]["kind"]=="credit" and c["command"]["tx"]==j
                assert c["command"]["amount"]==r["amount"] and c["wallet"]==r["destination"]
                assert local.wallets[r["destination"]].state()["credits"][str(j)]==r["amount"]
                t=self.wire.now*SUBTICKS
                cr=decision_ref(c)
                # First seven fields retain I01 layout; the final canonical
                # credit reference is included in original nonce/hash binding.
                self.records[j]=(t,r["source"],r["destination"],r["amount"],r["fee"],r["ops"],n,cr)
                self.admit_refs[j]=cr
                self.admit_pending.remove(j)
                self.ledger.settled(j,t)
            self.cpu.add(n,"block_admit",ADMIT,admit)
    def schedule(self,t):
        chain=self.ledger;native=t*SUBTICKS
        chain.max_pending=max(chain.max_pending,sum(map(len,chain.pending)))
        for n in range(N):
            if chain.eligible(n,native) and not self.cpu.has(n,"block_propose"):
                def propose(n=n):
                    assert chain.propose_node(n,self.wire.now*SUBTICKS)
                self.cpu.add(n,"block_propose",SELECTION[self.mode],propose)
    def receive(self,k,phase):
        self.ledger.receive(k,phase,self.wire.now*SUBTICKS)
    def pending(self):
        return bool(self.admit_pending) or not self.ledger.finished()
    def report(self,order,ok,t,cpu):
        c=self.ledger
        assert not self.pending() and set(self.admit_refs)==set(ok)
        assert sorted(j for b in c.blocks[c.initial:] for j in b.tx)==sorted(ok)
        assert c.exact_audits==(len(c.blocks)-c.initial if self.mode=="r2" else 0)
        assert cpu["cpu_completed_block_admit"]==len(ok)
        assert cpu["cpu_completed_block_propose"]==len(c.blocks)-c.initial
        assert cpu["cpu_completed_block_receive"]==c.block_messages
        assert cpu["cpu_used_block_admit_msu"]==ADMIT*len(ok)
        assert cpu["cpu_used_block_propose_msu"]==SELECTION[self.mode]*(len(c.blocks)-c.initial)
        assert cpu["cpu_used_block_receive_msu"]==BLOCK_RECEIVE*c.block_messages
        m=c.metrics((t+1)*SUBTICKS,t*SUBTICKS,len(ok))
        m.update(exact_audit_count=c.exact_audits,selection_digest=c.selection_hash.hexdigest(),
                 block_digest=hashlib.sha256(b"".join(b.h for b in c.blocks[c.initial:])).hexdigest(),
                 certified_credit_refs=[[j,self.admit_refs[j]] for j in order if j in self.admit_refs],
                 block_all_peers=N,block_selection_charge_msu=SELECTION[self.mode])
        return m
