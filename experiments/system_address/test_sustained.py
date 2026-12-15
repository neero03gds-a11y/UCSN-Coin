"""S02.4 focused checks for the persistent queue, archive and measurement gates."""
from contextlib import closing, ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest

from sustained import (ArchivedNode, Inbox, NoticeProtocol, workload, opening, batch, old,
                       identity, percentiles, decode, request_proof)
from h3_transfer_proofs import payment_network


class QueueTest(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.path = Path(stack.enter_context(TemporaryDirectory())) / "inbox.db"
        self.body = dict(request=dict(tx=7), signature="fixture")
        self.box = Inbox(self.path)
        self.addCleanup(self.box.db.close)

    def test_conflicting_copy_or_epoch_cannot_replace_the_first(self):
        self.assertEqual(self.box.store(2, self.body), 1)
        self.assertEqual(self.box.store(2, self.body), 0)
        with self.assertRaises(ValueError):
            self.box.store(2, dict(self.body, signature="changed"))
        with self.assertRaises(ValueError):
            self.box.store(3, self.body)
        self.assertEqual(self.box.pending(2), [self.body])
        self.assertEqual(self.box.pending(3), [])

    def test_failed_posting_rolls_back_and_finished_item_cannot_reopen(self):
        self.box.store(2, self.body)
        with self.assertRaises(ValueError):
            self.box.finish(2, 2)
        self.box.db.close()
        again = Inbox(self.path)
        self.addCleanup(again.db.close)
        self.assertEqual(again.pending(2), [self.body])
        again.finish(2, 1)
        self.assertEqual(again.store(2, self.body), 0)
        self.assertEqual(again.pending(2), [])
        with self.assertRaises(ValueError):
            again.finish(2, 1)


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(TemporaryDirectory()))
        data, _ = workload(15)
        stack.enter_context(payment_network(identity(data, "r2_v1")))
        block = data["blocks"][0]
        self.req = opening(data).requests(block, block["clock"][1])

        class TestProtocol(NoticeProtocol):
            order_type = ArchivedNode

        protocol = TestProtocol(stack, root, "r2_v1", 2, False, 5, settlement_path=root)
        self.cert = protocol.agree(1, self.req)[0]
        self.node = protocol.replicas[0]
        self.args = (0, root / "agreement0.db", old.MEMBERS, old.KEYS, protocol.verify)
        self.protocol = protocol

    def test_interrupted_archive_is_atomic_and_reopen_ignores_duplicate(self):
        before = self.node.load()
        self.node.db.execute("CREATE TRIGGER stop BEFORE UPDATE ON data "
                             "BEGIN SELECT RAISE(ABORT,'simulated stop'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.node.archive(1)
        self.assertEqual(before, self.node.load())
        self.assertEqual(self.node.db.execute("SELECT COUNT(*) FROM archive").fetchone()[0], 0)
        self.node.db.execute("DROP TRIGGER stop")
        self.node.archive(1)
        with closing(ArchivedNode(*self.args)) as other:
            state = other.load()
            self.assertEqual(state["certs"]["1"], self.cert)
            self.assertEqual(state["rounds"], {})
            self.assertEqual(other.commit(state, self.cert), [])
            for r in self.req.values():
                body = decode(request_proof(self.protocol.runtime.owners[r["source"]], r))
                self.assertEqual(other.ingest(body), [])
            self.assertEqual(other.load(), state)

    def test_invalid_quorum_is_not_archived(self):
        altered = self.node.load()
        altered["certs"]["1"]["responses"].pop()
        self.node.save(altered)
        with self.assertRaisesRegex(ValueError, "unsealed round"):
            self.node.archive(1)
        self.assertEqual(self.node.load(), altered)

    def test_stale_certificate_after_next_decision(self):
        data, _ = workload(15)
        block = data["blocks"][1]
        req = opening(data).requests(block, block["clock"][1])
        for node in self.protocol.replicas.values():
            node.archive(1)
        self.protocol.agree(2, req)
        for node in self.protocol.replicas.values():
            state = node.load()
            before = node.load()
            self.assertEqual(state["epoch"], 2)
            self.assertEqual(node.commit(state, self.cert), [])
            stale = dict(self.cert, epoch=2)
            self.assertEqual(node.commit(state, stale), [])
            self.assertEqual(state, before)
            self.assertEqual(node.load(), before)

    def test_later_round_survives_archival(self):
        self.node.tick(100)
        before = self.node.load()["rounds"]["2"]
        self.node.archive(1)
        with closing(ArchivedNode(*self.args)) as other:
            self.assertEqual(other.load()["rounds"]["2"], before)
            self.assertEqual(other.load()["certs"]["1"], self.cert)


class MeasurementTest(unittest.TestCase):
    def test_common_workload(self):
        data, due = workload()
        self.assertEqual((len(data["blocks"]), len(due)), (241, 720))
        self.assertFalse(data["blocks"][8]["payments"])
        self.assertEqual([list(due.values()).count(t) for t in range(12000, 12004)], [24]*4)
        self.assertEqual(max(due.values()), 73102)
        self.assertEqual(len([j for j in due if j%9 == 0]), 80)
        self.assertEqual(sum(bool(b.get("system_messages")) for b in data["blocks"]), 8)

    def test_nearest_rank_percentiles(self):
        self.assertEqual(percentiles(range(1, 101)), [50, 95, 99])
        self.assertEqual(percentiles([6, 1, 3]), [3, 6, 6])
        with self.assertRaises(ValueError):
            percentiles([-1, 2])
        with self.assertRaises(ValueError):
            percentiles([])


if __name__ == "__main__":
    unittest.main()
