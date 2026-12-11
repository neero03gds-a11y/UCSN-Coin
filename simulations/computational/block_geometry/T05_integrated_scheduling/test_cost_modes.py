import sys,unittest,random
from pathlib import Path
from collections import defaultdict,deque
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_open_modes import OpenPaths
from cost_modes import CostModes
from three_modes import USER,SYSTEM,BLOCK

class CostModesTest(unittest.TestCase):
    def make(self,w=.5):
        g=nx.complete_graph(16)
        m=CostModes(g,[(0,0,0)]*16,401,defaultdict(deque),[0]*16,{},time_weight=w)
        return g,m,OpenPaths(g)
    def test_exact_pruning(self):
        for w in (0.,.25,.5,.75,1.):
            g,m,paths=self.make(w);rng=random.Random(3)
            for j in range(20):
                s,d=0,15
                ps=paths[s,d];weights={e:1+rng.random()*5 for a,b in g.edges for e in ((a,b),(b,a))}
                cost=lambda p:sum(weights[e] for e in p)
                for c in (USER,SYSTEM,BLOCK):
                    phase=1000 if c==BLOCK else 0
                    offset=(j*31+phase*7+s)%len(ps)
                    def key(pair):
                        i,p=pair
                        penalty=2*m.models[s].forward(m.features(p[0],c))[1] if c==USER else 0
                        return m.obj.score(len(p),cost(p)+penalty),(0 if c==BLOCK and len(p)==1 else 1,(i-offset)%len(ps)),p
                    expected=min(map(key,enumerate(ps)))[2]
                    self.assertEqual(m.pick(s,d,g,paths,cost,j,c,j,phase),expected)
            self.assertEqual(m.cost_route_report()["user_evaluated"]+m.cost_route_report()["user_pruned"],20*15)
    def test_direct_and_no_fixed_cap(self):
        g,m,paths=self.make(0)
        self.assertEqual(m.pick(0,15,g,paths,len,1,BLOCK,0,1000),((0,15),))
        self.assertEqual(m.cost_route_report()["block_pruned"],14)
        self.assertEqual(m.open_report()["block_max_candidates"],15)
    def test_time_weight_matters(self):
        g,m,paths=self.make(1)
        cost=lambda p:sum(100 if e==(0,15) else 1 for e in p)
        self.assertGreater(len(m.pick(0,15,g,paths,cost,1,SYSTEM,0,0)),1)
        g,m,paths=self.make(0)
        self.assertEqual(m.pick(0,15,g,paths,cost,1,SYSTEM,0,0),((0,15),))

if __name__=="__main__":unittest.main()
