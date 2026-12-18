import json
import unittest
from experiments.mining.q15_v2_work import Rules
from v3_block import build_block
from v3_mining_adapter import seal,verify
from v3_parent_envelope import canonical

class NativeWorkTests(unittest.TestCase):
    def test_native_modes(self):
        rows=[dict(hash="a",coord=[1,0,0],time_ms=1,parents=[]),dict(hash="b",coord=[0,1,0],time_ms=2,parents=[])]
        delays={"a":0,"b":0}
        block=build_block("c",rows,(0,0,0),10,delays,["tx"],1)
        manifest={"network":"ucsn-v3-research","profile":"q15-multi-v2-lab-v1"}
        producer=Rules(manifest,canonical); receiver=Rules(manifest,canonical)
        for mode in ("kawpow","randomx"):
            with self.subTest(mode=mode):
                payload=json.loads(seal(block,1,mode,producer))
                self.assertTrue(verify(payload,1,receiver,"c",rows,(0,0,0),10,delays))
                self.assertFalse(verify(payload,2,receiver,"c",rows,(0,0,0),10,delays))
if __name__=="__main__": unittest.main()
