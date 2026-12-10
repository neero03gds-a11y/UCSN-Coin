import unittest
from cost_time_objective import Resources,Prices,Objective,pareto,from_integrated
class ObjectiveTest(unittest.TestCase):
    def test_components_and_units(self):
        self.assertAlmostEqual(Prices().cost(Resources(10,4,50,1,3,10000)),26)
    def test_tradeoff(self):
        self.assertGreater(Objective(100,10,.8).improvement(100,10,120,5),0)
        self.assertLess(Objective(100,10,.1).improvement(100,10,120,5),0)
    def test_pareto_feasible_only(self):
        a=dict(cost=1,delay=3,feasible=True)
        b=dict(cost=3,delay=1,feasible=True)
        c=dict(cost=3,delay=4,feasible=True)
        d=dict(cost=0,delay=0,feasible=False)
        self.assertEqual(pareto([a,b,c,d]),[a,b])
    def test_unknown_cost_not_claimed_measured(self):
        x=from_integrated(dict(candidate="r2",profile="hotspot",recovery_mode=0,hop_kb_tx=10,offered=10,cpu_units=20,system_p95_ms=100))
        self.assertEqual(x["partial_cost"],11)
        self.assertIn("edge_ticks",x["excluded"])
if __name__=="__main__":unittest.main()
