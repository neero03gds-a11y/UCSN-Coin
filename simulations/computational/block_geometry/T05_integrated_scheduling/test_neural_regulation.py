import sys,unittest
from pathlib import Path
from collections import defaultdict,deque
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_regulation import RegulatedModes,CoordinationRank,helper_choice
from neural_open_modes import OpenPaths
from three_modes import USER

class RegulationTest(unittest.TestCase):
    def make(self):
        g=nx.complete_graph(4)
        return g,RegulatedModes(g,[(0,0,0)]*4,401,defaultdict(deque),[0]*4,{})
    def test_load_and_error_change_sampling(self):
        g,m=self.make()
        self.assertEqual(m.sample_interval(0),8)
        m.qout[0]=24;self.assertEqual(m.sample_interval(0),64)
        m.qout[0]=0;m.ema[0]=.05;self.assertEqual(m.sample_interval(0),32)
        m.ema[0]=.2;self.assertEqual(m.sample_interval(0),16)
    def test_snapshot_and_deterministic_fallback(self):
        g,m=self.make();p=OpenPaths(g);before=m.models[0].fingerprint();blob=m.snapshot(0)
        m.train(0,(.1,.2,.3,1),.2)
        self.assertNotEqual(before,m.models[0].fingerprint())
        self.assertFalse(m.restore(0,blob[:-1]+b"x"))
        a=m.pick(0,3,g,p,len,1,USER,1,0)
        self.assertIn(0,m.disabled)
        self.assertTrue(m.restore(0,blob))
        self.assertEqual(before,m.models[0].fingerprint());self.assertNotIn(0,m.disabled)
        self.assertIn(a,p[0,3])
    def test_coordinator_eligibility_and_learning(self):
        r=CoordinationRank(1,.8);m={0:(1,1,1),1:(1,1,1),2:(0,0,0)}
        for _ in range(80):
            r.observe(0,1,1,1,35)
            r.observe(1,1,1,1,2)
        self.assertEqual(r.rank({0,1},m),[1,0])
        self.assertNotIn(2,r.rank({0,1},m))
        self.assertEqual(r.model.updates,160)
    def test_work_placement_tradeoff(self):
        # Remote helper is fast but costs additional communication.
        hops=lambda a,b:abs(a-b)
        estimate=lambda a,b:abs(a-b)
        load=lambda n:100 if n==0 else 0
        self.assertEqual(helper_choice([0,5],0,0,0,load,estimate,hops,0),0)
        self.assertEqual(helper_choice([0,5],0,0,0,load,estimate,hops,1),5)
if __name__=="__main__":unittest.main()
