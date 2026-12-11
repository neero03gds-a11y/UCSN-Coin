"""H3.3a: actual H3 envelopes on the existing M1 send/receive/CPU path.

One independent diagnostic transfer alongside the original workload.
It is intentionally NOT authorization of the original engine transactions.
All proof/replica work runs in explicit scheduled receiver/pump jobs.
Test wallets are outside the workload supply, checked separately.
"""
import hashlib
import tempfile
from pathlib import Path
from h3_wallet_replica import WalletReplica
from h3_message_adapter import Endpoint,fragment
from h3_transfer_proofs import ProofVerifier,request_proof,certificate_proof
from h3_transfer_bridge import TransferBridge,BoundedAssembly

PHASE=900
PUMP=108
RECEIVE=109

class SharedProbe:
    def __init__(self,groups,send,submit,first_id):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.members={1000000:tuple(groups[0][:3]),1000001:tuple(groups[-1][:3])}
        self.source,self.destination=self.members
        self.leaders={w:ns[0] for w,ns in self.members.items()}
        self.keys={n:("h3-m1-probe:"+str(n)).encode() for ns in self.members.values() for n in ns}
        self.owner_keys={w:("probe-owner:"+str(w)).encode() for w in self.members}
        self.v=ProofVerifier(self.members,self.keys,self.owner_keys,
                             lambda r:(r["fee"],r["ops"])==(1,1))
        self.e={};self.bridges={};self.assembly={};self.wallet={}
        for w,ns in self.members.items():
            for n in ns:
                self.wallet[n]=w
                r=WalletReplica(n,self.path/f"r{n}.db",w,100 if w==self.source else 0,ns,self.keys,self.v)
                self.e[n]=Endpoint(r,self.path/f"e{n}.db")
                self.bridges[n]=TransferBridge(r,self.path/f"b{n}.db",self.v,ttl=2000)
                self.assembly[n]=BoundedAssembly(ttl=2000)
        self.req=dict(tx=0,source=self.source,destination=self.destination,amount=10,fee=1,ops=1)
        self.send=send;self.submit=submit;self.seq=first_id
        self.frames={};self.flight=set();self.scheduled=set();self.finished=set()
        self.round={};self.pump_count=0;self.received=0;self.sent=0;self.remote=0
        self.wire_bytes=0;self.max_frame=0;self.local=0;self.complete_at=None
        self.suppressed=0;self.duplicates=0
    def emit(self,p):
        s,d=p["src"],p["dst"]
        assert s in self.e and d in self.e
        for f in fragment(p):
            assert 0<len(f)<=1000
            key=(s,d,hashlib.sha256(f).digest())
            # Transport-local outstanding window: do not grow the send queue
            # with identical copies while a frame is already in transit/CPU.
            if key in self.flight:
                self.suppressed+=1
                continue
            j=self.seq;self.seq+=1
            self.frames[j]=(d,f,key);self.flight.add(key)
            self.sent+=1;self.remote+=s!=d;self.local+=s==d
            self.wire_bytes+=len(f);self.max_frame=max(self.max_frame,len(f))
            self.send(s,d,j,PHASE)
    def target(self,j):
        return self.frames[j][0]
    def receive(self,j,t):
        n,f,key=self.frames.pop(j)
        self.flight.remove(key);self.received+=1
        p=self.assembly[n].feed(f,t)
        if p is None:return
        replies=self.bridges[n].receive(p) if "source_wallet" in p else self.e[n].receive(p)
        for q in replies:self.emit(q)
    def start(self,n,c):
        e=self.e[n];s=e.r.state()["height"]+1
        b=e.start(s,c)
        self.round[n]=(s,b)
    def tick(self,t,charge):
        if self.ready():
            if self.complete_at is None:self.complete_at=t
            return
        if t%40:return
        for n in sorted(self.e):
            if n not in self.scheduled and n not in self.finished:
                self.scheduled.add(n);self.submit(n,n,PUMP,charge)
    def pump(self,n,t):
        self.scheduled.remove(n);self.pump_count+=1
        e=self.e[n];r=e.r;bri=self.bridges[n];w=self.wallet[n]
        bri.discover()
        # A local round must finish and acknowledge every member before
        # opening another slot in this no-fault diagnostic. No remote reads.
        active=False
        if n in self.round:
            s,b=self.round[n]
            pending=e.pending(s,b)
            for p in pending:self.emit(p)
            active=e.load(s,b)["phase"]!="done" or bool(pending)
        height=r.state()["height"]
        if n==self.leaders[w]:
            if not active:
                if w==self.source and height<2:
                    kind="hold" if height==0 else "debit"
                    proof=(request_proof(self.owner_keys[w],self.req) if height==0
                           else certificate_proof(1,r.certificate(1)))
                    self.start(n,dict(wallet=w,tx=0,kind=kind,amount=10,fee=1,ops=1,
                                      prev=r.state()["root"],proof=proof))
                    s,b=self.round[n]
                    for p in e.pending(s,b):self.emit(p)
                    return
                if w==self.destination and height==0:
                    c=bri.pending_credit()
                    if c is not None:
                        self.start(n,c)
                        s,b=self.round[n]
                        for p in e.pending(s,b):self.emit(p)
                    return
            if w==self.source and height==2:
                for p in bri.pending_offers():self.emit(p)
                pending=bri.db.execute("SELECT COUNT(*) FROM outgoing WHERE receipt IS NULL").fetchone()[0]
                if not active and not pending:self.finished.add(n)
            elif w==self.destination and height==1 and not active:self.finished.add(n)
        elif height==(2 if w==self.source else 1):
            self.finished.add(n)
    def ready(self):
        return len(self.finished)==len(self.e) and not self.frames and not self.scheduled
    def report(self):
        assert self.ready() and self.sent==self.received
        for w,ns in self.members.items():
            states=[self.e[n].r.state() for n in ns]
            assert all(x==states[0] for x in states)
            assert states[0]["height"]==(2 if w==self.source else 1)
        src=self.e[self.leaders[self.source]].r.state()
        dst=self.e[self.leaders[self.destination]].r.state()
        assert (src["balance"],dst["balance"],src["fee"],src["ops"])==(88,10,1,1)
        assert not src["holds"] and dst["credits"]=={"0":10}
        assert self.remote+self.local==self.sent
        row=dict(h3_probe_frames=self.sent,h3_probe_remote_frames=self.remote,
                 h3_probe_local_frames=self.local,h3_probe_bytes=self.wire_bytes,
                 h3_probe_max_frame=self.max_frame,h3_probe_pumps=self.pump_count,
                 h3_probe_suppressed=self.suppressed,h3_probe_complete_tick=self.complete_at,
                 h3_probe_conserved=True,h3_probe_source=src["balance"],h3_probe_destination=dst["balance"])
        for n in self.e:
            self.bridges[n].close();self.e[n].close();self.e[n].r.close()
        self.tmp.cleanup()
        return row
