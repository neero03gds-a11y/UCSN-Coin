"""Focused H3.2c transport bridge tests, not M1 network measurements."""
import tempfile
import unittest
from pathlib import Path
from h3_wallet_replica import WalletReplica,decode,encode
from h3_message_adapter import Endpoint,fragment,reassemble
from h3_transfer_proofs import ProofVerifier,request_proof,certificate_proof
from h3_transfer_bridge import BoundedAssembly,TransferBridge


class TestAssembly(unittest.TestCase):
    def test_out_of_order_duplicate_and_missing(self):
        a=BoundedAssembly(max_active=2,max_frames=8,ttl=10)
        p={"payload":"x"*1500}
        f=fragment(p)
        self.assertEqual(len(f),3)
        self.assertIsNone(a.feed(f[2],0))
        self.assertIsNone(a.feed(f[2],1))
        self.assertIsNone(a.feed(f[0],2))
        self.assertEqual(a.feed(f[1],3),p)
        self.assertEqual(a.stats["duplicate"],1)
        self.assertEqual(a.stats["complete"],1)
        self.assertEqual(len(a.active),0)

    def test_cap_expiry_and_duplicate_does_not_extend(self):
        a=BoundedAssembly(max_active=1,max_frames=3,ttl=5)
        f=fragment({"data":"a"*1000})
        g=fragment({"data":"b"*1000})
        self.assertIsNone(a.feed(f[0],0))
        self.assertIsNone(a.feed(g[0],1))
        self.assertEqual(a.stats["refused"],1)
        self.assertIsNone(a.feed(f[0],4))
        self.assertIsNone(a.feed(g[0],5))
        self.assertEqual(a.stats["expired"],1)
        self.assertEqual(a.feed(g[1],6),{"data":"b"*1000})
        self.assertLessEqual(a.stats["peak_chunks"],3)
        self.assertEqual(len(a.active),0)

    def test_frame_limits_and_corruption(self):
        a=BoundedAssembly(max_active=2,max_frames=3,ttl=10)
        f=fragment({"data":"a"*1000})
        invalid=decode(f[0]);invalid["n"]=4
        self.assertIsNone(a.feed(encode(invalid),0))
        self.assertIsNone(a.feed(b"x"*1001,1))
        corrupt=decode(f[-1]);corrupt["data"]="YQ=="
        self.assertIsNone(a.feed(f[0],2))
        self.assertIsNone(a.feed(encode(corrupt),3))
        self.assertEqual(a.stats["complete"],0)
        self.assertEqual(a.stats["invalid"],3)
        self.assertEqual(len(a.active),0)
        self.assertIsNone(a.feed(f[0],4))
        self.assertEqual(a.feed(f[1],5),{"data":"a"*1000})


class TestBridge(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.members={7:(10,20,30),8:(40,50,60),9:(70,80,90)}
        self.wallet={n:w for w,ns in self.members.items() for n in ns}
        self.keys={n:("replica-"+str(n)).encode() for n in self.wallet}
        self.owners={w:("owner-"+str(w)).encode() for w in self.members}
        self.v=ProofVerifier(self.members,self.keys,self.owners,
                             lambda r:(r["fee"],r["ops"])==(1,1))
        self.e={}
        self.b={}
        for n in self.wallet:self.open(n)
        self.tick=0
        self.transport_frames=0
        self.transport_bytes=0

    def open(self,n):
        w=self.wallet[n]
        r=WalletReplica(n,self.root/f"r{n}.db",w,100 if w==7 else 0,
                        self.members[w],self.keys,self.v)
        self.e[n]=Endpoint(r,self.root/f"c{n}.db")
        self.b[n]=TransferBridge(r,self.root/f"b{n}.db",self.v)

    def restart(self,n):
        self.b[n].close();self.e[n].close();self.e[n].r.close()
        self.open(n)

    def tearDown(self):
        for n in self.wallet:
            self.b[n].close();self.e[n].close();self.e[n].r.close()
        self.tmp.cleanup()

    def decide(self,w,c):
        n=self.members[w][0]
        e=self.e[n];s=e.r.state()["height"]+1;b=e.start(s,c)
        for _ in range(6):
            for p in e.pending(s,b):
                for q in self.e[p["dst"]].receive(reassemble(fragment(p))):
                    self.e[q["dst"]].receive(reassemble(fragment(q)))
        self.assertEqual(e.load(s,b)["phase"],"done")
        for peer in self.members[w]:
            self.assertEqual(self.e[peer].r.certificate(s)[1],c)
        return certificate_proof(s,e.r.certificate(s))

    def debit(self,tx=123,destination=8):
        r=dict(tx=tx,source=7,destination=destination,amount=10,fee=1,ops=1)
        c=dict(wallet=7,tx=tx,kind="hold",amount=10,fee=1,ops=1,
               prev=self.e[10].r.state()["root"],proof=request_proof(self.owners[7],r))
        hold=self.decide(7,c)
        c.update(kind="debit",prev=self.e[10].r.state()["root"],proof=hold)
        return self.decide(7,c)

    def wire(self,p,drop_last=False,duplicate=False):
        f=self.b[p["src"]].frames(p)
        frames=list(reversed(f[:-1] if drop_last else f))
        if duplicate:frames=frames[:1]+frames
        replies=[]
        for frame in frames:
            self.tick+=1;self.transport_frames+=1;self.transport_bytes+=len(frame)
            replies.extend(self.b[p["dst"]].receive_frame(frame,self.tick))
        return replies

    def offer(self,n=10,dst=40):
        return next(p for p in self.b[n].pending_offers() if p["dst"]==dst)

    def test_crash_before_discovery_lost_receipt_and_exact_credit(self):
        debit=self.debit()
        self.assertEqual(self.b[10].meta("cursor"),0)
        # Debit committed before bridge discovery: recover from local log.
        self.restart(10)
        self.assertEqual(len(self.b[10].pending_offers()),3)
        offer=self.offer()
        self.assertEqual(offer["proof"],debit)
        self.assertGreater(len(self.b[10].frames(offer)),1)
        self.assertEqual(self.wire(offer,drop_last=True),[])
        self.assertIsNone(self.b[40].pending_credit())
        # Partial assembly is volatile; a retry after restart is sufficient.
        self.restart(40)
        self.assertEqual(self.wire(offer,duplicate=True),[])
        self.restart(40)
        credit=self.b[40].pending_credit()
        self.assertIsNotNone(credit)
        self.assertEqual(self.wire(offer),[]) # not yet certified
        self.assertEqual(len(self.b[10].pending_offers()),3)
        self.decide(8,credit)
        # Destination committed but did not yet discover or send receipt.
        self.restart(40)
        receipts=self.wire(offer)
        self.assertEqual(len(receipts),1)
        self.assertEqual(receipts[0]["kind"],"receipt")
        self.assertEqual(len(self.b[10].pending_offers()),3) # lost receipt
        self.restart(10)
        receipts=self.wire(self.offer())
        self.assertEqual(len(receipts),1)
        self.wire(receipts[0],duplicate=True)
        self.restart(10)
        self.assertEqual(self.b[10].pending_offers(),[])
        self.assertIsNone(self.b[40].pending_credit())
        for _ in range(2):
            for receipt in self.wire(offer):self.wire(receipt)
        self.assertEqual(self.b[10].pending_offers(),[])
        src=self.e[10].r.state();dst=self.e[40].r.state()
        self.assertEqual((src["balance"],dst["balance"],src["fee"],src["ops"]),(88,10,1,1))
        self.assertEqual(src["balance"]+dst["balance"]+src["fee"]+src["ops"],100)
        self.assertEqual(dst["credits"],{"123":10})
        print("BRIDGE_FRAMES",self.transport_frames,"BRIDGE_BYTES",self.transport_bytes,flush=True)

    def test_wrong_destination_and_uncertified_receipt(self):
        debit=self.debit()
        self.assertEqual(self.wire(self.b[10].packet(9,70,"offer",debit)),[])
        self.assertIsNone(self.b[70].pending_credit())
        offer=self.offer()
        self.assertEqual(self.wire(offer),[])
        self.wire(self.b[40].packet(7,10,"receipt",debit))
        self.assertEqual(len(self.b[10].pending_offers()),3)
        credit=self.b[40].pending_credit()
        cert=self.decide(8,credit)
        self.wire(self.b[70].packet(7,10,"receipt",cert))
        self.assertEqual(len(self.b[10].pending_offers()),3)
        altered=decode(cert);altered["votes"]=altered["votes"][:1]
        self.wire(self.b[40].packet(7,10,"receipt",encode(altered).decode()))
        self.assertEqual(len(self.b[10].pending_offers()),3)
        for receipt in self.wire(offer):self.wire(receipt)
        self.assertEqual(self.b[10].pending_offers(),[])

    def test_other_replica_can_recover_delivery_without_primary(self):
        self.debit()
        # Source primary never discovers its outbox. Another committed
        # replica publishes the proof independently; no mutable remote read.
        self.restart(20)
        offer=self.offer(20,40)
        self.wire(offer)
        self.decide(8,self.b[40].pending_credit())
        # Destination receipt can be regenerated by a different committed
        # replica even if it did not originally receive the offer.
        self.restart(50)
        receipts=self.wire(self.offer(20,50))
        self.assertEqual(len(receipts),1)
        self.wire(receipts[0])
        self.assertEqual(self.b[20].pending_offers(),[])
        # Primary can later catch up its separate delivery state by replay.
        for receipt in self.wire(self.offer(10,50)):self.wire(receipt)
        self.assertEqual(self.b[10].pending_offers(),[])
        self.assertEqual(self.e[50].r.state()["credits"],{"123":10})


if __name__=="__main__":unittest.main(verbosity=2)
