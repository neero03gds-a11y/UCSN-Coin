import sys,unittest
from pathlib import Path
from collections import defaultdict,deque
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_open_modes import OpenPaths,OpenModes,OpenGrowthGate
from three_modes import USER,SYSTEM,BLOCK
from gate_controller import N,REG,ue

class OpenTest(unittest.TestCase):
    def test_every_reachable_first_hop_and_no_loop(self):
        g=nx.complete_graph(16)
        p=OpenPaths(g)[0,15]
        self.assertEqual(len(p),15)
        self.assertEqual({path[0][1] for path in p},set(range(1,16)))
        for path in p:
            self.assertEqual(path[-1][1],15)
            self.assertEqual(len({0,*[e[1] for e in path]}),len(path)+1)
    def test_all_three_modes_can_change_path(self):
        g=nx.complete_graph(16);p=OpenPaths(g)
        m=OpenModes(g,[(0,0,0)]*16,401,defaultdict(deque),[0]*16,{})
        cost=lambda path:sum(100 if e==(0,15) else 1 for e in path)
        for c in (USER,SYSTEM,BLOCK):
            route=m.pick(0,15,g,p,cost,1,c,1,1000 if c==BLOCK else 0)
            self.assertNotEqual(route,((0,15),))
            self.assertGreater(len(route),1)
        self.assertEqual(m.open_report()["block_detours"],1)
        self.assertEqual(m.open_report()["user_max_candidates"],15)
        self.assertEqual(m.open_report()["system_max_candidates"],15)
        self.assertEqual(m.open_report()["block_max_candidates"],15)
    def test_more_than_eight_additions_and_repeated_endpoint(self):
        g=nx.path_graph(N);mob={(1,2)};original={ue(*e) for e in g.edges}
        gate=OpenGrowthGate(mob)
        targets=[b for b in range(2,N) if REG[b]!=REG[0]][:10]
        self.assertEqual(len(targets),10)
        t=0
        for b in targets:
            path=tuple(zip(range(b),range(1,b+1)))
            for _ in range(2):
                t+=20
                for i in range(8):gate.observe_local(path[0],path,3,USER,0)
                new=gate.propose(g,mob,t,{},{},{})
                gate.reset()
            self.assertEqual(new,ue(0,b))
            gate.activate(g,mob,new)
        self.assertEqual(gate.activated,10)
        self.assertEqual(sum(0 in e for e in gate.added),10)
        self.assertTrue(original<={ue(*e) for e in g.edges})
    def test_physical_spare_still_required(self):
        g=nx.path_graph(N);mob={(1,2)};gate=OpenGrowthGate(mob)
        b=next(b for b in range(2,N) if REG[b]!=REG[0])
        path=tuple(zip(range(b),range(1,b+1)))
        for t in (20,40):
            for i in range(8):gate.observe_local(path[0],path,3,USER,0)
            gate.tx[0]=80
            self.assertIsNone(gate.propose(g,mob,t,{},{},{}))
            gate.reset()
        self.assertEqual(gate.activated,0)
if __name__=="__main__":unittest.main()
