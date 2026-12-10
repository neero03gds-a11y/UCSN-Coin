import unittest
from collections import deque
from durable_owner import DurablePilot

class Harness:
    def __init__(self,seed=0,recover=True):
        self.bal=[100,0];self.fee=self.ops=0;self.credits=[];self.rejections=[];self.q=deque()
        self.txs=[(0,0,1,30,1,2,0),(0,1,0,20,1,0,3),(0,0,1,999,1,0,0)]
        self.p=DurablePilot(seed,[[0,1,2],[3,4,5]],[0,0,0,1,1,1],self.txs,[(0,3),(3,0),(0,3)],
            lambda s,d,j,phase:self.q.append((s,d,j,phase)),self.debit,self.credit,self.rejections.append,True,
            initial=self.bal,owners=[0,3],snapshot=lambda:(self.bal,self.fee,self.ops),recover=recover)
    def debit(self,j):
        _,s,d,a,f,u,_=self.txs[j]
        assert self.bal[s]>=a+f+u
        self.bal[s]-=a+f+u;self.fee+=f;self.ops+=u
    def credit(self,j):
        assert j not in self.credits
        self.credits.append(j)
        _,s,d,a,f,u,_=self.txs[j];self.bal[d]+=a
    def begin(self,j,ok):
        if ok:
            _,s,d,a,f,u,_=self.txs[j];self.p.persist_hold(j,s,a+f+u)
        self.p.begin(j,ok)
    def step(self):
        _,d,j,phase=self.q.popleft()
        assert self.p.receiver(j,phase)==d
        self.p.step(j,phase)
        assert sum(self.bal)+self.fee+self.ops+self.p.inflight==100
    def drain(self):
        while self.q:self.step()
    def cleanup(self):
        for db in self.p.db.values():db.close()
        self.p.tmp.cleanup()

class PersistentOwnerTest(unittest.TestCase):
    def test_source_rollback_and_postcommit_reopen(self):
        h=Harness(0)
        h.begin(0,True);h.drain()
        self.assertEqual(h.bal,[67,30])
        r=h.p.report()
        self.assertEqual(r["rolled_back"],1)
        self.assertEqual(r["postcommit_replays"],1)
        self.assertEqual(r["db_reopens"],2)
        self.assertEqual(r["atomic_postings"],2)
        self.assertTrue(r["durable_balance_match"])
    def test_destination_recovery_and_onward_spend(self):
        h=Harness(20)
        h.begin(0,True)
        while not h.credits:h.step()
        self.assertEqual(h.bal,[67,30])
        h.begin(1,True);h.drain()
        self.assertEqual(h.bal,[87,9]);self.assertEqual(h.fee+h.ops,4)
        r=h.p.report()
        self.assertGreaterEqual(r["rolled_back"],1)
        self.assertEqual(r["atomic_postings"],4)
        self.assertEqual(r["outbox_rows"],4)
    def test_persistent_hold_blocks_overreservation(self):
        h=Harness(recover=False)
        try:
            h.p.persist_hold(0,0,33)
            h.p.persist_hold(0,0,33)
            with self.assertRaises(AssertionError):h.p.persist_hold(2,0,68)
            self.assertEqual(h.p.db[0].execute("SELECT tx,w,amount FROM holds").fetchall(),[(0,0,33)])
            self.assertEqual(h.p.balance(0),100)
        finally:h.cleanup()
    def test_rejection_has_no_posting(self):
        h=Harness(recover=False)
        h.begin(2,False);h.drain()
        self.assertEqual(h.rejections,[2]);self.assertEqual(h.bal,[100,0])
        r=h.p.report()
        self.assertEqual(r["atomic_postings"],0)
        self.assertEqual(r["outbox_rows"],0)
        self.assertEqual(r["rejected"],1)
if __name__=="__main__":unittest.main()
