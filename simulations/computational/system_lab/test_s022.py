"""Regression cases for time, transactional publications, event accounting and run isolation."""
from contextlib import ExitStack, closing
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys
import unittest

from model import DAY, PERIOD, HERE, EconomyState, clock
from wallet import Wallet, allocate_rewards
from economy import Ledger
from rewards import RewardIndex
from reward_probe import compare
from millisecond_probe import scenario
from index_probe import publication_fixture, packet
from system_index import SystemIndex
from system_address import identity, verify_graph_data
from checkpoint import opening
from network import VARIANTS, Protocol, batch, request_proof, decode
from h3_i3b3_local_blocks import LocalBlocks
from h3_transfer_proofs import payment_network


class TimeAndClaims(unittest.TestCase):
    def test_calendar_and_tie(self):
        for tie in (False, True):
            data = scenario(tie)
            indexed = opening(data, indexed=True)
            plain = opening(data)
            events = []
            for block in data["blocks"]:
                tx = block["payments"][0][0]
                event = indexed.apply(block, [tx], {tx: True})
                self.assertEqual(event, plain.apply(block, [tx], {tx: True}))
                events.append(event)
            self.assertEqual(len(events), 10 + int(tie))
            self.assertEqual(len({x["time"] for x in events}), 10)
            self.assertEqual([x["time"] for x in events if x["closed"]], [PERIOD*1000])
            self.assertEqual(events[5]["closed"], [[250, 0, 250]])
            self.assertTrue(events[5]["paid"])
            self.assertFalse(events[6]["paid"])
            self.assertEqual(indexed.snapshot()["epoch"], len(events))

    def test_clock_units_and_genesis(self):
        data = scenario()
        for v in VARIANTS:
            self.assertNotEqual(identity(data, v), identity(dict(data, time_unit="s"), v))
        self.assertEqual(clock(10, [10, 9, 10], "ms"), 10)
        for votes in ([9]*3, [False]*3, [20.1]*3, [367*DAY*1000]*3):
            with self.assertRaises(ValueError):
                clock(10, votes, "ms")
        with self.assertRaises(ValueError):
            clock(10, [10]*3)
        with self.assertRaises(ValueError):
            opening(dict(data, time_unit="us"))

    def test_fractional_discount_and_exact_expiry(self):
        wallets = {i: Wallet(i, 0) for i in range(3)}
        index = RewardIndex(wallets)
        ledger = Ledger(0, 0, block_previous=1)
        w = wallets[1]
        index.advance(0)
        w.last_owner_activity = 0
        w.reference.record(0, 7, True)
        w.discount(0, 1)
        w.discount(0, 1)
        self.assertEqual(w.excluded_until, Fraction(2*DAY, 7))
        index.refresh(1, 0)
        carry = index.allocate(ledger, 3, 5, 0)
        index.advance(w.excluded_until - Fraction(1, 1000))
        self.assertNotIn(1, index.regular)
        index.advance(w.excluded_until)
        self.assertIn(1, index.regular)
        self.assertEqual(index.allocate(ledger, 1, 2, carry), 0)
        self.assertEqual(index.view(1).pending, 11)
        index.advance(PERIOD)
        self.assertNotIn(1, index.regular)
        self.assertEqual(index.view(1).fee_pending, 7)
        self.assertEqual(index.allocate(ledger, 9, 4, 0), 9)
        self.assertEqual(index.view(1).pending, 11)

    def test_frequent_renewal_preserves_last_deadline(self):
        w = Wallet(0, 0)
        index = RewardIndex({0: w})
        for i in range(100):
            index.advance(i)
            w.last_owner_activity = i
            index.refresh(0, i)
            index.refresh(0, i)
            self.assertLessEqual(len(index.queue), 2)
        index.advance(PERIOD+98)
        self.assertIn(0, index.regular)
        index.advance(PERIOD+99)
        self.assertFalse(index.regular)

    def test_population_changes_and_rotating_dust(self):
        rng = random.Random(402)
        group = {i: Wallet(i, rng.randrange(6) if i else 0) for i in range(27)}
        alternative = deepcopy(group)
        index = RewardIndex(alternative)
        a, b = Ledger(0, 0), Ledger(0, 0)
        left = right = 0
        for i in range(100):
            now = i if i < 10 else (i-9)*DAY
            index.advance(now)
            if i == 12:
                a.block_previous = b.block_previous = 0
            for _ in range(3):
                k = rng.choice(index.created)
                index.settle(k)
                delay = Fraction(rng.randrange(7)*DAY, 3)
                for w in (group[k], alternative[k]):
                    w.last_owner_activity = now
                    w.excluded_until = max(now, w.excluded_until) + delay
                index.refresh(k, now)
            activity, fees = rng.randrange(50), rng.randrange(30)
            left, regular, credited = allocate_rewards(a, group, now, activity, fees, left)
            right = index.allocate(b, activity, fees, right)
            self.assertEqual(index.details(), (regular, credited))
            self.assertEqual((left, a), (right, b))
            self.assertEqual(group, {k: index.view(k) for k in group})
        self.assertEqual(compare(100)["index_followup_checks"], 0)

    def test_multi_period_exact_remint(self):
        a, b = [EconomyState(dict(normal_percent=100), [[0, 0], [0, 10**8], [0, 0]],
                             unit="ms", indexed=flag) for flag in (False, True)]
        for i, t in enumerate((0, PERIOD*1000, PERIOD*1500+1, 2*PERIOD*1000, 365*DAY*1000+1)):
            block = dict(clock=[t]*3, miner=0, payments=[[3*i, 1, 2, 20000, 50]])
            self.assertEqual(a.apply(block, [3*i], {3*i: True}), b.apply(block, [3*i], {3*i: True}))
            self.assertEqual(a.snapshot(), b.snapshot())


class DurablePublications(unittest.TestCase):
    def test_atomic_index_and_reopen(self):
        for v in VARIANTS:
            with self.subTest(v=v), ExitStack() as stack:
                ledger, producer, state, _ = publication_fixture(stack, v)
                path = producer.path.parent / "reader.db"

                def reader():
                    obj = stack.enter_context(closing(LocalBlocks(path, ledger.mode, ledger.seed,
                                                                  ledger.genesis, runtime=producer.runtime)))
                    return obj, SystemIndex(obj, state.address, state.owners)

                peer, index = reader()
                start = peer.initial
                bodies = []
                for i in (1, 2):
                    ledger.system_payload = packet(state, i)
                    self.assertTrue(ledger.propose_node(0, 1000*i))
                    bodies.append(producer.raw(start+i-1))
                self.assertIsNone(peer.accept(bodies[1]))
                peer.db.execute("""CREATE TEMP TRIGGER fail_cost BEFORE INSERT ON publisher_costs
                                   BEGIN SELECT RAISE(ABORT,'cut'); END""")
                with self.assertRaisesRegex(sqlite3.IntegrityError, "cut"):
                    peer.accept(bodies[0])
                self.assertIsNone(peer.raw(start))
                self.assertEqual(index.state.entries, {})
                self.assertEqual(peer.db.execute("SELECT COUNT(*) FROM system_entries").fetchone()[0], 0)
                peer.db.execute("DROP TRIGGER fail_cost")
                self.assertEqual(peer.accept(bodies[0]), "accepted")
                self.assertEqual(peer.accept(bodies[0]), "duplicate")
                peer.close()
                peer, index = reader()
                self.assertEqual(index.tip, start)
                second = decode(bodies[1])["system"]
                self.assertTrue(verify_graph_data(peer, start+1, second, state.address, state.owners))
                self.assertFalse(index.check(start+1, dict(second, state="wrong")))
                self.assertEqual(peer.accept(bodies[1]), "accepted")
                self.assertEqual(index.state.entries, state.entries)
                self.assertEqual(index.state.publisher_bytes, state.publisher_bytes)
                with peer.db:
                    peer.db.execute("UPDATE publisher_costs SET cost=cost+1")
                with self.assertRaisesRegex(ValueError, "invalid system index"):
                    reader()


class Isolation(unittest.TestCase):
    def test_imports_and_links(self):
        result = subprocess.check_output([sys.executable, "-B", "-c",
            "import run,hold_notices,sys,json;print(json.dumps([m for m in sys.modules if m.startswith('run_')]))"],
            cwd=HERE)
        self.assertEqual(json.loads(result), [])
        from h3_lab_config import address_edges
        from h3_i2c2b_address_wire import AddressWire
        from collections import Counter
        self.assertEqual(address_edges(), AddressWire("neighbor", "normal", 402, Counter()).edges)

    def test_independent_runtimes(self):
        from tempfile import TemporaryDirectory
        with ExitStack() as stack:
            def protocol(count, epochs):
                path = Path(stack.enter_context(TemporaryDirectory()))
                return Protocol(stack, path, "r2_v1", epochs, False, count)
            a, b = protocol(3, 1), protocol(6, 12)
            self.assertEqual((a.replicas[0].epochs, b.replicas[0].epochs), (1, 12))
            self.assertEqual(batch.EPOCHS, 5)
            request = dict(tx=0, source=0, destination=1, amount=100, bps=25, fee=0, ops=0)
            a.requests[0] = request
            b.requests[0] = dict(request, bps=50)
            with payment_network(identity(scenario(), "r2_v1")):
                proof = decode(request_proof(a.runtime.owners[0], request))
                self.assertEqual(a.verify(proof), request)
                self.assertIsNone(b.verify(proof))
            self.assertNotIn(5, a.runtime.owners)
            self.assertIn(5, b.runtime.owners)
