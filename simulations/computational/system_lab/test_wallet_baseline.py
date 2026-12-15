"""Coin-only reference for W08.3. The lab still signs the payment itself."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from model import HERE
from run import compare, execute
from network import VARIANTS, old
from hold_notices import confirmed_credits


class WalletBaseline(unittest.TestCase):
    def test_two_accounts_and_durable_credit(self):
        data = json.loads((HERE / "scenario.json").read_text(encoding="utf-8"))
        data["blocks"] = data["blocks"][:1]
        # Keep mining rewards out of the sender and recipient balances.
        data["blocks"][0].update(miner=2, payments=[[2, 0, 1, 100_000, 50]])
        self.assertEqual(data["opening"][:2], [[0, 90_000_000]] * 2)
        for faults in (False, True):
            with self.subTest(faults=faults), TemporaryDirectory() as work:
                rows = []
                for variant in VARIANTS:
                    state = Path(work) / (variant + "-state")
                    row = execute(data, variant, Path(work) / variant, faults, notice_state=state)
                    rows.append(row)
                    self.assertEqual(row["balances"][:2], [89_899_500, 90_100_000])
                    self.assertEqual(row["results"][0]["charged"], 500)
                    receipts = set()
                    for node in old.MEMBERS:
                        path = state / f"acks{node}.db"
                        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                            credit, = confirmed_credits(db, 1)
                            self.assertEqual(list(confirmed_credits(db, 0)), [])
                            self.assertEqual((credit["status"], credit["tx"], credit["recipient"],
                                              credit["amount"]), ("credited", 2, 1, 100_000))
                            receipts.add((credit["root"], credit["hold"]))
                    self.assertEqual(len(receipts), 1)
                compare(rows)
