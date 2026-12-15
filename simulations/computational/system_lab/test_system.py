import json
import tempfile
import unittest
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path

from model import HERE, DAY, clock, EconomyState
from checkpoint import Journal, recover, quorum, attest, digest, encode, decode
from run import execute, compare, run_all, VARIANTS
from competition import trial


def sample():
    return json.loads((HERE / "scenario.json").read_text())


def simple(i, amount=10000, rate=50):
    return dict(clock=[i*DAY+1]*3, miner=0, payments=[[3*i, 0, 1, amount, rate]])


class Economics(unittest.TestCase):
    def setUp(self):
        self.e = EconomyState(dict(miner_percent=33), [[0, 10**8], [0, 0], [0, 0]])

    def apply(self, i, amount=10000):
        return self.e.apply(simple(i, amount), [3*i], {3*i: True})

    def test_calendar_and_pause(self):
        self.e = EconomyState(dict(normal_percent=100), [[0, 10**8], [0, 0], [0, 0]])
        self.apply(1)
        self.assertEqual(self.apply(30, 20000)["closed"], [[50, 0, 50]])
        result = self.apply(91)
        self.assertEqual(result["closed"], [[100, 0, 100], [0, 0, 0]])
        self.assertEqual(result["remint"], [0, 150])
        self.assertEqual(result["paid"], {"0": 150})
        self.assertEqual(result["pending"], 0)

    def test_strict_growth(self):
        for i in [1, 31]:
            self.apply(i)
        self.assertEqual(self.apply(61)["closed"], [[50, 0, 50]])

    def test_first_levy_requires_eligibility_even_for_block_producer(self):
        e = EconomyState(dict(normal_percent=100), [[0, 0], [0, 10**8], [0, 0]])
        e.apply(dict(clock=[0]*3, miner=0, payments=[[0,1,2,20000,50]]), [0], {0:True})
        row = e.apply(dict(clock=[60*DAY]*3, miner=0, payments=[]), [], {})
        self.assertEqual(row["remint"], [0, 100])
        self.assertEqual(row["paid"], {})
        self.assertEqual(row["fee_carry"], 100)
        row = e.apply(dict(clock=[90*DAY]*3, miner=0, payments=[[3,1,2,20000,50]]), [3], {3:True})
        self.assertEqual(row["paid_fees"], {"1": 100})
        self.assertEqual(row["fee_carry"], 0)
        self.assertEqual(e.wallets[0].fee_earned, 0)

    def test_opening_activity_does_not_make_wallet_eligible_for_fees(self):
        e = EconomyState(dict(block_cycle=12), [[0, 0], [0, 10**8], [0, 0]])
        for i, d in enumerate((0,60)):
            row = e.apply(dict(clock=[d*DAY]*3, miner=0, payments=[[3*i,1,2,20000,50]]),
                          [3*i], {3*i:True})
        self.assertEqual(row["credited"], [0,1,2])
        self.assertEqual(row["paid_fees"], {"0":0, "1":100, "2":0})
        self.assertEqual(row["eligible"], [1])
        self.assertEqual(row["remint"], [0,100])

    def test_discount_and_price(self):
        b = simple(1, rate=25)
        b["reports"] = [[0, 100], [1, 120], [2, 1000]]
        r = self.e.apply(b, [3], {3: True})
        self.assertNotIn(0, r["eligible"])
        self.assertEqual(r["charged"], 25)
        self.assertEqual(self.apply(31)["index"], [110, 1])
        self.assertEqual(self.apply(61)["index"], [110, 1])

    def test_no_repeat(self):
        self.apply(1)
        with self.assertRaises(ValueError):
            self.e.requests(simple(1), 2*DAY)

    def test_reject_does_not_activate(self):
        b = simple(1, 10**18)
        r = self.e.apply(b, [3], {3: False})
        self.assertEqual((r["charged"], r["eligible"]), (0, []))

    def test_reject_invalid_fees_times_and_signers(self):
        for rate in [0, 26, 49, 10001, True]:
            with self.assertRaises(ValueError):
                self.e.requests(simple(1, rate=rate), DAY)
        self.assertEqual(clock(2, [10, 11, 9999999]), 11)
        with self.assertRaises(ValueError):
            clock(9, [8, 9, 10])
        with self.assertRaises(ValueError):
            quorum("x", [attest(0, "x")] * 2)

    def test_halving_delay_and_end_of_supply(self):
        self.e = EconomyState(dict(total_atoms=1000000, normal_percent=70, block_cycle=2,
                                   activity_steps=3), [[0, 5000], [0, 0], [0, 0]])
        values = [self.apply(i, 1000 if i < 2 else 2000) for i in range(50)]
        self.assertEqual(values[0]["normal"], 175000)
        self.assertEqual(values[2]["normal"], 87500)
        self.assertEqual(values[3]["activity"], [0, 0])
        step = self.e.engine.schedule[1]
        split = [sum(x["activity"][i] for x in values[4:6]) for i in (0, 1)]
        self.assertEqual(split, [step * 33 // 100, step - step * 33 // 100])
        self.assertEqual(values[6]["activity"], [0, 0])
        self.assertTrue(any(x["activity"][0] > 0 for x in values))
        self.assertEqual(self.e.book.normal, 0)
        self.assertEqual(self.e.book.activity, self.e.engine.schedule[-1])
        self.assertFalse(values[-1]["season_over"])
        for i in range(50, 54):
            row = self.apply(i, 3000)
        self.assertTrue(row["season_over"])
        self.assertEqual(self.e.book.activity, 0)
        self.assertEqual(values[-1]["normal"], 0)
        self.e.verify()

    def test_opening_uses_only_step_once(self):
        self.e = EconomyState(dict(total_atoms=1000000, normal_percent=70,
                                   activity_steps=1, block_cycle=1),
                              [[0, 300000], [0, 0], [0, 0]])
        self.assertEqual(self.apply(0, 1000)["activity"], [99000, 201000])
        self.apply(1, 2000)
        self.assertEqual(self.apply(2)["activity"], [0, 0])
        self.assertEqual(self.e.book.activity, 0)

    def test_unconditional_opening_then_threshold(self):
        e = EconomyState(dict(total_atoms=1000000, normal_percent=70,
                              activity_steps=2, activity_ratio="1", block_cycle=2),
                         [[0, 0], [0, 0], [0, 0], [80*DAY, 0]])
        def empty(day):
            return e.apply(dict(clock=[day*DAY]*3, miner=0, payments=[]), [], {})
        for d in (0, 30):
            r = empty(d)
            self.assertEqual(r["activity"], [24750, 50250])
            self.assertEqual(r["eligible"], [])
            self.assertEqual(r["credited"], [0, 1, 2])
            self.assertEqual(r["remint"], [0, 0])
        self.assertEqual(r["paid"], {"0": 33500, "1": 33500, "2": 33500})
        self.assertEqual(r["closed"], [[0, 0, 0]])
        for d in (60, 90, 120):
            self.assertEqual(empty(d)["activity"], [0, 0])
        self.assertEqual(e.book.activity, 150000)
        self.assertEqual(e.wallets[3].earned, 0)
        self.assertTrue(all(w.last_owner_activity is None for w in e.wallets.values()))
        e.verify()


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.data = sample()
        cls.data["blocks"] = cls.data["blocks"][:2]
        cls.rows = [execute(cls.data, v, cls.base/v) for v in VARIANTS]
        cls.logs = []
        for n in range(3):
            j = Journal(cls.base / "dag2" / f"replica{n}.db")
            try:
                cls.logs.append(j.records())
            finally:
                j.close()

    def test_three_variants_in_every_comparison(self):
        from historical import c6
        from suite import PROFILES
        expected = ("r2_v1", "r2_v2", "dag2")
        self.assertEqual(VARIANTS, expected)
        self.assertEqual(tuple(c6.VARIANTS), expected)
        self.assertEqual(tuple(v[0] for v in c6.VARIANTS.values()), ("r2", "r2", "dag2"))
        self.assertTrue({"standard", "dag8", "threshold", "compressed"} <= set(PROFILES))
        for i in range(3):
            with self.assertRaisesRegex(ValueError, "exactly once"):
                compare(self.rows[:i] + self.rows[i+1:])
        with self.assertRaisesRegex(ValueError, "exactly once"):
            compare([self.rows[0], self.rows[0], self.rows[2]])

    def test_mismatched_comparisons_fail(self):
        for path, value in [(("faults",), False), (("scenario_hash",), "other"),
                            (("balances",), []), (("supply_cap",), 42),
                            (("replay", "state"), "wrong"), (("metrics", "directed_edges"), 536),
                            (("metrics", "p9_checks"), 0), (("metrics", "order_root"), "wrong")]:
            with self.subTest(path=path):
                rows = deepcopy(self.rows)
                target = rows[1]
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaises(ValueError):
                    compare(rows)

    def test_failed_arm_keeps_sibling_results(self):
        directory = self.base / "partial"
        directory.mkdir()
        with patch("run.execute", side_effect=[self.rows[0], ValueError("injected"), self.rows[2]]):
            with self.assertRaisesRegex(ValueError, "failed variants.*r2_v2"):
                run_all(self.data, directory, True)
        self.assertTrue((directory / "r2_v1.json").is_file())
        self.assertTrue((directory / "r2_v2.error.txt").is_file())
        self.assertTrue((directory / "dag2.json").is_file())

    def test_variant_agreement(self):
        compare(self.rows)
        for row in self.rows:
            m = row["metrics"]
            self.assertEqual((m["accepted"], m["rejected"], m["serialized_durable_reopen"]), (4, 2, 64))
            self.assertGreater(m["paused_edge_slots"], 0)

            self.assertEqual(m["healed_actors"], 2)
            self.assertEqual(m["replayed_certificates"], 14)

    def test_same_slot_with_missed_messages_and_restart(self):
        for missing in (None, 0, 1, 2):
            with self.subTest(missing=missing):
                trials = [trial(v, missing) for v in VARIANTS]
                self.assertEqual(len({t["decision"] for t in trials}), 1)

    def test_one_missing_copy(self):
        logs = deepcopy(self.logs)
        logs[0].pop()
        restored = recover(logs, self.data, "dag2", self.base/"heal")
        self.assertEqual(restored, self.rows[-1]["replay"])

    def test_lost_quorum(self):
        with self.assertRaises(ValueError):
            recover([self.logs[0], self.logs[1][:-1]], self.data, "dag2", self.base/"lost")

    def test_rewritten_history_is_rejected(self):
        logs = deepcopy(self.logs)
        for log in logs:
            h, _, raw = log[-1]
            record = decode(raw)
            record["body"]["result"]["charged"] += 1
            log[-1] = (h, digest(record["body"]), encode(record))
        with self.assertRaisesRegex(ValueError, "attestation"):
            recover(logs, self.data, "dag2", self.base/"tampered")

    def test_even_resigned_wrong_certificate_is_rejected(self):
        logs = deepcopy(self.logs)
        for log in logs:
            h, _, raw = log[-1]
            record = decode(raw)
            record["body"]["batch"]["responses"][0]["sig"] = "0"*64
            root = digest(record["body"])
            record["votes"] = [attest(n, root) for n in range(3)]
            log[-1] = (h, root, encode(record))
        with self.assertRaisesRegex(ValueError, "order certificate"):
            recover(logs, self.data, "dag2", self.base/"badcert")


if __name__ == "__main__":
    unittest.main()
