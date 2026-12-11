"""H3.3c.1 focused coordinator fault trace with actual framed messages."""
import unittest
from collections import Counter,deque
from h3_wallet_replica import decode
from h3_message_adapter import fragment
from h3_takeover_scheduler import ClientJournal,TakeoverScheduler
from test_h3_wallet_scheduler import Harness

class FaultHarness(Harness):
    def __init__(self):
        super().__init__((100,10))
        self.j={w:ClientJournal() for w in self.members}
        self.controllers={}
        self.s={}
        self.offline=set()
        self.observed={w:-1 for w in self.members}
        self.dropped=0
        for w,ns in self.members.items():
            for n in ns:
                k=(w,n)
                self.controllers[k]=TakeoverScheduler(self.endpoints[k],self.bridges[k],
                    lambda kind,j,proof,w=w:self.record(w,kind,j,proof),self.j[w])
            self.s[w]=self.controllers[w,ns[0]]
            self.s[w].activate()

    def record(self,w,kind,j,proof):
        c=self.v.certified(proof,kind)
        assert c is not None and self.v(c) and c["wallet"]==w and c["tx"]==j
        leader=self.s[w].r
        assert leader.certificate(decode(proof)["slot"])[1]==c
        self.events.append((w,kind,j,proof))

    def failover(self,w,new):
        old=self.s[w]
        self.offline.add(old.r.node)
        old.deactivate()
        self.s[w]=self.controllers[w,new]
        assert new not in self.offline
        self.s[w].activate(self.observed[w])

    def deliver(self,packets,drop_replies=False):
        q=deque(packets)
        while q:
            p=q.popleft()
            k=(p.get("destination_wallet",p.get("wallet")),p["dst"])
            if p.get("kind") in ("prepare","accept","commit"):
                self.observed[p["wallet"]]=max(self.observed[p["wallet"]],p["ballot"])
            frames=fragment(p)
            self.frames+=len(frames);self.bytes+=sum(map(len,frames))
            if p["src"] in self.offline or p["dst"] in self.offline:
                self.dropped+=len(frames);continue
            assembled=None
            for f in reversed(frames):
                assert len(f)<=1000
                assembled=self.assembly[k].feed(f,self.t)
            assert assembled==p
            out=self.bridges[k].receive(assembled) if "source_wallet" in assembled else self.controllers[k].receive(assembled)
            if not drop_replies:q.extend(out)

    def poll(self,w,kind=None,nodes=None):
        self.t+=1
        return [p for p in self.s[w].poll()
                if (kind is None or p["kind"]==kind) and (nodes is None or p["dst"] in nodes)]

    def step(self):
        self.t+=1
        for w,s in sorted(self.s.items()):
            if s.r.node not in self.offline:self.deliver(s.poll())

    def recover(self):
        self.offline.clear()

    def finish_online(self):
        self.until(lambda:bool(self.seen(1,"credit",0)))
        self.until(lambda:all(s.operational_idle() for s in self.s.values()))

    def check_payment(self):
        self.recover();self.drain()
        s=self.states()
        assert (s[0]["balance"],s[1]["balance"],s[0]["fee"],s[0]["ops"])==(78,30,1,1)
        assert not s[0]["holds"]
        assert s[0]["terminal"]=={"0":"debit"} and s[1]["credits"]=={"0":20}
        assert Counter((w,k,j) for w,k,j,p in self.events)==Counter({(0,"hold",0):1,(0,"debit",0):1,(1,"credit",0):1})
        assert sum(x["balance"]+x["fee"]+x["ops"] for x in s.values())==110

class TestTakeover(unittest.TestCase):
    def make(self):
        h=FaultHarness();self.addCleanup(h.close)
        h.admit(0,0,1,20,True)
        return h

    def test_before_majority_and_stale_prepare(self):
        h=self.make();stale=h.poll(0,"prepare")
        h.deliver([p for p in stale if p["dst"]==0])
        self.assertFalse(h.events)
        h.failover(0,1)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        self.assertIn(0,h.offline)
        h.settle(0,0);h.finish_online()
        self.assertIsNone(h.endpoints[0,0].r.certificate(1))
        h.recover();h.deliver(stale);h.check_payment()

    def test_majority_accept_lost_votes(self):
        h=self.make();h.deliver(h.poll(0,"prepare"))
        accepts=h.poll(0,"accept",{0,1})
        self.assertEqual(len(accepts),2)
        accepted=accepts[0]["body"][0]
        h.deliver(accepts,drop_replies=True)
        self.assertFalse(h.events)
        h.failover(0,2)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        self.assertEqual(h.v.certified(h.seen(0,"hold",0)[0],"hold"),accepted)
        h.settle(0,0);h.finish_online()
        h.recover();h.deliver(accepts);h.check_payment()

    def test_committed_peer_before_callback_sync(self):
        h=self.make();h.deliver(h.poll(0,"prepare"));h.deliver(h.poll(0,"accept"))
        commit=h.poll(0,"commit",{1})
        self.assertEqual(len(commit),1);h.deliver(commit,drop_replies=True)
        self.assertIsNotNone(h.endpoints[0,1].r.certificate(1))
        self.assertIsNone(h.endpoints[0,2].r.certificate(1))
        self.assertFalse(h.events)
        h.failover(0,2)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        self.assertEqual(h.endpoints[0,2].r.certificate(1),h.endpoints[0,1].r.certificate(1))
        h.settle(0,0);h.finish_online()
        h.check_payment()

    def test_debit_notified_before_offer_delivery(self):
        h=self.make();h.until(lambda:bool(h.seen(0,"hold",0)));h.settle(0,0)
        unsent=[]
        for _ in range(50):
            packets=h.poll(0)
            if h.seen(0,"debit",0):
                unsent=[p for p in packets if p["kind"]=="offer"]
                break
            h.deliver(packets)
        self.assertTrue(unsent);self.assertFalse(h.seen(1,"credit",0))
        h.failover(0,1)
        h.finish_online()
        h.recover();h.deliver(unsent)
        h.check_payment()
        print("TAKEOVER_DEBIT",h.frames,h.bytes,h.dropped,flush=True)

    def test_minority_cannot_authorize(self):
        h=self.make();h.deliver(h.poll(0,"prepare",{0}))
        h.failover(0,1);h.offline.add(2)
        for _ in range(8):h.step()
        self.assertFalse(h.events)
        self.assertEqual(h.s[0].r.state()["height"],0)
        h.offline.remove(2)
        h.until(lambda:bool(h.seen(0,"hold",0)))
        h.settle(0,0);h.finish_online();h.check_payment()

if __name__=="__main__":unittest.main(verbosity=2)
