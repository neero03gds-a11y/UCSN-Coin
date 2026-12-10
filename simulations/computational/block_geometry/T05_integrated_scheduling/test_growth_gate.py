import sys,unittest
from pathlib import Path
from collections import Counter
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from growth_gate import GrowthGate,ue,rp,EPOCH,N,NODE_CAP,GROUPS

class GrowthTest(unittest.TestCase):
    def setUp(self):
        self.g=nx.path_graph(N)
        self.mob={(1,2)}
        self.s=GROUPS[0][0];self.d=GROUPS[-1][-1]
        self.path=tuple(zip(range(self.s,self.d),range(self.s+1,self.d+1)))
        self.pair=rp(self.s,self.d)
        self.initial={ue(*e) for e in self.g.edges}
    def epoch(self,gate,t,saturated=False):
        gate.reset()
        for _ in range(50):gate.observe(self.path[0],self.path,2)
        if saturated:
            gate.tx=[NODE_CAP*EPOCH]*N;gate.rx=gate.tx[:]
        return gate.propose(self.g,self.mob,t,{self.pair:50},{(self.s,self.d):50},Counter({self.pair:50}))
    def test_persistent_congestion_growth_preserves_original(self):
        gate=GrowthGate(self.mob,1)
        self.assertIsNone(self.epoch(gate,20))
        edge=self.epoch(gate,40)
        self.assertIsNotNone(edge)
        gate.activate(self.g,self.mob,edge)
        self.assertTrue(self.initial<={ue(*e) for e in self.g.edges})
        self.assertEqual(self.g.number_of_edges(),len(self.initial)+1)
        gate.observe(edge,(edge,),0)
        self.assertEqual(gate.growth_report()["growth_hops"],1)
        self.assertEqual(gate.metrics(self.mob)["original_mobile_edges"],1)
        self.assertIsNone(self.epoch(gate,60))
        self.assertEqual(gate.reasons["growth_cap"],1)
    def test_saturated_ports_prevent_growth(self):
        gate=GrowthGate(self.mob,4)
        self.assertIsNone(self.epoch(gate,20,True))
        self.assertIsNone(self.epoch(gate,40,True))
        self.assertEqual(gate.reasons["no_net_gain_or_ports"],1)
        self.assertEqual(self.g.number_of_edges(),len(self.initial))
    def test_no_demand_no_growth(self):
        gate=GrowthGate(self.mob,4)
        for t in (20,40,60):
            self.assertIsNone(gate.propose(self.g,self.mob,t,{}, {},Counter()))
        self.assertEqual(gate.proposed,0)
    def test_activation_cannot_reuse_growth_endpoint(self):
        gate=GrowthGate(self.mob,4)
        gate.activate(self.g,self.mob,(0,10))
        with self.assertRaises(AssertionError):
            gate.activate(self.g,self.mob,(0,12))
        self.assertTrue(self.initial<={ue(*e) for e in self.g.edges})
if __name__=="__main__":unittest.main()
