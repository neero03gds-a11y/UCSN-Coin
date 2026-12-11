"""H3.3b.2: shared M1 workload adapter for certified wallet slots (H0).
Only causal admission/settlement gates come from the engine. Genesis and
immutable request/fee fixtures are trusted simulation inputs, not an oracle.
No separate probe funds, no legacy owner authorization, no fault takeover.
"""
import hashlib
import tempfile
from pathlib import Path
from collections import Counter
from h3_wallet_replica import WalletReplica
from h3_message_adapter import Endpoint,fragment
from h3_transfer_proofs import ProofVerifier,request_proof
from h3_transfer_bridge import TransferBridge,BoundedAssembly
from h3_wallet_scheduler import WalletScheduler

PHASE=900
PUMP=108
RECEIVE=109

class SharedWallets:
    def __init__(self,initial,owners,groups,regions,txs,send,submit,
                 may_reject,authorize,debit,finish,snapshot):
        self.initial=initial[:];self.txs=txs;self.send=send;self.submit=submit
        self.may_reject=may_reject;self.authorize=authorize;self.debit=debit
        self.finish=finish;self.snapshot=snapshot
        self.tmp=tempfile.TemporaryDirectory();path=Path(self.tmp.name)
        touched=sorted({w for row in txs for w in row[1:3]})
        self.members={}
        for w in touched:
            n=owners[w];ns=list(groups[regions[n]]);i=ns.index(n)
            self.members[w]=tuple(ns[(i+k)%len(ns)] for k in range(3))
        keys={n:f"h3-m1-node-{n}".encode() for ns in self.members.values() for n in ns}
        owner_keys={w:f"h3-m1-owner-{w}".encode() for w in touched}
        self.owner_keys=owner_keys
        # The input workload specifies the tariff class and dynamic ops fee.
        # Validate exact immutable request terms, including zero system fees.
        def fee_policy(r):
            j=r["tx"]
            return 0<=j<len(txs) and tuple(r[k] for k in
                ("source","destination","amount","fee","ops"))==tuple(txs[j][1:6])
        self.v=ProofVerifier(self.members,keys,owner_keys,fee_policy)
        self.e={};self.b={};self.a={};self.s={}
        for w,ns in self.members.items():
            for n in ns:
                k=(w,n);r=WalletReplica(n,path/f"r{w}-{n}",w,initial[w],ns,keys,self.v)
                self.e[k]=Endpoint(r,path/f"e{w}-{n}")
                self.b[k]=TransferBridge(r,path/f"b{w}-{n}",self.v,ttl=2000)
                self.a[k]=BoundedAssembly(ttl=2000)
            k=(w,ns[0])
            self.s[w]=WalletScheduler(self.e[k],self.b[k],
                         lambda kind,j,proof,w=w:self.notify(w,kind,j,proof))
        self.frames={};self.flight=set();self.seq=len(txs)
        self.active=set();self.scheduled=set()
        self.pending={};self.decisions={};self.events=Counter()
        self.stats=Counter();self.inflight=0;self.peak=0;self.pumps=0
        self.max_frame=0;self.received=0;self.suppressed=0
        self.remote_bytes=0;self.local_bytes=0
    def admit(self,j):
        _,w,d,a,f,u,_=self.txs[j]
        r=dict(tx=j,source=w,destination=d,amount=a,fee=f,ops=u)
        self.s[w].admit(request_proof(self.owner_keys[w],r),self.may_reject(j))
        self.active.add(w)
    def begin(self,j,ok):
        assert j not in self.pending and j in self.decisions
        assert self.decisions[j][0]==ok
        self.pending[j]=ok
        if ok:
            w=self.txs[j][1]
            self.s[w].settle(j,self.decisions[j][1])
            self.active.add(w)
        else:self.finish(j,False)
    def notify(self,w,kind,j,proof):
        c=self.v.certified(proof,kind)
        assert c is not None and self.v(c) and c["wallet"]==w and c["tx"]==j
        assert self.e[w,self.members[w][0]].r.certificate(
            self.s[w].r.state()["height"])[1]==c
        self.events[kind,j]+=1;assert self.events[kind,j]==1
        _,src,dst,a,f,u,_=self.txs[j]
        if kind in ("hold","reject"):
            assert w==src and j not in self.decisions
            ok=kind=="hold";self.decisions[j]=(ok,proof)
            self.stats["source_quorums"]+=1
            if not ok:self.stats["rejected"]+=1
            self.authorize(j,ok)
        elif kind=="debit":
            assert w==src and self.pending[j] and self.events["hold",j]==1
            self.inflight+=a;self.peak=max(self.peak,self.inflight)
            self.debit(j)
        else:
            assert kind=="credit" and w==dst and self.pending[j] and self.events["debit",j]==1
            self.inflight-=a;assert self.inflight>=0
            self.stats["destination_quorums"]+=1
            self.finish(j,True)
    def emit(self,p):
        w=p.get("destination_wallet",p.get("wallet"));s,d=p["src"],p["dst"]
        k=(w,d);assert k in self.e
        for f in fragment(p):
            assert 0<len(f)<=1000
            key=(s,k,hashlib.sha256(f).digest())
            if key in self.flight:
                self.suppressed+=1;continue
            j=self.seq;self.seq+=1
            self.frames[j]=(k,f,key);self.flight.add(key)
            self.stats["protocol_messages"]+=1
            self.stats["protocol_wire_bytes"]+=len(f)
            self.stats["remote_protocol_messages"]+=s!=d
            if s!=d:self.remote_bytes+=len(f)
            else:self.local_bytes+=len(f)
            self.max_frame=max(self.max_frame,len(f))
            self.send(s,d,j,PHASE)
    def target(self,j):return self.frames[j][0][1]
    def receive(self,j,t):
        k,f,key=self.frames.pop(j);self.flight.remove(key);self.received+=1
        p=self.a[k].feed(f,t)
        if p is None:return
        out=self.b[k].receive(p) if "source_wallet" in p else self.e[k].receive(p)
        if k[1]==self.members[k[0]][0]:self.active.add(k[0])
        for q in out:self.emit(q)
    def tick(self,t,charge):
        if t%40:return
        for w in sorted(self.active-self.scheduled):
            self.scheduled.add(w);self.submit(self.members[w][0],w,PUMP,charge)
    def pump(self,w,t):
        self.scheduled.remove(w);self.pumps+=1
        s=self.s[w]
        for j in list(s.auth):
            if self.may_reject(j):s.enable_reject(j)
        for p in s.poll():self.emit(p)
        if s.idle():self.active.discard(w)
    def ready_to_finish(self):
        return not self.frames and not self.scheduled and not self.active
    def report(self):
        assert self.ready_to_finish() and not self.inflight
        assert self.received==self.stats["protocol_messages"]
        bal,fee,ops,outcomes=self.snapshot()
        assert len(self.pending)==len(self.decisions)==len(self.txs)
        assert all(self.pending[j]==outcomes[j] for j in self.pending)
        expected_events=Counter();term={w:{} for w in self.members}
        credits={w:{} for w in self.members}
        for j,(_,w,d,a,f,u,_) in enumerate(self.txs):
            ok=outcomes[j];term[w][str(j)]="debit" if ok else "reject"
            expected_events["hold" if ok else "reject",j]=1
            if ok:
                expected_events["debit",j]=expected_events["credit",j]=1
                credits[d][str(j)]=a
        assert self.events==expected_events
        f=u=slots=acked=0
        for w,ns in self.members.items():
            states=[self.e[w,n].r.state() for n in ns];s=states[0]
            assert all(x==s for x in states)
            assert s["balance"]==bal[w] and not s["holds"]
            assert s["terminal"]==term[w] and s["credits"]==credits[w]
            assert s["height"]==len(term[w])+len(credits[w])+sum(x=="debit" for x in term[w].values())
            f+=s["fee"];u+=s["ops"];slots+=s["height"]
            b=self.b[w,ns[0]]
            b.discover()
            assert not b.pending_offers() and b.pending_credit() is None
            acked+=b.db.execute("SELECT COUNT(*) FROM outgoing WHERE receipt IS NOT NULL").fetchone()[0]
        assert all(bal[w]==a for w,a in enumerate(self.initial) if w not in self.members)
        assert (f,u)==(fee,ops) and sum(bal)+f+u==sum(self.initial)
        assert acked==sum(outcomes)==self.stats["destination_quorums"]
        assert slots==sum(self.events.values())
        self.stats["acknowledged"]=acked
        result={k:self.stats[k] for k in ("protocol_messages","protocol_wire_bytes",
            "remote_protocol_messages","source_quorums","destination_quorums",
            "acknowledged","rejected")}
        # Legacy owner-pilot counters do not apply to this new protocol.
        result.update(durable_balance_match=True,h3_workload=True,h3_pumps=self.pumps,
            h3_certified_slots=slots,h3_certified_postings=2*acked,h3_wallets=len(self.members),
            h3_replicas=len(self.e),h3_max_frame=self.max_frame,h3_received=self.received,
            h3_suppressed=self.suppressed,h3_remote_bytes=self.remote_bytes,
            h3_local_bytes=self.local_bytes,peak_inflight_units=self.peak)
        for k in self.e:
            self.b[k].close();self.e[k].close();self.e[k].r.close()
        self.tmp.cleanup()
        return result
