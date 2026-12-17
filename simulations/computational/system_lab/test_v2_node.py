"""Public CLI and TCP tests for the standalone v2 journal; no access to peer databases."""
import asyncio
from contextlib import ExitStack
from copy import deepcopy
import json
import socket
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

    def enable_payments(self):
        keys = [v2.Ed25519PrivateKey.generate() for _ in self.scenario["opening"]]
        config = json.loads(self.config.read_bytes())
        # Use funded sender and recipient accounts distinct from all three mining reward slots.
        config["genesis"]["opening"][3:] = [[0, 5000000], [0, 0]]
        config["payments"] = dict(owners=list(map(v2.public, keys)), ops=5)
        self.config.write_text(json.dumps(config))
        return keys

    def sign_payment(self, port, key, amount, *, source=3, destination=4):
        quote = json.loads(command("node", "payment-info", "--connect", f"127.0.0.1:{port}",
                                   "--network", self.network))
        # Only the signing client opens the seed file. Node processes receive the signed envelope.
        (self.root / "quote").write_text(json.dumps(quote))
        (self.root / "external.seed").write_bytes(key.private_bytes_raw())
        return json.loads(command("node", "sign-payment", "--quote", self.root / "quote",
                                  "--key", self.root / "external.seed", "--source", source,
                                  "--destination", destination, "--amount", amount))

    def test_owner_payment_over_tcp_and_recovery(self):
        keys = self.enable_payments()
        a, pa, _ = self.start(0)
        genesis = self.call(pa)
        w = self.sign_payment(pa, keys[3], 1000000)
        original = deepcopy(w)
        wrong = self.sign_payment(pa, keys[4], 1000000)
        changed = deepcopy(w)
        changed["intent"]["destination"] = 1
        for bad in (wrong, changed):
            with self.assertRaisesRegex(ValueError, "signature"):
                self.call(pa, "submit", payment=bad)
        costly = self.sign_payment(pa, keys[3], 5000000)
        with self.assertRaisesRegex(ValueError, "insufficient funds"):
            self.call(pa, "submit", payment=costly)
        self.assertEqual(self.call(pa), genesis)

        # Send over TCP and close before reading any reply.
        with socket.create_connection(("127.0.0.1", pa)) as sock:
            sock.sendall(v2.encode(dict(network=self.network, op="submit", nonce="lost", payment=w)) + b"\n")
        deadline = time.monotonic() + 10
        while self.call(pa, "get", requester=keys[4], height=1) is None:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.04)
        pending = self.call(pa, "submit", payment=w)
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(self.call(pa), genesis)
        with self.assertRaisesRegex(ValueError, "another payment"):
            self.call(pa, "submit", payment=self.sign_payment(pa, keys[3], 2000000))
        self.stop(a)
        b, pb, _ = self.start(1, [pa])
        a, _, _ = self.start(0, [pb], pa)
        first = self.wait(pa, 1)
        self.assertEqual(first, self.wait(pb, 1))
        self.assertEqual(first["balances"][3:], [3994995, 1000000])
        confirmed = self.call(pb, "submit", payment=w)
        self.assertEqual(confirmed, dict(pending, status="finalized"))
        self.assertEqual((confirmed["commission"], confirmed["operations"], confirmed["debit"]), (5000, 5, 1005005))
        packet = self.call(pb, "get", requester=keys[4], height=1)
        self.assertEqual(packet["body"]["payload"]["proofs"][0]["request"]["signature"], original)
        self.assertEqual(len({v["member"] for v in packet["votes"]}), 2)

        c, pc, _ = self.start(2, [pb])
        self.assertEqual(self.wait(pc, 1), first)
        # Second, independently built candidate on another voter after network catch-up.
        follow_up = self.sign_payment(pb, keys[4], 400000, source=4, destination=3)
        f = self.root / "signed.json"
        f.write_text(json.dumps(follow_up))
        submitted = json.loads(command("node", "submit", "--connect", f"127.0.0.1:{pb}", "--network",
                                       self.network, f))
        self.assertEqual(submitted["debit"], 402005)
        second = self.wait(pa, 2)
        self.assertEqual(self.wait(pb, 2), second)
        self.assertEqual(self.wait(pc, 2), second)
        self.assertEqual(second["balances"][3:], [4394995, 597995])
        self.stop(a)
        _, resumed, _ = self.start(0, [pb], pa)
        self.assertEqual(self.wait(resumed, 2), second)
        _, fresh, _ = self.start("new-payments", [pc])
        self.assertEqual(self.wait(fresh, 2), second)
        for port in (resumed, pb, pc, fresh):
            self.assertEqual(self.call(port, "submit", payment=w), confirmed)
            self.assertEqual(self.call(port), second)

    def test_two_competing_submissions_only_one_debit(self):
        keys = self.enable_payments()
        a, pa, _ = self.start(0)
        b, pb, _ = self.start(1)
        wa = self.sign_payment(pa, keys[3], 3000000)
        wb = self.sign_payment(pb, keys[3], 4000000)
        ra = self.call(pa, "submit", payment=wa)
        rb = self.call(pb, "submit", payment=wb)
        self.assertEqual((ra["status"], rb["status"]), ("pending", "pending"))
        # Each payment alone is funded. The remaining voter sees B's candidate first.
        _, pc, _ = self.start(2, [pb])
        final = self.wait(pc, 1)
        self.stop(a)
        self.stop(b)
        for voter, port in ((0, pa), (1, pb)):
            self.start(voter, [pc], port)
            self.assertEqual(self.wait(port, 1), final)
        self.assertEqual(final["balances"][3:], [979995, 4000000])
        for port in (pa, pb, pc):
            self.assertEqual(self.call(port, "submit", payment=wb), dict(rb, status="finalized"))
            lost = self.call(port, "submit", payment=wa)
            self.assertEqual((lost["status"], lost["payment"], lost["checkpoint"]),
                             ("not-included", ra["payment"], final["checkpoint"]))
            self.assertEqual(self.call(port), final)

    def test_owner_proof_required_on_peer_replay(self):
        keys = self.enable_payments()
        _, port, _ = self.start(0)
        witness = self.sign_payment(port, keys[3], 1000000)
        self.call(port, "submit", payment=witness)
        packet = self.call(port, "get", requester=keys[4], height=1)
        signer = v2.local_key(self.root / "0")
        other = v2.local_key(self.root / "1")
        with ExitStack() as stack:
            replica = v2.Node(self.root / "validating", self.config, stack)
            def receive(body):
                root = digest(body)
                source = v2.signature(signer, [v2.payment.DOMAIN, "candidate", replica.network, root])
                votes = [dict(member=v2.public(k), signature=v2.signature(k, [v2.VERSION, "vote", replica.network, root]))
                         for k in (signer, other)]
                replica.receive(body, votes, source)
            first = packet["body"]
            for change in ("signature", "batch", "amount", "state"):
                bad = deepcopy(first)
                if change == "signature":
                    bad["input"]["external_payment"]["sig"] = "00"*64
                elif change == "batch":
                    batch = json.loads(bad["batch"]["value"])
                    batch[0]["signature"] = "00"*32
                    bad["batch"]["value"] = v2.encode(batch).decode()
                elif change == "amount":
                    bad["input"]["payments"][0][3] += 1
                else:
                    bad["result"]["normal"] += 1
                with self.subTest(change=change), self.assertRaises(ValueError):
                    receive(bad)
                self.assertEqual(replica.height, 0)
            receive(first)
            self.assertEqual(replica.balances[3:], [3994995, 1000000])
            with self.assertRaisesRegex(ValueError, "requires owner-signed"):
                replica.handle(dict(network=replica.network, op="offer", record=self.records[0]))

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
