"""S04 opt-in work checks, including independent recovery and duplicate submission."""
from contextlib import closing
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from auxpow import Job, Rules, TARGET, mine_parent, sha256d, solve, valid, PREFIX, slot
from dual_trial import run_trials, read_packets
from trial import encode, decode, execute, scenario, identity, VARIANTS
from checkpoint import Journal, recover, attest
from h3_wallet_replica import digest
from h3_i3b3_local_blocks import LocalBlocks


def flip(field, offset):
    raw = bytearray.fromhex(field)
    raw[offset] ^= 1
    return raw.hex()


class Parent(unittest.TestCase):
    def setUp(self):
        self.job = Job(bytes(32), bytes(range(32)), TARGET)
        self.good = solve(self.job, "aux")

    def test_trees_and_hash_order(self):
        self.assertTrue(valid(self.job, self.good))
        self.assertTrue(valid(self.job, mine_parent(self.job, [], [])))
        self.assertEqual({slot(n, 2) for n in range(4)}, set(range(4)))
        path = [sha256d(bytes([i])) for i in range(3)]
        for n in (0, 1, 2, 3):
            self.assertTrue(valid(self.job, mine_parent(self.job, path[:2], path, n)))
        # Require a fresh, canonical header below the locally bound target.
        raw = bytes.fromhex(self.good["header"])
        for n in range(1000):
            bad = raw[:-4] + n.to_bytes(4, "little")
            if int.from_bytes(sha256d(bad), "little") > TARGET:
                self.assertFalse(valid(self.job, dict(self.good, header=bad.hex())))
                break
        else:
            self.fail("no above-target control")

    def test_bad_chain_coinbase_or_parent(self):
        p = self.good
        for offset in (0, len(PREFIX), len(PREFIX)+4, len(PREFIX)+36, len(PREFIX)+40, -1):
            self.assertFalse(valid(self.job, dict(p, coinbase=flip(p["coinbase"], offset))))
        for field in ("chain", "branch"):
            for value in ([], [flip(p[field][0], 0)], ["ab"], ["00"*32]*31, 1):
                self.assertFalse(valid(self.job, dict(p, **{field: value})))
        for bad in (dict(p, header=flip(p["header"], 36)), dict(p, target=2**256),
                    dict(p, kind="direct"), dict(p, header=p["header"][:-2]),
                    dict(p, coinbase=p["coinbase"].upper()), {}, [], True, None):
            self.assertFalse(valid(self.job, bad))

    def test_wrong_job_or_method(self):
        for kind in ("direct", "aux"):
            proof = solve(self.job, kind)
            for field in ("manifest_hash", "block_hash", "target"):
                changed = replace(self.job, **{field: TARGET+1 if field == "target" else b"x"*32})
                self.assertFalse(valid(changed, proof))
        with self.assertRaises(ValueError):
            solve(self.job, "pool")


class Acceptance(unittest.TestCase):
    def test_network_separation_and_missing_mode(self):
        data = scenario(["direct", "aux"])
        for v in VARIANTS:
            self.assertNotEqual(identity(data, v), identity(scenario(), v))
        with self.assertRaises(ValueError):
            identity(dict(data, work_profile="other"), VARIANTS[0])
        with tempfile.TemporaryDirectory() as tmp:
            for bad in (scenario(), data):
                bad["blocks"][0]["work_mode"] = "direct" if "work_profile" not in bad else "unknown"
                with self.assertRaises(ValueError):
                    execute(bad, VARIANTS[0], Path(tmp)/"run")

    def test_replay_second_valid_proof_and_corrupt_quorum(self):
        with tempfile.TemporaryDirectory() as tmp:
            for variant in VARIANTS:
                data = scenario(["direct", "aux"])
                path = Path(tmp)/variant
                row = execute(data, variant, path, True)
                rules = Rules(identity(data, variant), encode)
                packets = read_packets(path)
                alternatives = {}
                for packet in packets:
                    proof = packet.pop("work")
                    for foreign in VARIANTS:
                        if foreign != variant:
                            other_rules = Rules(identity(data, foreign), encode)
                            self.assertFalse(other_rules.check(packet, proof))
                    other = "direct" if proof["kind"] == "aux" else "aux"
                    alternatives[packet["k"]] = rules.seal(packet, other)
                logs = []
                for i in range(2):
                    with closing(Journal(path / f"replica{i}.db")) as db:
                        logs.append(db.records())
                original = LocalBlocks.accept
                seen = []

                def replay(peer, raw):
                    packet = decode(raw)
                    other = alternatives[packet["k"]]
                    self.assertIsInstance(peer.check(other), dict)
                    before = peer.snapshot()
                    forged = dict(packet, work={"kind": "aux"})
                    self.assertIs(original(peer, encode(forged)), False)
                    self.assertEqual(peer.snapshot(), before)
                    status = original(peer, raw)
                    after = peer.snapshot()
                    self.assertEqual(original(peer, raw), "duplicate")
                    self.assertIs(original(peer, other), False)
                    self.assertEqual(peer.snapshot(), after)
                    seen.append(packet["k"])
                    return status

                with patch.object(LocalBlocks, "accept", replay):
                    result = recover(logs, data, variant, path/"again")
                self.assertEqual(len(seen), 2)
                self.assertEqual(row["replay"], result)
                # Re-attest a broken proof so the test reaches the work verifier.
                for index in (0, 1):
                    broken = deepcopy(logs)
                    height, _, raw = broken[0][index]
                    record = decode(raw)
                    proof = record["body"]["payload"]["work"]
                    key = "work" if index == 0 else "coinbase"
                    proof[key] = flip(proof[key], 0)
                    new_hash = digest(record["body"])
                    record["votes"] = [attest(n, new_hash) for n in range(3)]
                    for log in broken:
                        log[index] = (height, new_hash, encode(record))
                    dest = path/f"broken{index}"
                    with self.assertRaisesRegex(ValueError, "invalid serialized block"):
                        recover(broken, data, variant, dest)
                    with closing(Journal(dest/"recovered.db")) as db:
                        self.assertEqual(len(db.records()), index)

    def test_all_live_variants_match_stored_results(self):
        saved = json.loads(Path(__file__).with_name("dual_results.json").read_text())
        self.assertEqual(run_trials(), saved)


class Capacity(unittest.TestCase):
    def test_capacity_shock(self):
        from capacity import simulate
        result = simulate()
        self.assertEqual(result, json.loads(Path(__file__).with_name("capacity.json").read_text()))
        for row in result["phases"]:
            self.assertAlmostEqual(row["mean_interval"]/row["expected_interval"], 1, delta=.04)
            self.assertAlmostEqual(row["merged_wins"]/result["blocks_per_phase"],
                                   .9 if row["extra_rate"] else 0, delta=.02)
