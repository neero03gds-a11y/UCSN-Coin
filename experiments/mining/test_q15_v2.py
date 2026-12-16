"""Feed all three Q15 proofs through v2 ingress, checkpoint voting and independent recovery."""
from contextlib import closing, contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q19_trial import scenario
from trial import LAB, decode, encode, execute, identity
from checkpoint import Journal, attest, recover
from h3_wallet_replica import digest
from h3_i3b3_local_blocks import LocalBlocks
from network import Protocol
from system_address import work_profile
from ucsn_units import ATOMS
from work import sha256d
from q15_parent import rpc


def workload():
    data = scenario()
    data["work_profile"] = "q15-multi-v2-lab-v1"
    for i, (block, mode) in enumerate(zip(data["blocks"], ("aux", "kawpow", "randomx"), strict=True)):
        block.update(work_mode=mode, miner=i, payments=[[i, 1, 2, 1000, 50]])
    return data


@contextmanager
def regtest(directory):
    directory.mkdir(exist_ok=True)
    config = directory / "bitcoin.conf"
    if not config.exists():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        config.write_text(f"[regtest]\nrpcport={port}\n")
    daemon = os.environ.get("BITCOIND", "bitcoind")
    node = subprocess.Popen([daemon, "-regtest", f"-datadir={directory}", "-server", "-listen=0",
                             "-connect=0", "-dnsseed=0", "-discover=0", "-mocktime=1750000000",
                             "-printtoconsole=0"])
    try:
        rpc(directory, "-rpcwait", "-rpcwaittimeout=10", "getblockcount")
        with patch.dict(os.environ, UCSN_Q15_REGTEST_DIR=str(directory)):
            yield node
    finally:
        if node.poll() is None:
            node.terminate()
        node.wait(timeout=20)


def ledger(path):
    with closing(Journal(path)) as journal:
        return journal.records(), journal.balances()


def tamper(packet):
    packet = deepcopy(packet)
    work = packet["work"]
    field = {"aux": "coinbase", "kawpow": "mix", "randomx": "digest"}[work["mode"]]
    raw = bytearray.fromhex(work["proof"][field])
    raw[-1] ^= 1
    work["proof"][field] = raw.hex()
    return packet


class MultiWork(unittest.TestCase):
    def test_profile_bounds(self):
        data = workload()
        for variant in ("dag2", "r2_v1"):
            with self.assertRaises(ValueError):
                identity(data, variant)
        self.assertNotEqual(identity(data, "r2_v2"), identity(scenario(), "r2_v2"))
        data["blocks"][0]["work_mode"] = "direct"
        with TemporaryDirectory() as work, self.assertRaises(ValueError):
            execute(data, "r2_v2", Path(work)/"node")

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE"), "requires Q15 native libraries")
    def test_hash_above_local_target(self):
        data = workload()
        profile = work_profile(data, "r2_v2")
        verifier = profile.Rules(identity(data, "r2_v2"), encode)
        candidate = {"k": 3, "h": "target-control"}
        job = verifier.job(candidate)
        aux = profile.auxpow.solve(job, "aux")
        for mode in profile.MODES:
            for nonce in range(64):
                if mode == "aux":
                    header = bytes.fromhex(aux["header"])[:-4] + nonce.to_bytes(4, "little")
                    proof = dict(aux, header=header.hex())
                    value = int.from_bytes(sha256d(header), "little")
                else:
                    proof = profile.native_call(verifier.network, profile.native.calculate, mode, job,
                                                candidate["k"], nonce)
                    value = int(proof["digest"], 16)
                if value > job.target:
                    self.assertFalse(verifier.check(candidate, dict(mode=mode, proof=proof)))
                    break
            else:
                self.fail(f"missing above-target {mode} control")
        self.assertFalse(verifier.check(dict(candidate, k=1 << 32), dict(mode="kawpow", proof={})))

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE"), "build the pinned Q15 native libraries first")
    def test_live_and_rebuilt(self):
        with TemporaryDirectory() as work:
            self.check_network(Path(work), bitcoin=False)

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE") and shutil.which(os.environ.get("BITCOIND", "bitcoind"))
                         and shutil.which(os.environ.get("BITCOIN_CLI", "bitcoin-cli")), "requires Core and Q15 native libraries")
    def test_core_regtest(self):
        with TemporaryDirectory() as work, regtest(Path(work)/"core"):
            self.check_network(Path(work), bitcoin=True)

    def verify_member(self, peer, packet, alternative):
        raw = encode(packet)
        self.assertIsInstance(peer.check(raw), dict)
        self.assertIs(peer.check(encode(tamper(packet))), False)
        self.assertIsInstance(peer.check(alternative), dict)
        before = peer.snapshot()
        self.assertEqual(peer.accept(raw), "duplicate")
        self.assertIs(peer.accept(alternative), False)
        self.assertEqual(peer.snapshot(), before)

    def check_network(self, root, *, bitcoin):
        data, path = workload(), root / "node"
        profile = work_profile(data, "r2_v2")
        verifier = profile.Rules(identity(data, "r2_v2"), encode)
        alternatives = {}
        publish = Protocol.publish

        def submit(protocol, miner, results):
            packet = publish(protocol, miner, results)
            candidate = dict(packet)
            work = candidate.pop("work")
            mode = work["mode"]
            self.assertEqual(mode, data["blocks"][miner]["work_mode"])
            # A second valid work envelope for the very same signed block.
            other = "randomx" if mode == "kawpow" else "kawpow"
            alternatives[mode] = verifier.seal(candidate, other)
            self.assertFalse(verifier.check(dict(candidate, tick=candidate["tick"]+1), work))
            self.assertFalse(verifier.check(candidate, dict(work, mode=other)))
            for peer in protocol.blocks.peers[:3]:
                self.verify_member(peer, packet, alternatives[mode])
            return packet

        with patch.object(Protocol, "publish", submit):
            result = execute(data, "r2_v2", path, faults=False)

        voters = [ledger(path / f"replica{i}.db") for i in range(3)]
        self.assertEqual(voters, [voters[0]]*3)
        records, balances = voters[0]
        self.assertEqual(len(records), 3)
        expected = [amount for _, amount in data["opening"]]
        hashes = set()
        for i, (_, _, raw) in enumerate(records):
            body = decode(raw)["body"]
            packet, event = body["payload"], body["result"]
            hashes.add(packet["h"])
            self.assertFalse(body.get("siblings"))
            self.assertEqual((packet["root"], event["normal"]), (i, 50*ATOMS))
            for account, delta in event["net"].items():
                expected[int(account)] += delta
            expected[i] += 50*ATOMS + event["activity"][0] + event["remint"][0]
            if bitcoin and i == 0:
                proof = packet["work"]["proof"]
                header = bytes.fromhex(proof["header"])
                parent = sha256d(header)[::-1].hex()
                self.assertEqual(rpc(root/"core", "getbestblockhash"), parent)
                self.assertEqual(rpc(root/"core", "getblock", parent, "0"), header.hex()+"01"+proof["coinbase"])
                self.assertEqual(int(rpc(root/"core", "getblockcount")), proof["parent_height"])
        self.assertEqual(len(hashes), 3)
        self.assertEqual(expected, balances)

        original_accept = LocalBlocks.accept
        seen = []
        def check_rebuilt(peer, raw):
            packet = decode(raw)
            self.assertIs(original_accept(peer, encode(tamper(packet))), False)
            state = original_accept(peer, raw)
            self.assertEqual(state, "accepted")
            mode = packet["work"]["mode"]
            # Use the actual storage method without re-entering this observation hook.
            self.assertEqual(original_accept(peer, raw), "duplicate")
            self.assertIs(original_accept(peer, alternatives[mode]), False)
            seen.append(mode)
            return state

        with patch.object(LocalBlocks, "accept", check_rebuilt):
            independent = recover([rows for rows, _ in voters[:2]], data, "r2_v2", root/"fresh")
        self.assertEqual(seen, ["aux", "kawpow", "randomx"])
        self.assertEqual(ledger(root/"fresh/recovered.db"), voters[0])
        self.assertEqual(independent, result["replay"])
        offline = dict(os.environ, BITCOIN_CLI="no-bitcoin-rpc-during-replay")
        offline.pop("UCSN_Q15_REGTEST_DIR", None)
        cold = json.loads(subprocess.check_output([sys.executable, "-B", str(LAB.parents[2]/"ucsn.py"),
                                                   "resume", str(path)], env=offline, timeout=100))
        self.assertEqual(cold["actions"], ["verified"] * 3)
        self.assertEqual(cold["checkpoint"], independent["checkpoint"])
        for i in range(3):
            self.assertEqual(ledger(path/f"replica{i}.db"), voters[i])
        # Correct test signatures on bad proofs must not authorize reward postings.
        for i in range(3):
            broken = deepcopy(records)
            h, _, raw = broken[i]
            record = decode(raw)
            record["body"]["payload"] = tamper(record["body"]["payload"])
            hash_ = digest(record["body"])
            record["votes"] = [attest(n, hash_) for n in range(3)]
            broken[i] = (h, hash_, encode(record))
            dest = root/f"rejected-{i}"
            with self.assertRaisesRegex(ValueError, "invalid serialized block"):
                recover([broken, list(broken)], data, "r2_v2", dest)
            self.assertEqual(ledger(dest/"recovered.db")[0], records[:i])
        print(json.dumps(dict(profile=profile.PROFILE, regtest=bitcoin,
                              parent=parent if bitcoin else None, checkpoint=independent["checkpoint"],
                              modes=seen, base_subsidy_atoms=50*ATOMS, balances=balances)))
