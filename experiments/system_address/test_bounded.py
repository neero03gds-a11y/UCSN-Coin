"""Regression cases for bounded ingress, sender recovery and expiring fragments."""
import csv
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from bounded import MODES, VARIANTS, percentiles, Assembly, Spool, Window, decode, encode, fragment
from sustained import Inbox


def body(j):
    return dict(request=dict(tx=j), signature=f"original-{j}")


class AdmissionTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.box = Inbox(self.root/"in.db")
        self.addCleanup(self.box.db.close)
        self.window = Window(self.box, {i: i for i in range(9)}, 3)

    def test_stragglers_have_reserved_places(self):
        for j in (2, 1):
            self.assertEqual(self.window.accept(1, body(j)), "stored")
        self.assertEqual(self.window.accept(2, body(3)), "busy")
        self.assertFalse(self.box.pending(2))
        self.assertEqual(self.window.accept(1, body(0)), "stored")
        self.assertEqual(self.window.accept(1, body(2)), "duplicate")
        self.assertEqual(self.window.accept(2, body(3)), "busy")
        self.box.finish(1, 3)
        self.assertEqual(self.window.accept(2, body(3)), "stored")
        self.assertEqual(self.window.accept(1, body(1)), "duplicate")
        self.assertEqual(self.box.pending(1), [])
        self.assertEqual(self.box.pending(2), [body(3)])
        self.assertEqual(self.window.peak, 3)

    def test_conflicting_copy_after_posting(self):
        self.window.accept(1, body(0))
        self.box.finish(1, 1)
        with self.assertRaises(ValueError):
            self.window.accept(1, dict(body(0), signature="changed"))
        with self.assertRaises(ValueError):
            self.window.accept(2, body(0))
        self.assertEqual(self.window.accept(1, body(0)), "duplicate")

    def test_restart_after_busy_and_unacknowledged_delivery(self):
        path = self.root/"client.db"
        sender = Spool(path)
        for peer in range(3):
            sender.add(body(3), peer, 3)
        sender.reply(3, 0, True)
        sender.reply(3, 1, False)
        sender.db.close()
        again = Spool(path)
        self.addCleanup(again.db.close)
        self.assertEqual(again.pending(), [(3, 0), (3, 2)])
        self.assertEqual(again.pending(3), [])
        self.assertEqual(again.pending(6), [(3, 0)])
        for peer in (0, 2):
            self.assertEqual(again.packet(3, peer), body(3))
            again.reply(3, peer, False)
        self.assertFalse(again.pending())
        with self.assertRaises(ValueError):
            again.reply(3, 0, False)

    def test_failed_ack_keeps_original(self):
        sender = Spool(self.root/"sender.db")
        self.addCleanup(sender.db.close)
        sender.add(body(1), 0, 1)
        sender.db.execute("CREATE TRIGGER stop BEFORE DELETE ON spool "
                          "BEGIN SELECT RAISE(ABORT,'cut'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            sender.reply(1, 0, False)
        self.assertEqual(sender.packet(1, 0), body(1))


class FragmentTest(unittest.TestCase):
    def setUp(self):
        self.body = dict(original=body(0), padding="x"*600)
        self.a, self.b = fragment(self.body)

    def test_expiry_boundary_and_late_fragment(self):
        buffer = Assembly(2, 8)
        self.assertIsNone(buffer.receive(self.a, 9))
        self.assertIsNone(buffer.receive(self.b, 10))
        self.assertFalse(buffer.parts)
        self.assertIsNone(buffer.receive(self.a, 11))
        self.assertFalse(buffer.parts)

    def test_out_of_order_duplicate_and_replay(self):
        buffer = Assembly(2, 8)
        self.assertIsNone(buffer.receive(self.b, 3))
        self.assertIsNone(buffer.receive(self.b, 4))
        self.assertEqual(buffer.receive(self.a, 9), self.body)
        self.assertIsNone(buffer.receive(self.a, 9))
        self.assertFalse(buffer.parts)

    def test_limit_and_conflict(self):
        buffer = Assembly(2, 8)
        with self.assertRaises(ValueError):
            buffer.receive(encode(dict(decode(self.a), n=5)), 3)
        buffer.receive(self.a, 4)
        with self.assertRaises(ValueError):
            buffer.receive(encode(dict(decode(self.a), data="")), 5)
        with self.assertRaises(ValueError):
            buffer.receive(encode(dict(decode(self.b), id="wrong")), 6)


class TraceTest(unittest.TestCase):
    def test_committed_traces_match_original_control_by_id(self):
        base = Path(__file__).parent
        folder = base/"bounded"
        summary = json.loads((folder/"summary.json").read_text())
        self.assertCountEqual([(r["variant"], r["mode"]) for r in summary],
                              [(v, m) for v in VARIANTS for m in MODES])
        for r in summary:
            name = r["variant"]+"-"+r["mode"]+".csv"
            with self.subTest(trial=name), (folder/name).open() as new, (base/"sustained"/name).open() as old:
                rows = list(csv.DictReader(new))
                expected = list(csv.DictReader(old))
                self.assertEqual(len(rows), 720)
                self.assertEqual(len({t["tx"] for t in rows}), 720)
                self.assertEqual(len(rows), len(expected))
                delays, acks = [], []
                busy = 0
                for t, control in zip(rows, expected, strict=True):
                    for key in ("tx", "epoch", "offer"):
                        self.assertEqual(t[key], control[key])
                    for key in ("hold", "debit", "credit", "reject"):
                        self.assertEqual(bool(t[key]), bool(control[key]))
                    mask = int(t["busy_mask"])
                    self.assertIn(mask, range(8))
                    busy += mask.bit_count()
                    delays.append(int(t["posted"])-int(t["offer"]))
                    for n in range(3):
                        self.assertLessEqual(int(t[f"stored{n}"]), int(t[f"ack{n}"]))
                        acks.append(int(t[f"ack{n}"])-int(t["offer"]))
                        extra = (t["tx"], n) in (("0", 0), ("3", 1))
                        self.assertEqual(int(t[f"attempts{n}"]), 1 + ((mask >> n) & 1) + extra)
                self.assertEqual(busy, r["offers"]["busy_retries"])
                self.assertEqual(percentiles(delays), r["posting_latency"])
                self.assertEqual(percentiles(acks), r["ack_latency"])
                self.assertEqual(int(rows[-1]["posted"])-int(rows[-1]["offer"]), r["drain_ticks"])


if __name__ == "__main__":
    unittest.main()
