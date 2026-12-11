"""H3.2 focused authenticated event adapter, crash-fault research.

No remote database access. Coordinator persists its ballot, chosen value,
quorums and retransmittable phase messages in local SQLite before sending.
Replicas persist promises/accepts/commits before replying. Request replay
recovers lost replies. This is not yet M1 integration or a complete H3.
"""
import base64
import hashlib
import sqlite3
from h3_wallet_replica import encode,decode,digest

class Endpoint:
    def __init__(self,replica,path):
        self.r=replica
        self.node=replica.node
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS rounds(s INTEGER,b INTEGER,state BLOB NOT NULL,
            PRIMARY KEY(s,b));
        CREATE TABLE IF NOT EXISTS outbox(s INTEGER,b INTEGER,phase TEXT,dst INTEGER,
            packet BLOB NOT NULL,acked INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(s,b,phase,dst));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('last',-1)")
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('wallet',?)",(replica.wallet,))
            self.db.execute("INSERT OR IGNORE INTO meta VALUES('node',?)",(self.node,))
        assert self.db.execute("SELECT v FROM meta WHERE k='wallet'").fetchone()[0]==replica.wallet
        assert self.db.execute("SELECT v FROM meta WHERE k='node'").fetchone()[0]==self.node
    def close(self):self.db.close()
    def owner(self,b):return self.r.members[b%3]
    def packet(self,dst,kind,slot,b,body):
        v=dict(src=self.node,dst=dst,wallet=self.r.wallet,kind=kind,slot=slot,ballot=b,body=body)
        return dict(v,signature=self.r.sign(self.node,"wire-v1",v))
    def valid(self,p):
        try:
            v={k:p[k] for k in ("src","dst","wallet","kind","slot","ballot","body")}
            return (set(p)==set(v)|{"signature"} and v["dst"]==self.node and
                    v["wallet"]==self.r.wallet and type(v["slot"]) is int and v["slot"]>0 and
                    self.r.ballot_ok(v["ballot"]) and self.r.verify(v["src"],"wire-v1",v,p["signature"]))
        except (KeyError,TypeError,ValueError):return False
    def load(self,s,b):
        row=self.db.execute("SELECT state FROM rounds WHERE s=? AND b=?",(s,b)).fetchone()
        return None if row is None else decode(row[0])
    def save(self,s,b,x):
        self.db.execute("INSERT OR REPLACE INTO rounds VALUES(?,?,?)",(s,b,encode(x)))
    def enqueue(self,s,b,kind,body):
        for n in self.r.members:
            self.db.execute("INSERT OR IGNORE INTO outbox(s,b,phase,dst,packet) VALUES(?,?,?,?,?)",
                            (s,b,kind,n,encode(self.packet(n,kind,s,b,body))))
    def start(self,s,cmd,floor=-1):
        assert type(s) is int and s>0 and type(floor) is int
        # The observed floor is provided by a takeover timer/driver; the
        # driver does not authorize a decision. A majority promise is required.
        with self.db:
            last=self.db.execute("SELECT v FROM meta WHERE k='last'").fetchone()[0]
            epoch=max(last,floor)//3+1
            b=epoch*3+self.r.members.index(self.node)
            assert self.r.ballot_ok(b) and b>max(last,floor)
            self.db.execute("UPDATE meta SET v=? WHERE k='last'",(b,))
            # A local replacement supersedes older incomplete rounds in
            # this slot. A certified commit is retained for catch-up.
            for old,raw in self.db.execute("SELECT b,state FROM rounds WHERE s=?",(s,)).fetchall():
                x=decode(raw)
                if x["phase"] in ("prepare","accept"):
                    x["phase"]="superseded";self.save(s,old,x)
            self.save(s,b,dict(phase="prepare",requested=cmd,chosen=None,promises={},votes={},acks=[]))
            self.enqueue(s,b,"prepare",None)
        return b
    def pending(self,s,b):
        x=self.load(s,b)
        if x is None or x["phase"]=="superseded":return []
        phase="commit" if x["phase"]=="done" else x["phase"]
        return [decode(p) for (p,) in self.db.execute(
            "SELECT packet FROM outbox WHERE s=? AND b=? AND phase=? AND acked=0 ORDER BY dst",(s,b,phase))]
    def reply(self,p,kind,body):
        return [self.packet(p["src"],kind,p["slot"],p["ballot"],body)]
    def receive(self,p):
        if not self.valid(p):return []
        s,b,k,body,src=p["slot"],p["ballot"],p["kind"],p["body"],p["src"]
        if k in ("prepare","accept","commit") and src!=self.owner(b):return []
        if k=="prepare":
            if body is not None:return []
            promise=self.r.prepare(s,b)
            return self.reply(p,"promise",promise) if promise is not None else []
        if k=="accept":
            if not isinstance(body,list) or len(body)!=2:return []
            cmd,promises=body
            vote=self.r.accept(s,b,cmd,promises)
            return self.reply(p,"vote",vote) if vote is not None else []
        if k in ("commit","sync"):
            if not isinstance(body,list) or len(body)!=2:return []
            cmd,cert=body
            if not self.r.verify_cert(s,b,cmd,cert):return []
            self.r.commit(s,b,cmd,cert)
            old=self.r.certificate(s)
            # A repeat commit may be a no-op; acknowledge only the exact
            # already certified command, never an unapplied future slot.
            if old is None or old[1]!=cmd:return []
            return self.reply(p,"ack" if k=="commit" else "sync_ack",digest(cmd))
        if k=="sync_request":
            if body is not None:return []
            old=self.r.certificate(s)
            if old is None:return []
            cb,cmd,cert=old
            return [self.packet(src,"sync",s,cb,[cmd,cert])]
        if k not in ("promise","vote","ack") or self.owner(b)!=self.node:return []
        with self.db:
            x=self.load(s,b)
            if x is None:return []
            phase=x["phase"]
            if k=="promise" and phase=="prepare":
                if not isinstance(body,list) or len(body)!=4 or body[0]!=src:return []
                n,ab,av,sig=body
                if not self.r.verify(n,"promise",[s,b,ab,av],sig):return []
                x["promises"][str(src)]=body
                self.mark(s,b,"prepare",src)
                if len(x["promises"])>=2:
                    promises=[x["promises"][n] for n in sorted(x["promises"])]
                    chosen=self.r.chosen(s,b,x["requested"],promises)
                    if chosen is None:raise AssertionError("invalid prepare quorum")
                    x["chosen"]=chosen;x["phase"]="accept"
                    self.enqueue(s,b,"accept",[chosen,promises])
            elif k=="vote" and phase=="accept":
                if not isinstance(body,list) or len(body)!=2 or body[0]!=src:return []
                if not self.r.verify(src,"accept",[s,b,x["chosen"]],body[1]):return []
                x["votes"][str(src)]=body
                self.mark(s,b,"accept",src)
                if len(x["votes"])>=2:
                    cert=[x["votes"][n] for n in sorted(x["votes"])]
                    assert self.r.verify_cert(s,b,x["chosen"],cert)
                    x["phase"]="commit"
                    self.enqueue(s,b,"commit",[x["chosen"],cert])
            elif k=="ack" and phase in ("commit","done"):
                if body!=digest(x["chosen"]):return []
                if src not in x["acks"]:x["acks"].append(src)
                self.mark(s,b,"commit",src)
                if len(x["acks"])>=2:x["phase"]="done"
            else:return []
            self.save(s,b,x)
        return []
    def mark(self,s,b,kind,src):
        self.db.execute("UPDATE outbox SET acked=1 WHERE s=? AND b=? AND phase=? AND dst=?",(s,b,kind,src))
    def request_sync(self,peer,slot):
        # A caller retries this request if no authenticated sync arrives.
        return self.packet(peer,"sync_request",slot,0,None)

def fragment(packet):
    """Bound serialized wire frames, including JSON/base64 overhead."""
    raw=encode(packet);key=hashlib.sha256(raw).hexdigest()
    chunks=[raw[i:i+600] for i in range(0,len(raw),600)]
    frames=[encode(dict(id=key,i=i,n=len(chunks),data=base64.b64encode(c).decode())) for i,c in enumerate(chunks)]
    assert all(len(f)<=1000 for f in frames)
    return frames

def reassemble(frames):
    """Focused complete-frame reassembly; transport still needs bounded
    incremental buffers, per-frame delivery/CPU charging and retries."""
    f=[decode(x) for x in frames]
    if not f:return None
    n=f[0]["n"];key=f[0]["id"];parts={}
    for x in f:
        if x["n"]!=n or x["id"]!=key or not 0<=x["i"]<n:return None
        raw=base64.b64decode(x["data"],validate=True)
        if x["i"] in parts and parts[x["i"]]!=raw:return None
        parts[x["i"]]=raw
    if len(parts)!=n:return None
    raw=b"".join(parts[i] for i in range(n))
    if hashlib.sha256(raw).hexdigest()!=key:return None
    return decode(raw)
