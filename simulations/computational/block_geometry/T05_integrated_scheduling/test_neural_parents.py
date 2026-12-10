import unittest
from types import SimpleNamespace
from neural_parents import TinyMLP,NeuralParents

class TestNeural(unittest.TestCase):
    def test_sgd_reduces_error_and_deterministic(self):
        a,b=TinyMLP(123),TinyMLP(123);x=(.8,.4,.6,.7);target=.12
        before=abs(a.forward(x)[1]-target)
        for _ in range(120):
            a.train(x,target);b.train(x,target)
        self.assertLess(abs(a.forward(x)[1]-target),before)
        self.assertEqual(a.fingerprint(),b.fingerprint())
        self.assertEqual(a.updates,120)
    def test_local_view_and_frozen_control(self):
        blocks=[SimpleNamespace(depth=i,h=bytes([i]),parents=() if i<2 else (0,1),tx=(1,)) for i in range(5)]
        ledger=SimpleNamespace(blocks=blocks,accepted=[{0,1,2,3}],initial=2,
             accept_times={2:{0:7},3:{0:9}},roots={2:0,3:1},born={2:4,3:5},masks=[1,2,7,11,19])
        a=NeuralParents(401,2,True);b=NeuralParents(401,2,False)
        for x in (a,b):
            _,p,_,_=x.select(ledger,0,10)
            self.assertEqual(len(p),2);self.assertLessEqual(set(p),ledger.accepted[0])
            self.assertNotIn(4,p)
        self.assertEqual(a.report()["nsn_updates"],2)
        self.assertEqual(b.report()["nsn_updates"],0)
        self.assertEqual(a.report()["nsn_local_samples"],2)
        a.select(ledger,0,11)
        self.assertEqual(a.report()["nsn_updates"],2)
    def test_newest_and_two_distinct_parents(self):
        blocks=[SimpleNamespace(depth=0,h=bytes([i]),parents=(),tx=()) for i in range(2)]
        ledger=SimpleNamespace(blocks=blocks,accepted=[{0,1}],initial=2,accept_times={},roots={},born={},masks=[1,2])
        r=NeuralParents(1,1)
        self.assertEqual(r.select(ledger,0,0)[1],(0,1))
if __name__=="__main__":unittest.main()
