import unittest

from demand import requests


class TestDemand(unittest.TestCase):
    def test_exact_amount_historical_weight_and_reproducibility(self):
        for distribution in ("equal", "skewed"):
            events = list(requests(230, 15, 20_000, 10_000, 17, 81, distribution))
            self.assertEqual(events, list(requests(230, 15, 20_000, 10_000, 17, 81, distribution)))
            self.assertEqual(sum(event.amount for event in events), 10_000)
            self.assertEqual(sum(event.historical_count_weight for event in events), 20_000)
            self.assertEqual(len(events), 81)
            self.assertTrue(all(event.amount > 0 and event.sender != event.recipient for event in events))

    def test_zero_and_atom_bound(self):
        self.assertEqual(list(requests(0, 0, 100, 0, 2, 20)), [])
        self.assertEqual(len(list(requests(0, 0, 100, 2, 2, 20))), 2)
        with self.assertRaises(ValueError):
            list(requests(0, 0, 0, 2, 2, 20))
