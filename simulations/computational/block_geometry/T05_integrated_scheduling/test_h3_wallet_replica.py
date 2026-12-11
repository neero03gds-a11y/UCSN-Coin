"""Focused H3 wallet replica tests; no shared-network performance claim."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from h3_wallet_replica import WalletReplica

class TestWalletReplica(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.members=(0,1,2)
        self.keys={n:hashlib.sha256(("test-key:"+str(n)).encode()).digest() for n in self.members}
        self.nodes=[self.open(n) for n in self.members]
    def open(self,n):
        # Explicit test fixture only, NOT production authentication.
        return WalletReplica(n,Path(self.tmp.name)/f"{n}.db",7,100,self.members,self.keys,
                             lambda cmd:cmd["proof"]=="fixture:"+cmd["kind"]+":"+str(cmd["tx"]))
    def tearDown(self):
        for n in self.nodes:n.close()
        self.tmp.cleanup()
    def cmd(self,kind,tx,amount,fee=0,ops=0):
        return dict(wallet=7,tx=tx,kind=kind,amount=amount,fee=fee,ops=ops,
                    prev=self.nodes[0].state()["root"],proof=f"fixture:{kind}:{tx}")
    def promises(self,slot,b,nodes=(0,1)):
        return [self.nodes[n].prepare(slot,b) for n in nodes]
    def votes(self,slot,b,cmd,p,nodes=(0,1)):
        return [self.nodes[n].accept(slot,b,cmd,p) for n in nodes]
    def commit(self,slot,b,cmd,cert):
        for n in self.nodes:self.assertTrue(n.commit(slot,b,cmd,cert))
        self.assertEqual(self.nodes[0].state(),self.nodes[1].state())
        self.assertEqual(self.nodes[1].state(),self.nodes[2].state())
    def execute(self,slot,cmd,b=0):
        p=self.promises(slot,b);cert=self.votes(slot,b,cmd,p)
        self.assertNotIn(None,cert);self.commit(slot,b,cmd,cert);return cert
    def test_multiple_holds_and_credit(self):
        self.execute(1,self.cmd("hold",1,60,2,1))
        self.execute(2,self.cmd("hold",2,30,1,1))
        self.execute(3,self.cmd("reject",3,6))
        self.execute(4,self.cmd("debit",2,30,1,1))
        self.execute(5,self.cmd("credit",4,10))
        self.execute(6,self.cmd("debit",1,60,2,1))
        s=self.nodes[0].state()
        self.assertEqual((s["balance"],s["fee"],s["ops"],s["holds"]),(15,3,2,{}))
        self.assertEqual(s["terminal"],{"1":"debit","2":"debit","3":"reject"})
    def test_majority_accepted_then_coordinator_crash(self):
        old=self.cmd("hold",1,60,1,0)
        alternate=self.cmd("hold",2,30)
        p=self.promises(1,0);cert=self.votes(1,0,old,p)
        self.assertNotIn(None,cert)
        # Primary disappears before broadcasting its certificate; durable
        # acceptor 1 restarts; successor learns prior value from 1 and 2.
        self.nodes[1].close();self.nodes[1]=self.open(1)
        p2=self.promises(1,4,(1,2))
        self.assertEqual(self.nodes[2].chosen(1,4,alternate,p2),old)
        self.assertIsNone(self.nodes[2].accept(1,4,alternate,p2))
        self.assertIsNone(self.nodes[1].accept(1,0,old,p))
        cert2=self.votes(1,4,old,p2,(1,2))
        self.assertNotIn(None,cert2)
        self.commit(1,4,old,cert2)
        self.assertFalse(self.nodes[0].commit(1,0,old,cert))
        self.assertEqual(self.nodes[0].state()["holds"],{"1":[60,1,0]})
    def test_predecision_takeover_and_stale_ballot(self):
        first=self.cmd("hold",1,80);second=self.cmd("hold",2,30)
        p=self.promises(1,0);p2=self.promises(1,4,(1,2))
        self.assertIsNone(self.nodes[1].accept(1,0,first,p))
        cert=self.votes(1,4,second,p2,(1,2))
        self.assertNotIn(None,cert);self.commit(1,4,second,cert)
    def test_minority_and_tampered_proof(self):
        c=self.cmd("hold",1,50)
        p=self.promises(1,0)
        self.assertIsNone(self.nodes[0].accept(1,0,c,p[:1]))
        self.assertIsNone(self.nodes[0].accept(1,0,c,[p[0],p[0]]))
        bad=[p[0],list(p[1])];bad[1][-1]="00"
        self.assertIsNone(self.nodes[0].accept(1,0,c,bad))
        vote=self.nodes[0].accept(1,0,c,p)
        self.assertFalse(self.nodes[0].commit(1,0,c,[vote]))
        self.assertFalse(self.nodes[0].commit(1,0,c,[vote,vote]))
        self.assertEqual(self.nodes[0].state()["balance"],100)
    def test_invalid_funding_and_replays(self):
        self.execute(1,self.cmd("hold",1,80,2,1))
        p=self.promises(2,0)
        for c in [self.cmd("hold",2,18),self.cmd("reject",2,17),
                  self.cmd("debit",1,80,2,0),self.cmd("hold",1,1),
                  self.cmd("credit",2,10,1,0),
                  dict(self.cmd("credit",2,10),proof="bad")]:
            self.assertIsNone(self.nodes[0].accept(2,0,c,p))
        c=self.cmd("credit",2,10);cert=self.votes(2,0,c,p)
        self.commit(2,0,c,cert)
        self.assertFalse(self.nodes[0].commit(2,0,c,cert))
        p3=self.promises(3,0)
        self.assertIsNone(self.nodes[0].accept(3,0,self.cmd("credit",2,10),p3))
        self.assertEqual(self.nodes[0].state()["balance"],110)
    def test_durable_commit_and_wallet_domain(self):
        c=self.cmd("hold",1,30);cert=self.execute(1,c)
        self.nodes[0].close();self.nodes[0]=self.open(0)
        self.assertEqual(self.nodes[0].certificate(1),[0,c,cert])
        self.assertFalse(self.nodes[0].commit(1,0,c,cert))
        self.assertIsNone(self.nodes[0].prepare(1,8))
        altered=dict(c,wallet=8)
        self.assertFalse(self.nodes[0].verify_cert(1,0,altered,cert))
        self.assertEqual(self.nodes[0].state(),self.nodes[1].state())

if __name__=="__main__":unittest.main(verbosity=2)
