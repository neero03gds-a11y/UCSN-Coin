import unittest
from types import SimpleNamespace
from spacetime_parents import SpaceTimeParents

class SpaceTimeTest(unittest.TestCase):
    def ledger(self):
        blocks=[SimpleNamespace(depth=i,h=bytes([i]),parents=() if i==0 else (0,),tx=(1,)) for i in range(5)]
        return SimpleNamespace(blocks=blocks,accepted=[{0,1,2,3}],initial=1,
            accept_times={1:{0:45},2:{0:48},3:{0:49}},roots={1:1,2:2,3:1},
            born={1:42,2:44,3:43},masks=[1,3,5,11,31])
    def test_same_window_remote_4d(self):
        a=SpaceTimeParents(1,[(0,0,0),(1,0,0),(3,3,3)],40,0,False)
        _,p,_,_=a.select(self.ledger(),0,50)
        self.assertIn(2,p);self.assertEqual(a.report()["st_parent_modes"]["4d"],1)
        self.assertNotIn(4,p)
    def test_no_future_or_unknown_parent(self):
        a=SpaceTimeParents(1,[(0,0,0),(1,0,0),(3,3,3)],40,0,False)
        l=self.ledger()
        _,p,_,_=a.select(l,0,80)
        self.assertLessEqual(set(p),l.accepted[0])
        self.assertEqual(a.report()["st_parent_modes"]["4d"],0)
    def test_planar_choice_and_learning(self):
        a=SpaceTimeParents(1,[(0,0,0),(1,0,0),(3,3,3)],40,0,True)
        l=self.ledger();l.accepted[0].remove(2)
        _,p,_,_=a.select(l,0,50)
        self.assertEqual(a.report()["st_parent_modes"]["2d"],1)
        self.assertEqual(a.report()["st_parent_updates"],2)
        a.select(l,0,51)
        self.assertEqual(a.report()["st_parent_updates"],2)
if __name__=="__main__":unittest.main()
