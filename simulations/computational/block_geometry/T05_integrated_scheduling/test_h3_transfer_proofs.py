"""Focused end-to-end certified cross-wallet transfer, outside shared M1."""
import tempfile
import unittest
from pathlib import Path
from h3_wallet_replica import WalletReplica,decode,encode
from h3_message_adapter import Endpoint,fragment,reassemble
from h3_transfer_proofs import ProofVerifier,request_proof,certificate_proof

class TestTransferProofs(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.members={7:(10,20,30),8:(40,50,60),9:(70,80,90)}
        self.keys={n:("replica-"+str(n)).encode() for ns in self.members.values() for n in ns}
        self.owners={w:("owner-"+str(w)).encode() for w in self.members}
        # Explicit test fee policy, not finalized UCSN fee parameters.
        self.verify=ProofVerifier(self.members,self.keys,self.owners,
                                  lambda r:(r["fee"],r["ops"])==(1,1))
        self.e={}
        for w,ns in self.members.items():
            for n in ns:
                r=WalletReplica(n,self.root/f"r{n}.db",w,100 if w==7 else 0,ns,self.keys,self.verify)
                self.e[n]=Endpoint(r,self.root/f"c{n}.db")
        self.request=dict(tx=123,source=7,destination=8,amount=10,fee=1,ops=1)
        self.frame_max=0;self.frame_count=0;self.credit_frame_count=0
    def tearDown(self):
        for e in self.e.values():e.close();e.r.close()
        self.tmp.cleanup()
    def cmd(self,w,kind,proof,**changes):
        leader=self.members[w][0]
        c=dict(wallet=w,tx=123,kind=kind,amount=10,fee=0 if kind=="credit" else 1,
               ops=0 if kind=="credit" else 1,prev=self.e[leader].r.state()["root"],proof=proof)
        c.update(changes);return c
    def transmit(self,p):
        f=fragment(p)
        self.frame_count+=len(f);self.frame_max=max(self.frame_max,max(map(len,f)))
        if p["kind"] in ("accept","commit") and p["body"][0]["kind"]=="credit":
            self.credit_frame_count=max(self.credit_frame_count,len(f))
        replies=self.e[p["dst"]].receive(reassemble(f))
        for q in replies:
            ff=fragment(q);self.frame_count+=len(ff);self.frame_max=max(self.frame_max,max(map(len,ff)))
            self.e[q["dst"]].receive(reassemble(ff))
    def decide(self,w,c):
        n=self.members[w][0];e=self.e[n];s=e.r.state()["height"]+1
        b=e.start(s,c)
        for _ in range(6):
            for p in e.pending(s,b):self.transmit(p)
        self.assertEqual(e.load(s,b)["phase"],"done")
        for peer in self.members[w]:self.assertEqual(self.e[peer].r.certificate(s)[1],c)
        return certificate_proof(s,e.r.certificate(s))
    def hold(self):
        return self.decide(7,self.cmd(7,"hold",request_proof(self.owners[7],self.request)))
    def debit(self):
        return self.decide(7,self.cmd(7,"debit",self.hold()))
    def test_end_to_end_and_conservation(self):
        debit=self.debit()
        c=self.cmd(8,"credit",debit)
        self.decide(8,c)
        a=self.e[10].r.state();b=self.e[40].r.state()
        self.assertEqual((a["balance"],b["balance"],a["fee"],a["ops"]),(88,10,1,1))
        self.assertEqual(a["balance"]+b["balance"]+a["fee"]+a["ops"],100)
        self.assertEqual(a["holds"],{})
        self.assertEqual(b["credits"],{"123":10})
        self.assertLessEqual(self.frame_max,1000)
        print("TRANSFER_FRAME_MAX",self.frame_max,"FRAME_COUNT",self.frame_count,
              "CREDIT_ENVELOPE_MAX_FRAMES",self.credit_frame_count,flush=True)
        # Repeated credit is locally invalid despite valid external proof.
        r=self.e[40].r
        again=self.cmd(8,"credit",debit)
        s=2;ballot=3
        promises=[self.e[n].r.prepare(s,ballot) for n in (40,50)]
        self.assertIsNone(r.accept(s,ballot,again,promises))
    def test_request_binding_and_fee_policy(self):
        p=request_proof(self.owners[7],self.request)
        self.assertTrue(self.verify(self.cmd(7,"hold",p)))
        self.assertFalse(self.verify(self.cmd(7,"hold",p,amount=11)))
        self.assertFalse(self.verify(self.cmd(8,"hold",p)))
        wrong=dict(self.request,fee=0)
        self.assertFalse(self.verify(self.cmd(7,"hold",request_proof(self.owners[7],wrong),fee=0)))
        self.assertFalse(self.verify(self.cmd(7,"hold",request_proof(self.owners[8],self.request))))
    def test_hold_is_not_debit_and_certificate_tamper(self):
        hold=self.hold()
        self.assertFalse(self.verify(self.cmd(8,"credit",hold)))
        self.assertTrue(self.verify(self.cmd(7,"debit",hold)))
        self.assertFalse(self.verify(self.cmd(7,"debit",hold,tx=124)))
        p=decode(hold);p["votes"]=p["votes"][:1]
        self.assertFalse(self.verify(self.cmd(7,"debit",encode(p).decode())))
        p=decode(hold);p["votes"]=[p["votes"][0],p["votes"][0]]
        self.assertFalse(self.verify(self.cmd(7,"debit",encode(p).decode())))
    def test_destination_amount_and_source_cert_binding(self):
        debit=self.debit()
        self.assertTrue(self.verify(self.cmd(8,"credit",debit)))
        self.assertFalse(self.verify(self.cmd(9,"credit",debit)))
        self.assertFalse(self.verify(self.cmd(8,"credit",debit,amount=11)))
        self.assertFalse(self.verify(self.cmd(8,"credit",debit,tx=124)))
        self.assertFalse(self.verify(self.cmd(8,"credit",debit,fee=1)))
        p=decode(debit);p["command"]["amount"]=11
        self.assertFalse(self.verify(self.cmd(8,"credit",encode(p).decode(),amount=11)))
        p=decode(debit);p["votes"][0][0]=40
        self.assertFalse(self.verify(self.cmd(8,"credit",encode(p).decode())))

if __name__=="__main__":unittest.main(verbosity=2)
