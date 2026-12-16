"""Wallet-facing state from the real S01 receipt and checkpoint stores."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from q17_system_transport import LAB
from hold_notices import NoticeProtocol, recipient_payments
from recipient_inbox import wallet_snapshot
from run import execute


class RecipientInboxTest(unittest.TestCase):
    def test_notice_then_checkpoint_and_reconnect(self):
        snapshots = []

        class Reader(NoticeProtocol):
            def snapshot(self, db):
                actual = wallet_snapshot(self.receipt_path, scenario, "r2_v2", 1)
                rows = [(r["tx"], r["amount"], r["status"]) for r in recipient_payments(
                    db, self.ack_logs[0], 1, self.epoch, self.parent, self.root, self.runtime)]
                if rows != [(r["tx"], r["amount"], r["status"]) for r in actual]:
                    raise AssertionError("independent read-only wallet disagrees")
                return rows

            def receive_notice(self, packet, recipient, epoch, parent, root, backup):
                ack = super().receive_notice(packet, recipient, epoch, parent, root, backup)
                if recipient == 1:
                    with closing(sqlite3.connect(self.receipt_path/"recipient1.db")) as db:
                        snapshots.append(self.snapshot(db))
                return ack

            def remember_final_credit(self, record):
                super().remember_final_credit(record)
                with closing(sqlite3.connect(self.receipt_path/"recipient1.db")) as db:
                    snapshots.append(self.snapshot(db))
                snapshots.append(self.snapshot(None))

        scenario = json.loads((LAB/"scenario.json").read_text())
        scenario["blocks"] = scenario["blocks"][:1]
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            execute(scenario, "r2_v2", folder/"results", faults=False,
                    notice_state=folder/"notices", notice_factory=Reader)
        self.assertGreaterEqual(len(snapshots), 3)
        for snapshot in snapshots[:-2]:
            self.assertEqual(snapshot, [(0, 100000, "guaranteed_pending")])
        self.assertEqual(snapshots[-2:], [[(0, 100000, "credited")]]*2)


if __name__ == "__main__":
    unittest.main()
