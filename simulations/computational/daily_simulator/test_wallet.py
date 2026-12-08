import unittest
from fractions import Fraction

from economy import DAY, PERIOD
from wallet import WINDOW, Reference, Wallet, food_index, maintenance, transfer


class TestWalletRules(unittest.TestCase):
    def test_m01_funding_and_operations(self):
        wallets = {i: Wallet(i, 0) for i in range(3)}
        wallets[0].balance = 10_052
        rejected = transfer(wallets, 0, 1, 2, 0, 10_000, 50, 3)
        self.assertFalse(rejected.fulfilled)
        self.assertEqual([w.balance for w in wallets.values()], [10_052, 0, 0])
        paid = transfer(wallets, 0, 1, 2, 0, 10_000, 50, 2)
        self.assertTrue(paid.fulfilled)
        self.assertEqual(sum(w.balance for w in wallets.values()) + paid.commission, 10_052)
        self.assertEqual(wallets[2].reference.received, 2)

    def test_m02_priority_expiry_and_income(self):
        wallet = Wallet(1, 0)
        wallet.reference.record(0, 400, False)
        self.assertEqual(wallet.reference.basis(0), (400, DAY))
        wallet.receive(DAY, 200, "normal_mining")
        wallet.receive(DAY, 100, "community")
        wallet.receive(DAY, 100, "activity")
        self.assertEqual(wallet.reference.basis(WINDOW), (200, WINDOW))
        self.assertEqual(wallet.reference.basis(WINDOW + DAY), (0, DAY))
        self.assertEqual(wallet.balance, 400)

    def test_m03_fractional_and_additive(self):
        wallet = Wallet(1, 0, pending=21)
        now = WINDOW - 1
        wallet.reference.record(0, 100_000, True)
        wallet.discount(now, 10_000)
        self.assertEqual(wallet.excluded_until - now, Fraction(now, 10))
        wallet.reference.record(now, 100_000, True)
        wallet.discount(now + DAY, 10_000)
        self.assertEqual(wallet.excluded_until, now + Fraction(now, 10) + Fraction(WINDOW, 10))
        self.assertEqual(wallet.pending, 21)
        wallet.reference = Reference()
        wallet.reference.record(1000 * DAY, 50, False)
        wallet.discount(1000 * DAY, 50)
        self.assertEqual(wallet.excluded_until, 1001 * DAY)

    def test_m04_filter_and_continuity(self):
        vals = [1] * 2 + [2] * 3 + [5] * 5 + [9] * 60 + [10] * 8 + [30] * 3 + [300]
        value, submitted, retained = food_index(dict(enumerate(vals)))
        self.assertEqual((value, submitted, retained), (Fraction(645, 73), 82, 73))
        self.assertEqual(food_index({}, value), (value, 0, 0))
        self.assertEqual(food_index({}), (None, 0, 0))
        self.assertEqual(food_index({1: 10}), (10, 1, 1))
        self.assertEqual(food_index({1: 1, 2: 100}, value), (value, 2, 0))

    def test_m05_owner_activity_no_balance_gate(self):
        wallet = Wallet(1, 0)
        self.assertFalse(wallet.eligible(0))
        wallet.last_owner_activity = 0
        self.assertTrue(wallet.eligible(PERIOD - 1))
        wallet.receive(PERIOD, 1, "community")
        self.assertFalse(wallet.eligible(PERIOD))
        wallet.last_owner_activity = PERIOD
        wallet.excluded_until = PERIOD + 1
        self.assertFalse(wallet.eligible(PERIOD))
        self.assertTrue(wallet.eligible(PERIOD + 1))

    def test_m10_coverage(self):
        self.assertIsNone(maintenance(0))
        self.assertFalse(maintenance(100, 0, 1)["covered"])
        self.assertTrue(maintenance(100, Fraction(1, 10), 10)["covered"])
        self.assertIsNone(maintenance(0, 1, 0)["ratio"])
