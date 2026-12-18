import unittest
from v3_checkpoint_adapter import snapshot,proposal,validate

class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(hash="a",coord=[1,0,0],time_ms=1,parents=[]),
                   dict(hash="b",coord=[1,0,0],time_ms=2,parents=["a"]),
                   dict(hash="c",coord=[9,0,0],time_ms=3,parents=["a","b"])]
        self.d={"a":0,"b":0,"c":0}
    def test_ancestors(self):
        p=snapshot(self.rows)
        self.assertEqual(p[2].ancestors,frozenset({"a","b"}))
        self.assertEqual(p[0].coord,p[1].coord)
    def test_replay(self):
        e=proposal("checkpoint-a",self.rows,(0,0,0),100,self.d)
        self.assertTrue(validate(e,"checkpoint-a",self.rows,(0,0,0),100,self.d))
        self.assertFalse(validate(e,"checkpoint-b",self.rows,(0,0,0),100,self.d))
    def test_missing_and_noncausal(self):
        with self.assertRaises(ValueError): snapshot(self.rows[1:])
        bad=[dict(r) for r in self.rows];bad[1]["time_ms"]=1
        with self.assertRaises(ValueError): snapshot(bad)
    def test_duplicate(self):
        with self.assertRaises(ValueError): snapshot(self.rows+[self.rows[0]])
if __name__=="__main__": unittest.main()
