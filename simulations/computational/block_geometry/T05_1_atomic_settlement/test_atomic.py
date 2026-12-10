"""Focused tests for durable, idempotent participant and decision state."""
import tempfile
import unittest
from pathlib import Path
from t05_atomic import Region, Coordinator, Tx

class AtomicTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        p = Path(self.tmp.name)
        self.src = Region(p/'source.db', 0, 1000000)
        self.dst = Region(p/'destination.db', 1, 1000000)
        self.coord = Coordinator(p/'decision.db')
        self.x = Tx(0, 0, 1, 200000, 1000)
    def tearDown(self):
        for a in (self.src, self.dst, self.coord): a.close()
        self.tmp.cleanup()
    def test_duplicate_commit(self):
        for a in (self.src, self.dst):
            self.assertEqual(a.prepare(self.x), 'yes')
            self.assertEqual(a.prepare(self.x), 'yes')
            a.decide(self.x, 'commit'); a.decide(self.x, 'commit')
        self.assertEqual(self.src.wallet(), (798000,1000,1000))
        self.assertEqual(self.dst.wallet(), (1200000,0,0))
        self.assertEqual(self.src.reserved(),0)
    def test_abort_before_prepare(self):
        self.src.decide(self.x,'abort')
        self.assertEqual(self.src.prepare(self.x),'no')
        self.assertEqual(self.src.reserved(),0)
        self.assertEqual(self.src.wallet(),(1000000,0,0))
    def test_durable_commit_survives_timeout(self):
        self.coord.start(self.x,5)
        self.coord.vote(0,0,'yes'); self.coord.vote(0,1,'yes')
        self.coord.crash(); self.coord.open()
        self.coord.expire(0,20)
        self.assertEqual(self.coord.status(0)[1],'commit')
    def test_prepared_hold_survives_restart(self):
        self.src.prepare(self.x)
        self.src.crash(); self.src.open()
        self.assertEqual(self.src.reserved(),202000)
        self.src.decide(self.x,'abort')
        self.assertEqual(self.src.reserved(),0)
        self.assertEqual(self.src.wallet(),(1000000,0,0))
    def test_commit_requires_prepare(self):
        with self.assertRaises(AssertionError): self.src.decide(self.x,'commit')
        self.assertEqual(self.src.wallet(),(1000000,0,0))
    def test_abort_cannot_be_reversed(self):
        self.coord.start(self.x,5)
        self.coord.expire(0,5)
        self.coord.vote(0,0,'yes'); self.coord.vote(0,1,'yes')
        self.assertEqual(self.coord.status(0)[1],'abort')

if __name__ == '__main__': unittest.main()
