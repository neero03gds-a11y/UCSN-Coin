"""H1/H2: local protocol cache replay and persistent transport outbox.
Fixed owner, simulated actor outages; no coordinator takeover or BFT.
Transport receipts are ordinary messages on the shared M1 network.
"""
import heapq
from collections import Counter
from durable_owner import DurablePilot
from quorum_pilot import SRC_REQ,SRC_VOTE,PROOF,DST_REQ,DST_VOTE,ACK

RECEIPT=100

class RecoveryPilot(DurablePilot):
    def __init__(self,*args,clock,restore,mode,**kw):
        super().__init__(*args,**kw)
        self.clock=clock;self.restore=restore;self.mode=mode
        self.recovery=Counter();self.timer=[];self.offline={}
        self.started_keys=set()
        for db in self.db.values():
            db.executescript("""
            CREATE TABLE transport(tx INTEGER,phase INTEGER,src INTEGER,dst INTEGER,
              payload BLOB NOT NULL,acked INTEGER NOT NULL DEFAULT 0,
              attempt INTEGER NOT NULL DEFAULT 0,due INTEGER NOT NULL DEFAULT 0,
              PRIMARY KEY(tx,phase));
            CREATE TABLE inbox(tx INTEGER,phase INTEGER,payload BLOB NOT NULL,PRIMARY KEY(tx,phase));
            """)
    def sender(self,j,phase):
        s,d=self.dests[j]
        if SRC_REQ<=phase<SRC_REQ+3:return s
        if SRC_VOTE<=phase<SRC_VOTE+3:return self.members(s)[phase-SRC_VOTE]
        if phase==PROOF:return s
        if DST_REQ<=phase<DST_REQ+3:return d
        if DST_VOTE<=phase<DST_VOTE+3:return self.members(d)[phase-DST_VOTE]
        if phase==ACK:return d
        raise AssertionError(phase)
    def receiver(self,j,phase):
        if phase>=RECEIPT:return self.sender(j,phase-RECEIPT)
        return super().receiver(j,phase)
    def payload_receipt(self,j,phase,payload):
        n=super().receiver(j,phase)
        return self.sign(n,"transport-receipt",str((j,phase)).encode()+payload)
    def emit(self,s,d,j,phase,payload):
        assert self.sender(j,phase)==s and self.receiver(j,phase)==d
        db=self.db[s];now=self.clock()
        with db:
            prior=db.execute("SELECT dst,payload FROM transport WHERE tx=? AND phase=?",(j,phase)).fetchone()
            if prior is not None:
                assert prior==(d,payload)
                return
            db.execute("INSERT INTO transport VALUES(?,?,?,?,?,0,0,?)",(j,phase,s,d,payload,now))
        self.recovery["transport_rows"]+=1
        self.transmit(s,j,phase)
    def transmit(self,s,j,phase):
        db=self.db[s];now=self.clock()
        d,payload,acked,attempt=db.execute("SELECT dst,payload,acked,attempt FROM transport WHERE tx=? AND phase=?",(j,phase)).fetchone()
        if acked:return
        attempt+=1
        due=now+min(4000,200*(2**min(attempt-1,4)))
        with db:db.execute("UPDATE transport SET attempt=?,due=? WHERE tx=? AND phase=?",(attempt,due,j,phase))
        if self.mode==2:heapq.heappush(self.timer,(due,s,j,phase,attempt))
        if attempt>1:self.recovery["retry_messages"]+=1
        if self.mode==2 and attempt==1 and s!=d and (j*17+phase*13+self.seed)%97==0:
            self.recovery["dropped_sends"]+=1;return
        super().emit(s,d,j,phase,payload)
    def receipt(self,j,phase,payload):
        s=self.sender(j,phase);d=super().receiver(j,phase)
        receipt=self.payload_receipt(j,phase,payload)
        if self.mode==2:
            # One injected loss for a subset of transport receipts.
            key=j,phase
            if key not in self.started_keys and s!=d and (j*19+phase*11+self.seed)%113==0:
                self.started_keys.add(key);self.recovery["dropped_receipts"]+=1;return
        self.recovery["receipt_messages"]+=1
        super().emit(d,s,j,phase+RECEIPT,receipt)
    def step(self,j,phase):
        n=self.receiver(j,phase)
        if self.mode==2 and self.clock()<self.offline.get(n,0):
            self.recovery["offline_deliveries"]+=1;return
        if phase>=RECEIPT:
            original=phase-RECEIPT
            db=self.db[n]
            payload,acked=db.execute("SELECT payload,acked FROM transport WHERE tx=? AND phase=?",(j,original)).fetchone()
            assert self.wire[j,phase]==self.payload_receipt(j,original,payload)
            if not acked:
                with db:db.execute("UPDATE transport SET acked=1 WHERE tx=? AND phase=?",(j,original))
                self.recovery["transport_acked"]+=1
            return
        wire=self.wire[j,phase]
        db=self.db[n]
        prior=db.execute("SELECT payload FROM inbox WHERE tx=? AND phase=?",(j,phase)).fetchone()
        if prior is not None:
            assert prior[0]==wire
            self.recovery["duplicate_deliveries"]+=1
        else:
            # Actor outages are injected only between events. This inbox row
            # is not atomic with the entire multi-step handler.
            super().step(j,phase)
            with db:db.execute("INSERT INTO inbox VALUES(?,?,?)",(j,phase,wire))
        self.receipt(j,phase,wire)
    def rebuild(self,n):
        db=self.db[n]
        wallet=db.execute("SELECT w,balance FROM wallet ORDER BY w").fetchall()
        holds=db.execute("SELECT tx,w,amount FROM holds ORDER BY tx").fetchall()
        self.restore(n,wallet,holds)
        # Discover relevant transaction IDs from local persistent request,
        # proof and inbox records, not from an old volatile transaction list.
        rows=db.execute("SELECT tx,stage,payload FROM journal ORDER BY tx,stage").fetchall()
        requests={j:p for j,st,p in rows if st=="request"}
        decisions={j:p for j,st,p in rows if st=="source_decision"}
        proofs={j:p for j,st,p in rows if st=="proof"}
        credits={j for j,st,p in rows if st=="credit"}
        acks={j for j,st,p in rows if st=="ack"}
        inbox=db.execute("SELECT tx,phase,payload FROM inbox ORDER BY tx,phase").fetchall()
        for j in requests:
            assert self.dests[j][0]==n
            old=self.pending.pop(j)
            self.source.pop(j,None);self.cert.pop(j,None);self.acked.discard(j)
            data=requests[j]
            ok=data==self.payload(j,True)
            assert data==self.payload(j,ok) and old==ok
            self.pending[j]=ok;self.source[j]={}
            if j in decisions:
                cert=self.decode_cert(decisions[j][-68:],self.members(n),data)
                self.cert[j]=cert
                if not ok or j in acks:self.acked.add(j)
        for j in proofs:
            assert self.dests[j][1]==n
            self.arrived.discard(j);self.dest.pop(j,None)
            self.arrived.add(j);self.dest[j]={}
        for j,phase,wire in inbox:
            if SRC_VOTE<=phase<SRC_VOTE+3:
                assert j in requests
                self.source[j][self.members(n)[phase-SRC_VOTE]]=wire
            elif DST_VOTE<=phase<DST_VOTE+3:
                assert j in proofs
                self.dest[j][self.members(n)[phase-DST_VOTE]]=wire
        for j in credits:assert j in proofs and len(self.dest[j])>=2
        # Discard this actor's timer cache and reconstruct retry deadlines
        # from persisted transport rows. Other actors and in-flight packets
        # are unaffected. The test clock survives the modeled restart.
        self.timer=[x for x in self.timer if x[1]!=n]
        heapq.heapify(self.timer)
        for j,phase,payload,acked,attempt,due in db.execute("SELECT tx,phase,payload,acked,attempt,due FROM transport"):
            self.wire.pop((j,phase),None);self.wire[j,phase]=payload
            if self.mode==2 and not acked:
                heapq.heappush(self.timer,(due,n,j,phase,attempt))
                self.recovery["restored_timers"]+=1
        self.recovery["restored_requests"]+=len(requests)
        self.recovery["restored_proofs"]+=len(proofs)
        self.recovery["restored_wallets"]+=len(wallet)
        self.recovery["restored_holds"]+=len(holds)
    def tick(self,t):
        # Restart selected protocol actors; network forwarding and block
        # construction continue, so this is not a full physical-node outage.
        if t in (40,100,160,300,600):
            n=(self.seed+t//20*7)%len(self.region)
            self.reopen(n);self.rebuild(n)
            self.recovery["actor_restarts"]+=1
            if self.mode==2:self.offline[n]=t+12
        if self.mode!=2:return
        # Bound retry bursts to four retransmissions per model tick.
        # Receipts and retries both use normal network and CPU accounting.
        sent=0
        while self.timer and self.timer[0][0]<=t and sent<4:
            due,s,j,phase,attempt=heapq.heappop(self.timer)
            row=self.db[s].execute("SELECT acked,attempt FROM transport WHERE tx=? AND phase=?",(j,phase)).fetchone()
            if row!=(0,attempt):continue
            if t<self.offline.get(s,0):
                heapq.heappush(self.timer,(self.offline[s],s,j,phase,attempt));continue
            self.transmit(s,j,phase);sent+=1
    def ready_to_finish(self):
        return self.recovery["transport_rows"]==self.recovery["transport_acked"]
    def report(self):
        assert self.ready_to_finish()
        for db in self.db.values():assert db.execute("SELECT count(*) FROM transport WHERE acked=0").fetchone()[0]==0
        result={k:self.recovery[k] for k in ("transport_rows","transport_acked","receipt_messages","retry_messages","dropped_sends","dropped_receipts","offline_deliveries","duplicate_deliveries","actor_restarts","restored_requests","restored_proofs","restored_wallets","restored_holds","restored_timers")}
        result.update(super().report())
        return result
