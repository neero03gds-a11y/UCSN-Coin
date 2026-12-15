import json
import sqlite3
import tempfile
from contextlib import closing
import unittest
from copy import deepcopy
from pathlib import Path

from model import HERE
from run import execute
from system_address import identity, join, SystemState, sign_message, VARIANTS, verify_graph_data
from h3_wallet_replica import decode, encode
from h3_i3b3_local_blocks import LocalBlocks, envelope
from adaptive_sim import initial_blocks
from network import SEED


def scenario():
    data = json.loads((HERE / "scenario.json").read_text())
    data["blocks"] = data["blocks"][:2]
    return data


class GenesisAddress(unittest.TestCase):
    def setUp(self):
        self.data = scenario()
        self.keys = {i: f"l2-test-owner-{i}".encode() for i in range(len(self.data["opening"]))}

    def test_join_and_payment_boundary(self):
        from checkpoint import opening
        networks = [identity(self.data, variant) for variant in VARIANTS]
        self.assertEqual(len({n["system_address"] for n in networks}), 3)
        for network in networks:
            address = join(network, network.copy())
            for key in network:
                with self.assertRaises(ValueError):
                    join(network, dict(network, **{key: "wrong"}))
            other = deepcopy(self.data)
            other["blocks"].clear()
            self.assertEqual(identity(other, network["variant"]), network)
            other["opening"][0][1] += 1
            self.assertNotEqual(identity(other, network["variant"]), network)
            block = deepcopy(self.data["blocks"][0])
            block["payments"][0][2] = address
            with self.assertRaises(ValueError):
                opening(self.data).requests(block, block["clock"][1])

    def test_invalid_inputs_are_atomic(self):
        for variant in VARIANTS:
            addr = identity(self.data, variant)["system_address"]
            state = SystemState(addr, self.keys)
            profile = sign_message(addr, self.keys, "profile", 0, 0, 1, "Szervezet")
            bad_cases = [dict(profile, signature="0"*64), dict(profile, destination="wrong"),
                         sign_message(addr, self.keys, "unknown", 0, 0, 1, "x"),
                         sign_message(addr, self.keys, "profile", 1, 0, 1, "x"),
                         sign_message(addr, self.keys, "trust_vote", 0, 0, 1, True),
                         dict(profile, fee=dict(payer=2, unit="lab-encoded-bytes")),
                         sign_message(addr, self.keys, "profile", 0, 0, 3, "gap"), profile]
            for bad in bad_cases:
                with self.assertRaises(ValueError):
                    state.apply([profile, bad])
                self.assertEqual((state.entries, state.publisher_bytes), ({}, {}))
            state.apply([profile])
            with self.assertRaises(ValueError):
                state.apply([profile])

    def test_three_networks_publish_update_vote_and_recover(self):
        with tempfile.TemporaryDirectory() as tmp:
            for variant in VARIANTS:
                data = deepcopy(self.data)
                addr = identity(data, variant)["system_address"]
                def msg(*args):
                    return sign_message(addr, self.keys, *args)
                data["blocks"][0]["system_messages"] = {variant: [msg("profile", 0, 0, 1, "Első")]}
                data["blocks"][1]["system_messages"] = {variant: [
                    msg("profile", 0, 0, 2, "Frissített"), msg("data_vote", 1, 0, 1, True),
                    msg("trust_vote", 2, 0, 1, False)]}
                base = Path(tmp) / variant
                run = execute(data, variant, base, faults=True)
                ctrl = execute(self.data, variant, Path(tmp) / (variant+"-off"), faults=True)
                for key in ("balances", "results"):
                    self.assertEqual(run[key], ctrl[key])
                self.assertEqual(run["replay"]["order"], ctrl["replay"]["order"])
                state = decode((base / "rebuild/system_state.json").read_bytes())
                self.assertEqual(state["entries"]["profile/0/0"]["value"], "Frissített")
                self.assertIs(state["entries"]["data_vote/0/1"]["value"], True)
                self.assertIs(state["entries"]["trust_vote/0/2"]["value"], False)
                expected = {}
                for block in data["blocks"]:
                    for item in block["system_messages"][variant]:
                        key = str(item["source"])
                        expected[key] = expected.get(key, 0) + len(encode(item))
                self.assertEqual(state["publisher_bytes"], expected)
                self.assertEqual(run["metrics"]["serialized_local_accept"], 128)

    def test_profile_only_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            for variant in VARIANTS:
                data = deepcopy(self.data)
                data["blocks"] = data["blocks"][:1]
                block = data["blocks"][0]
                block["payments"] = []
                addr = identity(data, variant)["system_address"]
                block["system_messages"] = {variant: [sign_message(
                    addr, self.keys, "profile", 0, 0, 1, "Névjegy")]}
                path = Path(tmp) / variant
                row = execute(data, variant, path, faults=True)
                self.assertEqual(row["metrics"]["accepted"], 0)
                self.assertEqual(row["metrics"]["financial_slots"], 0)
                self.assertEqual(row["metrics"]["serialized_local_accept"], 64)
                self.assertIn("profile/0/0", decode((path / "rebuild/system_state.json").read_bytes())["entries"])

                # An internally consistent, owner-signed alternative publication
                # cannot be substituted into the already identified graph block.
                with closing(sqlite3.connect(path / "replica0.db")) as db:
                    record = decode(db.execute("SELECT body FROM commits").fetchone()[0])
                payload = record["body"]["payload"].copy()
                payload.pop("sig")
                mode = "dag2" if variant == "dag2" else "r2"
                genesis = initial_blocks("dag2" if mode == "dag2" else "3D")
                with closing(LocalBlocks(path / "independent.db", mode, SEED, tuple(genesis))) as peer:
                    peer.check_system = lambda k, pkt: verify_graph_data(peer, k, pkt, addr, self.keys)
                    self.assertIsInstance(peer.check(envelope(payload)), dict)
                    changed = sign_message(addr, self.keys, "profile", 0, 0, 1, "Másik névjegy")
                    root = SystemState(addr, self.keys).apply([changed])
                    payload["system"] = dict(address=addr, messages=[changed], state=root)
                    self.assertIs(peer.check(envelope(payload)), False)
