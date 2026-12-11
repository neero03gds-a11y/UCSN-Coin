"""Focused H3.2 event tests; no shared-network or real debit-proof claim."""
import tempfile
import unittest
from pathlib import Path
from h3_wallet_replica import WalletReplica,initial_state
from h3_message_adapter import Endpoint,fragment,reassemble

class TestEvents(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.members=(10,20,30)
        self.keys={n:("test-key-"+str(n)).encode() for n in self.members}
        self.e={}
        for n in self.members:self.open(n)
        self.frames=[]
    def open(self,n):
        r=WalletReplica(n,self.root/f"r{n}.db",7,100,self.members,self.keys,
                        lambda cmd:cmd["proof"]=="fixture:"+cmd["kind"])
        self.e[n]=Endpoint(r,self.root/f"c{n}.db")
    def restart(self,n):
        self.e[n].close();self.e[n].r.close();self.open(n)
    def tearDown(self):
        for e in self.e.values():e.close();e.r.close()
        self.tmp.cleanup()
    def cmd(self,tx=1,kind="hold",amount=10,prev=None):
        return dict(wallet=7,tx=tx,kind=kind,amount=amount,fee=1,ops=1,
                    prev=prev or initial_state(7,100)["root"],proof="fixture:"+kind)
    def send(self,p,drop_reply=False):
        f=fragment(p)
        self.frames.extend(map(len,f))
        assert reassemble(list(reversed(f))+f[:1])==p
        replies=self.e[p["dst"]].receive(reassemble(f))
        if not drop_reply:
            for q in replies:
                ff=fragment(q);self.frames.extend(map(len,ff))
                self.e[q["dst"]].receive(reassemble(ff))
        return replies
    def step(self,leader,slot,b,nodes=None,drop_reply=False):
        for p in self.e[leader].pending(slot,b):
            if nodes is None or p["dst"] in nodes:self.send(p,drop_reply)
    def finish(self,leader,slot,b,nodes=None):
        for _ in range(6):self.step(leader,slot,b,nodes)
        self.assertEqual(self.e[leader].load(slot,b)["phase"],"done")
    def assert_committed(self,cmd,nodes=None,slot=1):
        for n in nodes or self.members:
            self.assertEqual(self.e[n].r.certificate(slot)[1],cmd)
    def test_predecision_takeover_and_stale_owner(self):
        a=self.cmd();b=self.e[10].start(1,a)
        stale=self.e[10].pending(1,b)[0]
        self.step(10,1,b,{10})
        c=self.cmd(tx=2);b2=self.e[20].start(1,c,b)
        self.finish(20,1,b2)
        self.assert_committed(c)
        self.assertEqual(self.send(stale),[])
    def test_majority_accept_without_replies_preserved(self):
        a=self.cmd();b=self.e[10].start(1,a)
        self.step(10,1,b)
        self.assertEqual(self.e[10].load(1,b)["phase"],"accept")
        self.step(10,1,b,{10,20},drop_reply=True)
        self.assertEqual(self.e[10].load(1,b)["phase"],"accept")
        self.restart(20)
        b2=self.e[30].start(1,self.cmd(tx=2),b)
        self.finish(30,1,b2,{20,30})
        self.assert_committed(a,{20,30})
        self.step(30,1,b2)
        self.assert_committed(a)
    def test_minority_and_wrong_ballot_owner(self):
        a=self.cmd();b=self.e[10].start(1,a)
        for _ in range(4):self.step(10,1,b,{10})
        self.assertEqual(self.e[10].load(1,b)["phase"],"prepare")
        self.assertIsNone(self.e[10].r.certificate(1))
        wrong=self.e[20].packet(30,"prepare",1,b,None)
        self.assertEqual(self.send(wrong),[])
        tampered=dict(self.e[10].pending(1,b)[0],body="changed")
        self.assertFalse(self.e[tampered["dst"]].valid(tampered))
    def test_persistent_outbox_and_idempotent_ack(self):
        a=self.cmd();b=self.e[10].start(1,a)
        self.step(10,1,b);self.step(10,1,b)
        self.assertEqual(self.e[10].load(1,b)["phase"],"commit")
        before=self.e[10].pending(1,b)
        self.step(10,1,b,drop_reply=True)
        self.restart(10)
        self.assertEqual(self.e[10].pending(1,b),before)
        self.finish(10,1,b)
        self.assert_committed(a)
        for n in self.members:self.assertEqual(self.e[n].r.state()["holds"],{"1":[10,1,1]})
        self.assertEqual(self.e[10].pending(1,b),[])
        for p in before:self.send(p)
        self.assert_committed(a)
    def test_catchup_before_next_slot(self):
        a=self.cmd();b=self.e[10].start(1,a)
        self.finish(10,1,b,{10,20})
        self.assertIsNone(self.e[30].r.certificate(1))
        self.restart(30)
        request=self.e[30].request_sync(20,1)
        replies=self.e[20].receive(request)
        self.assertEqual(len(replies),1)
        self.send(replies[0])
        self.assert_committed(a)
        c=self.cmd(kind="debit",prev=self.e[20].r.state()["root"])
        b2=self.e[20].start(2,c,b)
        self.finish(20,2,b2)
        self.assert_committed(c,slot=2)
        for n in self.members:
            self.assertEqual(self.e[n].r.state()["balance"],88)
            self.assertEqual(self.e[n].r.state()["holds"],{})
    def test_packet_fragment_budget(self):
        b=self.e[10].start(1,self.cmd())
        self.finish(10,1,b)
        self.assertLessEqual(max(self.frames),1000)
        p=self.e[10].packet(20,"sync",1,b,["x"*5000])
        f=fragment(p)
        self.assertGreater(len(f),1)
        self.assertIsNone(reassemble(f[:-1]))
        self.assertEqual(reassemble(f),p)
        print("WIRE_MAX_BYTES",max(self.frames),"LARGE_FRAMES",len(f),flush=True)

if __name__=="__main__":unittest.main(verbosity=2)
