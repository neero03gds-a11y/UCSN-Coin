"""DAG reference checks in whole atoms. No change to historical workloads."""
import tempfile
import unittest
from pathlib import Path

from model import EconomyState, fee
from checkpoint import Journal, digest, attest
from run import dag_reference
from ucsn_units import ATOMS, DECIMALS


class Precision(unittest.TestCase):
    def setUp(self):
        self.policy = dag_reference()["policy"]
        self.state = EconomyState(self.policy, [[0, 0]] * 3)

    def test_supply_and_units(self):
        self.assertEqual((DECIMALS, ATOMS), (8, 100_000_000))
        self.assertEqual(self.policy["total_atoms"], 18_000_000_000_000_000_000)
        self.assertEqual(self.state.book.normal, 126_000_000_000 * ATOMS)
        self.assertEqual(sum(self.state.engine.schedule), 54_000_000_000 * ATOMS)
        self.assertEqual(self.state.engine.normal_reward(0, 0, 1), 50 * ATOMS)

    def test_fee_and_atom_boundaries(self):
        for rate, threshold in ((50, 200), (25, 400)):
            self.assertEqual(fee(threshold - 1, rate), 0)
            self.assertEqual(fee(threshold, rate), 1)
            self.assertEqual(fee(10 * ATOMS, rate), 10 * ATOMS // threshold)
        self.assertEqual(fee(self.policy["total_atoms"], 50), 90_000_000_000_000_000)

    def test_single_atom_transfer(self):
        e = EconomyState(self.policy, [[0, 1], [0, 0], [0, 0]])
        result = e.apply(dict(clock=[1]*3, miner=2, payments=[[2, 0, 1, 1, 50]]), [2], {2: True})
        self.assertEqual(result["net"], {"0": -1, "1": 1})
        self.assertEqual(e.balances()[:2], [0, 1])
        e.verify()

    def test_full_normal_cap_in_cycle_batches(self):
        engine, book = self.state.engine, self.state.book
        width = self.policy["block_cycle"]
        for cycle in range(35):
            amount = engine.normal_reward(cycle, 0, width)
            self.assertEqual(amount, engine.normal_reward(cycle, 0, 1) +
                             engine.normal_reward(cycle, 1, width - 1))
            book.normal -= amount
            book.circulating += amount
            book.verify(self.policy["total_atoms"])
        self.assertEqual(book.normal, 0)
        self.assertEqual(book.circulating, 126_000_000_000 * ATOMS)
        self.assertEqual(engine.normal_reward(35, 0, 1), 0)

    def test_durable_balance_above_signed_int64(self):
        balance = self.state.book.normal - 1
        self.assertGreater(balance, 2**63 - 1)
        snapshot = EconomyState(self.policy, [[0, balance], [0, 1], [0, 0]]).snapshot()
        body = {"height": 1, "result": {"state": digest(snapshot)}}
        record = {"body": body, "votes": [attest(n, digest(body)) for n in (0, 1)]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "money.db"
            journal = Journal(path)
            try:
                journal.commit(record, snapshot)
            finally:
                journal.close()
            restored = Journal(path)
            try:
                self.assertEqual(restored.balances(), [balance, 1, 0])
            finally:
                restored.close()
