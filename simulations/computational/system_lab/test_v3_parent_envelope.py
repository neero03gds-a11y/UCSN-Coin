import unittest
from copy import deepcopy
from v3_parent_policy import Parent
from v3_parent_envelope import build, verify, digest

class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.c=(0,0,0)
        self.ps=[Parent("a",(1,0,0),10,frozenset()),Parent("b",(1,0,0),11,frozenset())]
        self.d={"a":0,"b":0}
    def test_replay(self):
        e=build(self.c,100,self.ps,self.d)
        self.assertTrue(verify(e,self.c,100,list(reversed(self.ps)),self.d))
    def test_tampering(self):
        e=build(self.c,100,self.ps,self.d)
        for key,value in [("mode","free"),("parents",["a","a"]),("coord",[1,0,0]),("weight",[1,1]),("window_ms",1)]:
            bad=deepcopy(e);bad["body"][key]=value;bad["hash"]=digest(bad["body"])
            self.assertFalse(verify(bad,self.c,100,self.ps,self.d))
    def test_snapshot(self):
        e=build(self.c,100,self.ps,self.d)
        self.assertFalse(verify(e,self.c,100,self.ps,{"a":1,"b":0}))
        self.assertFalse(verify(e,self.c,100,self.ps[:1],{"a":0}))
if __name__=="__main__": unittest.main()
