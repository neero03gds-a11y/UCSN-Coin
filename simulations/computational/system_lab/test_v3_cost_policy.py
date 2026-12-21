import unittest
from fractions import Fraction
from v3_parent_policy import Parent
from v3_cost_policy import select_cost, validate_cost

class CostTests(unittest.TestCase):
    def setUp(self):
        self.c=(0,0,0)
        self.ps=[Parent("a",(1,0,0),10,frozenset()),Parent("b",(0,1,0),10,frozenset()),Parent("c",(9,0,0),10,frozenset({"x","y"}))]
        self.d={"a":0,"b":0,"c":1000000}
    def test_tradeoff(self):
        self.assertIn("c",select_cost(self.c,100,self.ps,self.d,time_weight=0))
        self.assertEqual(select_cost(self.c,100,self.ps,self.d,time_weight=1),("2d","a","b"))
    def test_replay(self):
        p=select_cost(self.c,100,self.ps,self.d,time_weight=Fraction(1,2))
        self.assertTrue(validate_cost(self.c,100,list(reversed(self.ps)),self.d,p))
        self.assertFalse(validate_cost(self.c,100,self.ps,self.d,("free","a","b")))
    def test_explicit_mode_must_have_eligible_parents(self):
        self.assertIsNone(select_cost((100, 100, 100), 100, self.ps, self.d, required_mode="2d"))
        self.assertIsNone(select_cost(self.c, 40000, self.ps, self.d, required_mode="4d"))
        with self.assertRaisesRegex(ValueError, "unknown construction mode"):
            select_cost(self.c, 100, self.ps, self.d, required_mode="unknown")

    def test_invalid_snapshot(self):
        with self.assertRaises(ValueError): select_cost(self.c,100,self.ps,{"a":0})
        with self.assertRaises(ValueError): select_cost(self.c,100,self.ps,self.d,time_weight=2)
if __name__=="__main__": unittest.main()
