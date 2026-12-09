#!/usr/bin/env python3
import unittest
from holdbook import HoldBook,reference_cancelled

class TestHoldBook(unittest.TestCase):
    def test_multiple_and_no_overdraw(self):
        balances=[1000,0];b=HoldBook(balances)
        self.assertTrue(b.reserve(1,0,600,0))
        self.assertTrue(b.reserve(2,0,300,1));self.assertEqual(b.available(0),100)
        self.assertFalse(b.reserve(3,0,101,2));self.assertEqual(b.peak_wallet,2)
        self.assertEqual(b.release(1,'settled'),(0,600,0));balances[0]-=600;balances[1]+=600;b.check_wallet(0)
        self.assertEqual(b.available(0),100);self.assertEqual(b.release(2,'expired'),(0,300,1))
        self.assertEqual(b.available(0),400);b.check_empty();self.assertEqual(sum(balances),1000)
    def test_idempotence_and_late_receipt(self):
        b=HoldBook([1000]);self.assertTrue(b.reserve(1,0,700,1));self.assertTrue(b.reserve(1,0,700,9))
        self.assertFalse(b.reserve(1,0,800,9));self.assertEqual(b.active[1],(0,700,1));self.assertEqual(b.created,1)
        self.assertEqual(b.release(1,'failed'),(0,700,1));self.assertIsNone(b.release(1,'settled'));self.assertFalse(b.reserve(1,0,700,10))
        self.assertEqual(b.available(0),1000);b.check_empty()
    def test_reference_cancellation_and_dependent_spend(self):
        txs=[(0,0,1,600,3,1,0),(1,1,2,500,2,1,0),(2,0,2,600,3,1,0)]
        bal,out,f,u,v=reference_cancelled([1000,0,0],txs,{0:'expired'})
        self.assertEqual(out,[False,False,True]);self.assertEqual(bal,[396,0,600]);self.assertEqual((f,u,v),(3,1,600))
        self.assertEqual(sum(bal)+f+u,1000)
if __name__=='__main__':unittest.main(verbosity=2)
