import unittest
from borrowable_routes import BorrowableRoutes
P=[((0,i),(i,9)) for i in range(1,5)]

class BorrowTest(unittest.TestCase):
    def test_idle_and_block(self):
        r=BorrowableRoutes(2);cost=lambda p: 10+P.index(p)
        self.assertEqual(r.pick(0,9,P,cost,0,False,False,P[0]),P[0])
        self.assertFalse(r.state)
        self.assertEqual(r.pick(0,9,P,cost,1,True,False,P[0]),P[0])
        self.assertEqual(r.pick(0,9,P,cost,2,False,True,P[0]),P[0])
        self.assertEqual(r.pick(0,9,P,cost,10,False,False,P[0]),P[0])
        self.assertEqual(r.report()["idle_borrow"],1)
        self.assertEqual(r.report()["block_unchanged"],1)
    def test_remap_and_fallback(self):
        r=BorrowableRoutes(1);c={p:10+i for i,p in enumerate(P)}
        r.pick(0,9,P,c.__getitem__,0,True,False,P[0])
        self.assertEqual(r.pick(0,9,P[1:],c.__getitem__,1,True,False,P[1]),P[1])
        self.assertEqual(r.report()["invalid_remaps"],1)
        c[P[1]]=100;c[P[2]]=100;c[P[3]]=1
        self.assertEqual(r.pick(0,9,P[1:],c.__getitem__,2,True,False,P[3]),P[3])
        self.assertEqual(r.report()["system_fallback"],1)
    def test_one_path(self):
        r=BorrowableRoutes(2)
        for sys in (True,False):
            self.assertEqual(r.pick(0,9,P[:1],lambda p:1,0,sys,False,P[0]),P[0])
        self.assertEqual(r.report()["used_route_max"],1)
    def test_dynamic_switch(self):
        r=BorrowableRoutes(2);cost=lambda p:10+P.index(p)
        r.pick(0,9,P,cost,0,True,False,P[0])
        for _ in range(20):r.pick(0,9,P,cost,1,False,False,P[0])
        r.pick(0,9,P,cost,20,False,False,P[0])
        self.assertEqual(r.state[(0,9)]["active"],0)
        self.assertGreaterEqual(r.report()["role_switches"],4)
if __name__=="__main__":unittest.main()
