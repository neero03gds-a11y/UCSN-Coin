import unittest
from copy import deepcopy
from v3_block import build_block,verify_block,record
from v3_parent_envelope import digest

class BlockTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(hash="a",coord=[1,0,0],time_ms=1,parents=[]),
                   dict(hash="b",coord=[0,1,0],time_ms=2,parents=[])]
        self.d={"a":0,"b":0}
    def test_growth(self):
        rows=list(self.rows)
        for t in range(10,20):
            delays={r["hash"]:0 for r in rows}
            b=build_block("checkpoint-"+str(t),rows,(0,0,0),t,delays,["tx-"+str(t)],t)
            self.assertTrue(verify_block(b,"checkpoint-"+str(t),rows,(0,0,0),t,delays))
            rows.append(record(b))
        self.assertEqual(len({r["hash"] for r in rows}),12)
        self.assertEqual(sum(r["coord"]==[0,0,0] for r in rows),10)
    def test_hash(self):
        b=build_block("c",self.rows,(0,0,0),10,self.d,["tx"],1)
        bad=deepcopy(b);bad["body"]["transactions"]=["other"]
        self.assertFalse(verify_block(bad,"c",self.rows,(0,0,0),10,self.d))
        self.assertFalse(verify_block(b,"wrong",self.rows,(0,0,0),10,self.d))
    def test_duplicate_tx(self):
        with self.assertRaises(ValueError):
            build_block("c",self.rows,(0,0,0),10,self.d,["tx","tx"],1)
if __name__=="__main__": unittest.main()
