"""Focused, deterministic fixture tests; not an integrated H3 proof."""
import hashlib
import hmac
import unittest
from dataclasses import replace
from h3_local_neighbor_policy import (
    Neighbors, Binding, Bindings, Envelope, retarget, RouteHint,
    LocalPolicy, Ingress, Pumps,
)

KEY=b"fixture-binding-verifier-not-production-consensus"
def proof(service,generation,leader):
    return hmac.digest(KEY,f"{service}:{generation}:{leader}".encode(),"sha256")
def binding(service,generation,leader):
    return Binding(service,generation,leader,proof(service,generation,leader))
def verified(b):
    return hmac.compare_digest(b.proof,proof(b.service,b.generation,b.leader))

class TestLocalNeighbors(unittest.TestCase):
    def setUp(self):
        self.n=Neighbors(1,{2,3,4},ttl=5)
        self.p=LocalPolicy(self.n,hop_price=1,time_price=1,margin=2)
        self.e=Envelope(0,3,42,hashlib.sha256(b"immutable-request").hexdigest(),
                        0,8,(0,1),8)
    def hear(self,n,seq=0,t=0,link=0,cpu=0,free=100,auth=True):
        return self.n.hear(n,seq,t,link,cpu,free,authenticated=auth)
    def test_only_direct_authenticated_observation(self):
        self.assertFalse(self.hear(8))
        self.assertFalse(self.hear(2,auth=False))
        self.assertTrue(self.hear(2))
        self.assertIsNone(self.n.live(8,0))
    def test_timeout_and_replay_cannot_refresh(self):
        self.hear(2)
        self.assertFalse(self.hear(2,t=4))
        self.assertIsNone(self.n.live(2,5))
        self.assertTrue(self.hear(2,seq=1,t=6))
        self.assertIsNotNone(self.n.live(2,6))
    def test_detour_when_total_estimated_cost_lower(self):
        self.hear(2,link=120)
        self.hear(3,link=3)
        hs=[RouteHint(2,8,2,1),RouteHint(3,8,20,3)]
        self.assertEqual(self.p.choose(self.e,hs,0,preferred=2),3)
    def test_hysteresis_keeps_near_equal_preferred(self):
        self.hear(2,link=2)
        self.hear(3)
        hs=[RouteHint(2,8,2,1),RouteHint(3,8,2,1)]
        self.assertEqual(self.p.choose(self.e,hs,0,preferred=2),2)
        self.assertEqual(self.p.choose(self.e,hs,0),3)
    def test_expired_neighbor_avoided_then_hold(self):
        self.hear(2)
        self.hear(3,t=4)
        hs=[RouteHint(2,8,0,0),RouteHint(3,8,5,2)]
        self.assertEqual(self.p.choose(self.e,hs,5,preferred=2),3)
        self.assertIsNone(self.p.choose(self.e,hs,9))
    def test_visited_wrong_target_and_hop_budget(self):
        for n in (2,3,4):self.hear(n)
        e=replace(self.e,visited=(0,1,2),hops_left=2)
        hs=[RouteHint(2,8,0,0),RouteHint(3,9,0,0),RouteHint(4,8,0,2)]
        self.assertIsNone(self.p.choose(e,hs,0))
        self.assertEqual(e.forward(4).hops_left,1)
        with self.assertRaises(AssertionError):e.forward(2)
        self.assertIsNone(self.p.choose(replace(e,hops_left=0),hs,0))
    def test_helper_only_if_cheaper_and_has_capacity(self):
        self.hear(2,link=2,cpu=1,free=20)
        self.hear(3,free=2)
        self.assertEqual(self.p.helper("proof_prepare",10,60,2,3,2),2)
        self.assertIsNone(self.p.helper("proof_prepare",10,0,2,3,2))
        self.assertIsNone(self.p.helper("proof_prepare",21,60,2,3,2))
        self.assertIsNone(self.p.helper("debit",10,60,2,3,2))
    def test_tie_break_deterministic(self):
        self.hear(3)
        self.hear(2)
        hs=[RouteHint(3,8,1,1),RouteHint(2,8,1,1)]
        self.assertEqual(self.p.choose(self.e,hs,0),2)
        self.assertEqual(self.p.choose(self.e,list(reversed(hs)),0),2)

class TestGenerations(unittest.TestCase):
    def setUp(self):
        self.b=Bindings(verified)
        self.assertTrue(self.b.accept(binding(42,0,8)))
        self.e=Envelope(7,3,42,"digest",0,8,(0,4,5),4)
    def test_neighbor_redirect_requires_verified_new_binding(self):
        bad=Binding(42,1,9,b"not verified")
        self.assertFalse(self.b.accept(bad))
        self.assertEqual(retarget(self.e,self.b),self.e)
        self.assertTrue(self.b.accept(binding(42,1,9)))
        new=retarget(self.e,self.b)
        self.assertEqual((new.target,new.generation),(9,1))
        self.assertEqual(new.identity,self.e.identity)
        self.assertEqual((new.visited,new.hops_left,new.body_digest),
                         (self.e.visited,self.e.hops_left,self.e.body_digest))
        self.assertFalse(self.b.accept(binding(42,0,8)))
        self.assertFalse(self.b.accept(binding(42,1,10)))
    def test_relay_can_continue_from_last_hop_after_switch(self):
        n=Neighbors(5,{8,9,11},ttl=5)
        n.hear(8,0,0,0,0,10,authenticated=True)
        n.hear(9,0,4,1,0,10,authenticated=True)
        n.hear(11,0,4,2,0,10,authenticated=True)
        p=LocalPolicy(n)
        self.assertIsNone(p.choose(self.e,[RouteHint(8,8,0,0)],5))
        self.b.accept(binding(42,1,9))
        r=retarget(self.e,self.b)
        hop=p.choose(r,[RouteHint(9,9,0,0),RouteHint(11,9,1,1)],5)
        self.assertEqual(hop,9)
        self.assertEqual(r.forward(hop).visited,(0,4,5,9))
    def test_stale_delivery_and_new_generation_duplicate(self):
        j=Ingress()
        self.assertEqual(j.receive(self.e,8,self.b),"admit")
        self.b.accept(binding(42,1,9))
        self.assertEqual(j.receive(self.e,8,self.b),"stale")
        r=retarget(self.e,self.b)
        self.assertEqual(j.receive(r,9,self.b),"duplicate")
        self.assertEqual(j.receive(replace(r,body_digest="altered"),9,self.b),"conflict")
        self.assertEqual(len(j.admitted),1)
    def test_lost_old_delivery_new_generation_admitted_once(self):
        j=Ingress()
        self.b.accept(binding(42,1,9))
        r=retarget(self.e,self.b)
        self.assertEqual(j.receive(self.e,8,self.b),"stale")
        self.assertEqual(j.receive(r,9,self.b),"admit")
        self.assertEqual(j.receive(r,9,self.b),"duplicate")
    def test_old_pump_cannot_block_or_clear_replacement(self):
        p=Pumps()
        p.activate(42,0,8)
        old=p.schedule(42)
        self.assertIsNone(p.schedule(42))
        p.activate(42,1,9)
        new=p.schedule(42)
        self.assertFalse(p.complete(old,8))
        self.assertIsNone(p.schedule(42))
        self.assertTrue(p.complete(new,9))
        self.assertEqual(p.stats["completed_charged"],2)
        self.assertEqual(p.stats["stale"],1)
        self.assertFalse(p.pending)
    def test_old_pump_after_new_completion_still_stale(self):
        p=Pumps()
        p.activate(42,0,8)
        old=p.schedule(42)
        p.activate(42,1,9)
        new=p.schedule(42)
        self.assertTrue(p.complete(new,9))
        next_job=p.schedule(42)
        self.assertFalse(p.complete(old,8))
        self.assertIsNone(p.schedule(42))
        self.assertTrue(p.complete(next_job,9))
        self.assertEqual(p.stats["completed_charged"],3)

if __name__=="__main__":unittest.main(verbosity=2)
