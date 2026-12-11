"""H3.2c: bounded fragment reception and recoverable certified delivery.

A bridge reads only its own replica's committed log. The source debit is
rediscovered after a crash even if it committed before the outbox insert.
An offer is durable at the destination before a credit is proposed. Only a
verified destination credit certificate stops source retransmission.
Focused crash-fault component, not yet attached to shared M1 or finality.
"""
import base64
import hashlib
import hmac
import sqlite3

from h3_wallet_replica import encode, decode
from h3_message_adapter import fragment
from h3_transfer_proofs import certificate_proof


class BoundedAssembly:
    """Incremental reception with explicit model time and fixed memory bound.

    Each frame <=1000 B, decoded chunk <=600 B, up to max_frames per
    envelope, at most max_active incomplete envelopes. TTL measures time
    since last new fragment; a duplicate cannot prolong the TTL.
    Replays of complete messages are handled by durable protocol state.
    """
    def __init__(self,max_active=128,max_frames=32,ttl=100):
        if any(type(x) is not int or x<=0 for x in (max_active,max_frames,ttl)):
            raise ValueError("invalid assembly bounds")
        self.max_active=max_active
        self.max_frames=max_frames
        self.ttl=ttl
        self.active={}
        self.now=-1
        self.stats=dict(received=0,bytes=0,duplicate=0,expired=0,
                        refused=0,invalid=0,complete=0,peak_chunks=0)

    def expire(self,tick):
        if type(tick) is not int or tick<self.now:
            raise ValueError("nonmonotonic model clock")
        self.now=tick
        for key,x in list(self.active.items()):
            if tick-x["last"]>=self.ttl:
                del self.active[key]
                self.stats["expired"]+=1

    def feed(self,frame,tick):
        self.expire(tick)
        self.stats["received"]+=1
        if not isinstance(frame,bytes):
            self.stats["invalid"]+=1
            return None
        self.stats["bytes"]+=len(frame)
        try:
            if len(frame)>1000:
                raise ValueError("frame size")
            f=decode(frame)
            if set(f)!={"id","i","n","data"}:
                raise ValueError("frame fields")
            key,i,n=f["id"],f["i"],f["n"]
            if (not isinstance(key,str) or len(key)!=64 or
                any(c not in "0123456789abcdef" for c in key) or
                type(i) is not int or type(n) is not int or
                not 1<=n<=self.max_frames or not 0<=i<n or
                not isinstance(f["data"],str)):
                raise ValueError("frame bounds")
            chunk=base64.b64decode(f["data"],validate=True)
            if not 1<=len(chunk)<=600 or (i<n-1 and len(chunk)!=600):
                raise ValueError("chunk size")
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError):
            self.stats["invalid"]+=1
            return None
        x=self.active.get(key)
        if x is None:
            if len(self.active)>=self.max_active:
                self.stats["refused"]+=1
                return None
            x=dict(n=n,last=tick,parts={})
            self.active[key]=x
        if x["n"]!=n or (i in x["parts"] and x["parts"][i]!=chunk):
            del self.active[key]
            self.stats["invalid"]+=1
            return None
        if i in x["parts"]:
            self.stats["duplicate"]+=1
            return None
        x["parts"][i]=chunk
        x["last"]=tick
        self.stats["peak_chunks"]=max(self.stats["peak_chunks"],
                                      sum(len(v["parts"]) for v in self.active.values()))
        if len(x["parts"])!=n:
            return None
        raw=b"".join(x["parts"][j] for j in range(n))
        del self.active[key]
        try:
            if hashlib.sha256(raw).hexdigest()!=key:
                raise ValueError("digest mismatch")
            p=decode(raw)
            if not isinstance(p,dict):
                raise ValueError("envelope shape")
        except (ValueError,TypeError,UnicodeError):
            self.stats["invalid"]+=1
            return None
        self.stats["complete"]+=1
        return p


class TransferBridge:
    """Local durable replayable outbox/inbox and certified receipts.

    Each replica can rediscover its own certified debits/credits. Receipt
    delivery is pull-retry: every repeated offer after destination commit
    returns a certified receipt. No receipt-of-receipt loop. Driver controls
    retries and local credit scheduling; no remote reads or wall-clock use.
    """
    def __init__(self,replica,path,verifier,**assembly_options):
        self.r=replica
        self.v=verifier
        self.a=BoundedAssembly(**assembly_options)
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS outgoing(tx INTEGER PRIMARY KEY,
            proof TEXT NOT NULL,receipt TEXT);
        CREATE TABLE IF NOT EXISTS incoming(tx INTEGER PRIMARY KEY,proof TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS credited(tx INTEGER PRIMARY KEY,proof TEXT NOT NULL);
        """)
        with self.db:
            for k,v in (("wallet",self.r.wallet),("node",self.r.node),("cursor",0)):
                self.db.execute("INSERT OR IGNORE INTO meta VALUES(?,?)",(k,v))
        assert self.meta("wallet")==self.r.wallet and self.meta("node")==self.r.node
        assert tuple(self.v.members[self.r.wallet])==self.r.members

    def close(self):self.db.close()
    def meta(self,k):
        return self.db.execute("SELECT v FROM meta WHERE k=?",(k,)).fetchone()[0]

    def debit(self,proof):
        c=self.v.certified(proof,"debit")
        if c is None or self.v.debit_request(c) is None:
            return None
        return c

    def credit(self,proof):
        c=self.v.certified(proof,"credit")
        if c is None or not self.v(c):
            return None
        return c

    def discover(self):
        """Read only local committed records; insertion+cursor atomic in bridge DB.

        A crash before this transaction leaves a replayable local commit.
        No cross-database atomic commit is claimed.
        """
        with self.db:
            cursor=self.meta("cursor")
            height=self.r.state()["height"]
            assert cursor<=height,"local history disappeared; H5 recovery required"
            for slot in range(cursor+1,height+1):
                cert=self.r.certificate(slot)
                assert cert is not None,"missing local certified slot"
                proof=certificate_proof(slot,cert)
                c=cert[1]
                if c["kind"]=="debit":
                    assert self.debit(proof)==c
                    self.db.execute("INSERT OR IGNORE INTO outgoing(tx,proof) VALUES(?,?)",(c["tx"],proof))
                    old=self.db.execute("SELECT proof FROM outgoing WHERE tx=?",(c["tx"],)).fetchone()[0]
                    assert self.debit(old)==c
                elif c["kind"]=="credit":
                    assert self.credit(proof)==c
                    self.db.execute("INSERT OR IGNORE INTO credited VALUES(?,?)",(c["tx"],proof))
                    old=self.db.execute("SELECT proof FROM credited WHERE tx=?",(c["tx"],)).fetchone()[0]
                    assert self.credit(old)==c
                self.db.execute("UPDATE meta SET v=? WHERE k='cursor'",(slot,))

    def packet(self,wallet,node,kind,proof):
        assert node in self.v.members[wallet]
        body=dict(src=self.r.node,source_wallet=self.r.wallet,
                  dst=node,destination_wallet=wallet,kind=kind,proof=proof)
        sig=hmac.digest(self.v.replica_keys[self.r.node],
                        encode(["H3-bridge-v1",body]),"sha256").hex()
        return dict(body,signature=sig)

    def valid(self,p):
        fields={"src","source_wallet","dst","destination_wallet","kind","proof"}
        if set(p)!=fields|{"signature"}:
            return False
        body={k:p[k] for k in fields}
        if (any(type(body[k]) is not int for k in ("src","source_wallet","dst","destination_wallet"))
            or body["dst"]!=self.r.node or body["destination_wallet"]!=self.r.wallet
            or body["src"] not in self.v.members.get(body["source_wallet"],())
            or not isinstance(body["proof"],str) or not isinstance(p["signature"],str)):
            return False
        expected=hmac.digest(self.v.replica_keys[body["src"]],
                            encode(["H3-bridge-v1",body]),"sha256").hex()
        return hmac.compare_digest(expected,p["signature"])

    def pending_offers(self):
        self.discover()
        result=[]
        for (proof,) in self.db.execute("SELECT proof FROM outgoing WHERE receipt IS NULL ORDER BY tx"):
            c=self.debit(proof)
            target=self.v.debit_request(c)["destination"]
            result.extend(self.packet(target,n,"offer",proof) for n in self.v.members[target])
        return result

    def pending_credit(self):
        """Candidate only: credit requires the destination's normal quorum."""
        self.discover()
        state=self.r.state()
        for tx,proof in self.db.execute("""SELECT tx,proof FROM incoming
                WHERE tx NOT IN (SELECT tx FROM credited) ORDER BY tx"""):
            c=self.debit(proof)
            cmd=dict(wallet=self.r.wallet,tx=tx,kind="credit",amount=c["amount"],
                     fee=0,ops=0,prev=state["root"],proof=proof)
            assert str(tx) not in state["credits"] and self.v(cmd)
            return cmd
        return None

    def receive(self,p):
        try:
            if not self.valid(p):
                return []
            kind,proof=p["kind"],p["proof"]
            if kind=="offer":
                debit=self.debit(proof)
                if debit is None:return []
                req=self.v.debit_request(debit)
                if req["source"]!=p["source_wallet"] or req["destination"]!=self.r.wallet:
                    return []
                self.discover()
                tx=debit["tx"]
                # Persist before making a credit candidate visible.
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO incoming VALUES(?,?)",(tx,proof))
                    old=self.db.execute("SELECT proof FROM incoming WHERE tx=?",(tx,)).fetchone()[0]
                    if self.debit(old)!=debit:return []
                row=self.db.execute("SELECT proof FROM credited WHERE tx=?",(tx,)).fetchone()
                if row is None:return []
                credit=self.credit(row[0])
                if self.debit(credit["proof"])!=debit:return []
                return [self.packet(p["source_wallet"],p["src"],"receipt",row[0])]
            if kind=="receipt":
                credit=self.credit(proof)
                if credit is None or credit["wallet"]!=p["source_wallet"]:return []
                debit=self.debit(credit["proof"])
                if debit is None or debit["wallet"]!=self.r.wallet:return []
                self.discover()
                tx=debit["tx"]
                with self.db:
                    row=self.db.execute("SELECT proof,receipt FROM outgoing WHERE tx=?",(tx,)).fetchone()
                    if row is None or self.debit(row[0])!=debit:return []
                    if row[1] is None:
                        self.db.execute("UPDATE outgoing SET receipt=? WHERE tx=?",(proof,tx))
                return []
            return []
        except (KeyError,TypeError,ValueError,AttributeError,OverflowError):
            return []

    def frames(self,p):
        frames=fragment(p)
        if len(frames)>self.a.max_frames:
            raise ValueError("envelope exceeds research assembly budget")
        return frames

    def receive_frame(self,frame,tick):
        p=self.a.feed(frame,tick)
        return [] if p is None else self.receive(p)
