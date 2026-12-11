import sys,unittest
from pathlib import Path
from collections import defaultdict,deque
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"I01_R2_DAG2_integrated/engine"))
from neural_selective import Activation,SelectiveModes
from neural_open_modes import OpenPaths
from three_modes import USER
from gate_controller import REG

class SelectiveTest(unittest.TestCase):
    def test_scopes(self):
        for remote in (False,True):
            ctx=(remote,0)
            self.assertFalse(Activation("off").decide(ctx))
            self.assertTrue(Activation("always").decide(ctx))
            self.assertEqual(Activation("remote").decide(ctx),remote)
    def test_adaptive_observed_loss(self):
        a=Activation("adaptive")
        for remote in (False,True):
            ctx=(remote,0)
            for i in range(8):
                on=a.decide(ctx)
                a.feedback(ctx,on,1.,(.1 if on else 1.) if remote else (1. if on else .1))
            self.assertEqual(a.observed[ctx,False],4)
            self.assertEqual(a.observed[ctx,True],4)
            # Ignore scheduled exploration; check the learned exploitation.
            a.count[ctx,False]+=2
            self.assertEqual(a.choose(ctx),remote)
    def test_no_local_inference_and_delivery_feedback(self):
        g=nx.complete_graph(64);paths=OpenPaths(g)
        r=SelectiveModes(g,[(0,0,0)]*64,401,defaultdict(deque),[0]*64,{},scope="remote")
        d=next(x for x in range(1,64) if REG[x]==REG[0])
        b=next(x for x in range(1,64) if REG[x]!=REG[0])
        for j,end in enumerate((d,b)):
            p=r.pick(0,end,g,paths,len,1,USER,j,0)
            pkt=(j,0,p,0)
            r.record_enqueue(p[0],pkt,USER,1)
            r.record_hop(pkt,USER,1,2)
            r.delivered((j,0,p,len(p)),3)
        report=r.scope_report()
        self.assertEqual(report["local_off"],1)
        self.assertEqual(report["remote_on"],1)
        self.assertEqual(report["feedback"],2)
        self.assertGreater(report["inferences"],0)
        self.assertFalse(r.samples)

if __name__=="__main__":unittest.main()
