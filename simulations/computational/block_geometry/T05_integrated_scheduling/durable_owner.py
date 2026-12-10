"""T05 persistent owner-wallet pilot: atomic local journal/hold/posting/outbox.
This is not replicated account consensus or full process/network recovery.
The inherited M1 event loop keeps scheduling and quorum collection in memory.
"""
import sqlite3
from pathlib import Path
from collections import Counter
from quorum_pilot import QuorumPilot,PROOF,ACK

class InjectedRollback(Exception):pass

class DurablePilot(QuorumPilot):
    def __init__(self,*args,initial,owners,snapshot,recover=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.initial=tuple(initial);self.owners=tuple(owners)
        self.snapshot=snapshot;self.recover=recover
        self.persistence=Counter()
        self.tested=set()
        self.cache_debit=self.debit;self.cache_credit=self.credit
        self.debit=self.project_debit;self.credit=self.project_credit
        for n,db in self.db.items():
            db.executescript("""
            CREATE TABLE wallet(w INTEGER PRIMARY KEY, balance INTEGER NOT NULL CHECK(balance>=0));
            CREATE TABLE holds(tx INTEGER PRIMARY KEY,w INTEGER NOT NULL,amount INTEGER NOT NULL CHECK(amount>0));
            CREATE TABLE totals(id INTEGER PRIMARY KEY CHECK(id=1),fee INTEGER NOT NULL,ops INTEGER NOT NULL);
            INSERT INTO totals VALUES(1,0,0);
            CREATE TABLE posting(tx INTEGER,leg TEXT,w INTEGER,delta INTEGER,fee INTEGER,ops INTEGER,
                PRIMARY KEY(tx,leg));
            CREATE TABLE outbox(tx INTEGER,phase INTEGER,payload BLOB NOT NULL,PRIMARY KEY(tx,phase));
            """)
            with db:
                db.executemany("INSERT INTO wallet VALUES(?,?)",[(w,v) for w,v in enumerate(initial) if owners[w]==n])
    def balance(self,w):
        row=self.db[self.owners[w]].execute("SELECT balance FROM wallet WHERE w=?",(w,)).fetchone()
        assert row is not None
        return row[0]
    def persist_hold(self,j,w,amount):
        db=self.db[self.owners[w]]
        with db:
            prior=db.execute("SELECT w,amount FROM holds WHERE tx=?",(j,)).fetchone()
            if prior is not None:
                assert prior==(w,amount);return
            held=db.execute("SELECT coalesce(sum(amount),0) FROM holds WHERE w=?",(w,)).fetchone()[0]
            assert self.balance(w)>=held+amount
            db.execute("INSERT INTO holds VALUES(?,?,?)",(j,w,amount))
        self.persistence["durable_holds"]+=1
    def reopen(self,n):
        path=Path(self.tmp.name)/f"node{n}.db"
        self.db[n].close()
        db=sqlite3.connect(path)
        db.execute("PRAGMA synchronous=FULL")
        assert db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
        self.db[n]=db;self.persistence["db_reopens"]+=1
    def project_debit(self,j):
        self.cache_debit(j)
        w=self.txs[j][1]
        assert self.snapshot()[0][w]==self.balance(w)
        self.persistence["projection_checks"]+=1
    def project_credit(self,j):
        self.cache_credit(j)
        w=self.txs[j][2]
        assert self.snapshot()[0][w]==self.balance(w)
        self.persistence["projection_checks"]+=1
    def atomic_post(self,n,j,stage,data,fail=False):
        db=self.db[n]
        _,s,d,a,f,u,_=self.txs[j]
        debit=stage=="source_decision"
        w=s if debit else d
        leg="debit" if debit else "credit"
        assert n==self.owners[w]
        delta=-(a+f+u) if debit else a
        fee,ops=(f,u) if debit else (0,0)
        phase=PROOF if debit else ACK
        payload=data[-68:] if debit else self.sign(n,"ack",data)
        with db:
            prior=db.execute("SELECT payload FROM journal WHERE tx=? AND stage=?",(j,stage)).fetchone()
            if prior is not None:
                assert prior[0]==data
                assert db.execute("SELECT w,delta,fee,ops FROM posting WHERE tx=? AND leg=?",(j,leg)).fetchone()==(w,delta,fee,ops)
                assert db.execute("SELECT payload FROM outbox WHERE tx=? AND phase=?",(j,phase)).fetchone()==(payload,)
                return False
            if debit:
                assert db.execute("SELECT w,amount FROM holds WHERE tx=?",(j,)).fetchone()==(w,-delta)
                assert self.balance(w)>=-delta
                db.execute("DELETE FROM holds WHERE tx=?",(j,))
            db.execute("UPDATE wallet SET balance=balance+? WHERE w=?",(delta,w))
            assert self.balance(w)>=0
            db.execute("UPDATE totals SET fee=fee+?,ops=ops+? WHERE id=1",(fee,ops))
            db.execute("INSERT INTO journal VALUES(?,?,?)",(j,stage,data))
            db.execute("INSERT INTO posting VALUES(?,?,?,?,?,?)",(j,leg,w,delta,fee,ops))
            db.execute("INSERT INTO outbox VALUES(?,?,?)",(j,phase,payload))
            if fail:raise InjectedRollback()
        return True
    def record(self,n,j,stage,data):
        if stage not in ("source_decision","credit") or not self.pending[j]:
            return super().record(n,j,stage,data)
        db=self.db[n]
        w=self.txs[j][1 if stage=="source_decision" else 2]
        prior=self.balance(w)
        key=(j,stage)
        inject=self.recover and key not in self.tested and (j*17+n*7+(0 if stage=="source_decision" else 5)+self.seed)%23==0
        if inject:
            self.tested.add(key)
            # Failure before commit. All rows and the wallet update roll back
            # together; reopen and execute the same certified operation.
            try:self.atomic_post(n,j,stage,data,fail=True)
            except InjectedRollback:
                self.persistence["rolled_back"]+=1
                self.reopen(n)
                assert self.balance(w)==prior
                assert self.db[n].execute("SELECT 1 FROM journal WHERE tx=? AND stage=?",(j,stage)).fetchone() is None
            else:raise AssertionError("injection did not roll back")
        changed=self.atomic_post(n,j,stage,data)
        if not changed:
            self.stats["durable_duplicates"]+=1
            return False
        self.stats["durable_writes"]+=1
        self.persistence["atomic_postings"]+=1
        if inject:
            # Failure boundary after commit, before volatile projection.
            # Replay from reopened store must NOT reapply the debit or credit.
            committed=self.balance(w)
            self.reopen(n)
            assert not self.atomic_post(n,j,stage,data)
            assert self.balance(w)==committed
            self.persistence["postcommit_replays"]+=1
        return True
    def report(self):
        bal,fee,ops=self.snapshot()
        reconstructed=list(self.initial);f=u=debits=credits=outboxes=0
        for n,db in self.db.items():
            for w,b in db.execute("SELECT w,balance FROM wallet"):
                assert self.owners[w]==n and b==bal[w]
            assert db.execute("SELECT count(*) FROM holds").fetchone()[0]==0
            nf,nu=db.execute("SELECT fee,ops FROM totals WHERE id=1").fetchone()
            f+=nf;u+=nu
            for j,leg,w,delta,pf,pu in db.execute("SELECT tx,leg,w,delta,fee,ops FROM posting"):
                reconstructed[w]+=delta
                assert self.owners[w]==n
                if leg=="debit":
                    debits+=1;assert db.execute("SELECT 1 FROM journal WHERE tx=? AND stage='source_decision'",(j,)).fetchone()
                else:
                    credits+=1;assert leg=="credit" and db.execute("SELECT 1 FROM journal WHERE tx=? AND stage='credit'",(j,)).fetchone()
            for j,phase,payload in db.execute("SELECT tx,phase,payload FROM outbox"):
                assert self.wire[j,phase]==payload
                outboxes+=1
        assert reconstructed==list(bal) and (f,u)==(fee,ops)
        assert debits==credits==self.stats["destination_quorums"]
        assert outboxes==2*debits==self.persistence["atomic_postings"]
        assert self.persistence["durable_holds"]==debits
        assert self.persistence["projection_checks"]==outboxes
        assert self.persistence["rolled_back"]==self.persistence["postcommit_replays"]
        result={k:self.persistence[k] for k in ("durable_holds","atomic_postings","rolled_back","postcommit_replays","db_reopens","projection_checks")}
        result.update(durable_balance_match=True,outbox_rows=outboxes)
        result.update(super().report())
        return result
