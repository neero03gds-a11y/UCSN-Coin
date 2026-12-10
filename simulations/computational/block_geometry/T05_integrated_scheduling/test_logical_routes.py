import unittest
from logical_routes import RouteRoles

P=[((0,i),(i,9)) for i in range(1,5)]

class RolesTest(unittest.TestCase):
    def test_exclusivity_and_dynamic_switch(self):
        r=RouteRoles(2);cost=lambda p:P.index(p)+1
        self.assertEqual(r.pick(0,9,P,cost,0,True),P[0])
        self.assertNotEqual(r.pick(0,9,P,cost,0,False),P[0])
        # Fill previous demand window with user traffic, then observe both shared lanes change.
        for _ in range(30):r.pick(0,9,P,cost,1,False)
        self.assertNotEqual(r.pick(0,9,P,cost,20,False),P[0])
        self.assertEqual(r.report()["dynamic_role_switches"],2)
        for _ in range(30):r.pick(0,9,P,cost,21,True)
        r.pick(0,9,P,cost,40,True)
        self.assertEqual(r.report()["dynamic_role_switches"],4)
    def test_invalid_path_remap(self):
        r=RouteRoles(1);cost=lambda p:P.index(p)+1
        self.assertEqual(r.pick(0,9,P,cost,0,True),P[0])
        self.assertEqual(r.pick(0,9,P[1:],cost,1,True),P[1])
        self.assertEqual(r.report()["fixed_invalid_remaps"],1)
        self.assertNotEqual(r.pick(0,9,P[1:],cost,1,False),P[1])
    def test_congestion_remap(self):
        r=RouteRoles(1);costs={p:i+1 for i,p in enumerate(P)}
        r.pick(0,9,P,costs.__getitem__,0,True)
        costs[P[0]]=100
        self.assertEqual(r.pick(0,9,P,costs.__getitem__,20,True),P[1])
        self.assertEqual(r.report()["fixed_congestion_remaps"],1)
    def test_insufficient_diversity(self):
        r=RouteRoles(2);cost=lambda p:P.index(p)+1
        self.assertEqual(r.pick(0,9,P[:2],cost,0,True),P[0])
        self.assertEqual(r.pick(0,9,P[:2],cost,0,False),P[1])
        self.assertEqual(r.report()["reduced_dynamic_epochs"],1)
        self.assertEqual(r.pick(0,9,P[:1],cost,1,False),P[0])
        self.assertEqual(r.report()["degraded_messages"],1)

if __name__=="__main__":unittest.main()
