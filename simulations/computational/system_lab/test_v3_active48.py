import json
import unittest
from experiments.mining.q15_active48 import Rules
from v3_block import build_block,record
from v3_mining_adapter import seal,verify
from v3_parent_envelope import canonical,digest

class Active48Tests(unittest.TestCase):
    def test_aux_transitions(self):
        rows=[dict(hash="a",coord=[1,0,0],time_ms=1,parents=[]),dict(hash="b",coord=[0,1,0],time_ms=2,parents=[])]
        manifest={"network":"ucsn-v3-active48-research","genesis":"genesis"}
        producer=Rules(manifest,canonical); receiver=Rules(manifest,canonical)
        for k,t in enumerate((1000,2000,3500),1):
            delays={r["hash"]:0 for r in rows}
            anchor=producer.tip
            block=build_block(anchor,rows,(0,0,0),t,delays,["tx-"+str(k)],k)
            payload=json.loads(seal(block,k,"aux",producer))
            self.assertTrue(verify(payload,k,receiver,anchor,rows,(0,0,0),t,delays))
            change=producer.transition([payload],payload,t)
            self.assertEqual(change,receiver.transition([payload],payload,t))
            body=dict(q17=change,payload=payload)
            checkpoint=digest(body)
            producer.commit(body,checkpoint);receiver.commit(body,checkpoint)
            self.assertEqual(producer.state.lanes,receiver.state.lanes)
            self.assertEqual(producer.state.height,k)
            with self.assertRaises(ValueError):receiver.transition([payload],payload,t)
            rows.append(record(block))
        self.assertEqual(producer.state.lanes["aux"].error_ticks, 3000)  # 500 ms late, six ticks/ms
if __name__=="__main__": unittest.main()
