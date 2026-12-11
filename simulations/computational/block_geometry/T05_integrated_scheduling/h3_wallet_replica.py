"""H3 reusable per-wallet crash-fault replica state machine (research).

Transport-independent: each instance sees only its local SQLite database
and explicit authenticated messages. No global balance reads or coordinator
access to remote databases. Two of three equally weighted acceptors.
Not yet wired into the shared M1 scheduler or the cross-region proof format.
HMAC is a simulated authentication mechanism, not production key isolation.
"""
import hashlib
import hmac
import json
import sqlite3

def encode(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def decode(v):
    return json.loads(v)

def digest(v):
    return hashlib.sha256(encode(v)).hexdigest()

def initial_state(wallet,balance):
    assert type(wallet) is int and wallet>=0 and type(balance) is int and balance>=0
    return dict(wallet=wallet,height=0,root=digest(["h3-genesis",wallet,balance]),
                balance=balance,holds={},terminal={},credits={},fee=0,ops=0)

def transition(state,slot,cmd,authorize):
    """Pure local validity; caller supplies an explicit proof verifier.
    The verifier must not inspect another replica's mutable state.
    HOLD/REJECT require an authenticated request, CREDIT a source decision.
    DEBIT consumes the exact earlier reservation, never a fresh balance read.
    No timeout-based hold release or cross-region abort in this first slice.
    """
    if set(cmd)!={"wallet","tx","kind","amount","fee","ops","prev","proof"}:
        return None
    if cmd["wallet"]!=state["wallet"] or slot!=state["height"]+1 or cmd["prev"]!=state["root"]:
        return None
    if any(type(cmd[k]) is not int for k in ("wallet","tx","amount","fee","ops")):
        return None
    if cmd["tx"]<0 or cmd["amount"]<=0 or min(cmd["fee"],cmd["ops"])<0:
        return None
    if not isinstance(cmd["proof"],str):return None
    tx=str(cmd["tx"]);kind=cmd["kind"]
    if kind not in ("hold","reject","debit","credit"):return None
    amounts=[cmd[k] for k in ("amount","fee","ops")]
    total=sum(amounts)
    s=decode(encode(state))
    available=s["balance"]-sum(sum(v) for v in s["holds"].values())
    if kind in ("hold","reject"):
        if tx in s["holds"] or tx in s["terminal"] or not authorize(cmd):
            return None
        if kind=="hold":
            if available<total:return None
            s["holds"][tx]=amounts
        else:
            if available>=total:return None
            s["terminal"][tx]="reject"
    elif kind=="debit":
        if s["holds"].get(tx)!=amounts or tx in s["terminal"]:
            return None
        # The adapter is responsible for binding this phase to the certified
        # hold. Local state also independently checks exact reserved amounts.
        if not authorize(cmd):return None
        del s["holds"][tx];s["balance"]-=total
        s["fee"]+=cmd["fee"];s["ops"]+=cmd["ops"]
        s["terminal"][tx]="debit"
    else:
        if tx in s["credits"] or cmd["fee"] or cmd["ops"] or not authorize(cmd):
            return None
        s["balance"]+=cmd["amount"];s["credits"][tx]=cmd["amount"]
    assert s["balance"]>=sum(sum(v) for v in s["holds"].values())>=0
    s["height"]=slot;s["root"]=digest([state["root"],slot,cmd])
    return s

class WalletReplica:
    def __init__(self,node,path,wallet,balance,members,keys,authorize):
        self.node=node;self.wallet=wallet;self.members=tuple(members)
        assert len(self.members)==len(set(self.members))==3 and node in self.members
        self.keys=keys;self.authorize=authorize
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS slots(s INTEGER PRIMARY KEY,promised INTEGER NOT NULL,
            accepted INTEGER,value BLOB);
        CREATE TABLE IF NOT EXISTS committed(s INTEGER PRIMARY KEY,ballot INTEGER NOT NULL,
            value BLOB NOT NULL,cert BLOB NOT NULL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('state',?)",(encode(initial_state(wallet,balance)),))
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('identity',?)",(encode([node,wallet,balance,list(members)]),))
        assert decode(self.db.execute("SELECT v FROM meta WHERE k='identity'").fetchone()[0])==[node,wallet,balance,list(members)]
    def close(self):self.db.close()
    def state(self):
        return decode(self.db.execute("SELECT v FROM meta WHERE k='state'").fetchone()[0])
    def sign(self,node,domain,value):
        return hmac.digest(self.keys[node],encode(["H3-wallet-v1",self.wallet,list(self.members),domain,value]),"sha256").hex()
    def verify(self,node,domain,value,signature):
        return node in self.members and isinstance(signature,str) and hmac.compare_digest(self.sign(node,domain,value),signature)
    def ballot_ok(self,b):
        return type(b) is int and 0<=b<2**63 and b%3<len(self.members)
    def prepare(self,slot,b):
        if not self.ballot_ok(b) or slot!=self.state()["height"]+1:return None
        with self.db:
            row=self.db.execute("SELECT promised,accepted,value FROM slots WHERE s=?",(slot,)).fetchone()
            if row is not None and b<row[0]:return None
            if row is None:
                self.db.execute("INSERT INTO slots VALUES(?,?,NULL,NULL)",(slot,b))
                old=[None,None]
            else:
                self.db.execute("UPDATE slots SET promised=? WHERE s=?",(b,slot))
                old=[row[1],decode(row[2]) if row[2] is not None else None]
        value=[slot,b,*old]
        return [self.node,*old,self.sign(self.node,"promise",value)]
    def chosen(self,slot,b,cmd,promises):
        """Check authenticated prepare quorum, select highest prior acceptance.
        A proposer may choose a new valid command only when no prior value exists.
        """
        if not self.ballot_ok(b) or len(promises)<2 or len(promises)>3:return None
        seen=set();accepted={}
        for node,ab,av,signature in promises:
            if node in seen or not self.verify(node,"promise",[slot,b,ab,av],signature):return None
            seen.add(node)
            if ab is None:
                if av is not None:return None
            else:
                if not self.ballot_ok(ab) or ab>b or av is None:return None
                if ab in accepted and accepted[ab]!=av:return None
                accepted[ab]=av
        return accepted[max(accepted)] if accepted else cmd
    def accept(self,slot,b,cmd,promises):
        if self.chosen(slot,b,cmd,promises)!=cmd:return None
        if transition(self.state(),slot,cmd,self.authorize) is None:return None
        with self.db:
            row=self.db.execute("SELECT promised,accepted,value FROM slots WHERE s=?",(slot,)).fetchone()
            if row is not None and (b<row[0] or (row[1]==b and decode(row[2])!=cmd)):return None
            self.db.execute("INSERT OR REPLACE INTO slots VALUES(?,?,?,?)",(slot,b,b,encode(cmd)))
        return [self.node,self.sign(self.node,"accept",[slot,b,cmd])]
    def verify_cert(self,slot,b,cmd,cert):
        if not self.ballot_ok(b) or not 2<=len(cert)<=3:return False
        return len({n for n,_ in cert})==len(cert) and all(self.verify(n,"accept",[slot,b,cmd],sig) for n,sig in cert)
    def commit(self,slot,b,cmd,cert):
        if not self.verify_cert(slot,b,cmd,cert):return False
        with self.db:
            old=self.db.execute("SELECT value FROM committed WHERE s=?",(slot,)).fetchone()
            if old is not None:
                if decode(old[0])!=cmd:raise AssertionError("conflicting certified command")
                return False
            new=transition(self.state(),slot,cmd,self.authorize)
            if new is None:return False
            self.db.execute("INSERT INTO committed VALUES(?,?,?,?)",(slot,b,encode(cmd),encode(cert)))
            self.db.execute("UPDATE meta SET v=? WHERE k='state'",(encode(new),))
        return True
    def certificate(self,slot):
        row=self.db.execute("SELECT ballot,value,cert FROM committed WHERE s=?",(slot,)).fetchone()
        return None if row is None else [row[0],decode(row[1]),decode(row[2])]
