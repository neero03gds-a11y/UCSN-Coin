import unittest
from dataclasses import replace
from decimal import Decimal

from economy import Config
from funded import Actors, Funded
from test_simulator import day


class TestPopulation(unittest.TestCase):
    def test_activity_target_and_demand_floor(self):
        world = Funded(Config("test"), Actors(maximum_wallets=64, addresses_per_wallet=10,
                                              calibrate_activity=True))
        sample = replace(day(0, 0), wallets=640, active=80)
        selected, target = world.participants(0, sample, 64, 1000)
        self.assertEqual((len(set(selected)), target), (8, 8))
        self.assertEqual(world.participants(0, sample, 64, 1000), (selected, target))
        sample = replace(sample, active=0)
        self.assertEqual(len(world.participants(0, sample, 64, 0)[0]), 0)
        self.assertEqual(len(world.participants(0, sample, 64, 1)[0]), 2)

    def test_contraction_preserves_wallets_and_balances(self):
        world = Funded(Config("test"), Actors(maximum_wallets=16, addresses_per_wallet=10,
                                              calibrate_activity=True))
        first = replace(day(0, 30, Decimal(0)), wallets=160, active=160)
        record = world.advance(0, first, 0, "source_estimate")
        self.assertEqual((record["wallets"], record["new_wallets"]), (16, 16))
        original = [wallet.balance for wallet in world.wallets.values()]
        second = replace(day(1, 0, Decimal(0)), wallets=40, active=20)
        record = world.advance(1, second, 0, "source_estimate")
        self.assertEqual((record["wallets"], record["modeled_participants"]), (16, 2))
        self.assertEqual(record["departed_participants"], 14)
        third = replace(second, time=day(2, 0).time, wallets=160, active=160)
        record = world.advance(2, third, 0, "source_estimate")
        self.assertEqual(record["returning_participants"], 14)
        self.assertEqual(record["new_wallets"], 0)
        self.assertEqual(original, [wallet.balance for wallet in world.wallets.values()])
