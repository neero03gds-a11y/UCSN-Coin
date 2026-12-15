"""Small checks for paused, resumed and rejected financial windows."""
from contextlib import closing
import sqlite3
import unittest
from unittest.mock import patch

from admission_recovery import scenario
from checkpoint import opening
from network import decode, encode, i1
from test_partition_recovery import PartitionCase


class Settlement(PartitionCase):
    def setUp(self):
        super().setUp()
        self.balances = opening(scenario(self.variant)).balances()
        self.folder = self.protocol.path / "window1"

    def detached(self, live=(0, 1)):
        return self.protocol.settle_partition(1, self.requests, self.balances, live)

    def test_wait_without_quorum_or_complete_admission(self):
        before = self.split()
        self.assertIsNone(self.detached())
        for body in self.packets:
            self.nodes[2].ingest(body)
        self.assertIsNone(self.detached((2,)))
        self.assertFalse(self.folder.exists())
        self.assertEqual(before[:2], [self.nodes[n].load() for n in (0, 1)])

    def test_missing_order_copy_with_open_wallets_stops_before_transmission(self):
        self.pairs()
        original = self.nodes[0].load()
        self.detached()
        self.nodes[0].save(original)
        with patch.object(self.protocol, "dispatch", side_effect=AssertionError("sent too early")):
            with self.assertRaisesRegex(ValueError, "missing paired orders"):
                self.protocol.agree(1, self.requests)

    def test_wrong_marker_cannot_open_another_order(self):
        self.pairs()
        self.detached()
        marker, = self.protocol.path.glob("isolated-1-*")
        marker.rename(marker.with_name("isolated-1-2-incorrect"))
        with self.assertRaisesRegex(ValueError, "wrong partition marker"):
            self.protocol.agree(1, self.requests)
        self.assertEqual(self.nodes[2].load()["epoch"], 0)

    def test_ordinary_open_window_still_rejects_partial_order(self):
        self.pairs()
        self.assertTrue(self.advance())
        self.folder.mkdir()
        with self.assertRaisesRegex(ValueError, "unexpected partial order"):
            self.protocol.agree(1, self.requests)

    def test_modified_persisted_proof_cannot_repair_late_wallet(self):
        self.pairs()
        self.detached()
        certs = self.protocol.agree(1, self.requests)
        with closing(sqlite3.connect(self.folder / "w0n0.sqlite")) as db, db:
            data = decode(db.execute("SELECT v FROM l2 WHERE k='data'").fetchone()[0])
            data["certs"]["1"]["responses"][0]["sig"] = "0"*64
            db.execute("UPDATE l2 SET v=? WHERE k='data'", (encode(data),))
        with patch.object(self.protocol, "replay_wallet", side_effect=AssertionError("premature catch-up")):
            with self.assertRaisesRegex(ValueError, "invalid stored partition proof"):
                self.protocol.settle(1, self.balances, certs)

    def test_lost_certificate_resumes_without_vote(self):
        self.pairs()
        expected = self.detached()
        certs = self.protocol.agree(1, self.requests)
        mesh = self.protocol.mesh
        send = mesh.message
        delivered = 0

        def lose_third(kind, src, dst, body, deliver):
            nonlocal delivered
            if body.get("kind") == "wallet_cert" and dst == 2:
                delivered += 1
                if delivered == 5:  # Each of the first two had a duplicate.
                    return
            return send(kind, src, dst, body, deliver)

        with patch.object(i1.Replica, "start", side_effect=AssertionError("wallet revote")):
            with patch.object(mesh, "message", lose_third):
                with self.assertRaisesRegex(ValueError, "undelivered wallet certificate"):
                    self.protocol.settle(1, self.balances, certs)
            self.assertEqual(expected, self.protocol.settle(1, self.balances, certs)[0])
            self.assertEqual(mesh.stats["partition_applied"], 5)
            self.assertEqual(mesh.stats["partition_duplicates"], 5)

    def test_no_ack_does_not_block_payment_or_reopen_hold(self):
        self.pairs()
        with patch.object(self.protocol, "receive_notice", return_value=None):
            expected = self.detached()
            self.assertEqual(sum(expected.values()), 2)
            self.assertEqual(self.protocol.mesh.stats["notice_unconfirmed"], 4)
            certs = self.protocol.agree(1, self.requests)
            actual, rejected, wallets = self.protocol.settle(1, self.balances, certs)
            self.assertEqual(actual, expected)
            self.assertEqual(len(rejected), 1)
            self.assertFalse(any(w["holds"] for w in wallets.values()))


if __name__ == "__main__":
    unittest.main()
