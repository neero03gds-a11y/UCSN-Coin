"""Bind original logical role groups to current physical services at dispatch.

The original input/receipt multiplicity is not changed by remapping.
An already dispatched request remains pinned; its later migration/retry
needs a separate generation-aware transport gate. No funds logic here.
"""
import unittest

def plan_roles(original, wallets, leader):
    assert len(original)==len(wallets)==2
    targets=tuple(leader(w) for w in wallets)
    # A single original message covers both roles when initially co-located.
    # This gate's common node takeover maps that group to one replacement.
    if original[0]==original[1]:
        assert targets[0]==targets[1], "split original coalesced role group unsupported"
    routes=tuple((targets[0],3) if n==original[0] else (targets[1],4)
                 for n in sorted(set(original)))
    assert len(routes)==len(set(original))
    return targets,routes

class RolePlans:
    def __init__(self):
        self.targets={}
    def bind(self,j,original,wallets,leader):
        assert j not in self.targets, "role dispatch must happen once"
        targets,routes=plan_roles(original,wallets,leader)
        self.targets[j]=targets
        return targets,routes
    def get(self,j,original):
        return self.targets.get(j,original)

class TestRolePlans(unittest.TestCase):
    def plan(self,original,mapped):
        return plan_roles(original,(10,20),{10:mapped[0],20:mapped[1]}.__getitem__)
    def test_h0_original_order(self):
        self.assertEqual(self.plan((8,3),(8,3)),((8,3),((3,4),(8,3))))
    def test_source_switch(self):
        self.assertEqual(self.plan((8,55),(9,55)),((9,55),((9,3),(55,4))))
    def test_destination_switch(self):
        self.assertEqual(self.plan((51,8),(51,9)),((51,9),((9,4),(51,3))))
    def test_original_coalesced_group(self):
        self.assertEqual(self.plan((8,8),(9,9)),((9,9),((9,3),)))
        with self.assertRaises(AssertionError):
            self.plan((8,8),(9,10))
    def test_distinct_roles_remain_distinct_at_same_replacement(self):
        self.assertEqual(self.plan((8,9),(9,9)),((9,9),((9,3),(9,4))))
    def test_bound_route_is_not_silently_retargeted_or_dispatched_twice(self):
        p=RolePlans()
        self.assertEqual(p.get(0,(8,55)),(8,55))
        p.bind(0,(8,55),(10,20),{10:9,20:55}.__getitem__)
        self.assertEqual(p.get(0,(8,55)),(9,55))
        with self.assertRaises(AssertionError):
            p.bind(0,(8,55),(10,20),{10:8,20:55}.__getitem__)

def verify():
    result=unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(TestRolePlans))
    assert result.wasSuccessful()
    print("ROLE_ROUTE_FOCUSED_PASS",result.testsRun,flush=True)

if __name__=="__main__":verify()
