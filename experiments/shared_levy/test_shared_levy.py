"""Q69 research tests. No production network, no real funds."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
import shared_levy as lab

HERE = Path(__file__).resolve().parent
NETWORK = "ab"*32
CRASH = """import json, os, sys
sys.path.insert(0,sys.argv[1])
import shared_levy as lab
lab.execute(sys.argv[2], json.loads(sys.argv[3]), 100,
            lambda stage: os._exit(73) if stage == sys.argv[4] else None)
"""
class Trial(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.keys = [Ed25519PrivateKey.generate() for _ in range(2)]
        self.owners = [k.public_key().public_bytes_raw().hex() for k in self.keys]
        self.opening = dict(zip(self.owners,[20000,0]))
        self.intent = dict(network=NETWORK,sender=self.owners[0],recipient=self.owners[1],
                           amount=10000,bps=50,sender_share_bps=5000,operations=5,nonce="01"*16,expires=200)

    def fresh(self, name="state"):
        path = self.root / (name+".db")
        lab.initialize(path, NETWORK, self.opening)
        return path

    def sign(self, **changes):
        i = dict(self.intent,**changes)
        return dict(intent=i,approvals={role:key.sign(lab.message(i,role)).hex()
                                        for role,key in zip(("sender","recipient"),self.keys)})

    def assert_final(self,path,receipt,gross=10000):
        s=lab.snapshot(path)
        self.assertEqual(s["balances"][self.owners[0]],20000-receipt["sender_debit"])
        self.assertEqual(s["balances"][self.owners[1]],receipt["recipient_credit"])
        self.assertEqual((s["pool"],s["operations"]),(receipt["levy"],receipt["operations"]))
        self.assertEqual(s["receipts"],[receipt])
        self.assertEqual(receipt["sender_levy"]+receipt["recipient_levy"],receipt["levy"])
        self.assertEqual(receipt["recipient_credit"]+receipt["recipient_levy"],gross)

    def test_example_and_original_m01_control(self):
        path=self.fresh()
        receipt=lab.execute(path,self.sign(),100)
        self.assertEqual([receipt[k] for k in ("levy","sender_levy","recipient_levy","sender_debit","recipient_credit")],
                         [50,25,25,10030,9975])
        self.assert_final(path,receipt)
        result=lab.terms(dict(self.intent,sender_share_bps=10000))
        self.assertEqual((result["sender_debit"],result["recipient_credit"],result["levy"]),(10055,10000,50))
        print("ECO-R004 example 50/50: sender 10030, recipient 9975, pool 50, U 5; M01 control 10055/10000.")

    def test_fixed_half_rejects_alternative_split(self):
        path=self.fresh()
        before=lab.snapshot(path)
        for share in (0,1,3333,4999,5001,9999,10000):
            with self.subTest(share=share), self.assertRaisesRegex(ValueError,"50/50"):
                lab.execute(path,self.sign(sender_share_bps=share),100)
            self.assertEqual(lab.snapshot(path),before)
        self.assert_final(path,lab.execute(path,self.sign(sender_share_bps=5000),100))

    def test_integer_grid_and_residual(self):
        count=0
        for amount in (1,199,200,201,999,10000,10001):
            for rate in (50,125,10000):
                for share in (0,1,3333,5000,9999,10000):
                    t=lab.terms(dict(self.intent,amount=amount,bps=rate,sender_share_bps=share))
                    self.assertEqual(t["levy"],amount*rate//10000)
                    self.assertEqual(t["sender_levy"],t["levy"]*share//10000)
                    self.assertEqual(t["sender_debit"],t["recipient_credit"]+t["levy"]+t["operations"])
                    if share==10000:
                        self.assertEqual(t["recipient_credit"],amount)
                    count+=1
        self.assertEqual(count,126)
        print("ECO-R004 arithmetic hypotheses:",count,"cases")

    def test_missing_approval_expiry_funds_and_changed_terms(self):
        path=self.fresh()
        before=lab.snapshot(path)
        cases=[]
        for role in ("sender","recipient"):
            w=self.sign(); del w["approvals"][role]; cases.append((w,100))
        invalid=self.sign(); invalid["intent"]["amount"]+=1; cases.append((invalid,100))
        swapped=self.sign(); swapped["approvals"]["sender"]=swapped["approvals"]["recipient"]; cases.append((swapped,100))
        cases.extend([(self.sign(),200),(self.sign(amount=20000),100),(self.sign(bps=25),100),
                      (self.sign(network="cd"*32),100),(self.sign(sender_share_bps=10001),100)])
        for w,now in cases:
            with self.subTest(w=w["intent"],now=now), self.assertRaises((ValueError,InvalidSignature)):
                lab.execute(path,w,now)
            self.assertEqual(lab.snapshot(path),before)

    def test_nonce_conflict_and_replay_after_expiry(self):
        path=self.fresh()
        w=self.sign()
        original=lab.execute(path,w,100)
        self.assertEqual(lab.execute(path,w,500),original)
        with self.assertRaisesRegex(ValueError,"nonce already used"):
            lab.execute(path,self.sign(amount=1234),100)
        self.assert_final(path,original)

    def test_concurrent_replay(self):
        path=self.fresh()
        w=self.sign()
        with ThreadPoolExecutor(max_workers=8) as pool:
            receipts=list(pool.map(lambda _:lab.execute(path,w,100),range(8)))
        self.assertTrue(all(r==receipts[0] for r in receipts))
        self.assert_final(path,receipts[0])

    def test_competing_signed_orders_have_one_funded_result(self):
        path=self.fresh()
        orders=[self.sign(amount=15000,nonce=nonce*16) for nonce in ("02","03")]
        def attempt(w):
            try:
                return lab.execute(path,w,100)
            except ValueError as exc:
                self.assertIn("insufficient sender funds",str(exc))
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(attempt,orders))
        finals=[r for r in result if r is not None]
        self.assertEqual(len(finals),1)
        self.assert_final(path,finals[0],gross=15000)

    def test_process_crashes_before_and_after_atomic_commit(self):
        w=self.sign()
        phases=("after_debit","after_credit","after_pool","after_receipt","after_commit")
        for stage in phases:
            with self.subTest(stage=stage):
                path=self.fresh(stage)
                before=lab.snapshot(path)
                r=subprocess.run([sys.executable,"-B","-c",CRASH,str(HERE),str(path),json.dumps(w),stage],
                                 capture_output=True,text=True,timeout=30)
                self.assertEqual(r.returncode,73,r.stderr)
                if stage!="after_commit":
                    self.assertEqual(lab.snapshot(path),before)
                else:
                    self.assertEqual(len(lab.snapshot(path)["receipts"]),1)
                receipt=lab.execute(path,w,100 if stage!="after_commit" else 500)
                self.assert_final(path,receipt)
                self.assertEqual(lab.execute(path,w,500),receipt)
        print("ECO-R004 crash recovery: four before-commit and one committed lost-response case passed.")

if __name__=="__main__":
    unittest.main(verbosity=2)
