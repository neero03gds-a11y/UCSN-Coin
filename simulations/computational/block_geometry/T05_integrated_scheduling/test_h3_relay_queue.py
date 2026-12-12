"""Use actual M1 ClassQueue and serve_classes for local suffix repair tests."""
import unittest
from collections import Counter,defaultdict
from h3_relay_queue import redirect_queued,forwarded_envelope
from h3_local_neighbor_policy import Neighbors,LocalPolicy,Envelope,Bindings,Ingress
from test_h3_local_neighbor_policy import binding,verified
from three_modes import ClassQueue,serve_classes

class RelayTests(unittest.TestCase):
    def setUp(self):
        self.queues=defaultdict(lambda:ClassQueue(lambda p:1 if p[1]==900 else 0))
        self.active=set()
        self.qout=[0]*12;self.qin=[0]*12;self.reserved=Counter()
        self.spent=Counter({(0,4):1,(4,5):1})
        self.path=((0,4),(4,5),(5,8))
        self.pkt=(7,3,self.path,2)
        self.item=(self.pkt,1)
        self.edge=(5,8)
        self.env=Envelope(7,3,42,"digest",0,8,(0,4,5),4)
        self.b=Bindings(verified)
        self.assertTrue(self.b.accept(binding(42,0,8)))
        self.n=Neighbors(5,{8,9,11},ttl=10)
        for peer,wait in ((8,20),(9,1),(11,0)):
            self.n.hear(peer,0,0,wait,0,0,authenticated=True)
        self.policy=LocalPolicy(self.n)
        self.enqueue(self.item,self.edge)
    def enqueue(self,item,edge):
        p,t=item
        self.queues[edge].append(item);self.active.add(edge)
        self.qout[edge[0]]+=1;self.qin[edge[1]]+=1
        self.reserved.update(p[2][p[3]:])
    def redirect(self,candidates,suspects=(8,)):
        return redirect_queued(queues=self.queues,active=self.active,
            qout=self.qout,qin=self.qin,reserved=self.reserved,
            edge=self.edge,item=self.item,env=self.env,bindings=self.b,
            policy=self.policy,candidates=candidates,suspects=suspects,t=2)
    def snapshot(self):
        return (list(self.qout),list(self.qin),dict(self.reserved),set(self.active),
                tuple(self.queues[self.edge].q[0]))
    def test_no_verified_address_no_delivery_to_new_leader(self):
        old=self.snapshot()
        self.assertIsNone(self.redirect([(((5,9),),0)]))
        self.assertEqual(self.snapshot(),old)
    def test_last_hop_retarget_preserves_prefix_and_drains_real_scheduler(self):
        self.b.accept(binding(42,1,9))
        updated,p=self.redirect([(((5,9),),0)])
        self.assertEqual(updated.identity,self.env.identity)
        self.assertEqual(updated.body_digest,self.env.body_digest)
        self.assertEqual(updated.generation,1)
        self.assertEqual(p[2],((0,4),(4,5),(5,9)))
        self.assertEqual(p[3],2)
        self.assertEqual(self.reserved[(5,8)],0)
        self.assertEqual(self.reserved[(5,9)],1)
        self.assertEqual(sum(self.qout),1)
        self.assertEqual(sum(self.qin),1)
        actual=[]
        def send(e,item,c):
            self.spent[e]+=1
            self.qout[e[0]]-=1;self.qin[e[1]]-=1;self.reserved[e]-=1
            actual.append(forwarded_envelope(updated,item[0]))
            if not self.queues[e]:self.active.discard(e)
        serve_classes(self.queues,sorted(self.active),4,2,2,send)
        self.assertEqual(sum(self.spent.values()),3)
        self.assertEqual(self.spent[(5,8)],0)
        self.assertEqual(self.spent[(5,9)],1)
        self.assertFalse(any(self.reserved.values()))
        self.assertFalse(any(self.qout) or any(self.qin) or self.active)
        self.assertEqual(len(actual),1)
        ingress=Ingress()
        self.assertEqual(ingress.receive(self.env,8,self.b),"stale")
        self.assertEqual(ingress.receive(actual[0],9,self.b),"admit")
        self.assertEqual(ingress.receive(actual[0],9,self.b),"duplicate")
    def test_route_around_suspected_next_hop_without_changing_service(self):
        updated,p=self.redirect([(((5,11),(11,8)),1)])
        self.assertEqual(updated,self.env)
        self.assertEqual(p[2][-2:],((5,11),(11,8)))
        self.assertEqual(self.reserved[(11,8)],1)
        self.assertEqual(sum(self.reserved.values()),2)
        self.assertEqual(sum(self.spent.values()),2)
    def test_no_loop_or_unknown_direct_peer(self):
        old=self.snapshot()
        self.assertIsNone(self.redirect([(((5,4),(4,8)),0),
                                         (((5,10),(10,8)),0),
                                         (((5,11),(11,5),(5,8)),0)]))
        self.assertEqual(self.snapshot(),old)
    def test_keep_other_queued_messages_and_shared_reservations(self):
        other=((8,3,((5,8),),0),1)
        self.enqueue(other,self.edge)
        self.b.accept(binding(42,1,9))
        self.redirect([(((5,9),),0)])
        self.assertEqual(tuple(self.queues[self.edge].q[0]),(other,))
        self.assertIn(self.edge,self.active)
        self.assertEqual(self.reserved[self.edge],1)
        self.assertEqual(self.qout[5],2)
        self.assertEqual(self.qin[8],1)
        self.assertEqual(self.qin[9],1)
    def test_hop_budget_and_hold_are_not_reset_by_retarget(self):
        from dataclasses import replace
        self.env=replace(self.env,hops_left=1)
        self.b.accept(binding(42,1,9))
        old=self.snapshot()
        self.assertIsNone(self.redirect([(((5,11),(11,9)),0)]))
        self.assertEqual(self.snapshot(),old)
    def test_no_change_without_suspicion_or_new_binding(self):
        old=self.snapshot()
        self.assertIsNone(self.redirect([(((5,11),(11,8)),0)],suspects=()))
        self.assertEqual(self.snapshot(),old)
    def test_new_binding_may_retarget_even_before_timeout(self):
        self.b.accept(binding(42,1,9))
        updated,p=self.redirect([(((5,9),),0)],suspects=())
        self.assertEqual(updated.target,9)
        self.assertEqual(p[2][-1],(5,9))

if __name__=="__main__":unittest.main(verbosity=2)
