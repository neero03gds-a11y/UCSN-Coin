import unittest
from collections import defaultdict
import networkx as nx
from three_modes import ClassQueue, serve_classes, LocalMaps, Modes, USER, SYSTEM, BLOCK, parse_map

class ThreeModeTest(unittest.TestCase):
    def setUp(self):
        self.base=nx.Graph([(0,1),(1,2),(0,3),(3,2)])
        self.coords=[(0,0,0),(1,0,0),(2,0,0),(0,1,0)]
    def test_native_queues_and_borrowing(self):
        q=defaultdict(lambda:ClassQueue(lambda p:p[0]))
        for c in (USER,USER,USER,SYSTEM,BLOCK):q[(0,1)].append(((c,),0))
        got=[]
        tx,rx,ec,served,borrowed=serve_classes(q,[(0,1)],4,4,0,lambda e,item,c:got.append(c))
        self.assertEqual(len(got),4)
        self.assertEqual(dict(served),{USER:2,SYSTEM:1,BLOCK:1})
        self.assertFalse(borrowed)
        self.assertEqual(ec[(0,1)],4)
        self.assertEqual(len(q[(0,1)]),1)
        for _ in range(3):q[(0,1)].append(((USER,),0))
        tx,rx,ec,served,borrowed=serve_classes(q,[(0,1)],4,4,1,lambda *a:None)
        self.assertEqual(served[USER],4)
        self.assertEqual(borrowed[USER],2)
        self.assertFalse(q[(0,1)])
    def test_shared_edge_limit(self):
        q=defaultdict(lambda:ClassQueue(lambda p:p[0]))
        for c in (USER,SYSTEM,BLOCK):q[(0,1)].append(((c,),0))
        tx,rx,ec,served,borrowed=serve_classes(q,[(0,1)],4,2,0,lambda *a:None)
        self.assertEqual(ec[(0,1)],2)
        self.assertEqual(len(q[(0,1)]),1)
    def test_separate_modes_do_not_need_general_candidates(self):
        m=Modes(self.base,self.coords)
        self.assertEqual(m.pick(0,1,self.base,{},len,1,BLOCK,0,1000),((0,1),))
        p=m.pick(0,2,self.base,{},len,1,SYSTEM,0,0)
        self.assertEqual(p,((0,1),(1,2)))
        self.assertEqual(m.report()["user_candidate_search"],0)
    def test_map_learn_and_incomplete_fallback(self):
        m=LocalMaps(self.base,self.coords)
        self.assertIsNone(m.route(0,2,8,len))
        payload=m.payloads[1]
        node,records=parse_map(payload)
        self.assertEqual(node,1)
        self.assertIn(2,records)
        m.learn(0,payload)
        self.assertEqual(m.route(0,2,8,len),((0,1),(1,2)))
        self.assertIsNone(m.route(0,2,1,len))
        with self.assertRaises(AssertionError):
            m.learn(0,payload[:-1]+bytes([payload[-1]^1]))
    def test_system_crossover_only_under_congestion(self):
        m=Modes(self.base,self.coords)
        a=((0,1),(1,2));b=((0,3),(3,2))
        cost=lambda p:10 if p==a else len(p)
        self.assertEqual(m.pick(0,2,self.base,{(0,2):[a,b]},cost,1,SYSTEM,0,0),a)
        self.assertEqual(m.pick(0,2,self.base,{(0,2):[a,b]},cost,20,SYSTEM,1,0),b)
        self.assertEqual(m.report()["system_crossover"],1)

if __name__=="__main__":unittest.main()
