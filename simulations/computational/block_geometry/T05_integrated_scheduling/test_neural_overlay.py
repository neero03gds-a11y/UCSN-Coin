import sys,unittest
from pathlib import Path
from collections import defaultdict,deque
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_overlay import NeuralModes,LocalGrowthGate
from three_modes import USER,SYSTEM,BLOCK
from gate_controller import GROUPS,N,ue

class OverlayTest(unittest.TestCase):
    def test_bounded_route_and_actual_learning(self):
        g=nx.Graph([(0,1),(1,3),(0,2),(2,3)])
        q=defaultdict(deque);out=[0]*4
        m=NeuralModes(g,[(0,0,0)]*4,401,q,out,{})
        paths={(0,3):[((0,1),(1,3)),((0,2),(2,3))]}
        before=m.models[0].fingerprint()
        for j in range(32):
            p=m.pick(0,3,g,paths,lambda path:len(path),j,USER,j,0)
            self.assertIn(p,paths[0,3])
            pkt=(j,0,p,0)
            m.record_enqueue(p[0],pkt,USER,j)
            sample=m.record_hop(pkt,USER,j,j+5)
            if sample:m.train(*sample)
        self.assertNotEqual(before,m.models[0].fingerprint())
        self.assertEqual(m.neural_report()["route_neural_updates"],2)
        self.assertEqual(m.neural_report()["route_neural_decisions"],32)
    def test_other_classes_not_neural(self):
        g=nx.path_graph(3)
        m=NeuralModes(g,[(0,0,0)]*3,401,defaultdict(deque),[0]*3,{})
        paths={(0,2):[((0,1),(1,2))]}
        self.assertEqual(m.pick(0,2,g,paths,len,1,SYSTEM,0,0),((0,1),(1,2)))
        self.assertEqual(m.pick(0,1,g,{},len,1,BLOCK,0,1000),((0,1),))
        self.assertEqual(m.neural_report()["route_neural_decisions"],0)
    def test_local_growth_keeps_initial_edges(self):
        g=nx.path_graph(N);mob={(1,2)}
        a,b=GROUPS[0][0],GROUPS[-1][-1]
        path=tuple(zip(range(a,b),range(a+1,b+1)))
        original={ue(*e) for e in g.edges}
        gate=LocalGrowthGate(mob,1)
        for t in (20,40):
            for i in range(8):gate.observe_local(path[0],path,3,USER,0)
            new=gate.propose(g,mob,t,{}, {},{})
            gate.reset()
            if t==20:self.assertIsNone(new)
        self.assertEqual(new,ue(a,b))
        gate.activate(g,mob,new)
        self.assertTrue(original<={ue(*e) for e in g.edges})
        self.assertEqual(g.number_of_edges(),len(original)+1)
    def test_no_growth_from_block_traffic(self):
        g=nx.path_graph(N);mob={(1,2)}
        gate=LocalGrowthGate(mob,4)
        for t in (20,40):
            for i in range(60):gate.observe_local((0,1),((0,1),),3,BLOCK,0)
            self.assertIsNone(gate.propose(g,mob,t,{}, {},{}))
            gate.reset()
        self.assertEqual(gate.local_epoch_samples,0)

if __name__=="__main__":unittest.main()
