"""Focused S02 checks. Run from the repository root with unittest discovery."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from publication_overlap import PublicationProbe, VARIANTS, trial
from catchup import workload, LAB
from run import execute
from checkpoint import Journal
from network import Mesh, Protocol, USER, old, decode


class Scheduling(unittest.TestCase):
    def test_partial_drain_preserves_queued_work(self):
        for variant in VARIANTS:
            with self.subTest(variant=variant):
                mesh = Mesh(variant, False)
                received = []
                for i in range(10):
                    mesh.message(USER, 32, 48, {"i": i}, received.append)
                mesh.drain(until=lambda: bool(received))
                self.assertTrue(0 < len(received) < 10)
                mesh.drain()
                self.assertEqual(sorted(msg["i"] for msg in received), list(range(10)))
                mesh.audit()

    def setUp(self):
        self.packets = []
        self.runner = Protocol.__new__(Protocol)
        self.runner.root = "previous"
        self.runner.mesh = SimpleNamespace(message=lambda *args: self.packets.append(args))
        self.views = {n: {} for n in old.MEMBERS}
        self.ready = []
        for n in old.MEMBERS:
            self.runner.send_clock(4, [10, 11, 12], n, self.views, self.ready.append)

    def test_clock_ready_only_after_distinct_samples(self):
        samples = [p for p in self.packets if p[2] == 1]
        for *_, msg, receive in reversed(samples[1:]):
            receive(msg)
        self.assertFalse(self.ready)
        with self.assertRaises(ValueError):
            receive(msg)
        self.assertFalse(self.ready)
        samples[0][-1](samples[0][-2])
        self.assertEqual(self.ready, [1])

    def test_clock_rejects_late_or_misdirected_samples(self):
        *_, msg, receive = self.packets[0]
        with self.assertRaises(ValueError):
            receive(dict(msg, time=13))
        with self.assertRaises(ValueError):
            receive(self.packets[3][-2])
        self.runner.root = "changed"
        with self.assertRaises(ValueError):
            receive(msg)
        self.assertFalse(any(self.views.values()))
        self.assertFalse(self.ready)


class InterruptedPosting(unittest.TestCase):
    def test_third_journal_rollback_does_not_execute_fourth_batch(self):
        commit = Journal.commit
        def interrupt(journal, record, snapshot, fail=False):
            return commit(journal, record, snapshot, fail=record["body"]["height"] == 3)

        for variant in VARIANTS:
            with self.subTest(variant=variant), TemporaryDirectory() as work:
                path = Path(work) / "run"
                probe = PublicationProbe("overlap")
                with patch.object(Journal, "commit", interrupt):
                    with self.assertRaisesRegex(InterruptedError, "before atomic commit"):
                        trial(path, variant, True, "burst", probe=probe)
                self.assertIn("first_vote", probe.events)
                self.assertNotIn("journal", probe.events)
                self.assertNotIn("settle4", probe.events)
                self.assertFalse((path / "state/window4").exists())
                for n in old.MEMBERS:
                    with closing(Journal(path / f"audit/replica{n}.db")) as journal:
                        self.assertEqual([r[0] for r in journal.records()], [1, 2])
                    with closing(sqlite3.connect(path / f"state/agreement{n}.db")) as db:
                        state = decode(db.execute("SELECT v FROM data WHERE k='state'").fetchone()[0])
                        self.assertIn(f"cert.{n}", probe.events)
                        self.assertEqual(state["epoch"], 4)

                # Reuse S01 replay into fresh journals, keeping the failed ones intact.
                data = workload(variant)
                data["blocks"].append(json.loads((LAB / "scenario.json").read_text())["blocks"][3])
                with patch("network.request_proof", side_effect=AssertionError("resigned payment")):
                    replay = execute(data, variant, path / "resumed", False, notice_state=path / "state")
                baseline = json.loads(Path(__file__).with_name("payment_overlap.json").read_text())
                ref = next(r for r in baseline if r["load"] == "burst" and r["mode"] == "local_chain"
                           and r["variant"] == variant)
                self.assertEqual(replay["balances"], ref["balances"])
                for key in ("state", "order"):
                    self.assertEqual(replay["replay"][key], ref[key])
                for key in ("accepted", "rejected"):
                    self.assertEqual(replay["metrics"][key], ref[key])
                for n in old.MEMBERS:
                    with closing(sqlite3.connect(path / f"state/acks{n}.db")) as db:
                        entries = db.execute("SELECT COUNT(*) FROM final_credits").fetchone()[0]
                        self.assertEqual(entries, ref["accepted"])
