import unittest
from decimal import Decimal
from fractions import Fraction

from economy import ATOMS, Config
from funded import Actors, Funded
from test_simulator import day


class TestFunded(unittest.TestCase):
    def test_supply_independence_and_reproducibility(self):
        config = Config("fixture", block_cycle=10)
        actors = Actors(max_requests=8, discount_share_bps=3000)
        worlds = [Funded(config, actors), Funded(config, actors),
                  Funded(Config("alternative", normal_percent=80, block_cycle=10), actors)]
        for index in range(90):
            source = day(index, int(index != 0), Decimal("0.03"), tx=50)
            records = [world.advance(index, source, 3 * ATOMS, "source_estimate") for world in worlds]
            one, two, alternative = records
            self.assertEqual(one, two)
            self.assertEqual(one["demand_atoms"], alternative["demand_atoms"])
            self.assertEqual(one["fulfilled_atoms"] + one["unfulfilled_atoms"], 3 * ATOMS)
            self.assertEqual(one["fulfilled"] + one["unfulfilled"], 50)
            for record in records:
                self.assertEqual(sum(record[k] for k in (
                    "renewable", "pending", "circulating", "normal_remaining", "activity_remaining"
                )), config.total_atoms)
        self.assertNotEqual(worlds[0].ledger.normal, worlds[2].ledger.normal)

    def test_settlement_and_no_eligible_carry(self):
        for settlement in ("block", "offset", "claim"):
            world = Funded(Config(settlement), Actors(settlement=settlement))
            world.ensure_wallets(2, 0)
            wallet = world.wallets[0]
            world.ledger.block_previous = 0  # ordinary post-opening cycle
            world.ledger.activity_community = 210_000
            world.block(0, 0, 2)
            self.assertEqual(world.unallocated, 1)
            wallet.last_owner_activity = 0
            world.block(0, 1, 2)
            self.assertEqual(wallet.earned, 2)
            if settlement == "offset":
                self.assertEqual(world.pay_due(30 * 86400), 2)
            elif settlement == "claim":
                self.assertEqual(world.settle(wallet, 2), 2)
            self.assertEqual(wallet.pending, 0)

    def test_opening_zero_demand_in_all_settlement_modes(self):
        for settlement in ("block", "offset", "claim"):
            cfg = Config(settlement, total_atoms=10000, activity_steps=1, block_cycle=4)
            world = Funded(cfg, Actors(settlement=settlement))
            r = world.advance(0, day(0, 3, tx=0), 0, "derived_zero_tx")
            self.assertEqual((r["activity_miner"], r["activity_community"]), (990, 2010))
            self.assertEqual([w.earned for w in world.wallets.values()], [1005, 1005])
            self.assertEqual(r["eligible"], 0)
            if settlement == "offset":
                self.assertEqual(world.pay_due(30*86400), 2010)
            if settlement == "claim":
                self.assertEqual(sum(world.settle(w, 1) for w in world.wallets.values()), 2010)
            self.assertEqual(world.ledger.pending, 0)
            world.verify()

    def test_food_reference_and_external_maintenance(self):
        world = Funded(Config("indices"), Actors())
        first = world.advance(0, day(0, 0, tx=0), 0, "derived_zero_tx", reports={1: 9})
        self.assertIsNone(first["food_index"])
        later = world.advance(30, day(30, 0, tx=0), 0, "derived_zero_tx",
                              reports={1: 9}, price=Fraction(1, ATOMS), cost=1)
        self.assertEqual(later["food_index"], "9")
        self.assertFalse(later["maintenance"]["covered"])
