"""Exercise the active-window boundary, independent targets and cold v2 replay."""
from decimal import Decimal, localcontext
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from test_q15_v2 import ledger, regtest
from q15_parent import rpc
from work import sha256d
from test_q17_retarget import CLI, input_file, workload
from trial import decode, encode, identity
from checkpoint import recover
from experiments.mining import auxpow, q15_active48 as policy
from ucsn_units import ATOMS


def cli(*args):
    return decode(subprocess.check_output([sys.executable, "-B", str(CLI), *map(str, args)], timeout=900))


def scenario():
    data = workload(64)
    data["work_profile"] = policy.PROFILE
    modes = ["kawpow", "randomx", "aux"] + ["aux"] * 47 + [None, "aux"] + ["kawpow", "randomx"] * 2
    data["blocks"] = [dict(miner=i % 3, clock=[t-1, t, t+1], work_mode=mode or "aux",
                           payments=[[i, 0, 1, 1000, 50]] if mode else [])
                      for i, (mode, t) in enumerate(zip(modes, range(3000, (len(modes)+1)*3000, 3000)))]
    return data


class Active48(unittest.TestCase):
    def test_exact_window_cap_and_simultaneous_blocks(self):
        state = policy.Retarget()
        state.accept("randomx", 0)
        for i in range(1, 48):
            state.accept("aux", i*2000)
        self.assertEqual(state.active_count(), 2)
        state.accept("aux", 96000)
        self.assertEqual(state.active_count(), 1)
        self.assertEqual(state.lanes["randomx"].target, policy.TARGET)
        aux = state.lanes["aux"]
        state.accept("randomx", 96000)
        self.assertEqual(state.lanes["randomx"].error_ticks, 42000)
        self.assertEqual(state.lanes["aux"], aux)
        state.accept("kawpow", 96000)
        state.accept("randomx", 96001)
        self.assertEqual(state.lanes["randomx"].error_ticks, 36002)
        state.accept("randomx", 96001)
        self.assertEqual(state.lanes["randomx"].error_ticks, 30002)
        self.assertEqual(state.active_count(), 3)

    def test_old_sibling_job_and_wrong_target(self):
        rules = policy.Rules(identity(scenario(), "r2_v2"), encode)
        candidate = dict(h="first", coord=[0, 1], k=4)
        sibling = dict(candidate, h="late")
        first = decode(rules.seal(candidate, "aux"))
        late = decode(rules.seal(sibling, "aux"))
        forged = dict(first["work"], proof=auxpow.solve(rules.job(candidate, rules.tip, "aux", policy.TARGET*2), "aux"))
        self.assertFalse(rules.check(candidate, forged))
        self.assertFalse(rules.check(candidate, dict(forged, mode="unknown")))
        for time, block in ((10, first), (11, None)):
            if block is None:
                block = decode(rules.seal(dict(candidate, h="next", coord=[1, 2]), "aux"))
            change = rules.transition([block], block, time)
            rules.commit(dict(payload=block, q17=change), block["h"])
        self.assertNotEqual(rules.state.lanes["aux"].target, policy.TARGET)
        self.assertEqual(rules.transition([late], None, 12)["blocks"][0]["target"], policy.TARGET)
        with self.assertRaisesRegex(ValueError, "stale primary"):
            rules.transition([late], late, 12)
        self.assertFalse(rules.check(dict(sibling, coord=[5, 6]), late["work"]))
        empty = rules.transition([], None, 13)
        rules.commit(dict(payload=None, q17=empty), "empty")
        self.assertEqual((rules.state.height, rules.tip), (2, "next"))

    @unittest.skipUnless(shutil.which(os.environ.get("BITCOIND", "bitcoind"))
                         and shutil.which(os.environ.get("BITCOIN_CLI", "bitcoin-cli")), "requires Core")
    def test_core_parent_at_retargeted_difficulty(self):
        data = scenario()
        data["blocks"] = data["blocks"][:4]
        for block in data["blocks"]:
            block["work_mode"] = "aux"
        with TemporaryDirectory() as work:
            folder = Path(work)
            out = folder/"node"
            with regtest(folder/"core"):
                cli("run", "--v2", "--clean", "--scenario", input_file(folder, data), "--out", out)
                logs = [ledger(out/f"replica{i}.db") for i in range(3)]
                self.assertEqual(logs, [logs[0]]*3)
                targets = []
                for height, _, raw in logs[0][0]:
                    body = decode(raw)["body"]
                    proof = body["payload"]["work"]["proof"]
                    parent = sha256d(bytes.fromhex(proof["header"]))[::-1].hex()
                    self.assertEqual(proof["parent_height"], height)
                    self.assertEqual(rpc(folder/"core", "getblockhash", str(height)), parent)
                    targets.append(body["q17"]["blocks"][0]["target"])
                self.assertEqual(len(set(targets)), 3)
            recover([r for r, _ in logs[:2]], data, "r2_v2", folder/"offline")
            self.assertEqual(ledger(folder/"offline/recovered.db"), logs[0])

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE"), "requires native Q15 proof libraries")
    def test_voters_restart_and_independent_rebuild(self):
        data = scenario()
        with TemporaryDirectory() as work:
            folder = Path(work)
            full = input_file(folder, data)
            ref = None
            for name in ("continuous", "restart"):
                out = folder/name
                if name == "restart":
                    prefix = folder/"prefix.json"
                    prefix.write_bytes(encode(dict(data, blocks=data["blocks"][:-4])))
                    cli("run", "--v2", "--clean", "--scenario", prefix, "--out", out)
                    cli("run", "--scenario", full, "--out", out)
                else:
                    cli("run", "--v2", "--clean", "--scenario", full, "--out", out)
                voters = [ledger(out/f"replica{i}.db") for i in range(3)]
                self.assertEqual(voters, [voters[0]]*3)
                fresh = folder/(name+"-fresh")
                recover([r for r, _ in voters[:2]], data, "r2_v2", fresh)
                self.assertEqual(ledger(fresh/"recovered.db"), voters[0])
                if ref is None:
                    ref = voters[0]
                    self.verify_rows(ref[0], data)
                self.assertEqual(voters[0], ref)

    def verify_rows(self, rows, data):
        past = []
        last = {}
        targets = {mode: policy.TARGET for mode in policy.MODES}
        errors = dict.fromkeys(policy.MODES, 0)
        rewards = 0
        checked_changed = set()
        rules = policy.Rules(identity(data, "r2_v2"), encode)
        self.assertEqual(len(rows), len(data["blocks"]))
        for (_, _, raw), spec in zip(rows, data["blocks"]):
            body = decode(raw)["body"]
            q = body["q17"]
            now = spec["clock"][1]
            mode = spec["work_mode"]
            if spec["payments"]:
                self.assertEqual(q["blocks"], [dict(mode=mode, hash=body["payload"]["h"], target=targets[mode])])
                if targets[mode] != policy.TARGET and mode not in checked_changed:
                    candidate = dict(body["payload"])
                    work = candidate.pop("work")
                    wrong = rules.job(candidate, work["anchor"], mode, policy.TARGET)
                    self.assertFalse(rules.verify_proof(candidate, mode, work["proof"], wrong))
                    checked_changed.add(mode)
                self.assertEqual(body["result"]["normal"], 50*ATOMS)
                rewards += 1
                if mode in last:
                    delta = (now-last[mode]) * 6 // len(set(past[-48:]))
                    errors[mode] += min(delta, 48000)-6000
                last[mode] = now
                past.append(mode)
                with localcontext() as ctx:
                    ctx.prec = 200
                    exponent = Decimal(errors[mode] * 256 // 48000) / 256
                    targets[mode] = min((1 << 256)-1, max(1, int(Decimal(policy.TARGET)*Decimal(2)**exponent)))
            else:
                self.assertIsNone(body["payload"])
                self.assertEqual(q["blocks"], [])
                self.assertEqual(body["result"]["normal"], 0)
            self.assertEqual(q["height"], len(past))
            for lane, target in targets.items():
                self.assertEqual(q["lanes"][lane]["target"], target)
                self.assertEqual(q["lanes"][lane]["error_ticks"], errors[lane])
        self.assertEqual(checked_changed, set(policy.MODES))
        self.assertEqual(rewards, 55)
