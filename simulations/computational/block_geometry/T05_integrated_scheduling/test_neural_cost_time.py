import sys,unittest
from pathlib import Path
from collections import Counter,defaultdict,deque
from types import SimpleNamespace
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_cost_time import Tradeoff,ContextPolicy,SpaceTimeParents,CostModes,CostGrowth
from neural_open_modes import OpenPaths
from three_modes import USER,SYSTEM,BLOCK
from gate_controller import N,REG,ue

class CostTest(unittest.TestCase):
    def test_cost_time_tradeoff(self):
        cheap=(.1,.9);fast=(.9,.1)
        self.assertLess(Tradeoff(.2).loss(*cheap),Tradeoff(.2).loss(*fast))
        self.assertGreater(Tradeoff(.8).loss(*cheap),Tradeoff(.8).loss(*fast))
    def test_context_learning_and_deterministic_off(self):
        p=ContextPolicy(("simple","search"),Tradeoff(.5),True)
        est={"simple":(.1,.2),"search":(.2,.3)}
        self.assertEqual(p.choose(0,est),"simple")
        p.update(0,"simple",1.,1.)
        self.assertEqual(p.choose(0,est),"search")
        p.update(0,"search",.1,.1)
        self.assertEqual(p.choose(0,est),"search")
        off=ContextPolicy(("simple","search"),Tradeoff(.5),False)
        off.update(0,"simple",1.,1.)
        self.assertEqual(off.choose(0,est),"simple")
    def test_time_window_never_references_unaccepted_block(self):
        blocks=[SimpleNamespace(depth=i,h=bytes([i]),parents=() if i<2 else (0,1),tx=(1,)) for i in range(6)]
        ledger=SimpleNamespace(blocks=blocks,accepted=[{0,1,2,3,4}],initial=2,
             accept_times={2:{0:7},3:{0:9},4:{0:12}},roots={2:0,3:63,4:40},born={2:4,3:5,4:8},
             masks=[1,2,7,11,19,35])
        p=SpaceTimeParents(401,N,window=40)
        for t in (12,13,14,15,16,17):
            _,parents,_,_=p.select(ledger,0,t)
            self.assertEqual(len(parents),2)
            self.assertLessEqual(set(parents),ledger.accepted[0])
            self.assertNotIn(5,parents)
        self.assertEqual(p.report()["geometry_available_4d"],6)
        self.assertGreater(p.report()["geometry_4d"],0)
        self.assertGreater(p.report()["geometry_same_window_parents"],0)
    def test_all_three_modes_feedback(self):
        g=nx.complete_graph(5)
        q=defaultdict(deque)
        r=CostModes(g,[(0,0,0)]*5,401,q,[0]*5,{},weight=.5)
        paths=OpenPaths(g)
        for j,c in enumerate((USER,SYSTEM,BLOCK)):
            p=r.pick(0,4,g,paths,len,1,c,j,0 if c!=BLOCK else 1000)
            r.delivered((j,0 if c!=BLOCK else 1000,p,len(p)),5)
        self.assertEqual(r.cost_report()["route_feedback"],3)
    def test_growth_cost_and_safe_retirement(self):
        g=nx.path_graph(N);mob={(1,2)};original={ue(*e) for e in g.edges}
        b=next(b for b in range(4,N) if REG[b]!=REG[0])
        path=tuple(zip(range(b),range(1,b+1)))
        gate=CostGrowth(mob,.5)
        for t in (20,40):
            for i in range(8):gate.observe_local(path[0],path,3,USER,0)
            edge=gate.propose(g,mob,t,{},{},{})
            gate.reset()
        self.assertEqual(edge,ue(0,b))
        gate.activate(g,mob,edge)
        self.assertEqual(gate.setup_cost,4)
        for t in (60,80,100):
            gate.propose(g,mob,t,{},{},{})
            gate.reset()
        reserved=Counter({edge:1});queues=defaultdict(deque)
        self.assertIsNone(gate.retire_ready(g,mob,reserved,queues,100))
        reserved[edge]=0
        self.assertEqual(gate.retire_ready(g,mob,reserved,queues,100),edge)
        self.assertTrue(original<={ue(*e) for e in g.edges})
        self.assertEqual(gate.retired,1)
if __name__=="__main__":unittest.main()
