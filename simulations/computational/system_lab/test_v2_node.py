"""Public CLI and TCP tests for the standalone v2 journal; no access to peer databases."""
import asyncio
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

import v2_node as v2
from checkpoint import attest
from h3_wallet_replica import digest

LAB = Path(__file__).resolve().parent
CLI = [sys.executable, "-B", str(LAB.parents[2] / "ucsn.py")]


def command(*args):
    return subprocess.check_output([*CLI, *map(str, args)], text=True, timeout=40)


class Standalone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store = tempfile.TemporaryDirectory()
        cls.addClassCleanup(store.cleanup)
        cls.folder = Path(store.name)
        cls.scenario = json.loads((LAB / "scenario.json").read_text())
        cls.scenario["blocks"] = cls.scenario["blocks"][:3]
        cls.scenario["work_profile"] = "q15-active48-v2-lab-v1"
        for block in cls.scenario["blocks"]:
            block["work_mode"] = "aux"
        path = cls.folder / "scenario.json"
        path.write_text(json.dumps(cls.scenario))
        cls.reference = json.loads(command("run", "--v2", "--clean", "--scenario", path, "--out",
                                           cls.folder / "producer", "--export-checkpoints", cls.folder / "wire"))
        cls.records = [json.loads((cls.folder / "wire" / f"{height}.json").read_bytes()) for height in (1, 2, 3)]

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.voters = [command("node", "key", "--dir", self.root / str(i)).strip() for i in range(3)]
        self.config = self.root / "network.json"
        genesis = {k: v for k, v in self.scenario.items() if k != "blocks"}
        self.config.write_text(json.dumps(dict(version=v2.VERSION, genesis=genesis, voters=self.voters)))

    def start(self, name, peers=(), port=0):
        proc = subprocess.Popen([*CLI, "node", "serve", "--dir", str(self.root / str(name)),
                                 "--config", str(self.config), "--listen", f"127.0.0.1:{port}",
                                 *[arg for p in peers for arg in ("--peer", f"127.0.0.1:{p}")]],
                                stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(self.stop, proc)
        ready = json.loads(proc.stdout.readline())
        self.network = ready["network"]
        return proc, ready["port"], ready["node"]

    @staticmethod
    def stop(proc):
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)

    def call(self, port, op="status", **fields):
        return asyncio.run(v2.call(("127.0.0.1", port), self.network, op, **fields))[1]

    def wait(self, port, height):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            state = self.call(port)
            if state["height"] == height:
                return state
            time.sleep(.04)
        self.fail(f"height {height} timed out at {state}")

    def offer(self, port, height):
        return json.loads(command("node", "offer", "--dir", self.root / "0", "--connect", f"127.0.0.1:{port}",
                                  "--network", self.network, self.folder / "wire" / f"{height}.json"))

    def test_empty_peer_live_catchup_restart_and_relay(self):
        # Start voter A alone. One signed vote cannot change any balance.
        a, pa, _ = self.start(0)
        genesis = self.call(pa)
        self.offer(pa, 1)
        self.assertEqual(self.call(pa), genesis)
        # Terminate with its first vote durable, before anyone else saw it.
        self.stop(a)
        b, pb, _ = self.start(1, [pa])
        a, _, _ = self.start(0, [pb], pa)
        self.assertEqual(self.wait(pa, 1), self.wait(pb, 1))
        c, pc, _ = self.start(2, [pa])
        self.offer(pa, 2)
        reference2 = self.wait(pb, 2)
        self.assertEqual(reference2, self.wait(pa, 2))
        reader_dir = self.root / "new"
        self.assertFalse(reader_dir.exists())
        reader, pr, key = self.start("new", [pb])
        self.assertNotIn(key, self.voters)
        self.assertEqual(self.wait(pr, 2), reference2)
        self.stop(reader)
        self.offer(pa, 3)
        final = self.wait(pb, 3)
        self.assertEqual(self.wait(pa, 3), final)
        self.assertEqual(self.wait(pc, 3), final)
        self.stop(a)
        _, pr, same_key = self.start("new", [pa, pb])
        self.assertEqual(key, same_key)
        self.assertEqual(self.wait(pr, 3), final)
        self.assertEqual(final["checkpoint"], self.reference["replay"]["checkpoint"])
        self.assertEqual(final["block"], self.records[2]["body"]["payload"]["h"])
        self.assertEqual(final["balances"], self.reference["balances"])
        self.assertNotEqual(final["balances"], genesis["balances"])
        # A non-voter can relay previously certified history while original voters are offline.
        self.stop(b)
        self.stop(c)
        _, fresh_port, fresh_key = self.start("fresh", [pr])
        self.assertNotIn(fresh_key, [key, *self.voters])
        self.assertEqual(self.wait(fresh_port, 3), final)

    def test_tcp_peer_identity_and_network_binding(self):
        _, port, key = self.start(0)
        self.assertEqual(key, self.voters[0])
        with self.assertRaisesRegex(ValueError, "foreign network"):
            asyncio.run(v2.call(("127.0.0.1", port), "another-chain", "status"))
        with self.assertRaises(ValueError):
            self.call(port, "get", height=1)
        other = v2.Ed25519PrivateKey.generate()
        self.assertIsNone(self.call(port, "get", requester=other, height=1))
        record = self.records[0]
        msg = [v2.VERSION, "offer", self.network, digest(record)]
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            self.call(port, "offer", record=record, signature=v2.signature(other, msg))
        self.assertEqual(self.call(port)["height"], 0)

    def test_invalid_quorum_foreign_network_and_recomputed_state(self):
        with ExitStack() as stack:
            node = v2.Node(self.root / "observer", self.config, stack)
            keys = [v2.local_key(self.root / str(i)) for i in range(2)]
            def vote(body, key):
                msg = [v2.VERSION, "vote", node.network, digest(body)]
                return dict(member=v2.public(key), signature=v2.signature(key, msg))
            body = self.records[0]["body"]
            v0, v1 = [vote(body, key) for key in keys]
            source = self.records[0]["votes"]
            original = node.balances
            node.receive(body, [v0], source)
            self.assertEqual(node.height, 0)
            for bad in ([v0, v0], [v0, dict(v1, signature="00"*64)]):
                with self.assertRaises(ValueError):
                    node.receive(body, bad, source)
            with self.assertRaisesRegex(ValueError, "missing quorum"):
                node.receive(body, [v0, v1], source[:1])
            with self.assertRaisesRegex(ValueError, "foreign network"):
                node.handle(dict(network="other", op="status"))
            # Even a signed body must reproduce the locally derived state.
            changed = deepcopy(body)
            changed["result"]["normal"] += 1
            changed_source = [attest(n, digest(changed)) for n in (0, 1)]
            with self.assertRaisesRegex(ValueError, "invalid v2 checkpoint"):
                node.receive(changed, [vote(changed, key) for key in keys], changed_source)
            self.assertEqual((node.height, node.balances), (0, original))
            node.receive(body, [v0, v1], source)
            node.receive(body, [v0, v1], source)
            self.assertEqual(node.height, 1)
            with self.assertRaisesRegex(ValueError, "conflicting"):
                node.receive(changed, [vote(changed, key) for key in keys], changed_source)
            with self.assertRaisesRegex(ValueError, "predecessor"):
                third = self.records[2]["body"]
                node.receive(third, [vote(third, key) for key in keys], self.records[2]["votes"])
