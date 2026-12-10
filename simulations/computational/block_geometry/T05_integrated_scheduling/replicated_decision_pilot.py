"""H3-H5 focused replicated decision-log pilot.
One regional wallet group, three crash-fault acceptors, explicit quorum
promises/accepts, HMAC test certificates, certified checkpoint + suffix.
Not the integrated M1 transport; not full cross-region settlement or BFT.
"""
import argparse,hashlib,hmac,json,sqlite3,tempfile,random,heapq
from collections import Counter
from pathlib import Path

def enc(v):return json.dumps(v,separators=(",",":"),sort_keys=True).encode()
def dec(v):return json.loads(v)
def digest(v):return hashlib.sha256(enc(v)).hexdigest()
GENESIS=[100000,100000]
ROOT=digest(["genesis",GENESIS])
KEYS=[hashlib.sha256(f"test replica {n}".encode()).digest() for n in range(3)]
def sig(n,domain,v):return hmac.digest(KEYS[n],enc([domain,v]),"sha256").hex()
def verify(cert,domain,v):
    return len(cert)>=2 and len({n for n,_ in cert})==len(cert) and all(0<=n<3 and hmac.compare_digest(s,sig(n,domain,v)) for n,s in cert)

class Node:
    def __init__(self,n,path):
        self.n=n;self.path=path
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v BLOB);
        CREATE TABLE IF NOT EXISTS slot(s INTEGER PRIMARY KEY,promised INTEGER,accepted INTEGER,value BLOB);
        CREATE TABLE IF NOT EXISTS committed(s INTEGER PRIMARY KEY,b INTEGER,value BLOB,cert BLOB);
        """)
        if self.db.execute("SELECT count(*) FROM meta").fetchone()[0]==0:
            with self.db:
                for k,v in {"height":0,"root":ROOT,"balances":GENESIS,"seen":[]}.items():self.put(k,v)
    def put(self,k,v):self.db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(k,enc(v)))
    def get(self,k):return dec(self.db.execute("SELECT v FROM meta WHERE k=?",(k,)).fetchone()[0])
    def state(self):return [self.get(k) for k in ("height","root","balances","seen")]
    def close(self):self.db.close()
    def prepare(self,s,b):
        if s!=self.get("height")+1:return None
        with self.db:
            row=self.db.execute("SELECT promised,accepted,value FROM slot WHERE s=?",(s,)).fetchone()
            if row is not None and b<row[0]:return None
            if row is None:
                self.db.execute("INSERT INTO slot VALUES(?,?,-1,NULL)",(s,b))
                return [-1,None]
            self.db.execute("UPDATE slot SET promised=? WHERE s=?",(b,s))
            return [row[1],dec(row[2]) if row[2] is not None else None]
    def valid(self,s,v):
        height,root,bal,seen=self.state()
        ident,w,d,a,prev=v
        return s==height+1 and prev==root and ident not in seen and w!=d and w in (0,1) and d in (0,1) and a>0 and bal[w]>=a
    def accept(self,s,b,v):
        if not self.valid(s,v):return None
        with self.db:
            row=self.db.execute("SELECT promised,accepted,value FROM slot WHERE s=?",(s,)).fetchone()
            if row is None or b<row[0]:return None
            if row[1]==b and dec(row[2])!=v:raise AssertionError("same ballot equivocation")
            self.db.execute("UPDATE slot SET promised=?,accepted=?,value=? WHERE s=?",(b,b,enc(v),s))
        return sig(self.n,"accept",[s,b,v])
    def commit(self,s,b,v,cert):
        assert verify(cert,"accept",[s,b,v])
        old=self.db.execute("SELECT value FROM committed WHERE s=?",(s,)).fetchone()
        if old is not None:
            assert dec(old[0])==v
            return False
        if s<=self.get("height"):return False  # certified checkpoint covers old prefix
        assert self.valid(s,v)
        _,_,bal,seen=self.state()
        ident,w,d,a,prev=v
        bal[w]-=a;bal[d]+=a
        seen.append(ident)
        with self.db:
            self.db.execute("INSERT INTO committed VALUES(?,?,?,?)",(s,b,enc(v),enc(cert)))
            for k,value in {"height":s,"root":digest([prev,s,v]),"balances":bal,"seen":seen}.items():self.put(k,value)
        assert sum(bal)==sum(GENESIS) and min(bal)>=0
        return True
    def checkpoint_vote(self,state):
        assert state==self.state()
        return [self.n,sig(self.n,"checkpoint",state)]
    def restore(self,state,cert):
        assert verify(cert,"checkpoint",state) and state[0]>=self.get("height")
        assert sum(state[2])==sum(GENESIS) and len(state[3])==state[0]
        with self.db:
            self.db.execute("DELETE FROM slot");self.db.execute("DELETE FROM committed")
            for k,v in zip(("height","root","balances","seen"),state):self.put(k,v)

class Trial:
    def __init__(self,seed,mode,scenario):
        self.seed=seed;self.mode=mode;self.scenario=scenario;self.rng=random.Random(seed)
        self.tmp=tempfile.TemporaryDirectory()
        self.nodes=[Node(n,Path(self.tmp.name)/f"{n}.db") for n in range(3)]
        self.stats=Counter();self.seq=0;self.t=0;self.q=[];self.props={};self.decisions={}
        self.offline=set();self.s=0;self.ballot=0
        self.lost=set();self.certified=[]
    def send(self,src,dst,kind,*args,loss=True):
        self.stats["messages"]+=1
        self.stats["bytes"]+=len(enc([src,dst,kind,args]))
        key=(src,dst,kind,enc(args))
        if loss and self.scenario=="loss" and key not in self.lost and self.rng.random()<.12:
            self.lost.add(key);self.stats["lost"]+=1;return
        self.seq+=1;heapq.heappush(self.q,(self.t+self.rng.randint(1,3),self.seq,src,dst,kind,args))
    def propose(self,n,v):
        self.ballot+=1;b=self.ballot
        self.props[b]=dict(n=n,v=v,promises={},votes={},accepted=False,done=False)
        self.stats["ballots"]+=1
        for a in range(3):self.send(n,a,"prepare",self.s,b)
        return b
    def dispatch(self,src,dst,kind,args):
        if dst in self.offline:
            self.stats["offline_drops"]+=1;return
        node=self.nodes[dst]
        if kind=="prepare":
            s,b=args
            row=node.prepare(s,b)
            if row is not None:self.send(dst,src,"promise",s,b,row)
        elif kind=="promise":
            s,b,row=args
            if b not in self.props:return
            p=self.props[b]
            if p["accepted"] or p["done"]:return
            p["promises"][src]=row
            if len(p["promises"])>=2:
                known=[r for r in p["promises"].values() if r[0]>=0]
                v=max(known,key=lambda r:r[0])[1] if known else p["v"]
                if v!=p["v"]:self.stats["adopted_prior"]+=1
                p["v"]=v;p["accepted"]=True
                for a in range(3):self.send(dst,a,"accept",s,b,v)
        elif kind=="accept":
            s,b,v=args
            signature=node.accept(s,b,v)
            if signature:self.send(dst,src,"vote",s,b,v,signature)
            else:self.stats["stale_or_invalid"]+=1
        elif kind=="vote":
            s,b,v,signature=args
            p=self.props.get(b)
            if p is None or p["done"]:return
            assert p["v"]==v and signature==sig(src,"accept",[s,b,v])
            p["votes"][src]=signature
            if len(p["votes"])>=2:
                cert=sorted(p["votes"].items());p["done"]=True
                assert verify(cert,"accept",[s,b,v])
                if s in self.decisions:assert self.decisions[s][1]==v
                else:self.decisions[s]=(b,v,cert)
                for a in range(3):self.send(dst,a,"commit",s,b,v,cert,loss=False)
        elif kind=="commit":
            s,b,v,cert=args
            if s<=node.get("height")+1:node.commit(s,b,v,cert)
        else:raise AssertionError(kind)
    def pump(self,until,crash=None):
        while self.q and self.q[0][0]<=until:
            self.t,_,src,dst,kind,args=heapq.heappop(self.q)
            self.dispatch(src,dst,kind,args)
            if crash and crash():
                self.offline.add(0);self.nodes[0].close();self.stats["coordinator_crashes"]+=1
                # Discard the failed proposer's volatile collector.
                for b in list(self.props):
                    if self.props[b]["n"]==0:del self.props[b]
                crash=None
        self.t=until
    def restore_node(self,n):
        if n in self.offline:
            self.nodes[n]=Node(n,Path(self.tmp.name)/f"{n}.db");self.offline.remove(n)
    def command(self,ident,root):
        w=ident%2;return [ident,w,1-w,1+(ident*37+self.seed)%50,root]
    def run(self,count=24):
        pending=list(range(count));checkpoint=None
        while pending:
            self.s+=1;self.props={};self.q=[]
            # Workload submits the next slot only after certified previous
            # slot is delivered. This is intentionally a focused serial log.
            state=self.nodes[1].state();assert state[0]==self.s-1
            v=self.command(pending[0],state[1])
            b0=self.propose(0,v)
            crash=self.scenario in ("predecision","postaccept") and self.s%4==1
            if crash:
                if self.scenario=="predecision":
                    self.offline.add(0);self.nodes[0].close();self.props.pop(b0);self.stats["coordinator_crashes"]+=1
                    self.pump(self.t+12)
                else:
                    def majority_accepted():
                        # Fault injector observes durable rows; no proposer
                        # sees this global state or uses it to form decisions.
                        return sum(n.db.execute("SELECT accepted FROM slot WHERE s=?",(self.s,)).fetchone()==(b0,) for n in self.nodes)>=2 and self.s not in self.decisions
                    self.pump(self.t+18,majority_accepted)
            if self.scenario=="minority" and self.s%4==1:
                # A single live acceptor cannot create a fresh certificate.
                for n in (0,1):
                    self.offline.add(n);self.nodes[n].close()
                self.props.pop(b0,None)
                self.propose(2,v)
                self.pump(self.t+24)
                assert self.s not in self.decisions
                self.stats["minority_blocked"]+=1
                self.restore_node(1)
            competing=self.command(pending[1],state[1]) if len(pending)>1 else v
            # Deliberately offer a conflicting-but-valid command to the
            # successor after a majority accepted the original command.
            # A correct prepare quorum must adopt the earlier accepted value.
            successor=competing if crash and self.scenario=="postaccept" else v
            if self.mode>=4 and len(pending)>1:
                self.propose(1,v if self.s%2 else competing)
                self.propose(2,competing if self.s%2 or crash else v)
                self.stats["parallel_rounds"]+=1
            for attempt in range(20):
                self.pump(self.t+24)
                if self.s in self.decisions:break
                leader=1+(attempt%2);self.propose(leader,successor);self.stats["takeovers"]+=1
            else:raise AssertionError("unresolved slot")
            b,chosen,cert=self.decisions[self.s]
            assert chosen[0] in pending
            if crash and self.scenario=="postaccept":
                assert chosen==v
                self.stats["prior_decision_preserved"]+=1
            self.certified.append((self.s,b,chosen,cert))
            self.restore_node(0)
            # Certified log catch-up for recovered replica (reliable focused
            # delivery; loss on consensus messages measured separately).
            for n in range(3):self.send(1,n,"commit",self.s,b,chosen,cert,loss=False)
            self.pump(self.t+12)
            states=[n.state() for n in self.nodes]
            assert states[0]==states[1]==states[2]
            pending.remove(chosen[0])
            if chosen[0]!=v[0]:self.stats["alternate_first"]+=1
            if self.mode==5 and self.s%6==0:
                state=states[0]
                ckcert=[self.nodes[n].checkpoint_vote(state) for n in (1,2)]
                assert verify(ckcert,"checkpoint",state)
                checkpoint=(state,ckcert)
                self.stats["checkpoints"]+=1;self.stats["snapshot_bytes"]+=len(enc(checkpoint))
            if self.mode==5 and self.s%6==3 and checkpoint is not None:
                # Model complete loss of replica 0's disk; install quorum
                # snapshot, replay only certified suffix, verify exact state.
                self.nodes[0].close();path=Path(self.tmp.name)/"0.db";path.unlink()
                self.nodes[0]=Node(0,path)
                state,ckcert=checkpoint;self.nodes[0].restore(state,ckcert)
                for s,b,cmd,cert in self.certified[state[0]:]:
                    self.nodes[0].commit(s,b,cmd,cert)
                    self.stats["snapshot_tail_entries"]+=1
                assert self.nodes[0].state()==self.nodes[1].state()
                self.stats["disk_recoveries"]+=1
        end=self.nodes[1].state()
        assert len(set(end[3]))==count and end[0]==count
        expected=GENESIS[:]
        for ident in range(count):
            _,w,d,a,_=self.command(ident,ROOT);expected[w]-=a;expected[d]+=a
        assert end[2]==expected
        for n in self.nodes:n.close()
        self.tmp.cleanup()
        return dict(seed=self.seed,mode=self.mode,scenario=self.scenario,decided=count,ticks=self.t,
            state_hash=digest(end),balance_hash=digest(end[2]),**{k:self.stats[k] for k in (
                "messages","bytes","lost","offline_drops","ballots","takeovers","coordinator_crashes",
                "adopted_prior","stale_or_invalid","parallel_rounds","alternate_first","checkpoints",
                "snapshot_bytes","disk_recoveries","snapshot_tail_entries","minority_blocked","prior_decision_preserved")})

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for seed in (401,402,403):
        for mode in (3,4,5):
            for scenario in ("normal","predecision","postaccept","loss","minority"):
                r=Trial(seed,mode,scenario).run()
                assert r==Trial(seed,mode,scenario).run()
                if mode==5:assert r["disk_recoveries"]>0
                if scenario=="postaccept":assert r["prior_decision_preserved"]==6 and r["adopted_prior"]>0
                if scenario=="minority":assert r["minority_blocked"]==6
                if mode>=4 and scenario=="normal":assert r["alternate_first"]>0
                rows.append(r);print(json.dumps(r),flush=True)
    assert len({r["balance_hash"] for r in rows if r["seed"]==401})==1
    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    print("PASS",len(rows),"focused H3-H5 configurations with exact repeats",flush=True)
if __name__=="__main__":main()
