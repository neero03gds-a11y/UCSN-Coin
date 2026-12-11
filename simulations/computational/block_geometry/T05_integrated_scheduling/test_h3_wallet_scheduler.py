"""Focused H3.3b.1 tests: event transport, no original M1 engine yet."""
import tempfile
import unittest
from pathlib import Path
from collections import deque,Counter
from h3_wallet_replica import WalletReplica
from h3_message_adapter import Endpoint,fragment
from h3_transfer_proofs import ProofVerifier,request_proof
from h3_transfer_bridge import TransferBridge,BoundedAssembly
from h3_wallet_scheduler import WalletScheduler

class Harness:
    def __init__(self,initial):
        self.tmp=tempfile.TemporaryDirectory()
        path=Path(self.tmp.name)
        self.members={0:(0,1,2),1:(2,3,4)}
        self.keys={n:f"replica-{n}".encode() for n in range(5)}
        self.owners={w:f"owner-{w}".encode() for w in self.members}
        self.v=ProofVerifier(self.members,self.keys,self.owners,
                             lambda r:(r["fee"],r["ops"])==(1,1))
        self.endpoints={};self.bridges={};self.assembly={};self.s={};self.events=[]
        self.t=0;self.frames=0;self.bytes=0
        for w,ns in self.members.items():
            for n in ns:
                k=(w,n)
                r=WalletReplica(n,path/f"r{w}-{n}",w,initial[w],ns,self.keys,self.v)
                self.endpoints[k]=Endpoint(r,path/f"e{w}-{n}")
                self.bridges[k]=TransferBridge(r,path/f"b{w}-{n}",self.v)
                self.assembly[k]=BoundedAssembly()
            k=(w,ns[0])
            self.s[w]=WalletScheduler(self.endpoints[k],self.bridges[k],
                lambda kind,j,proof,w=w:self.record(w,kind,j,proof))
    def record(self,w,kind,j,proof):
        c=self.v.certified(proof,kind)
        assert c is not None and self.v(c) and c["wallet"]==w and c["tx"]==j
        leader=self.s[w].r
        assert leader.certificate(leader.state()["height"])[1]==c
        self.events.append((w,kind,j,proof))
    def request(self,j,w,d,a,fee=1,ops=1):
        r=dict(tx=j,source=w,destination=d,amount=a,fee=fee,ops=ops)
        return request_proof(self.owners[w],r)
    def admit(self,j,w,d,a,allowed=False):
        self.s[w].admit(self.request(j,w,d,a),allowed)
    def seen(self,w,kind,j):
        return [p for a,b,c,p in self.events if (a,b,c)==(w,kind,j)]
    def step(self):
        self.t+=1
        q=deque()
        for w in sorted(self.s):
            q.extend(self.s[w].poll())
        while q:
            p=q.popleft()
            k=(p.get("destination_wallet",p.get("wallet")),p["dst"])
            frames=fragment(p)
            assembled=None
            for f in reversed(frames):
                assert len(f)<=1000
                self.frames+=1;self.bytes+=len(f)
                assembled=self.assembly[k].feed(f,self.t)
            assert assembled==p
            out=self.bridges[k].receive(assembled) if "source_wallet" in assembled else self.endpoints[k].receive(assembled)
            q.extend(out)
    def until(self,pred):
        for _ in range(100):
            if pred():return
            self.step()
        raise AssertionError("bounded test did not drain")
    def settle(self,w,j):
        self.s[w].settle(j,self.seen(w,"hold",j)[0])
    def drain(self):
        self.until(lambda:all(s.idle() for s in self.s.values()))
    def states(self):
        out={}
        for w,ns in self.members.items():
            ss=[self.endpoints[w,n].r.state() for n in ns]
            assert all(x==ss[0] for x in ss)
            out[w]=ss[0]
        return out
    def close(self):
        for e in self.endpoints.values():e.close();e.r.close()
        for b in self.bridges.values():b.close()
        self.tmp.cleanup()

class TestWalletScheduler(unittest.TestCase):
    def make(self,initial=(100,10)):
        h=Harness(initial);self.addCleanup(h.close);return h
    def test_no_authorization_without_certificate(self):
        h=self.make();h.admit(0,0,1,20,True)
        s=h.s[0];self.assertTrue(s.poll())
        self.assertTrue(s.poll())
        self.assertFalse(h.events);self.assertEqual(s.r.state()["height"],0)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        self.assertEqual(len(h.seen(0,"hold",0)),1)
        self.assertEqual(h.states()[0]["holds"],{"0":[20,1,1]})
    def test_multiple_holds_and_exact_settlement(self):
        h=self.make();h.admit(0,0,1,20,True);h.admit(1,0,1,30)
        h.until(lambda:bool(h.seen(0,"hold",1)))
        self.assertEqual(h.states()[0]["holds"],{"0":[20,1,1],"1":[30,1,1]})
        h.settle(0,0)
        h.until(lambda:bool(h.seen(1,"credit",0)))
        h.settle(0,1);h.drain()
        s=h.states()
        self.assertEqual((s[0]["balance"],s[1]["balance"],s[0]["fee"],s[0]["ops"]),(46,60,2,2))
        self.assertFalse(s[0]["holds"])
        self.assertEqual(sum(x["balance"]+x["fee"]+x["ops"] for x in s.values()),110)
        self.assertEqual(Counter((w,k,j) for w,k,j,p in h.events),
                         Counter((w,k,j) for j in (0,1) for w,k in ((0,"hold"),(0,"debit"),(1,"credit"))))
        for j in (0,1):
            order=[k for w,k,i,p in h.events if i==j]
            self.assertEqual(order,["hold","debit","credit"])
        print("SCHEDULER_MULTI",h.frames,h.bytes,flush=True)
    def test_insufficient_defers_then_certified_reject(self):
        h=self.make();h.admit(0,0,1,70,True);h.admit(1,0,1,40)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        for _ in range(5):h.step()
        self.assertFalse(h.seen(0,"reject",1))
        self.assertFalse(h.seen(0,"hold",1))
        h.settle(0,0)
        h.until(lambda:bool(h.seen(1,"credit",0)))
        h.s[0].enable_reject(1)
        h.drain()
        self.assertEqual(len(h.seen(0,"reject",1)),1)
        self.assertEqual(h.states()[0]["terminal"],{"0":"debit","1":"reject"})
        self.assertFalse(h.seen(0,"debit",1))
    def test_incoming_funds_available_only_after_certified_credit(self):
        h=self.make((10,100))
        h.admit(1,0,1,20)
        h.admit(0,1,0,30,True)
        h.until(lambda:bool(h.seen(1,"hold",0)))
        self.assertFalse(h.seen(0,"hold",1))
        h.settle(1,0)
        h.until(lambda:bool(h.seen(0,"hold",1)))
        order=[(w,k,j) for w,k,j,p in h.events]
        self.assertLess(order.index((0,"credit",0)),order.index((0,"hold",1)))
        self.assertFalse(h.seen(0,"reject",1))
        h.settle(0,1);h.drain()
        s=h.states()
        self.assertEqual((s[0]["balance"],s[1]["balance"]),(18,88))
        self.assertEqual(sum(x["balance"]+x["fee"]+x["ops"] for x in s.values()),110)
    def test_duplicate_requests_and_wrong_settlement_proof(self):
        h=self.make();h.admit(0,0,1,20,True);h.admit(0,0,1,20,True)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        with self.assertRaises(ValueError):h.s[0].admit(h.request(0,0,1,21),True)
        with self.assertRaises(ValueError):h.s[0].admit(h.request(2,0,1,20,fee=2),True)
        with self.assertRaises(ValueError):h.s[0].settle(1,h.seen(0,"hold",0)[0])
        h.settle(0,0);h.settle(0,0);h.drain()
        h.admit(0,0,1,20,True);h.settle(0,0);h.drain()
        self.assertEqual(len(h.events),3)
        self.assertEqual(h.states()[1]["credits"],{"0":20})

if __name__=="__main__":unittest.main()
