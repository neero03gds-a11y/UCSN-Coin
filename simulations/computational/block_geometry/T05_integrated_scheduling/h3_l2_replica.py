"""L2 research: durable leaderless R/A/B snapshots, crash/omission model.
Uses the original H3 transition and request/transfer authorization rules.
New proof domain; NOT Paxos-compatible, Byzantine-safe or M1 integrated.
Adapted from Antoniadis et al., Leaderless consensus, JPDC 2023,
OFT-Archipelago algorithm 5 / appendix A: carry adopted value to next rank.
"""
import hmac
import sqlite3
from h3_wallet_replica import encode, decode, initial_state, transition
from h3_transfer_proofs import ProofVerifier, COMMAND_KEYS, PAYMENT_DOMAIN

def wire_sign(keys, member, body):
    domain = PAYMENT_DOMAIN.get()
    if domain is not None and isinstance(body, dict) and (
            "protocol" in body or ("wallet" in body and "slot" in body)):
        return hmac.digest(keys[member], encode(["UCSN-L2-wire-v2", domain, body]), "sha256").hex()
    return hmac.digest(keys[member], encode(["UCSN-L2-wire-v1",body]), "sha256").hex()

def signed(keys, member, body):
    return dict(body, sig=wire_sign(keys,member,body))

def valid_wire(keys,members,p):
    try:
        body={k:v for k,v in p.items() if k!="sig"}
        return (p["src"] in members and p["dst"] in members
            and hmac.compare_digest(wire_sign(keys,p["src"],body),p["sig"]))
    except (KeyError,TypeError,ValueError):return False

def verify_certificate(proof,members,keys):
    """Two distinct authenticated B snapshots for the same instance and
    request token, each containing exactly the same true value.
    Valid only under honest persisted protocol/crash assumptions.
    """
    try:
        c=proof["command"];w=proof["wallet"];s=proof["slot"]
        rank=proof["rank"];dst=proof["collector"];token=proof["token"]
        root=proof["prev"];rs=proof["responses"]
        if set(proof)!={"protocol","wallet","slot","prev","rank","collector","token","command","responses"}:return False
        if proof["protocol"]!="L2-v1" or set(c)!=COMMAND_KEYS:return False
        if type(s) is not int or s<=0 or type(rank) is not int or rank<0:return False
        if type(token) is not int or token<=0 or dst not in members:return False
        if c["wallet"]!=w or c["prev"]!=root or len(rs)!=2:return False
        if len({r["src"] for r in rs})!=2:return False
        v=encode(c).decode()
        for r in rs:
            if set(r)!={"wallet","slot","prev","members","src","dst","kind","phase","rank","token","value","sig"}:return False
            if (r["wallet"],r["slot"],r["prev"],r["members"],r["dst"],r["kind"],r["phase"],r["rank"],r["token"],r["value"]) != (w,s,root,list(members),dst,"resp","B",rank,token,[[True,v]]):return False
            if not valid_wire(keys,members,r):return False
        return True
    except (KeyError,TypeError,ValueError,AttributeError):return False

class L2Verifier(ProofVerifier):
    def certified(self,proof,kind):
        try:
            p=decode(proof);c=p["command"]
            ms=self.members.get(c["wallet"])
            if ms is None or c["kind"]!=kind:return None
            return c if verify_certificate(p,ms,self.replica_keys) else None
        except (KeyError,TypeError,ValueError,AttributeError):return None

class Replica:
    def __init__(self,node,path,wallet,balance,members,keys,authorize):
        self.node=node;self.wallet=wallet;self.members=tuple(members)
        self.keys=keys;self.authorize=authorize
        assert len(set(members))==3 and node in members
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS l2(k TEXT PRIMARY KEY,v BLOB NOT NULL)")
        ident=[node,wallet,balance,list(members),"L2-v1"]
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO l2 VALUES('identity',?)",(encode(ident),))
            self.db.execute("INSERT OR IGNORE INTO l2 VALUES('data',?)",(encode(dict(state=initial_state(wallet,balance),rounds={},certs={})),))
        assert decode(self.db.execute("SELECT v FROM l2 WHERE k='identity'").fetchone()[0])==ident
    def close(self):self.db.close()
    def load(self):return decode(self.db.execute("SELECT v FROM l2 WHERE k='data'").fetchone()[0])
    def state(self):return self.load()["state"]
    def save(self,x):
        with self.db:self.db.execute("UPDATE l2 SET v=? WHERE k='data'",(encode(x),))
    def packet(self,s,r,d,kind,phase,rank,token,value):
        return signed(self.keys,self.node,dict(wallet=self.wallet,slot=s,prev=r["pre"]["root"],
            members=list(self.members),src=self.node,dst=d,kind=kind,phase=phase,rank=rank,token=token,value=value))
    def broadcast(self,s,r):
        r["token"]+=1;r["responses"]={}
        p=r["phase"];v=r["v"];rank=r["rank"]
        val=[rank,v] if p=="R" else v if p=="A" else [r["flag"],v]
        return [self.packet(s,r,d,"req",p,rank,r["token"],val) for d in self.members]
    def start(self,c):
        x=self.load();pre=x["state"];s=pre["height"]+1
        assert transition(pre,s,c,self.authorize) is not None
        assert str(s) not in x["rounds"]
        r=dict(pre=pre,phase="R",rank=0,v=encode(c).decode(),token=0,
            responses={},R=[],A={},B={},decided=False)
        x["rounds"][str(s)]=r
        out=self.broadcast(s,r);self.save(x);return out
    def check_value(self,r,s,p,v):
        try:
            if p=="R":
                if not isinstance(v,list) or len(v)!=2 or type(v[0]) is not int or v[0]<0:return False
                v=v[1]
            elif p=="B":
                if not isinstance(v,list) or len(v)!=2 or type(v[0]) is not bool:return False
                v=v[1]
            if not isinstance(v,str):return False
            c=decode(v)
            return encode(c).decode()==v and transition(r["pre"],s,c,self.authorize) is not None
        except (TypeError,ValueError,KeyError,AttributeError):return False
    @staticmethod
    def union(values):
        return sorted({encode(v).decode():v for v in values}.values())
    def receive(self,m):
        x=self.load()
        try:
            if set(m)!={"wallet","slot","prev","members","src","dst","kind","phase","rank","token","value","sig"}:return []
            if m["wallet"]!=self.wallet or m["members"]!=list(self.members) or m["dst"]!=self.node:return []
            if not valid_wire(self.keys,self.members,m):return []
            s=m["slot"];p=m["phase"];rank=m["rank"];token=m["token"];v=m["value"]
            if type(s) is not int or s<=0 or type(rank) is not int or rank<0 or type(token) is not int or token<=0:return []
            r=x["rounds"].get(str(s))
            if r is None or m["prev"]!=r["pre"]["root"] or p not in ("R","A","B"):return []
        except (KeyError,TypeError,ValueError):return []
        if m["kind"]=="req":
            if not self.check_value(r,s,p,v):return []
            if p=="R":
                if v[0]!=rank:return []
                r["R"]=self.union(r["R"]+[v]);snap=r["R"]
            else:
                table=r[p];k=str(rank)
                table[k]=self.union(table.get(k,[])+[v]);snap=table[k]
            # Persist the received set before returning a signed snapshot.
            self.save(x)
            return [self.packet(s,r,m["src"],"resp",p,rank,token,snap)]
        if m["kind"]!="resp" or r["decided"] or (p,rank,token)!=(r["phase"],r["rank"],r["token"]):return []
        if str(m["src"]) in r["responses"]:return []
        if not isinstance(v,list) or not v or not all(self.check_value(r,s,p,a) for a in v):return []
        r["responses"][str(m["src"])]=m
        if len(r["responses"])<2:self.save(x);return []
        u=self.union([a for z in r["responses"].values() for a in z["value"]])
        if p=="R":
            r["R"]=self.union(r["R"]+u);r["rank"],r["v"]=max(r["R"]);r["phase"]="A"
        elif p=="A":
            r["flag"]=len(u)==1;r["v"]=max(u);r["phase"]="B"
        else:
            yes={v for flag,v in u if flag}
            assert len(yes)<=1,"conflicting true values"
            if len(u)==1 and yes:
                c=decode(next(iter(yes)))
                proof=dict(protocol="L2-v1",wallet=self.wallet,slot=s,prev=r["pre"]["root"],rank=rank,
                    collector=self.node,token=token,command=c,responses=list(r["responses"].values()))
                assert verify_certificate(proof,self.members,self.keys)
                new=transition(x["state"],s,c,self.authorize)
                assert new is not None
                r["decided"]=True;x["certs"][str(s)]=proof;x["state"]=new
                self.save(x);return []
            r["v"]=next(iter(yes)) if yes else max(v for _,v in u)
            r["rank"]+=1;r["phase"]="R"
        out=self.broadcast(s,r);self.save(x);return out
    def certificate(self,s):return self.load()["certs"].get(str(s))
    def catch_up(self,proof):
        # Certificate-based apply, not a second decision or a peer DB copy.
        if not verify_certificate(proof,self.members,self.keys) or proof["wallet"]!=self.wallet:return False
        x=self.load();s=proof["slot"];c=proof["command"]
        old=x["certs"].get(str(s))
        if old is not None:
            assert old["command"]==c
            return False
        new=transition(x["state"],s,c,self.authorize)
        if new is None:return False
        x["state"]=new;x["certs"][str(s)]=proof
        if str(s) in x["rounds"]:x["rounds"][str(s)]["decided"]=True
        self.save(x);return True
