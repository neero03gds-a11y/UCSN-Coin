import sys,unittest
from pathlib import Path
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from cost_growth import CostGrowthGate
from gate_controller import N,REG,ue,EPOCH
from three_modes import USER

class GrowthTest(unittest.TestCase):
    def make(self):
        g=nx.path_graph(N);mob={(1,2)}
        b=next(i for i in range(12,N) if REG[i]!=REG[0])
        return g,mob,b
    def qualify(self,gate,g,mob,b,t=0):
        p=tuple(zip(range(b),range(1,b+1)))
        for epoch in (1,2):
            for _ in range(8):gate.observe_local(p[0],p,3,USER,0)
            edge=gate.propose(g,mob,t+epoch*EPOCH,{},{},{})
            gate.reset()
        return edge
    def test_build_remote_and_preserve_original(self):
        g,mob,b=self.make();base=set(g.edges);gate=CostGrowthGate(mob)
        e=self.qualify(gate,g,mob,b)
        self.assertEqual(e,ue(0,b))
        gate.activate(g,mob,e,40)
        for _ in range(20):gate.account_tick()
        self.assertEqual(gate.cost_report()["cost_growth_edge_ticks"],20)
        self.assertTrue(base<=set(g.edges))
    def test_safe_retirement_and_blocked_inflight(self):
        g,mob,b=self.make();base=set(g.edges);gate=CostGrowthGate(mob)
        e=self.qualify(gate,g,mob,b);gate.activate(g,mob,e,40)
        for t in (100,120,140):
            self.assertIsNone(gate.retirement(g,mob,t,{e:1}))
            gate.reset()
        self.assertEqual(gate.blocked_retire,1)
        self.assertEqual(gate.retirement(g,mob,160,{}),e)
        self.assertEqual(set(g.edges),base)
        self.assertEqual(gate.retired,1)
    def test_active_edge_not_retired(self):
        g,mob,b=self.make();gate=CostGrowthGate(mob);e=self.qualify(gate,g,mob,b)
        gate.activate(g,mob,e,40)
        for t in (100,120,140,160):
            gate.edge_use[e]=50
            self.assertIsNone(gate.retirement(g,mob,t,{}))
            gate.reset()
        self.assertIn(e,gate.added)
    def test_saturated_ports(self):
        g,mob,b=self.make();gate=CostGrowthGate(mob);p=tuple(zip(range(b),range(1,b+1)))
        for t in (20,40):
            for _ in range(8):gate.observe_local(p[0],p,3,USER,0)
            gate.tx[0]=80
            self.assertIsNone(gate.propose(g,mob,t,{},{},{}));gate.reset()
if __name__=="__main__":unittest.main()
