"""T05.1: crash-recovery two-phase commit pilot, no Byzantine consensus.
All actors have their own durable SQLite state. The event harness observes but
never mutates another actor's financial state. Amounts in 1/10000 UCSN.
"""
import argparse, ast, csv, heapq, random, sqlite3, tempfile
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Tx:
    id: int
    src: int
    dst: int
    amount: int
    commission: int
    operating: int = 1000
    def payload(self): return repr((self.id,self.src,self.dst,self.amount,self.commission,self.operating))
    @property
    def debit(self): return self.amount+self.commission+self.operating
    @property
    def coord(self): return self.src+2

class Actor:
    def __init__(self, path):
        self.path=path; self.open()
    def open(self):
        self.db=sqlite3.connect(self.path)
        self.db.execute('PRAGMA synchronous=FULL')
    def crash(self): self.db.close(); self.db=None
    def close(self):
        if self.db is not None: self.db.close()

class Region(Actor):
    def __init__(self, path, region, initial):
        super().__init__(path); self.region=region
        self.db.executescript('CREATE TABLE wallet(balance INTEGER, commission INTEGER, operating INTEGER); CREATE TABLE holds(id INTEGER PRIMARY KEY, vote TEXT, state TEXT, amount INTEGER, payload TEXT NOT NULL);')
        with self.db: self.db.execute('INSERT INTO wallet VALUES(?,0,0)',(initial,))
    def wallet(self): return self.db.execute('SELECT * FROM wallet').fetchone()
    def record(self,i): return self.db.execute('SELECT vote,state,amount FROM holds WHERE id=?',(i,)).fetchone()
    def check_payload(self,x):
        row=self.db.execute('SELECT payload FROM holds WHERE id=?',(x.id,)).fetchone()
        assert row is None or row[0]==x.payload()
    def reserved(self): return self.db.execute("SELECT COALESCE(SUM(amount),0) FROM holds WHERE state='prepared'").fetchone()[0]
    def prepare(self,x):
        assert self.region in (x.src,x.dst)
        with self.db:
            self.check_payload(x); r=self.record(x.id)
            if r: return r[0] if r[1]!='abort' else 'no'
            hold=x.debit if self.region==x.src else 0
            vote='yes' if self.wallet()[0]-self.reserved()>=hold else 'no'
            self.db.execute('INSERT INTO holds VALUES(?,?,?,?,?)',(x.id,vote,'prepared' if vote=='yes' else 'rejected',hold if vote=='yes' else 0,x.payload()))
        return vote
    def decide(self,x,d):
        assert self.region in (x.src,x.dst) and d in ('commit','abort')
        with self.db:
            self.check_payload(x); r=self.record(x.id)
            if r and r[1] in ('commit','abort'):
                assert r[1]==d; return
            if d=='commit':
                assert r and r[0]=='yes' and r[1]=='prepared'
                if self.region==x.src:
                    self.db.execute('UPDATE wallet SET balance=balance-?,commission=commission+?,operating=operating+?',(x.debit,x.commission,x.operating))
                else:
                    self.db.execute('UPDATE wallet SET balance=balance+?',(x.amount,))
                self.db.execute("UPDATE holds SET state='commit' WHERE id=?",(x.id,))
            elif r:
                self.db.execute("UPDATE holds SET state='abort' WHERE id=?",(x.id,))
            else:
                # Tombstone prevents a delayed PREPARE from creating a new hold.
                self.db.execute("INSERT INTO holds VALUES(?,'no','abort',0,?)",(x.id,x.payload()))

class Coordinator(Actor):
    def __init__(self,path):
        super().__init__(path)
        self.db.executescript('CREATE TABLE tx(id INTEGER PRIMARY KEY, deadline INTEGER, decision TEXT, payload TEXT NOT NULL); CREATE TABLE votes(id INTEGER, region INTEGER, vote TEXT, PRIMARY KEY(id,region)); CREATE TABLE acks(id INTEGER, region INTEGER, PRIMARY KEY(id,region));')
    def start(self,x,deadline):
        with self.db: self.db.execute('INSERT INTO tx VALUES(?,?,NULL,?)',(x.id,deadline,x.payload()))
    def status(self,i): return self.db.execute('SELECT deadline,decision FROM tx WHERE id=?',(i,)).fetchone()
    def transaction(self,i):
        return Tx(*ast.literal_eval(self.db.execute('SELECT payload FROM tx WHERE id=?',(i,)).fetchone()[0]))
    def transactions(self):
        return [Tx(*ast.literal_eval(r[0])) for r in self.db.execute('SELECT payload FROM tx ORDER BY id')]
    def votes(self,i): return dict(self.db.execute('SELECT region,vote FROM votes WHERE id=?',(i,)))
    def acks(self,i): return {r[0] for r in self.db.execute('SELECT region FROM acks WHERE id=?',(i,))}
    def vote(self,i,region,v):
        with self.db:
            if self.status(i)[1] is not None: return
            old=self.votes(i).get(region)
            assert old is None or old==v
            self.db.execute('INSERT OR IGNORE INTO votes VALUES(?,?,?)',(i,region,v))
            votes=self.votes(i)
            if 'no' in votes.values(): self.db.execute("UPDATE tx SET decision='abort' WHERE id=? AND decision IS NULL",(i,))
            elif len(votes)==2: self.db.execute("UPDATE tx SET decision='commit' WHERE id=? AND decision IS NULL",(i,))
    def expire(self,i,t):
        with self.db: self.db.execute("UPDATE tx SET decision='abort' WHERE id=? AND decision IS NULL AND deadline<=?",(i,t))
    def ack(self,i,region,d):
        assert self.status(i)[1]==d
        with self.db: self.db.execute('INSERT OR IGNORE INTO acks VALUES(?,?)',(i,region))

# Time units are abstract ticks, not measured network milliseconds.
SCENARIOS=('normal','insufficient','overlap','loss_dup','partition','coordinator_pre','coordinator_post','participant_crash','sender_crash','abort_late','blocked','blocked_recover','random')

def run(scenario,seed):
    rng=random.Random(seed); q=[]; serial=0; sent=lost=dups=0
    random_fault=scenario in ('loss_dup','random')
    initial=[1000000,1000000] # 100 UCSN per region
    if scenario=='insufficient': initial[0]=10000
    amounts=[200000]
    if scenario=='overlap': amounts=[400000]*3
    if scenario=='random': amounts=[rng.randrange(1,50)*10000 for _ in range(12)]
    txs={i:Tx(i,i%2 if scenario=='random' else 0,1-i%2 if scenario=='random' else 1,a,a*(25 if i%2 else 50)//10000) for i,a in enumerate(amounts)}
    end=30 if scenario=='blocked' else 150
    deadline=8 if scenario=='abort_late' else 30
    outages={}
    if scenario in ('coordinator_pre','blocked','blocked_recover'): outages[2]=(1,999 if scenario=='blocked' else 40)
    if scenario=='participant_crash': outages[1]=(2,20)
    if scenario=='sender_crash': outages[0]=(2,20)
    if scenario=='random': outages={0:(7,19),3:(10,24)}
    decision_log={}; post_crashed=False; split_ticks=0; max_holds=0; first_complete={}; blocked_at_20=0; max_reserved=0
    def send(t,s,d,kind,x,value=''):
        nonlocal serial,sent,lost,dups
        sent+=1
        delay=rng.randint(1,4) if random_fault else 1
        if scenario=='abort_late' and kind=='prepare' and d==1: delay=12
        if scenario=='partition' and 2<=t<18 and (s==1 or d==1): lost+=1; return
        if random_fault and rng.random()<.20: lost+=1; return
        copies=2 if random_fault and rng.random()<.25 else 1; dups+=copies-1
        for c in range(copies):
            serial+=1; heapq.heappush(q,(t+delay+c,serial,s,d,kind,x,value))
    with tempfile.TemporaryDirectory() as tmp:
        actors=[Region(Path(tmp)/f'r{i}.db',i,initial[i]) for i in range(2)]+[Coordinator(Path(tmp)/f'c{i}.db') for i in range(2)]
        # Observer opens read-only connections to inspect durable state even when actor is offline.
        observers=[sqlite3.connect(a.path) for a in actors]
        for x in txs.values(): actors[x.coord].start(x,deadline)
        def decision(x): return observers[x.coord].execute('SELECT decision FROM tx WHERE id=?',(x.id,)).fetchone()[0]
        def rec(region,i): return observers[region].execute('SELECT vote,state,amount FROM holds WHERE id=?',(i,)).fetchone()
        for t in range(end+1):
            for i,a in enumerate(actors):
                off=outages.get(i)
                offline=off is not None and off[0]<=t<off[1]
                if offline and a.db is not None: a.crash()
                if not offline and a.db is None: a.open()
            while q and q[0][0]<=t:
                _,_,s,d,kind,x,v=heapq.heappop(q); i=x.id; a=actors[d]
                if a.db is None or (scenario=='partition' and 2<=t<18 and (s==1 or d==1)):
                    lost+=1; continue
                if kind=='prepare': send(t,d,x.coord,'vote',x,a.prepare(x))
                elif kind=='vote':
                    assert a.transaction(i)==x and s in (x.src,x.dst)
                    a.vote(i,s,v)
                    if scenario=='coordinator_post' and a.status(i)[1]=='commit' and not post_crashed:
                        # Commit has been flushed to SQLite, but no decision message sent yet.
                        post_crashed=True; outages[d]=(t,t+25); a.crash()
                elif kind=='decision': a.decide(x,v); send(t,d,x.coord,'ack',x,v)
                elif kind=='ack':
                    assert a.transaction(i)==x and s in (x.src,x.dst)
                    a.ack(i,s,v)
            for a in actors[2:]:
                if a.db is None: continue
                for x in a.transactions():
                    a.expire(x.id,t)
                    _,d=a.status(x.id)
                    if t%3==0:
                        if d is None:
                            for r in (x.src,x.dst):
                                if r not in a.votes(x.id): send(t,x.coord,r,'prepare',x)
                        else:
                            for r in (x.src,x.dst):
                                if r not in a.acks(x.id): send(t,x.coord,r,'decision',x,d)
            # Invariants: independent observer; no protocol reads these shared observations.
            wallets=[o.execute('SELECT * FROM wallet').fetchone() for o in observers[:2]]
            local=sum(sum(w) for w in wallets); effective=local; split=False; count=0; total_hold=0
            for r,o in enumerate(observers[:2]):
                holds=o.execute("SELECT COUNT(*),COALESCE(SUM(amount),0) FROM holds WHERE state='prepared' AND amount>0").fetchone()
                assert 0<=holds[1]<=wallets[r][0]; assert all(v>=0 for v in wallets[r]); count=max(count,holds[0]); total_hold+=holds[1]
            max_holds=max(max_holds,count); max_reserved=max(max_reserved,total_hold)
            for x in txs.values():
                d=decision(x); states=[rec(r,x.id) for r in (x.src,x.dst)]
                if x.id in decision_log: assert d==decision_log[x.id]
                if d: decision_log[x.id]=d
                applied=[bool(v and v[1]=='commit') for v in states]
                if any(applied): assert d=='commit'
                if d=='abort': assert not any(applied)
                if d=='commit':
                    # Logical conservation includes committed but not yet posted legs.
                    if not applied[0]: effective-=x.amount
                    if not applied[1]: effective+=x.amount
                    if applied[0]!=applied[1]: split=True
                if d and all(v and v[1]==d for v in states): first_complete.setdefault(x.id,t)
            assert effective==sum(initial)
            split_ticks+=split
            if t==20: blocked_at_20=sum(1 for x in txs.values() if x.id not in first_complete)
        decisions={i:decision(x) for i,x in txs.items()}
        final=[o.execute('SELECT * FROM wallet').fetchone() for o in observers[:2]]
        expected=[[v,0,0] for v in initial]
        for i,d in decisions.items():
            if d=='commit':
                x=txs[i]; expected[x.src][0]-=x.debit; expected[x.src][1]+=x.commission; expected[x.src][2]+=x.operating; expected[x.dst][0]+=x.amount
        if scenario!='blocked':
            assert len(first_complete)==len(txs) and all(decisions.values())
            assert final==[tuple(v) for v in expected]
            assert all(o.execute("SELECT COUNT(*) FROM holds WHERE state='prepared'").fetchone()[0]==0 for o in observers[:2])
            assert all(len(actors[x.coord].acks(i))==2 for i,x in txs.items())
        else:
            assert decisions=={0:None} and rec(0,0)[1]=='prepared' and rec(1,0)[1]=='prepared'
        if scenario=='overlap': assert list(decisions.values()).count('commit')==2 and max_holds==2
        if scenario=='insufficient': assert decisions[0]=='abort'
        if scenario=='abort_late': assert decisions[0]=='abort'
        if scenario in ('normal','coordinator_post','participant_crash','sender_crash','partition'): assert decisions[0]=='commit'
        if scenario=='blocked_recover': assert decisions[0]=='abort'
        for a in actors: a.close()
        for o in observers: o.close()
    return dict(scenario=scenario,seed=seed,requests=len(txs),commits=list(decisions.values()).count('commit'),aborts=list(decisions.values()).count('abort'),unresolved=list(decisions.values()).count(None),completed=len(first_complete),last_completion_tick=max(first_complete.values(),default=-1),blocked_at_20=blocked_at_20,max_concurrent_holds=max_holds,max_reserved_units=max_reserved,split_visibility_ticks=split_ticks,sent=sent,lost=lost,duplicate_copies=dups,final_balance_0=final[0][0],final_balance_1=final[1][0],commission=sum(w[1] for w in final),operating=sum(w[2] for w in final),invariants='PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',default='results.csv'); args=p.parse_args()
    rows=[run(s,seed) for s in SCENARIOS for seed in ((501,502,503) if s in ('random','loss_dup') else (501,))]
    with open(args.out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    for r in rows: print(r['scenario'],r['seed'],r['commits'],r['aborts'],r['unresolved'],r['last_completion_tick'],r['split_visibility_ticks'],r['invariants'])
