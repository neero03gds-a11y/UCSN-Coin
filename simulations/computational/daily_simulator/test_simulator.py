import sqlite3
import unittest
from datetime import timedelta
from decimal import Decimal
from fractions import Fraction

from economy import growth, ATOMS, PERIOD, Config, Economy, Ledger, block_time, fee, share, steps
from history import Day, Flow, GENESIS
from simulate import replay


def day(index, blocks, volume=None, tx=1):
    return Day(GENESIS + timedelta(days=index), blocks, None, Decimal(1), 2, 1, tx,
               tx, Decimal(0), volume, "partial", "observed" if volume is not None else "source_gap")


class TestP00(unittest.TestCase):
    def test_m01_amount_and_rate(self):
        self.assertEqual(fee(10_000, 25), 25)
        self.assertEqual(fee(10_000, 50), 50)
        self.assertEqual(fee(999, 25), 2)
        for amount, rate in [(-1, 50), (100, -1), (100, 10001)]:
            with self.assertRaises(ValueError):
                fee(amount, rate)

    def test_m06_independent_of_growth_and_remaining_reserve_type(self):
        for normal, activity in [(0, 1), (1, 0), (1, 1), (0, 0)]:
            ledger = Ledger(normal, activity)
            for i, total in enumerate([4000, 5000, 5000, 3000, 3300]):
                ledger.collect(total)
                miner = 0 if normal or activity else total * 33 // 100
                self.assertEqual(ledger.calendar_boundary(i * PERIOD), (total, miner, total-miner))

    def test_m06_transition_cannot_reassign_collected_levies(self):
        b = Ledger(0, 1)
        b.collect(1000)
        b.activity = 0
        b.collect(200)
        self.assertEqual(b.calendar_boundary(PERIOD), (1200, 66, 1134))
        b.collect(100)
        self.assertEqual(b.calendar_boundary(2*PERIOD), (100, 33, 67))
        self.assertEqual(b.remint(4*PERIOD), (99, 1201))
        self.assertEqual(b.remint(5*PERIOD), (0, 0))

    def test_retired_ratio_is_rejected(self):
        with self.assertRaises(ValueError):
            Config("legacy", miner_percent=50)

    def test_m09_defer_after_normal_and_never_combine(self):
        b = Ledger(0, 303, block_fee=109, block_previous=100)
        for total, expected in [(109, (0, 0, 0)), (120, (33, 69, 1)), (132, (33, 69, 2)),
                                (146, (32, 67, 3)), (161, (0, 0, 3))]:
            b.block_fee = total
            b.block_boundary([102, 102, 99])
            self.assertEqual((b.activity_miner, b.activity_community, b.next_step), expected)

    def test_only_activity_depends_on_ten_percent_threshold(self):
        for old, new, ok in [(None, 1, False), (0, 0, False), (0, 1, True),
                             (1000, 1099, False), (1000, 1100, True), (1000, 1101, True),
                             (11, 12, False), (11, 13, True), (10**30, 11*10**29-1, False)]:
            self.assertEqual(growth(new, old), ok)
            b = Ledger(1, 100, calendar_fee=new,
                       block_previous=old, block_fee=new)
            self.assertEqual(b.block_boundary([100]), (new, ok))
            self.assertEqual((b.activity_miner, b.activity_community), (33, 67) if ok else (0, 0))
            self.assertEqual(b.calendar_boundary(PERIOD), (new, 0, new))

    def test_first_step_no_volume_and_genesis_modes(self):
        for genesis, blocks in [("normal_reward", 3), ("clock_only", 3)]:
            model = Economy(Config("opening", total_atoms=10000, block_cycle=4,
                                   genesis=genesis, activity_steps=1))
            row = model.advance(0, day(0, blocks, tx=0), 0, "derived_zero_tx")
            self.assertEqual((row["activity_miner"], row["activity_community"]), (990, 2010))
            self.assertEqual(model.ledger.activity, 0)
            self.assertEqual(model.ledger.next_step, 1)
            row = model.advance(1, day(1, 4, tx=0), 0, "derived_zero_tx")
            self.assertEqual(row["activity_community"] + row["activity_miner"], 0)

    def test_full_width_opening_without_fees(self):
        cfg = Config("210k", genesis="normal_reward")
        e = Economy(cfg)
        row = e.advance(0, day(0, 209999, tx=0), 0, "derived_zero_tx")
        first = e.schedule[0]
        self.assertEqual(row["activity_miner"], first * 33 // 100)
        self.assertEqual(row["activity_community"], first - first * 33 // 100)
        self.assertEqual(row["activity_remaining"], sum(e.schedule[1:]))
        self.assertEqual(row["block_closed"][0]["next_step"], 1)
        row = e.advance(1, day(1, 210000, tx=0), 0, "derived_zero_tx")
        self.assertEqual(row["activity_miner"] + row["activity_community"], 0)
        self.assertEqual(row["activity_remaining"], sum(e.schedule[1:]))

    def test_m06_pause_and_remainders(self):
        ledger = Ledger(0, 0)
        ledger.collect(11)
        ledger.calendar_boundary(PERIOD)
        self.assertEqual(ledger.remint(PERIOD + PERIOD // 2), (1, 4))
        ledger.collect(13)
        ledger.calendar_boundary(2 * PERIOD)
        self.assertEqual(ledger.remint(3 * PERIOD), (6, 13))
        self.assertEqual(ledger.remint(4 * PERIOD), (0, 0))

    def test_m07_halving_and_crossing_mid_day(self):
        cfg = Config("test", normal_percent=100, block_cycle=2, total_atoms=200)
        economy = Economy(cfg)
        row = economy.advance(0, day(0, 3), 0, "source_estimate")
        self.assertEqual(row["normal_issued"], 100)
        self.assertEqual([item["height"] for item in row["block_closed"]], [1, 3])
        for i in range(1, 12):
            economy.advance(i, day(i, 2), 0, "source_estimate")
        self.assertEqual(economy.ledger.normal, 0)
        self.assertEqual(economy.ledger.circulating, 200)

    def test_m08_normalization_and_rounding(self):
        schedule = steps(9_000_000 * ATOMS, Fraction("1.33"), 8)
        self.assertEqual(sum(schedule), 9_000_000 * ATOMS)
        self.assertEqual(schedule, sorted(schedule))
        self.assertEqual(sum(share(schedule[0], i, 1, 11) for i in range(11)), schedule[0])

    def test_m08_subsequent_growth_issues_in_cycle_three_and_shift(self):
        ledger = Ledger(1, 500)
        schedule = [100, 200, 200]
        for total, expected in zip([100, 110, 110, 5, 6], [0, 67, 0, 0, 134]):
            ledger.block_fee = total
            ledger.block_boundary(schedule)
            self.assertEqual(ledger.activity_community, expected)

    def test_m09_post_normal_and_final_step(self):
        for prior, current, expected in [
            (1, 2, (3, 7)), (2, 2, (0, 0)), (3, 2, (0, 0))
        ]:
            ledger = Ledger(0, 30, block_fee=current, block_previous=prior)
            ledger.block_boundary([10, 20])
            self.assertEqual((ledger.activity_miner, ledger.activity_community), expected)
        for current, expected in [(2, (3, 7)), (1, (0, 0))]:
            ledger = Ledger(0, 10, block_fee=current, block_previous=1)
            ledger.block_boundary([10])
            self.assertEqual((ledger.activity_miner, ledger.activity_community), expected)
            ledger.block_boundary([10])
            self.assertEqual((ledger.activity_miner, ledger.activity_community), (0, 0))

    def test_clock_is_monotonic_and_bounded(self):
        for timing in ("interior", "end_aligned"):
            self.assertEqual(sorted(set(block_time(i, 144, timing) for i in range(1, 145))),
                             [block_time(i, 144, timing) for i in range(1, 145)])
            self.assertLess(block_time(144, 144, timing), 86400)

    def test_flow_labels_bounds_and_causality(self):
        missing = day(0, 0)
        observed = day(1, 2, Decimal("10"))
        measure = Flow([missing, observed])
        self.assertEqual(measure.value(observed, 2), (10 * ATOMS, "source_estimate"))
        self.assertEqual(measure.value(missing, Fraction(1, 2)), (5 * ATOMS, "imputed"))
        self.assertEqual(measure.value(day(2, 2, tx=0), 2), (0, "derived_zero_tx"))
        with self.assertRaises(ValueError):
            Flow([missing, observed], causal=True).value(missing, 1)

    def test_restore_determinism_and_isolation(self):
        days = tuple(day(i, int(i != 0), Decimal("0.001") * i) for i in range(68))
        configs = [Config("a", block_cycle=3), Config("b", block_cycle=3, miner_percent=33,
                                                     normal_percent=80, fee_bps=25)]
        flow = Flow(days)
        identity = {"version": 1}
        full = sqlite3.connect(":memory:")
        partial = sqlite3.connect(":memory:")
        self.addCleanup(full.close)
        self.addCleanup(partial.close)
        replay(full, days, configs, flow, identity)
        replay(partial, days, configs, flow, identity, limit=33)
        with self.assertRaises(ValueError):
            replay(partial, days, configs, flow, {"version": 2})
        replay(partial, days, configs, flow, identity)
        first = list(full.execute("SELECT * FROM daily"))
        self.assertEqual(first, list(partial.execute("SELECT * FROM daily")))
        self.assertEqual(list(full.execute("SELECT * FROM checkpoint")),
                         list(partial.execute("SELECT * FROM checkpoint")))
        self.assertIn('"a"', first[-1][2])
        self.assertIn('"b"', first[-1][2])
        self.assertNotEqual(Economy(configs[0]).ledger.normal, Economy(configs[1]).ledger.normal)
