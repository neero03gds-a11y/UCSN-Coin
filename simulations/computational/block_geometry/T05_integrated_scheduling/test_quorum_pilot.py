import sqlite3,unittest
from collections import deque
from quorum_pilot import QuorumPilot,PROOF

class Harness:
    def __init__(self,duplicate=False):
        self.bal=[100,0];self.fees=0;self.credits=[];self.rejects=[]
        self.q=deque()
        self.txs=[(0,0,1,30,1,2,0),(0,1,0,20,1,0,3),(0,0,1,999,1,0,0)]
        self.p=QuorumPilot(401,[[0,1,2],[3,4,5]],[0,0,0,1,1,1],self.txs,[(0,3),(3,0),(0,3)],
                           lambda s,d,j,phase:self.q.append((s,d,j,phase)),self.debit,self.credit,self.rejects.append,duplicate)
    def debit(self,j):
        _,s,d,a,f,u,_=self.txs[j]
        assert self.bal[s]>=a+f+u
        self.bal[s]-=a+f+u;self.fees+=f+u
    def credit(self,j):
        assert j not in self.credits
        self.credits.append(j)
        _,s,d,a,f,u,_=self.txs[j]
        self.bal[d]+=a
    def step(self):
        _,d,j,phase=self.q.popleft()
        assert self.p.receiver(j,phase)==d
        self.p.step(j,phase)
        assert sum(self.bal)+self.fees+self.p.inflight==100
    def drain(self):
        while self.q:self.step()
    def cleanup(self):
        for db in self.p.db.values():db.close()
        self.p.tmp.cleanup()

class QuorumTest(unittest.TestCase):
    def test_credit_after_quorum_and_reuse(self):
        h=Harness()
        h.p.begin(0,True)
        while not h.p.cert:h.step()
        self.assertEqual(h.bal,[67,0])
        self.assertEqual(h.p.inflight,30)
        while 0 not in h.credits:h.step()
        self.assertEqual(h.bal,[67,30])
        h.p.begin(1,True);h.drain()
        self.assertEqual(h.bal,[87,9]);self.assertEqual(h.fees,4)
        r=h.p.report()
        self.assertEqual(r["destination_quorums"],2)
        self.assertEqual(r["acknowledged"],2)
    def test_rejection_and_duplicates(self):
        h=Harness(True)
        h.p.begin(0,True);h.p.begin(0,True);h.p.begin(2,False)
        h.drain()
        self.assertEqual(h.credits,[0]);self.assertEqual(h.rejects,[2])
        self.assertEqual(h.bal,[67,30])
        r=h.p.report()
        self.assertEqual(r["source_quorums"],2)
        self.assertEqual(r["rejected"],1)
        self.assertEqual(r["destination_quorums"],1)
    def test_bad_certificate_rejected(self):
        h=Harness()
        try:
            h.p.begin(0,True)
            while not h.p.cert:h.step()
            original=h.p.wire[0,PROOF]
            h.p.wire[0,PROOF]=original[:-1]+bytes([original[-1]^1])
            while h.q and h.q[0][3]!=PROOF:h.step()
            with self.assertRaises(AssertionError):h.step()
            self.assertEqual(h.bal,[67,0])
            self.assertEqual(h.credits,[])
        finally:h.cleanup()
    def test_durable_rows_and_conflict_rejected(self):
        h=Harness()
        try:
            h.p.begin(0,True);h.drain()
            db=sqlite3.connect(h.p.db[0].execute("PRAGMA database_list").fetchone()[2])
            self.assertIsNotNone(db.execute("SELECT payload FROM journal WHERE tx=0 AND stage='source_decision'").fetchone())
            db.close()
            with self.assertRaises(AssertionError):h.p.record(0,0,"source_decision",b"conflicting")
        finally:h.cleanup()
if __name__=="__main__":unittest.main()
