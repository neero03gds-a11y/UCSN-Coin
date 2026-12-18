import unittest
from copy import deepcopy
from v3_block import build_block
from v3_mining_adapter import seal,verify
from v3_parent_envelope import digest

class MockRules:
    """Contract double only; not a proof of work."""
    def seal(self,candidate,mode):
        return dict(candidate,work=dict(mode=mode,proof=digest([candidate,mode])))
    def check(self,candidate,work):
        return work["proof"]==digest([candidate,work["mode"]])

class MiningAdapterTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(hash="a",coord=[1,0,0],time_ms=1,parents=[]),dict(hash="b",coord=[0,1,0],time_ms=2,parents=[])]
        self.d={"a":0,"b":0};self.rules=MockRules()
        self.block=build_block("c",self.rows,(0,0,0),10,self.d,["tx"],1)
    def valid(self,p):
        return verify(p,1,self.rules,"c",self.rows,(0,0,0),10,self.d)
    def test_modes(self):
        for mode in ("aux","kawpow","randomx"):
            self.assertTrue(self.valid(seal(self.block,1,mode,self.rules)))
    def test_tampering(self):
        p=seal(self.block,1,"aux",self.rules)
        for key,value in [("k",2),("coord",[1,0,0]),("h","wrong")]:
            bad=deepcopy(p);bad[key]=value
            self.assertFalse(self.valid(bad))
        p["work"]["mode"]="randomx"
        self.assertFalse(self.valid(p))
    def test_unknown(self):
        with self.assertRaises(ValueError):seal(self.block,1,"unknown",self.rules)
if __name__=="__main__": unittest.main()
