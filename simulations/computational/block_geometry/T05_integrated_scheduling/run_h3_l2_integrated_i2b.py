#!/usr/bin/env python3
"""I2b research: one node-local SQLite transaction for wallet/proof/delivery.
Reuse I1/I2a unchanged through a small namespaced SQL adapter. The simulated
crash rolls back an uncommitted transaction, closes and reopens the node.
Not an OS power-loss benchmark or independent-device atomicity claim.
"""
import argparse, collections, heapq, json, random, re, sqlite3, tempfile
from pathlib import Path
from unittest.mock import patch
import run_h3_l2_integrated_i2a as i2a
from h3_wallet_replica import encode, decode, digest
from h3_message_adapter import fragment

i1=i2a.i1
old=i1.old
CONNECT=sqlite3.connect
TABLES=re.compile(r"\b(l2|objects|outgoing|incoming)\b",re.I)

class Scoped:
    """Namespace the existing fixed SQL schemas on one physical connection.
    Constructors run outside events. Nested with-statements cannot commit
    an enclosing node event. No SQL supplied by a network peer is executed.
    """
    def __init__(self,node,name):
        assert re.fullmatch(r"[a-zA-Z0-9_]+",name)
        self.node=node
        self.name=name
    def sql(self,s):
        return TABLES.sub(lambda m:self.name+"_"+m.group(0).lower(),s)
    def execute(self,s,*args):return self.node.db.execute(self.sql(s),*args)
    def executescript(self,s):
        assert not self.node.inside
        return self.node.db.executescript(self.sql(s))
    def __enter__(self):
        if not self.node.inside:self.node.db.__enter__()
        return self
    def __exit__(self,*args):
        if not self.node.inside:return self.node.db.__exit__(*args)
        return False
    def close(self):pass

class Crash(Exception):pass

class Node:
    def __init__(self,n,path,batch_state):
        self.n=n;self.path=path;self.batch_state=batch_state
        self.inside=False
        self.db=CONNECT(path/f"atomic-node-{n}.sqlite")
        self.db.execute("PRAGMA journal_mode=DELETE")
        self.db.execute("PRAGMA synchronous=FULL")
        def scoped(file,*a,**kw):
            return Scoped(self,Path(file).stem)
        with patch.object(sqlite3,"connect",scoped):
            self.local=i1.Local(n,path,batch_state)
            self.delivery=i2a.Delivery(n,path/f"delivery{n}.sqlite")
    def close(self):
        self.local.close();self.delivery.close();self.db.close()
    def event(self,fn):
        assert not self.inside and not self.db.in_transaction
        self.db.execute("BEGIN IMMEDIATE");self.inside=True
        try:
            out=fn()
            self.db.commit()
            return out
        except BaseException:
            self.db.rollback()
            raise
        finally:self.inside=False
    def snapshot(self):
        # Durable exact state including round snapshots and pending transport.
        return tuple(self.db.iterdump())
    def work(self,t,crash):
        out=self.local.tick()
        if out and crash=="tick":raise Crash("after wallet tick, before enqueue")
        self.delivery.enqueue(out,t)
        d=self.delivery
        for mid,body in d.db.execute("SELECT id,body FROM incoming WHERE done=0 ORDER BY rowid").fetchall():
            m=decode(body)
            if not self.local.ready(m):continue
            out=self.local.receive(m)
            if out and crash=="receive":raise Crash("after wallet receive, before enqueue")
            d._enqueue(out,t)
            d.db.execute("UPDATE incoming SET done=1 WHERE id=?",(mid,))
        return d.due(t)
    def counts(self):
        d=self.delivery.db
        a,acked=d.execute("SELECT COUNT(*),COALESCE(SUM(ack),0) FROM outgoing").fetchone()
        b,done=d.execute("SELECT COUNT(*),COALESCE(SUM(done),0) FROM incoming").fetchone()
        return a,acked,b,done

def run(path,scenario,seed):
    b=i1.batch.Fixture(path,seed,"normal")
    try:
        br=b.run()
        local_batch={n:b.nodes[n].load() for n in old.MEMBERS if b.active(n)}
    finally:b.close()
    nodes={n:Node(n,path,x) for n,x in local_batch.items()}
    rng=random.Random(seed+3000);q=[];seq=0;stats=collections.Counter();t=0
    injected=False
    def send(msgs):
        nonlocal seq
        for m in msgs:
            remote=m["src"]!=m["dst"]
            if remote:
                stats["wire_messages"]+=1
                stats["wire_bytes"]+=sum(map(len,fragment(m)))
            if remote and scenario=="loss" and rng.random()<.12:
                stats["lost"]+=1;continue
            seq+=1;heapq.heappush(q,(t+(rng.randint(1,12) if remote else 0),seq,m))
    def reopen(n):
        nodes[n].close()
        nodes[n]=Node(n,path,local_batch[n])
        stats["reopens"]+=1
    try:
        for t in range(6000):
            for n,node in list(nodes.items()):
                mode=scenario if not injected and scenario in ("tick","receive") and t>=10 else None
                before=node.snapshot() if mode else None
                try:out=node.event(lambda:node.work(t,mode))
                except Crash:
                    # No packet from the aborted event has been emitted.
                    assert mode and node.snapshot()==before
                    reopen(n)
                    assert nodes[n].snapshot()==before
                    stats["rollbacks"]+=1;injected=True
                    continue
                send(out)
            while q and q[0][0]<=t:
                _,_,m=heapq.heappop(q);node=nodes[m["dst"]]
                stats["events"]+=1;assert stats["events"]<300000
                out=node.event(lambda:node.delivery.receive(m))
                send(out)
            if all(x.local.planned() is None for x in nodes.values()) and not q and not any(x.delivery.pending() for x in nodes.values()):break
        else:raise AssertionError(("I2b timeout",scenario,seed))
        if scenario in ("tick","receive"):assert injected and stats["rollbacks"]==1
        if scenario=="loss":assert stats["lost"]>0
        states=[x.local.states() for x in nodes.values()];assert all(x==states[0] for x in states)
        s=states[0];order=br["order"];bal,fee,ops,ok,reject=i1.oracle(order)
        for w,x in s.items():
            assert x["balance"]==bal[w] and x["fee"]==fee[w] and x["ops"]==ops[w] and not x["holds"]
            assert x["terminal"]=={str(j):("debit" if j in ok else "reject") for j in order if i1.batch.REQUESTS[j]["source"]==w}
            assert x["credits"]=={str(j):i1.batch.REQUESTS[j]["amount"] for j in ok if i1.batch.REQUESTS[j]["destination"]==w}
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==sum(old.INITIAL.values())
        slots=sum(x["height"] for x in s.values());assert slots==3*len(ok)+len(reject)
        counts=[sum(v) for v in zip(*(x.counts() for x in nodes.values()))]
        assert len(set(counts))==1,counts
        for n in nodes:
            saved=nodes[n].snapshot()
            reopen(n)
            assert nodes[n].snapshot()==saved and nodes[n].local.planned() is None and not nodes[n].delivery.pending()
        return dict(scenario=scenario,seed=seed,order=order,input_hash=br["input_hash"],state_hash=digest(s),slots=slots,success=len(ok),reject=len(reject),finance_ticks=t,unique_messages=counts[0],**stats)
    finally:
        for n in nodes.values():n.close()

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    rows=[]
    for scenario in ("normal","tick","receive","loss"):
        for seed in range(2):
            with tempfile.TemporaryDirectory() as tmp:r=run(Path(tmp),scenario,seed)
            rows.append(r);print("I2B_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    groups=collections.defaultdict(set)
    for r in rows:groups[tuple(r["order"])].add(r["state_hash"])
    assert len(rows)==8 and all(len(v)==1 for v in groups.values())
    print("I2B_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
