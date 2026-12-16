"""I3b3 actual serialized blocks on shared transport.
Retain original producer selector, proposal nonce and tree. Local DBs,
not global block metadata, authorize acceptance of a transported block.
Global structures remain for original selector and research metrics.
"""
import hashlib,time
from collections import defaultdict
from h3_i3b1_certified_blocks import (CertifiedLedger,BlockStage,MAX_TX,SUBTICKS,TICK_MS,N,make_block,new_mask,ADMIT,BLOCK_RECEIVE,SELECTION,old,decision_ref,request_ref)
from h3_i3b3_local_blocks import block_nonce,LocalBlocks,as_parent,envelope,frames,fragment_fields,DOMAIN
from h3_wallet_replica import encode,decode

class SerializedLedger(CertifiedLedger):
    def __init__(self,mode,seed,base,records,send,path,proofs,stats,*,parallel_blocks=False,voter_dir=None):
        super().__init__(mode,seed,base,records,send)
        self.parallel_blocks=parallel_blocks
        self.path=path;self.proofs=proofs;self.stats=stats
        self.genesis=tuple(self.blocks)
        self.peers=[LocalBlocks((voter_dir if voter_dir and n in old.MEMBERS else path)/f"blocks{n}.sqlite",mode,seed,self.genesis,parallel_blocks=parallel_blocks) for n in range(N)]
        self.partial=[{} for _ in range(N)]
        self.waiting=[{} for _ in range(N)]
        self.payloads={};self.actual_bytes=0
    def close(self):
        for p in self.peers:p.close()
    def mark(self,n,k,t):
        assert self.peers[n].raw(k) is not None and k not in self.accepted[n]
        self.full[n].add(k);self.accepted[n].add(k);self.accept_times[k][n]=t
        if len(self.accept_times[k])==N:self.all_time[k]=t
    def drain_local(self,n,t):
        progress=True
        while progress:
            progress=False
            pending=list(self.waiting[n].items())
            if not self.parallel_blocks:
                pending.sort()
            for key,raw in pending:
                result=self.peers[n].accept(raw)
                if result is None:continue
                assert result in ("accepted","duplicate"),(n,key,result)
                del self.waiting[n][key]
                progress=True
                if result=="duplicate":continue
                k=key[0]
                # The selector metrics track locally scheduled blocks by sequence.
                # External sibling bodies live in the peer store under their hashes.
                if k<len(self.blocks) and self.blocks[k].h.hex()==decode(raw)["h"] and k not in self.accepted[n]:
                    self.mark(n,k,t)
                self.stats["serialized_local_accept"]+=1
    def propose_node(self,n,t):
        q=self.pending[n];assert q or (getattr(self,"system_payload",None) or {}).get("messages")
        # Original selector may inspect only accepted ids. Cross-check
        # each locally available block against the selection representation.
        assert self.accepted[n]<=self.peers[n].ids()
        assert all(self.peers[n].parent(k,self.blocks[k].h.hex())==self.blocks[k] for k in self.accepted[n])
        start=time.process_time();chosen=self.select(n,t);self.selection_cpu+=time.process_time()-start
        if chosen is None:return False
        coord,parents,geom,temp=chosen;tx=tuple(q.popleft() for _ in range(min(MAX_TX,len(q))))
        records=tuple(self.txs[j] for j in tx)
        system=getattr(self,"system_payload",None)
        nonce=block_nonce(self.seed,n,t,records,tx,system)
        b=make_block(self.blocks,t*TICK_MS/1000,coord,parents,tx,nonce)
        body=dict(as_parent(b),domain=DOMAIN,mode=self.mode,seed=self.seed,root=n,tick=t,nonce=nonce,geom=list(geom),temp=list(temp),records=records,proofs=[self.proofs[j] for j in tx],parent_hashes=[self.blocks[p].h.hex() for p in parents])
        if system is not None:body["system"]=system
        raw=envelope(body)
        peer=self.peers[n]
        # Three negative controls with real payloads: invalid envelope
        # signature; correctly re-signed false block hash; correctly
        # re-signed invalid credit proof (not merely a transport checksum).
        bad=decode(raw);bad["sig"]="0"*64
        before=peer.snapshot()
        assert peer.accept(encode(bad)) is False
        wrong=dict(body,h="0"*64)
        assert peer.accept(envelope(wrong)) is False
        wrong=decode(encode(body))
        if wrong["proofs"]:wrong["proofs"][0]["credit"]["responses"][0]["sig"]="0"*64
        else:wrong["system"]["state"]="0"*64
        assert peer.accept(envelope(wrong)) is False
        if peer.work_rules is not None:
            # Exercise the unchanged negative controls above before adding work.
            assert peer.accept(raw) is False
            raw=peer.work_rules.seal(decode(raw),self.work_mode)
            self.stats["missing_work_rejected"]+=1
        # Missing local parent must defer even though the simulator's
        # global ledger knows it. Roll back the isolated control deletion.
        peer.db.execute("SAVEPOINT missing_parent_control")
        try:
            peer.db.execute("DELETE FROM blocks WHERE k=?",(parents[0],))
            assert peer.check(raw) is None
        finally:
            peer.db.execute("ROLLBACK TO missing_parent_control")
            peer.db.execute("RELEASE missing_parent_control")
        assert peer.snapshot()==before
        self.stats["serialized_missing_parent_control"]+=1
        self.stats["serialized_negative_reject"]+=3
        assert peer.accept(raw)=="accepted"
        assert peer.accept(raw)=="duplicate"
        self.stats["serialized_duplicate_reject"]+=1
        self.stats["serialized_local_accept"]+=1
        new_mask(self.blocks,self.masks,parents,b.id);self.blocks.append(b)
        self.roots[b.id]=n;self.nonces[b.id]=nonce;self.born[b.id]=t;self.geo[b.id]=geom;self.temp[b.id]=temp
        for j in tx:
            assert self.parallel_blocks or j not in self.first
            self.first.setdefault(j,t)
        self.mark(n,b.id,t)
        self.payloads[b.id]=raw
        fs=frames(raw,b.id,n);self.block_fragments+=len(fs)
        self.actual_bytes+=sum(map(len,fs))
        for child in self.source_trees[n][n]:
            for frag in fs:self.send(n,child,frag)
        return True
    def receive_bytes(self,n,raw,t):
        x,piece=fragment_fields(raw);k,root,idx,count,sha=(x[a] for a in ("k","root","i","n","sha"))
        assert k>=self.initial
        parts=self.partial[n].setdefault((k,sha),(root,count,sha,{}))
        assert parts[:3]==(root,count,sha)
        if idx in parts[3]:
            assert parts[3][idx]==piece
            return
        parts[3][idx]=piece
        self.stats["serialized_fragment_receive"]+=1
        for child in self.source_trees[root][n]:self.send(n,child,raw)
        if len(parts[3])==count:
            full=b"".join(parts[3][i] for i in range(count));del self.partial[n][k,sha]
            assert hashlib.sha256(full).hexdigest()==sha
            body=decode(full)
            assert body["k"]==k and body["root"]==root
            self.waiting[n][k,sha]=full
            if not set(body["parents"])<=self.peers[n].ids():
                self.missing_on_full+=1
            self.drain_local(n,t)
    def finished(self):
        return super().finished() and not any(self.partial) and not any(self.waiting)
    def audit_durable(self,ok):
        assert self.finished()
        expected_ids=set(range(len(self.blocks)))
        expected_rows=self.peers[0].snapshot()[0]
        for n,peer in enumerate(self.peers):
            assert expected_ids<=peer.ids()
            assert all(peer.raw(k,decode(raw)["h"])==raw for k,raw in self.payloads.items())
            snapshot=peer.snapshot()
            assert snapshot[0]==expected_rows
            assert set(dict(snapshot[1]))==set(ok)
            sources=dict(peer.db.execute("SELECT j,h FROM first_payment"))
            assert sources.keys()==set(ok)
            for j,k in snapshot[1]:
                assert j in decode(peer.raw(k,sources[j]))["tx"]
            peer.close()
            self.peers[n]=LocalBlocks(peer.path,self.mode,self.seed,self.genesis,
                                      runtime=peer.runtime,parallel_blocks=self.parallel_blocks)
            self.peers[n].work_rules=peer.work_rules
            if peer.system_index is not None:
                peer.system_index.reopen(self.peers[n])
            assert self.peers[n].snapshot()==snapshot
            self.stats["serialized_durable_reopen"]+=1

class SerializedStage(BlockStage):
    def __init__(self,wire,mode,seed,path):
        super().__init__(wire,mode,seed)
        self.proofs={}
        self.ledger=SerializedLedger(mode,seed,self.graph,self.records,self.send,path,self.proofs,wire.stats)
    def send(self,s,d,raw):
        assert self.graph.has_edge(s,d)
        self.ledger.block_messages+=1
        self.wire.submit_block(s,d,raw)
    def observe(self,n,local):
        from run_h3_l2_integrated_i2c1 import i1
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
                request=next(body for body in local.store.get(ref) if i1.batch.verify(body)==r)
                hold=local.find_cert(r["source"],j,"hold")
                debit=local.find_cert(r["source"],j,"debit")
                assert hold is not None and debit is not None
                assert all(local.v.valid_decision(x) for x in (hold,debit,c))
                self.proofs[j]=dict(request=request,hold=hold,debit=debit,credit=c)
                self.records[j]=(t,r["source"],r["destination"],r["amount"],r["fee"],r["ops"],n,cr)
                self.admit_refs[j]=cr
                self.admit_pending.remove(j)
                self.ledger.settled(j,t)
            self.cpu.add(n,"block_admit",ADMIT,admit)

    def receive_bytes(self,n,raw):
        self.ledger.receive_bytes(n,raw,self.wire.now*SUBTICKS)
    def report(self,order,ok,t,cpu):
        c=self.ledger
        c.audit_durable(ok)
        m=super().report(order,ok,t,cpu)
        assert self.wire.stats["serialized_local_accept"]==N*len(c.payloads)
        assert self.wire.stats["serialized_negative_reject"]==3*len(c.payloads)
        assert self.wire.stats["serialized_duplicate_reject"]==len(c.payloads)
        assert self.wire.stats["serialized_durable_reopen"]==N
        assert self.wire.stats["serialized_fragment_receive"]==c.block_messages
        assert self.wire.stats["serialized_missing_parent_control"]==len(c.payloads)
        m.update(serialized_wire_origin_bytes=c.actual_bytes,serialized_payload_bytes=sum(map(len,c.payloads.values())))
        return m
    def close(self):self.ledger.close()
