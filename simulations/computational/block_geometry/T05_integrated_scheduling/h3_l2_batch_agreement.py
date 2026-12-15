"""L2.3b research: autonomous batch proposal/order agreement in a crash model.
Uses existing R/A/B snapshot algorithm structure and signed wire helpers.
No fee priority, monetary execution, physical M1 or formal consensus proof.
"""
import sqlite3
from h3_wallet_replica import encode,decode,digest
from h3_l2_replica import signed,valid_wire,Replica
from h3_l2_canonical import request_ref

DOMAIN="L2-batch-v1"
GENESIS=digest([DOMAIN,"genesis"])
CAP=3
EPOCHS=5

def batch_ids(value,verify):
    try:
        bodies=decode(value)
        if not isinstance(bodies,list) or len(bodies)>CAP or encode(bodies).decode()!=value:return None
        ids=[]
        for body in bodies:
            r=verify(body)
            if r is None:return None
            ids.append(request_ref(r))
        if ids!=sorted(set(ids)):return None
        return ids
    except (TypeError,ValueError,KeyError,AttributeError):return None

def batch_root(prev,epoch,value,verify):
    ids=batch_ids(value,verify)
    assert ids is not None
    return digest([DOMAIN,prev,epoch,ids])

def verify_cert(cert,members,keys,verify,*,epochs=None):
    if epochs is None:epochs=getattr(verify,"epochs",EPOCHS)
    try:
        if set(cert)!={"protocol","epoch","prev","rank","collector","token","value","responses"} or cert["protocol"]!=DOMAIN:return False
        epoch,rank,collector,token,value=cert["epoch"],cert["rank"],cert["collector"],cert["token"],cert["value"]
        if type(epoch) is not int or not 1<=epoch<=epochs or type(rank) is not int or rank<0:return False
        if type(token) is not int or token<=0 or collector not in members or batch_ids(value,verify) is None:return False
        if len(cert["responses"])!=2 or len({p["src"] for p in cert["responses"]})!=2:return False
        for p in cert["responses"]:
            if set(p)!={"protocol","src","dst","kind","epoch","prev","phase","rank","token","value","sig"}:return False
            if (p["protocol"],p["dst"],p["kind"],p["epoch"],p["prev"],p["phase"],p["rank"],p["token"],p["value"])!=(DOMAIN,collector,"resp",epoch,cert["prev"],"B",rank,token,[[True,value]]):return False
            if not valid_wire(keys,members,p):return False
        return True
    except (KeyError,TypeError,ValueError,AttributeError):return False

class Node:
    def __init__(self,node,path,members,keys,verify):
        self.node=node;self.members=tuple(members);self.keys=keys;self.verify=verify
        self.epochs=getattr(verify,"epochs",EPOCHS)
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS data(k TEXT PRIMARY KEY,v BLOB)")
        ident=[DOMAIN,node,list(members)]
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO data VALUES('id',?)",(encode(ident),))
            self.db.execute("INSERT OR IGNORE INTO data VALUES('state',?)",(encode(dict(epoch=0,root=GENESIS,done=[],pending={},rounds={},certs={},deferred=[])),))
        assert decode(self.db.execute("SELECT v FROM data WHERE k='id'").fetchone()[0])==ident
    def close(self):self.db.close()
    def load(self):return decode(self.db.execute("SELECT v FROM data WHERE k='state'").fetchone()[0])
    def save(self,x):
        with self.db:self.db.execute("UPDATE data SET v=? WHERE k='state'",(encode(x),))
    def packet(self,d,kind,**body):
        return signed(self.keys,self.node,dict(protocol=DOMAIN,src=self.node,dst=d,kind=kind,**body))
    def all(self,kind,**body):return [self.packet(d,kind,**body) for d in self.members if d!=self.node]
    def ingest(self,body):
        req=self.verify(body)
        if req is None:return []
        ref=request_ref(req);x=self.load()
        if ref in x["done"] or ref in x["pending"]:return []
        x["pending"][ref]=body;self.save(x)
        return self.all("request",body=body)
    def broadcast(self,e,r):
        r["token"]+=1;r["responses"]={}
        p=r["phase"];v=r["v"];rank=r["rank"]
        val=[rank,v] if p=="R" else v if p=="A" else [r["flag"],v]
        return [self.packet(d,"req",epoch=e,prev=r["prev"],phase=p,rank=rank,token=r["token"],value=val) for d in self.members]
    def start(self,x,t):
        e=x["epoch"]+1
        if e>self.epochs or str(e) in x["rounds"] or t<20+50*(e-1)+self.node:return []
        ids=sorted(x["pending"])[:CAP]
        v=encode([x["pending"][k] for k in ids]).decode()
        r=dict(prev=x["root"],done=list(x["done"]),phase="R",rank=0,v=v,token=0,responses={},R=[],A={},B={},decided=False)
        x["rounds"][str(e)]=r
        return self.broadcast(e,r)
    def value_ok(self,r,p,v):
        try:
            if p=="R":
                if not isinstance(v,list) or len(v)!=2 or type(v[0]) is not int or v[0]<0:return False
                v=v[1]
            elif p=="B":
                if not isinstance(v,list) or len(v)!=2 or type(v[0]) is not bool:return False
                v=v[1]
            if not isinstance(v,str):return False
            ids=batch_ids(v,self.verify)
            return ids is not None and not set(ids)&set(r["done"])
        except (ValueError,TypeError,KeyError):return False
    def commit(self,x,cert):
        if not verify_cert(cert,self.members,self.keys,self.verify):return []
        e=cert["epoch"];k=str(e);v=cert["value"]
        if e<=x["epoch"]:
            old=x["certs"][k];assert old["value"]==v and old["prev"]==cert["prev"]
            return []
        if e!=x["epoch"]+1 or cert["prev"]!=x["root"]:return []
        ids=batch_ids(v,self.verify)
        assert not set(ids)&set(x["done"])
        x["root"]=batch_root(x["root"],e,v,self.verify);x["epoch"]=e
        x["done"].extend(ids);x["certs"][k]=cert
        for ref in ids:x["pending"].pop(ref,None)
        if k in x["rounds"]:x["rounds"][k]["decided"]=True
        return self.all("cert",cert=cert)
    def ready(self,x,m):
        if m["kind"]=="cert":return m["cert"]["epoch"]<=x["epoch"]+1
        return str(m["epoch"]) in x["rounds"] or m["epoch"]<=x["epoch"]
    def process(self,x,m):
        if m["kind"]=="cert":return self.commit(x,m["cert"])
        e,p,rank,token,v=m["epoch"],m["phase"],m["rank"],m["token"],m["value"]
        r=x["rounds"].get(str(e))
        if r is None or m["prev"]!=r["prev"]:return []
        if m["kind"]=="req":
            if not self.value_ok(r,p,v):return []
            if p=="R":
                if v[0]!=rank:return []
                r["R"]=Replica.union(r["R"]+[v]);snap=r["R"]
            else:
                table=r[p];k=str(rank);table[k]=Replica.union(table.get(k,[])+[v]);snap=table[k]
            return [self.packet(m["src"],"resp",epoch=e,prev=r["prev"],phase=p,rank=rank,token=token,value=snap)]
        if m["kind"]!="resp" or r["decided"] or (p,rank,token)!=(r["phase"],r["rank"],r["token"]):return []
        if str(m["src"]) in r["responses"] or not isinstance(v,list) or not v or not all(self.value_ok(r,p,a) for a in v):return []
        r["responses"][str(m["src"])]=m
        if len(r["responses"])<2:return []
        u=Replica.union([a for z in r["responses"].values() for a in z["value"]])
        if p=="R":
            r["R"]=Replica.union(r["R"]+u);r["rank"],r["v"]=max(r["R"]);r["phase"]="A"
        elif p=="A":
            r["flag"]=len(u)==1;r["v"]=max(u);r["phase"]="B"
        else:
            yes={v for flag,v in u if flag}
            assert len(yes)<=1
            if len(u)==1 and yes:
                cert=dict(protocol=DOMAIN,epoch=e,prev=r["prev"],rank=rank,collector=self.node,token=token,value=next(iter(yes)),responses=list(r["responses"].values()))
                assert verify_cert(cert,self.members,self.keys,self.verify)
                return self.commit(x,cert)
            r["v"]=next(iter(yes)) if yes else max(v for _,v in u)
            r["rank"]+=1;r["phase"]="R"
        return self.broadcast(e,r)
    def receive(self,m):
        try:
            if m["protocol"]!=DOMAIN or m["dst"]!=self.node or not valid_wire(self.keys,self.members,m):return []
            kind=m["kind"]
            if kind=="request":return self.ingest(m["body"])
            if kind=="cert":
                if not verify_cert(m["cert"],self.members,self.keys,self.verify):return []
            elif kind in ("req","resp"):
                if not 1<=m["epoch"]<=self.epochs or m["phase"] not in ("R","A","B") or type(m["rank"]) is not int or m["rank"]<0 or type(m["token"]) is not int or m["token"]<=0:return []
            else:return []
            x=self.load()
            if not self.ready(x,m):
                if m not in x["deferred"]:x["deferred"].append(m);self.save(x)
                return []
            out=self.process(x,m);self.save(x);return out
        except (KeyError,TypeError,ValueError,AttributeError):return []
    def tick(self,t):
        x=self.load();before=encode(x);out=self.start(x,t)
        # Process locally buffered future messages when their predecessor
        # and local round exist. No external start/catch-up call.
        while True:
            ready=[m for m in x["deferred"] if self.ready(x,m)]
            if not ready:break
            x["deferred"]=[m for m in x["deferred"] if not self.ready(x,m)]
            for m in ready:out+=self.process(x,m)
        if encode(x)!=before:self.save(x)
        return out
