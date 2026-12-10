"""T05 integrated funding-certificate pilot, fixed trusted per-wallet owners.
Durable per-node SQLite vote and decision logs; authenticated simulated messages
(HMAC test keys), no leader election, no replicated balance state or BFT claim.
"""
import hashlib,hmac,sqlite3,tempfile
from pathlib import Path
from collections import Counter,defaultdict

SRC_REQ=10;SRC_VOTE=20;PROOF=30;DST_REQ=40;DST_VOTE=50;ACK=60

class QuorumPilot:
    def __init__(self,seed,groups,region,txs,dests,send,debit,credit,reject,duplicate=False):
        self.groups=groups;self.region=region;self.txs=txs;self.dests=dests
        self.send=send;self.debit=debit;self.credit=credit;self.reject=reject
        self.duplicate=duplicate;self.seed=seed;self.stats=Counter()
        self.pending={};self.source={};self.dest={};self.cert={};self.arrived=set();self.acked=set()
        self.inflight=0;self.peak=0;self.sent_once=set()
        self.tmp=tempfile.TemporaryDirectory()
        self.db={}
        for n in range(len(region)):
            db=sqlite3.connect(Path(self.tmp.name)/f"node{n}.db")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE journal (tx INTEGER,stage TEXT,payload BLOB,PRIMARY KEY(tx,stage))")
            self.db[n]=db
        self.keys=[hashlib.sha256(f"experimental:{seed}:{n}".encode()).digest() for n in range(len(region))]
    def members(self,owner):
        group=self.groups[self.region[owner]]
        i=group.index(owner)
        return tuple(group[(i+k)%len(group)] for k in range(3))
    def record(self,n,j,stage,data):
        db=self.db[n]
        with db:
            prior=db.execute("SELECT payload FROM journal WHERE tx=? AND stage=?",(j,stage)).fetchone()
            if prior is not None:
                assert prior[0]==data
                self.stats["durable_duplicates"]+=1
                return False
            db.execute("INSERT INTO journal VALUES(?,?,?)",(j,stage,data))
        self.stats["durable_writes"]+=1
        return True
    def payload(self,j,ok):
        return repr((j,self.txs[j],self.dests[j],bool(ok))).encode()
    def sign(self,n,stage,data):
        return hmac.digest(self.keys[n],stage.encode()+b":"+data,"sha256")
    def verify(self,n,stage,data,sig):
        return hmac.compare_digest(self.sign(n,stage,data),sig)
    def receiver(self,j,phase):
        s,d=self.dests[j]
        if SRC_REQ<=phase<SRC_REQ+3:return self.members(s)[phase-SRC_REQ]
        if SRC_VOTE<=phase<SRC_VOTE+3:return s
        if phase==PROOF:return d
        if DST_REQ<=phase<DST_REQ+3:return self.members(d)[phase-DST_REQ]
        if DST_VOTE<=phase<DST_VOTE+3:return d
        if phase==ACK:return s
        raise AssertionError(phase)
    def emit(self,s,d,j,phase):
        self.stats["protocol_messages"]+=1
        self.send(s,d,j,phase)
        # Identical logical packet copy; deterministic, no random loss or retry.
        key=j,phase
        if self.duplicate and key not in self.sent_once and (j*17+phase*13+self.seed)%19==0:
            self.sent_once.add(key);self.stats["injected_duplicates"]+=1
            self.stats["protocol_messages"]+=1;self.send(s,d,j,phase)
    def begin(self,j,ok):
        if j in self.pending:return
        self.pending[j]=bool(ok);self.source[j]={};self.dest[j]={}
        s,d=self.dests[j]
        data=self.payload(j,ok)
        self.record(s,j,"request",data)
        for i,n in enumerate(self.members(s)):self.emit(s,n,j,SRC_REQ+i)
    def step(self,j,phase):
        s,d=self.dests[j];ok=self.pending[j];data=self.payload(j,ok)
        sm=self.members(s);dm=self.members(d)
        if SRC_REQ<=phase<SRC_REQ+3:
            i=phase-SRC_REQ;n=sm[i]
            self.record(n,j,"source_vote",data)
            # The simulated wire vote is derived from the durable record.
            self.emit(n,s,j,SRC_VOTE+i)
        elif SRC_VOTE<=phase<SRC_VOTE+3:
            i=phase-SRC_VOTE;n=sm[i]
            persisted=self.db[n].execute("SELECT payload FROM journal WHERE tx=? AND stage='source_vote'",(j,)).fetchone()
            assert persisted and persisted[0]==data
            sig=self.sign(n,"source",persisted[0]);assert self.verify(n,"source",data,sig)
            self.source[j][n]=sig
            if len(self.source[j])>=2 and j not in self.cert:
                certificate=tuple(sorted(self.source[j].items()))
                assert len(certificate)==2
                self.cert[j]=certificate
                self.record(s,j,"source_decision",data+b"".join(sig for _,sig in certificate))
                self.stats["source_quorums"]+=1
                if ok:
                    self.debit(j)
                    self.inflight+=self.txs[j][3];self.peak=max(self.peak,self.inflight)
                    self.emit(s,d,j,PROOF)
                else:
                    self.reject(j);self.acked.add(j);self.stats["rejected"]+=1
        elif phase==PROOF:
            certificate=self.cert[j]
            assert ok and len({n for n,_ in certificate})>=2
            assert all(n in sm and self.verify(n,"source",data,sig) for n,sig in certificate)
            if j in self.arrived:
                self.stats["duplicate_proofs"]+=1;return
            self.arrived.add(j)
            self.record(d,j,"proof",data+b"".join(sig for _,sig in certificate))
            for i,n in enumerate(dm):self.emit(d,n,j,DST_REQ+i)
        elif DST_REQ<=phase<DST_REQ+3:
            i=phase-DST_REQ;n=dm[i]
            certificate=self.cert[j]
            assert ok and len(certificate)>=2 and all(self.verify(k,"source",data,sig) and k in sm for k,sig in certificate)
            self.record(n,j,"destination_vote",data)
            self.emit(n,d,j,DST_VOTE+i)
        elif DST_VOTE<=phase<DST_VOTE+3:
            i=phase-DST_VOTE;n=dm[i]
            persisted=self.db[n].execute("SELECT payload FROM journal WHERE tx=? AND stage='destination_vote'",(j,)).fetchone()
            assert persisted and persisted[0]==data
            sig=self.sign(n,"destination",data);assert self.verify(n,"destination",data,sig)
            self.dest[j][n]=sig
            if len(self.dest[j])>=2 and self.record(d,j,"credit",data):
                self.stats["destination_quorums"]+=1
                self.credit(j)
                self.inflight-=self.txs[j][3];assert self.inflight>=0
                self.emit(d,s,j,ACK)
        elif phase==ACK:
            assert ok
            if self.record(s,j,"ack",data):
                self.acked.add(j);self.stats["acknowledged"]+=1
        else:raise AssertionError(phase)
    def report(self):
        assert self.inflight==0 and set(self.pending)==self.acked
        assert self.stats["source_quorums"]==len(self.pending)
        assert self.stats["destination_quorums"]==self.stats["acknowledged"]
        result={k:self.stats[k] for k in ("protocol_messages","durable_writes","durable_duplicates","source_quorums","destination_quorums","acknowledged","rejected","injected_duplicates","duplicate_proofs")}
        result["peak_inflight_units"]=self.peak
        for db in self.db.values():db.close()
        self.tmp.cleanup()
        return result
