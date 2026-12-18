import unittest
from v3_parent_policy import Parent, modes, select, validate

def p(h,c,t=10,anc=()):
    return Parent(h,c,t,frozenset(anc))

class PolicyTests(unittest.TestCase):
    def test_modes(self):
        c=(0,0,0); a=p("a",(1,0,0))
        self.assertIn("2d",modes(c,100,a,p("b",(0,1,0))))
        self.assertIn("3d",modes(c,100,a,p("b",(0,0,1))))
        self.assertIn("4d",modes(c,100,a,p("b",(9,0,0))))
        self.assertEqual(modes(c,100,p("a",(8,0,0)),p("b",(9,0,0))),("free",))
    def test_same_coordinate(self):
        a,b=p("a",(1,0,0)),p("b",(1,0,0))
        self.assertEqual(select((0,0,0),100,[a,b]),("2d","a","b"))
    def test_order_and_validation(self):
        c=(0,0,0); a,b,d=p("a",(1,0,0)),p("b",(0,1,0)),p("d",(9,0,0),anc=("x","y"))
        expected=select(c,100,[a,b,d])
        self.assertEqual(expected,select(c,100,[d,b,a]))
        self.assertTrue(validate(c,100,[a,b,d],expected))
        self.assertFalse(validate(c,100,[a,b,d],("free","a","b")))
    def test_future_and_expired(self):
        c=(0,0,0); a=p("a",(1,0,0))
        self.assertEqual(modes(c,100,a,p("b",(9,0,0),100)),())
        self.assertNotIn("4d",modes(c,40000,a,p("b",(9,0,0))))
    def test_duplicate_hash(self):
        a=p("a",(1,0,0))
        with self.assertRaises(ValueError): select((0,0,0),100,[a,a])

if __name__=="__main__": unittest.main()
