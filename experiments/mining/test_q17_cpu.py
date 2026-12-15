"""Reservation, native capacity and priority regression cases for the Q17 lab."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("cryptography"), "Q17 lab requires cryptography")
class TestCPU(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from q17_cpu import ScheduledCPU
        cls.scheduler = ScheduledCPU

    def queue(self, cpu, events, count, preferred):
        for i in range(count):
            def done(value=i):
                events.append((cpu.slot, preferred, value))
            done.preferred_work = preferred
            cpu.add(0, "receive", 4000, done)

    def test_reserved_quantum_and_cap(self):
        for period in (1, 2, 4, 8, 16):
            with self.subTest(period=period):
                cpu = self.scheduler(period)
                log = []
                self.queue(cpu, log, 64, False)
                self.queue(cpu, log, 64, True)
                for t in range(32):
                    cpu.tick(t)
                self.assertEqual(len(log), 64)
                self.assertEqual([t for t, fast, _ in log if fast], list(range(0, 32, period)))
                for t in range(32, 2000):
                    if not cpu.pending():
                        break
                    cpu.tick(t)
                self.assertEqual(cpu.report()["cpu_max_node_slot_msu"], 8000)
                for fast in (False, True):
                    self.assertEqual([n for _, f, n in log if f == fast], list(range(64)))

    def test_idle_share_is_borrowed_in_both_directions(self):
        for fast in (False, True):
            cpu = self.scheduler(8)
            log = []
            self.queue(cpu, log, 16, fast)
            for t in range(8):
                cpu.tick(t)
            self.assertEqual(len(log), 16)
            self.assertEqual(cpu.report()["cpu_used_msu"], 64000)

    def test_strict_priority_runs_two_jobs(self):
        cpu = self.scheduler(0)
        log = []
        self.queue(cpu, log, 2, False)
        self.queue(cpu, log, 2, True)
        cpu.tick(11)
        cpu.tick(12)
        self.assertEqual([f for _,f,_ in log], [True, True, False, False])
        self.assertEqual(cpu.report()["cpu_max_node_slot_msu"], 8000)
