import unittest
from collections import defaultdict, Counter
from physical_pause import PhysicalPause
from three_modes import ClassQueue, serve_classes

class PhysicalPauseTests(unittest.TestCase):
    def make(self):
        p=PhysicalPause(1,2,5)
        p.advance(0);p.advance(1)
        return p

    def queues(self):
        q=defaultdict(lambda:ClassQueue(lambda pkt:pkt[1]))
        for a,b in [(0,1),(1,0),(1,2),(2,1),(0,2),(2,0)]:
            for c in range(3):
                for j in range(4):
                    q[a,b].append(((j,c,((a,b),),0),0))
        return q

    def test_exact_trace_and_cpu_ledger_budgets(self):
        p=self.make()
        for t in range(2,7):
            p.advance(t)
            for n in range(3):
                want=not (n==1 and 2<=t<5)
                self.assertEqual(p.cpu_budget(n,8000),8000 if want else 0)
                self.assertEqual(p.ledger_allowed(n),want)
        self.assertEqual(p.trace,[[2,"physical_down",1],[5,"physical_up",1]])
        with self.assertRaises(ValueError):p.advance(4)

    def test_real_class_scheduler_keeps_all_offline_queues(self):
        p=self.make();p.advance(2);q=self.queues();sent=[]
        order=sorted(q)
        before={e:len(q[e]) for e in order}
        tx,rx,ec,served,borrowed=p.serve(q,order,4,2,2,lambda *a:sent.append(a))
        self.assertEqual(tx[1],0);self.assertEqual(rx[1],0)
        self.assertTrue(sent)
        self.assertTrue(all(1 not in e for e,*_ in sent))
        self.assertTrue(all(len(q[e])==before[e] for e in order if 1 in e))
        self.assertEqual(sum(served.values()),len(sent))
        self.assertLessEqual(max(tx+rx),4)
        self.assertLessEqual(max(ec.values()),2)
        p.advance(3);p.advance(4);p.advance(5)
        sent.clear()
        tx,rx,ec,served,borrowed=p.serve(q,order,4,2,5,lambda *a:sent.append(a))
        self.assertTrue(any(1 in e for e,*_ in sent))
        self.assertLessEqual(max(tx+rx),4)

    def test_disabled_control_exact_original_scheduler(self):
        p=PhysicalPause(1,2,5,enabled=False);p.advance(2)
        q1=self.queues();q2=self.queues();a=[];b=[];order=sorted(q1)
        expected=serve_classes(q1,order,4,2,2,lambda *v:a.append(v))
        actual=p.serve(q2,order,4,2,2,lambda *v:b.append(v))
        self.assertEqual(expected,actual);self.assertEqual(a,b)
        self.assertFalse(p.trace)

    def test_local_and_remote_sends_wait_only_for_source(self):
        p=self.make();p.advance(2);sent=[]
        cb=lambda *args:sent.append(args)
        self.assertFalse(p.send(1,1,7,3,cb))
        self.assertFalse(p.send(1,2,8,4,cb))
        self.assertTrue(p.send(0,1,9,5,cb))
        self.assertEqual(sent,[(0,1,9,5)])
        p.release(cb,lambda *a:None)
        self.assertEqual(len(sent),1)
        p.advance(3);p.advance(4);p.advance(5)
        p.release(cb,lambda *a:None);p.release(cb,lambda *a:None)
        self.assertEqual(sent,[(0,1,9,5),(1,1,7,3),(1,2,8,4)])
        self.assertEqual(p.report()["released_sends"],2)

    def test_inflight_final_and_forwarded_arrivals_once(self):
        p=self.make();p.advance(2);got=[]
        cb=lambda *a:got.append(a)
        final=(None,(1,0,((0,1),),1))
        forward=((1,2),(2,1,((0,1),(1,2)),1))
        online=(None,(3,2,((0,2),),1))
        self.assertFalse(p.arrive(*final,cb))
        self.assertFalse(p.arrive(*forward,cb))
        self.assertTrue(p.arrive(*online,cb))
        self.assertEqual(got,[online])
        p.advance(3);p.advance(4);p.advance(5)
        p.release(lambda *a:None,cb);p.release(lambda *a:None,cb)
        self.assertEqual(got,[online,final,forward])
        self.assertEqual(p.report()["released_arrivals"],2)

    def test_invalid_trace_and_skipped_boundary(self):
        with self.assertRaises(ValueError):PhysicalPause(1,5,5)
        p=self.make()
        with self.assertRaises(ValueError):p.advance(3)

if __name__=="__main__":unittest.main(verbosity=2)
