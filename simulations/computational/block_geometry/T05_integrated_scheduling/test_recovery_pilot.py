import unittest
from collections import deque
from recovery_pilot import RecoveryPilot,PROOF,RECEIPT

class Harness:
    def __init__(self,mode,seed=95):
        self.bal=[100,0];self.fee=self.ops=0;self.credits=[];self.rejections=[];self.q=deque();self.t=0
        self.txs=[(0,0,1,30,1,2,0),(0,1,0,20,1,0,3),(0,0,1,999,1,0,0)]
        self.p=RecoveryPilot(seed,[[0,1,2],[3,4,5]],[0,0,0,1,1,1],self.txs,[(0,3),(3,0),(0,3)],
            lambda s,d,j,phase:self.q.append((s,d,j,phase)),self.debit,self.credit,self.rejections.append,False,
            initial=self.bal,owners=[0,3],snapshot=lambda:(self.bal,self.fee,self.ops),
            recover=False,clock=lambda:self.t,restore=self.restore,mode=mode)
    def restore(self,n,wallet,holds):
        for w,b in wallet:self.bal[w]=b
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
        self.t+=1
        self.p.tick(self.t)
        if self.q:
            _,d,j,phase=self.q.popleft()
            assert self.p.receiver(j,phase)==d
            self.p.step(j,phase)
        assert sum(self.bal)+self.fee+self.ops+self.p.inflight==100
    def drain(self):
        for _ in range(12000):
            if not self.q and self.p.ready_to_finish() and set(self.p.pending)==self.p.acked:return
            self.step()
        raise AssertionError("drain failed")

class RecoveryTest(unittest.TestCase):
    def test_mid_vote_reconstruct(self):
        h=Harness(1);h.begin(0,True)
        while not h.p.source[0]:h.step()
        expected=dict(h.p.source[0])
        h.p.reopen(0);h.p.rebuild(0)
        self.assertEqual(h.p.source[0],expected)
        h.drain()
        self.assertEqual(h.bal,[67,30])
        self.assertEqual(h.p.report()["restored_requests"],1)
    def test_lost_proof_retry_from_durable_outbox(self):
        h=Harness(2,95);h.begin(0,True)
        while not h.p.cert:h.step()
        self.assertEqual(h.bal,[67,0])
        self.assertEqual(h.p.inflight,30)
        self.assertGreater(h.p.recovery["dropped_sends"],0)
        h.p.reopen(0);h.p.rebuild(0)
        h.drain()
        self.assertEqual(h.bal,[67,30]);self.assertEqual(h.credits,[0])
        r=h.p.report()
        self.assertGreater(r["retry_messages"],0)
        self.assertGreater(r["restored_timers"],0)
        self.assertEqual(r["transport_rows"],r["transport_acked"])
    def test_receiver_outage_and_onward_spend(self):
        h=Harness(2,401);h.p.offline[3]=40
        h.begin(0,True);h.drain()
        self.assertGreater(h.p.recovery["offline_deliveries"],0)
        h.begin(1,True);h.drain()
        self.assertEqual(h.bal,[87,9]);self.assertEqual(h.credits,[0,1])
        self.assertEqual(h.p.report()["destination_quorums"],2)
    def test_duplicate_delivery_and_receipt(self):
        h=Harness(1);h.begin(0,True)
        h.q.appendleft(h.q[0])
        h.drain()
        self.assertEqual(h.credits,[0])
        self.assertGreater(h.p.report()["duplicate_deliveries"],0)

if __name__=="__main__":unittest.main()
