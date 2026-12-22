"""Public CLI and TCP tests for the standalone v2 journal; no access to peer databases."""
import asyncio
import base64
from contextlib import ExitStack
from copy import deepcopy
import json
import os
import shutil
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
        cls.scenario = json.loads((LAB / "scenario.json").read_text())
        cls.scenario["blocks"] = cls.scenario["blocks"][:3]
        cls.scenario["work_profile"] = "q15-active48-v2-lab-v1"
        for block in cls.scenario["blocks"]:
            block["work_mode"] = "aux"

    def prepare_wire(self):
        path = self.root / "scenario.json"
        path.write_text(json.dumps(self.scenario))
        self.reference = json.loads(command("run", "--v2", "--clean", "--scenario", path, "--out",
                                           self.root / "producer", "--export-checkpoints", self.root / "wire"))
        self.records = [json.loads((self.root / "wire" / f"{height}.json").read_bytes()) for height in (1, 2, 3)]

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.voters = [command("node", "key", "--dir", self.root / str(i)).strip() for i in range(3)]
        self.config = self.root / "network.json"
        genesis = {k: v for k, v in self.scenario.items() if k != "blocks"}
        self.config.write_text(json.dumps(dict(version=v2.VERSION, genesis=genesis, voters=self.voters)))

    def start(self, name, peers=(), port=0, *, runner=None, discover=False, pool_db=None, q18_peer=None, mine_siblings=False, wait_ms=8000):
        entry = runner or [*CLI, "node"]
        proc = subprocess.Popen([*entry, "serve", "--dir", str(self.root / str(name)),
                                 "--config", str(self.config), "--listen", f"127.0.0.1:{port}",
                                 *(["--q18-wait-ms", str(wait_ms)] if wait_ms != 8000 else []),
                                 *(["--q18-peer", f"127.0.0.1:{q18_peer}"] if q18_peer else []),
                                 *(["--mine-siblings"] if mine_siblings else []),
                                 *(["--discover"] if discover else []),
                                 *(["--pool-db", str(pool_db)] if pool_db else []),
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
            if sys.platform == "win32" and sys.prefix != sys.base_prefix:
                # The Windows venv executable launches a child that owns the database and socket.
                result = subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                                        capture_output=True, timeout=10)
                if result.returncode and proc.poll() is None:
                    result.check_returncode()
            else:
                proc.kill()
        proc.wait(timeout=5)

    def call(self, port, op="status", **fields):
        return asyncio.run(v2.call(("127.0.0.1", port), self.network, op, **fields))[1]

    def wait(self, port, height, *, timeout=8):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = self.call(port)
            if state["height"] == height:
                return state
            time.sleep(.04)
        self.fail(f"height {height} timed out at {state}")

    def offer(self, port, height):
        return json.loads(command("node", "offer", "--dir", self.root / "0", "--connect", f"127.0.0.1:{port}",
                                  "--network", self.network, self.root / "wire" / f"{height}.json"))

    def run_pool_trial(self, full):
        from unittest.mock import patch
        mining = LAB.parents[2] / "experiments" / "mining"
        with patch.object(sys, "path", [str(mining), *sys.path]):
            from s05_pool_trial import run
            run(self, full)

    def test_pool_aux_restart_and_finality(self):
        self.run_pool_trial(False)

    def test_pool_regtest_kawpow_randomx_and_replay(self):
        if not (os.environ.get("UCSN_Q15_NATIVE") and shutil.which(os.environ.get("BITCOIND", "bitcoind"))
                and shutil.which(os.environ.get("BITCOIN_CLI", "bitcoin-cli"))):
            self.skipTest("requires Bitcoin Core and native Q15 libraries")
        self.run_pool_trial(True)

    def test_native_q18_independent_sibling_miners(self):
        keys = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        anna, bela = map(v2.public, keys)
        self.config = self.root / "q18.json"
        command("testnet", "config", "--config", self.config, "--voters", *self.voters,
                "--anna", anna, "--bela", bela, "--q18-siblings")
        miner, b, b_key = self.start(1, mine_siblings=True)
        leader, a, a_key = self.start(0, [b], q18_peer=b)
        third, c, _ = self.start(2, [a, b])
        opening = self.call(a)["balances"]
        witness = self.sign_payment(a, keys[0], 1000)
        self.call(a, "submit", payment=witness)
        end = self.wait(a, 1)
        reader, d, _ = self.start("q18-reader", [c])
        ports = (a, b, c, d)
        self.assertEqual(len({p.pid for p in (miner, leader, third, reader)}), 4)
        for port in ports:
            self.assertEqual(self.wait(port, 1), end)
        packets = [self.call(port, "get", height=1, requester=keys[0]) for port in ports]
        body = packets[0]["body"]
        self.assertTrue(all(p["body"] == body for p in packets))
        first = body["payload"]
        second, = body["siblings"]
        self.assertEqual(first["coord"], second["coord"])
        self.assertEqual(first["k"], second["k"])
        self.assertNotEqual(first["h"], second["h"])
        roster = sorted(self.voters)
        self.assertEqual([roster[x["root"]] for x in (first, second)], [a_key, b_key])
        self.assertEqual(first["tx"], second["tx"])
        self.assertEqual(first["payment"], second["payment"])
        self.assertEqual(len(first["tx"]), 1)
        self.assertEqual(body["q17"]["height"], 2)
        v2.verify(b_key, v2.proposal.sibling_message(witness, second), body["q18_approvals"][second["h"]])
        result = body["result"]
        ordered = sorted((first, second), key=lambda x: (x["k"], x["h"]))
        expected_keys = [(x["h"], x["root"]) for x in ordered]
        rewards, payouts = result["block_rewards"], result["operations_payouts"]
        self.assertEqual([(r["hash"], r["miner"]) for r in rewards], expected_keys)
        self.assertEqual([(r["block"], r["miner"]) for r in payouts], expected_keys)
        self.assertEqual([p["amount"] for p in payouts], [3, 2])
        self.assertEqual((result["charged"], result["operations_charged"], result["operations_reserved"]), (5, 5, 0))
        expected = opening.copy()
        expected[3] -= 1010
        expected[4] += 1000
        for reward, payout in zip(rewards, payouts):
            self.assertGreater(reward["normal"], 0)
            expected[reward["miner"]] += sum(reward[k] for k in ("normal", "activity", "remint")) + payout["amount"]
        self.assertEqual(end["balances"], expected)
        original = self.call(a, "payment-receipt", payment=witness)
        self.assertEqual(original["status"], "finalized")
        for port in ports:
            self.assertEqual(self.call(port, "submit", payment=witness), original)
            for op, role, owner in (("incoming-transfers", "recipient", bela), ("outgoing-transfers", "sender", anna)):
                row, = self.call(port, op, **{role: owner})["receipts"]
                self.assertEqual(row["payment"], original["payment"])
                self.assertEqual((row["amount"], row["commission"], row["operations"], row["debit"]), (1000, 5, 5, 1010))
            self.assertEqual(self.call(port), end)
        # Reopen the primary's own journal without mining support and create a
        # subsequent single-block checkpoint on top of the two graph members.
        self.stop(leader)
        _, a, _ = self.start(0, [b, c], port=a, q18_peer=d)
        self.assertEqual(self.call(a), end)
        self.assertEqual(self.call(a, "get", height=1, requester=keys[0])["body"], body)
        follow = self.sign_payment(a, keys[1], 500, source=4, destination=3)
        self.call(a, "submit", payment=follow)
        final = self.wait(a, 2)
        for port in ports:
            self.assertEqual(self.wait(port, 2), final)
            self.assertEqual(self.call(port, "submit", payment=witness), original)
        next_body = self.call(a, "get", height=2, requester=keys[0])["body"]
        self.assertEqual(next_body["payload"]["k"], first["k"] + 2)
        self.assertEqual(next_body["q17"]["height"], 3)
        self.assertFalse(next_body.get("siblings"))
        if report := os.environ.get("UCSN_Q18_REPORT"):
            Path(report).write_text(json.dumps(dict(processes=4, network=self.network, height=1, checkpoint=end["checkpoint"],
                opening=opening, balances=end["balances"], config=json.loads(self.config.read_bytes()),
                blocks=[{k: blk[k] for k in ("h", "coord", "k", "root", "tx")} for blk in ordered],
                rewards=rewards, payouts=payouts, receipt=original, next_checkpoint=final["checkpoint"],
                finalized_packet=packets[0]), indent=2) + "\n")

    def test_native_late_q18_after_first_ballot(self):
        self.check_late_q18(next_payment=False)

    def test_native_late_q18_with_new_transfer(self):
        self.check_late_q18(next_payment=True)

    def check_late_q18(self, *, next_payment):
        payer, payee = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        anna, bela = map(v2.public, (payer, payee))
        self.config = self.root / "late.json"
        command("testnet", "config", "--config", self.config, "--voters", *self.voters,
                "--anna", anna, "--bela", bela, "--q18-late")
        miner, b, b_key = self.start(1, mine_siblings=True)
        # Hold the real producer's TCP job at a one-shot gate until its own first
        # vote is observable. No other voter can form a quorum during this step.
        third = None
        with socket.socket() as gate:
            gate.bind(("127.0.0.1", 0))
            gate.listen(1)
            gate.settimeout(8)
            leader, a, a_key = self.start(0, q18_peer=gate.getsockname()[1], wait_ms=250)
            opening = self.call(a)["balances"]
            witness = self.sign_payment(a, payer, 1000)
            self.assertEqual(self.call(a, "submit", payment=witness)["status"], "pending")
            ballot = self.call(a, "get", height=1, requester=payer)
            self.assertEqual([v["member"] for v in ballot["votes"]], [a_key])
            self.assertNotIn("siblings", ballot["body"])
            client, _ = gate.accept()
            with client, client.makefile("rb") as held:
                job = held.readline()
                self.assertEqual(json.loads(job)["payment"], witness)
                with socket.create_connection(("127.0.0.1", b), timeout=12) as target, target.makefile("rb") as reply:
                    target.sendall(job)
                    response = reply.readline()
                if next_payment:
                    # In this variant withhold the mined block until the primary
                    # has committed the first checkpoint and charged the sender.
                    third, c, _ = self.start(2, [a])
                    self.wait(a, 1)
                at_delivery = self.call(a)
                self.assertEqual(at_delivery["height"], int(next_payment))
                client.sendall(response)
                entry = json.loads(response)["data"]
            deadline = time.monotonic() + 8
            while self.call(a, "q18-mined", height=1, job=digest(witness))["entries"] != [entry]:
                self.assertLess(time.monotonic(), deadline, "late reply did not reach the voting node")
                time.sleep(.025)
        primary = ballot["body"]["payload"]
        late = entry["block"]
        self.assertNotEqual(primary["h"], late["h"])
        self.assertEqual((primary["k"], primary["coord"], primary["tx"]), (late["k"], late["coord"], late["tx"]))
        v2.verify(b_key, v2.proposal.sibling_message(witness, late), entry["signature"])
        if third is None:
            third, c, _ = self.start(2, [a])
        self.stop(miner)
        miner, b, _ = self.start(1, [c], port=b)
        state1 = self.wait(c, 1)
        reader, d, _ = self.start("late-reader", [c])
        ports = (a, b, c, d)
        self.assertEqual(len({p.pid for p in (miner, leader, third, reader)}), 4)
        for port in ports:
            self.assertEqual(self.wait(port, 1), state1)
        packet1 = self.call(c, "get", height=1, requester=payer)
        self.assertEqual(packet1["body"], ballot["body"])
        result1 = packet1["body"]["result"]
        self.assertEqual((result1["charged"], result1["operations_charged"], result1["operations_reserved"]), (5, 5, 2))
        paid1, = result1["operations_payouts"]
        self.assertEqual((paid1["miner"], paid1["amount"]), (primary["root"], 3))
        self.assertEqual(state1["balances"][late["root"]], opening[late["root"]])
        self.assertEqual(state1["balances"][3:], [opening[3]-1010, opening[4]+1000])
        original = self.call(c, "payment-receipt", payment=witness)
        self.assertEqual(self.call(b, "q18-mined", height=1, job=digest(witness))["entries"], [entry])

        def participation(value):
            q = self.call(c, "community-info", target=bela, viewer=bela)
            intent = {k: q[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            intent.update(sender=bela, version=q["profile"]["version"], kind="participation", value=value, fee_atoms=0)
            self.call(c, "community-submit", message=dict(intent=intent, sig=v2.signature(payee, [v2.community.DOMAIN, intent])))

        # A different proposer learns the stored proof through A, with no direct
        # connection to the sibling miner. Exercise both native checkpoint types.
        if next_payment:
            back = self.sign_payment(c, payee, 400, source=4, destination=3)
            self.call(c, "submit", payment=back)
        else:
            participation(False)
        state2 = self.wait(c, 2)
        packet2 = self.call(c, "get", height=2, requester=payer)
        body2 = packet2["body"]
        self.assertEqual(body2["q18_late"], [entry])
        result2 = body2["result"]
        self.assertEqual((result2["charged"], result2["operations_charged"], result2["operations_reserved"]), (2, 5, 2) if next_payment else (0, 0, 0))
        pay, = [p for p in result2["operations_payouts"] if p["tx"] == late["tx"][0]]
        self.assertEqual((pay["reason"], pay["tx"], pay["block"], pay["miner"], pay["amount"]),
                         ("sibling", late["tx"][0], late["h"], late["root"], 2))
        reward, = [r for r in result2["block_rewards"] if r["hash"] == late["h"]]
        self.assertEqual(reward["miner"], late["root"])
        self.assertGreater(reward["normal"], 0)
        self.assertNotEqual(body2["payload"]["root"], late["root"])
        self.assertEqual(state2["balances"][late["root"]] - state1["balances"][late["root"]],
                         sum(reward[k] for k in ("normal", "activity", "remint")) + 2)
        self.assertEqual(state2["balances"][primary["root"]], state1["balances"][primary["root"]])
        customers = state1["balances"][3:]
        if next_payment:
            customers = [customers[0]+400, customers[1]-407]
        self.assertEqual(state2["balances"][3:], customers)
        for port in ports:
            self.assertEqual(self.wait(port, 2), state2)
            self.assertEqual(self.call(port, "get", height=2, requester=payer)["body"], body2)
            self.assertEqual(self.call(port, "submit", payment=witness), original)
            for op, role, owner in (("incoming-transfers", "recipient", bela), ("outgoing-transfers", "sender", anna)):
                row, = self.call(port, op, **{role: owner})["receipts"]
                self.assertEqual(row["payment"], original["payment"])
        self.stop(third)
        self.start(2, [a, b], port=c)
        self.assertEqual(self.call(c), state2)
        participation(not next_payment)
        state3 = self.wait(c, 3)
        body3 = self.call(c, "get", height=3, requester=payer)["body"]
        self.assertNotIn("q18_late", body3)
        self.assertEqual(body3["q17"]["height"], 4)
        self.assertEqual(state3["balances"][late["root"]], state2["balances"][late["root"]])
        for port in ports:
            self.assertEqual(self.wait(port, 3), state3)
        report_variable = "UCSN_Q18_LATE_PAYMENT_REPORT" if next_payment else "UCSN_Q18_LATE_REPORT"
        if path := os.environ.get(report_variable):
            Path(path).write_text(json.dumps(dict(processes=4, config=json.loads(self.config.read_bytes()),
                network=self.network, opening=opening, first_vote=ballot, state_before_delivery=at_delivery, late_entry=entry,
                packets=[packet1, packet2, self.call(c, "get", height=3, requester=payer)],
                states=[state1, state2, state3], receipt=original), indent=2) + "\n")

    def test_three_host_kit_roundtrip_and_compare_after_seed_restart(self):
        keys = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        anna, bela = map(v2.public, keys)
        self.config = self.root / "kit.json"
        setup = json.loads(command("testnet", "config", "--config", self.config, "--voters", *self.voters,
                                   "--anna", anna, "--bela", bela))
        seed, a, _ = self.start(0, discover=True)
        _, b, _ = self.start(1, [a], discover=True)
        _, c, _ = self.start(2, [a], discover=True)
        self.assertEqual(self.network, setup["network"])
        first = self.sign_payment(a, keys[0], 1000000)
        intent = first["intent"]
        intent.update(source_key=anna, destination_key=bela, receiver_request=intent["nonce"])
        first["sig"] = v2.signature(keys[0], [v2.payment.DOMAIN, intent])
        lookup = dict(owner=bela, amount=intent["amount"], receiver_request=intent["nonce"])
        for port in (a, b, c):
            notice = self.call(port, "incoming-notice", **lookup)
            self.assertEqual(notice["status"], "idle")
            self.assertEqual(notice["receiver_requests"], v2.payment.RECEIVER_REQUESTS)
        self.call(a, "submit", payment=first)
        for port in (a, b, c):
            self.wait(port, 1)
        self.stop(seed)
        back = self.sign_payment(b, keys[1], 250000, source=4, destination=3)
        self.call(b, "submit", payment=back)
        final = self.wait(c, 2)
        self.assertEqual(self.wait(b, 2), final)
        self.start(0, port=a)
        self.assertEqual(self.wait(a, 2), final)
        self.assertEqual(final["balances"][3:], [4244995, 748745])
        for port in (a, b, c):
            notice = self.call(port, "incoming-notice", **lookup)
            self.assertEqual(notice["status"], "finalized")
            self.assertEqual(notice["packet"]["body"]["input"]["external_payment"], first)
        flags = []
        for n, order in enumerate((first, back)):
            path = self.root / f"order-{n}.json"
            path.write_text(json.dumps(order))
            flags.extend(["--order", path])
        report = json.loads(command("testnet", "compare", "--config", self.config, "--connect",
                                    *(f"127.0.0.1:{port}" for port in (a,b,c)), *flags))
        self.assertEqual(report["state"], final)
        self.assertEqual(report["voters"], sorted(self.voters))
        self.assertEqual(report["receipts"], [self.call(b, "submit", payment=w) for w in (first, back)])
        duplicate = subprocess.run([*CLI, "testnet", "compare", "--config", str(self.config), "--connect",
                                    *(f"127.0.0.1:{a}" for _ in range(3))], capture_output=True, text=True)
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("three distinct configured voters", duplicate.stderr)

    def test_discovered_voters_survive_seed_loss_and_reader_restart(self):
        keys = self.enable_payments(settlement=True)
        seed, pa, _ = self.start(0, discover=True)
        _, pb, _ = self.start(1, [pa], discover=True)
        _, pc, _ = self.start(2, [pa], discover=True)
        reader, pr, member = self.start("discovery-reader", [pa], discover=True)

        def contacts(port):
            return self.call(port, "peer-exchange", contacts=[])

        for port in (pa, pb, pc, pr):
            deadline = time.monotonic() + 10
            while len(contacts(port)) != 3 and time.monotonic() < deadline:
                time.sleep(.05)
            records = contacts(port)
            self.assertEqual({(r["member"], r["port"]) for r in records}, set(zip(self.voters, (pa, pb, pc))))

        # Endpoints are signed by their voter for this network. Replies must also
        # prove live possession of the expected key when following a saved address.
        with self.assertRaisesRegex(ValueError, "signature"):
            self.call(pr, "peer-exchange", contacts=[dict(records[0], port=1, seq=records[0]["seq"] + 1)])
        with self.assertRaisesRegex(ValueError, "unexpected peer identity"):
            asyncio.run(v2.call(("127.0.0.1", pc), self.network, "status", expected_member=self.voters[1]))
        self.assertEqual(contacts(pr), records)
        self.stop(seed)
        self.stop(reader)
        payment = self.sign_payment(pb, keys[3], 1000000)
        self.call(pb, "submit", payment=payment)
        final = self.wait(pc, 1)
        self.assertEqual(self.wait(pb, 1), final)
        self.assertEqual(final["balances"][3:], [3994995, 1000000])
        self.assertFalse(any(final["reserved"]))

        _, recovered, same_member = self.start("discovery-reader")
        self.assertEqual(same_member, member)
        self.assertEqual(self.wait(recovered, 1), final)
        receipt = self.call(pb, "payment-receipt", payment=payment)
        self.assertEqual((receipt["status"], receipt["commission"], receipt["operations"], receipt["debit"]),
                         ("finalized", 5000, 5, 1005005))
        anna, bela = map(v2.public, keys[3:])
        for port in (pb, pc, recovered):
            self.assertEqual(self.call(port, "submit", payment=payment), receipt)
            self.assertEqual(self.call(port, "outgoing-transfers", sender=anna)["receipts"],
                             [dict(receipt, recipient=bela)])
            self.assertEqual(self.call(port, "incoming-transfers", recipient=bela)["receipts"],
                             [dict(receipt, sender=anna)])
            self.assertEqual(self.call(port), final)

    def test_empty_peer_live_catchup_restart_and_relay(self):
        self.prepare_wire()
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

    def enable_payments(self, *, settlement=False):
        keys = [v2.Ed25519PrivateKey.generate() for _ in self.scenario["opening"]]
        config = json.loads(self.config.read_bytes())
        # Use funded sender and recipient accounts distinct from all three mining reward slots.
        config["genesis"]["opening"][3:] = [[0, 5000000], [0, 0]]
        config["payments"] = dict(owners=list(map(v2.public, keys)), ops=5)
        if settlement:
            config["payments"]["settlement"] = v2.settlement.PROFILE
        self.config.write_text(json.dumps(config))
        return keys

    def test_ws06_profile_and_independent_votes_over_tcp(self):
        keys = self.enable_payments()
        config = json.loads(self.config.read_text())
        config["payments"].update(settlement=v2.settlement.NATIVE, community=v2.community.FEATURE)
        self.config.write_text(json.dumps(config))
        owner, voter = v2.public(keys[4]), v2.public(keys[3])
        a, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        _, pc, _ = self.start(2, [pa])

        def info(port=pa, version=None):
            return self.call(port, "community-info", target=owner, viewer=voter, version=version)

        def message(kind, value):
            q = info()
            who = keys[3] if kind.endswith("vote") else keys[4]
            i = {k: q[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            i.update(sender=v2.public(who), version=q["profile"]["version"], kind=kind, value=value)
            return dict(intent=i, sig=v2.signature(who, [v2.community.DOMAIN, i]))

        def run(kind, value):
            msg = message(kind, value)
            receipt = self.call(pa, "community-submit", message=msg)
            self.wait(pa, receipt["height"])
            self.wait(pb, receipt["height"])
            self.assertEqual(self.call(pa, "community-submit", message=msg)["status"], "finalized")
            return info()["profile"]

        card = dict(role="charity", name="Segítség", registry="https://example.org/org",
                    has_tax_id=False, has_registration_id=False)
        self.assertEqual(run("publish", card)["card"], card)
        for kind in ("data_vote", "trust_vote"):
            with self.assertRaises(ValueError):
                self.call(pa, "community-submit", message=message(kind, True))
        self.call(pa, "submit", payment=self.sign_payment(pa, keys[3], 100000))
        self.wait(pa, 2)
        self.assertEqual(run("data_vote", True)["ratings"]["data_vote"]["yes"], 1)
        self.assertEqual(run("trust_vote", False)["ratings"]["trust_vote"]["no"], 1)
        self.assertEqual(run("data_vote", None)["ratings"]["data_vote"]["yes"], 0)
        self.assertEqual(run("trust_vote", True)["ratings"]["trust_vote"]["no"], 0)
        run("data_vote", True)
        updated = run("publish", dict(card, name="Új név"))
        self.assertEqual(updated["ratings"]["data_vote"]["yes"], 0)
        self.assertEqual(updated["ratings"]["trust_vote"]["yes"], 1)
        self.assertEqual(info(version=1)["profile"]["ratings"]["data_vote"]["yes"], 1)
        self.assertIsNone(run("withdraw", None)["card"])
        self.assertEqual(run("new-activity", card)["ratings"]["trust_vote"]["yes"], 0)
        run("trust_vote", True)
        self.assertIsNone(run("publish", dict(role="individual"))["ratings"])
        with self.assertRaises(ValueError):
            self.call(pa, "community-submit", message=message("trust_vote", False))
        height = info()["height"] - 1
        self.wait(pc, height)
        self.stop(a)
        _, pr, _ = self.start("fresh-reader", [pb])
        self.assertEqual(self.wait(pr, height), self.call(pb))
        self.assertEqual(info(pr)["profile"], info(pb)["profile"])
        _, pa, _ = self.start(0, [pr], port=pa)
        self.assertEqual(info(pa, 1)["profile"], info(pr, 1)["profile"])

    def test_ws06_priced_publication_and_voluntary_exit(self):
        keys = self.enable_payments()
        config = json.loads(self.config.read_text())
        rates = [[1, 17], [4, 53]]
        config["payments"].update(settlement=v2.settlement.NATIVE, community="ws06-v2", profile_rates=rates,
                                  exit_commission="legacy")
        self.config.write_text(json.dumps(config))
        owner, voter = map(v2.public, (keys[4], keys[3]))
        _, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        _, pc, _ = self.start(2, [pa])

        def info(port=pa, target=owner):
            return self.call(port, "community-info", target=target, viewer=voter)

        def signed(index, target, kind, value, override=None):
            quote = info(target=target)
            i = {k: quote[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            i.update(sender=v2.public(keys[index]), version=quote["profile"]["version"], kind=kind, value=value)
            i["fee_atoms"] = v2.community.publication_fee(i, rates) if override is None else override
            return dict(intent=i, sig=v2.signature(keys[index], [v2.community.DOMAIN, i]))

        def commit(msg):
            receipt = self.call(pa, "community-submit", message=msg)
            for port in (pa, pb, pc):
                self.wait(port, receipt["height"])
            state = self.call(pa)
            self.assertEqual(self.call(pa, "community-submit", message=msg)["status"], "finalized")
            self.assertEqual(self.call(pa), state)
            return self.call(pa, "get", requester=keys[4], height=receipt["height"])["body"]["result"]

        card = dict(role="charity", name="Segítség 🌍", registry="https://example.org/org", has_tax_id=False,
                    has_registration_id=False)
        with self.assertRaisesRegex(ValueError, "insufficient funds"):
            self.call(pa, "community-submit", message=signed(4, owner, "publish", card))
        self.call(pa, "submit", payment=self.sign_payment(pa, keys[3], 100000))
        self.wait(pb, 1)
        msg = signed(4, owner, "publish", card)
        charge = (len(v2.encode(msg)) * 17 + 1023) // 1024
        self.assertEqual(msg["intent"]["fee_atoms"], charge)
        with self.assertRaisesRegex(ValueError, "incorrect approved data fee"):
            self.call(pa, "community-submit", message=signed(4, owner, "publish", card, charge-1))
        before = self.call(pa)["balances"][4]
        self.assertEqual(commit(msg)["operations_charged"], charge)
        for port in (pa, pb, pc):
            transfers = self.call(port, "incoming-transfers", recipient=owner)
            self.assertEqual([(r["height"], r["amount"]) for r in transfers["receipts"]], [(1, 100000)])
            self.assertEqual(transfers["cursor"]["height"], 2)
        self.assertEqual(self.call(pa)["balances"][4], before-charge)
        commit(signed(3, owner, "data_vote", True))
        update = signed(4, owner, "publish", dict(card, name="Új név"))
        self.assertEqual(update["intent"]["fee_atoms"], (len(v2.encode(update)) * 53 + 1023) // 1024)
        commit(update)
        commit(signed(3, owner, "data_vote", True))
        commit(signed(3, owner, "trust_vote", False))
        expected = info()["profile"]["ratings"]
        result = commit(signed(3, voter, "participation", False))
        self.assertNotIn(3, result["eligible"])
        self.assertNotIn(3, result["credited"])
        for port in (pa, pb, pc):
            self.assertFalse(info(port)["participating"])
            self.assertEqual(info(port)["permissions"], dict(data_vote=False, trust_vote=False))
            self.assertEqual(info(port)["profile"]["ratings"], expected)
        for kind in ("data_vote", "trust_vote"):
            with self.assertRaisesRegex(ValueError, "voluntary exit"):
                self.call(pa, "community-submit", message=signed(3, owner, kind, False))
        self.call(pa, "submit", payment=self.sign_payment(pa, keys[3], 100))
        self.wait(pa, 8)
        self.assertFalse(info()["participating"])
        _, reader, _ = self.start("exit-reader", [pb])
        self.assertEqual(self.wait(reader, 8), self.call(pa))
        self.assertEqual(info(reader)["profile"]["ratings"], expected)
        self.assertFalse(info(reader)["participating"])
        commit(signed(3, voter, "participation", True))
        self.assertEqual(info()["permissions"], dict(data_vote=True, trust_vote=True))
        self.assertEqual(info()["profile"]["ratings"], expected)
        commit(signed(3, owner, "trust_vote", True))
        self.assertEqual(info()["profile"]["ratings"]["trust_vote"]["yes"], 1)


    def test_exit_commission_at_certified_hold_and_finalized_participation(self):
        keys = self.enable_payments()
        config = json.loads(self.config.read_text())
        config["payments"].update(settlement=v2.settlement.NATIVE, community="ws06-v2", profile_rates=[[1, 17]])
        self.config.write_text(json.dumps(config))
        anna, bela = map(v2.public, keys[3:])
        _, pa, _ = self.start(0)

        def quote(sender, recipient, amount):
            return self.call(pa, "wallet-quote", sender=sender, recipient=recipient, amount=amount)

        def sign(q, bps=None):
            intent = {k: q[k] for k in v2.payment.FIELDS - {"nonce"}}
            intent.update(source_key=q["sender"], destination_key=q["recipient"], nonce="ac" * 16)
            if bps is not None:
                intent["bps"] = bps
            return dict(intent=intent, sig=v2.signature(keys[q["source"]], [v2.payment.DOMAIN, intent]))

        def participation(value):
            q = self.call(pa, "community-info", target=anna, viewer=anna)
            i = {k: q[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            i.update(sender=anna, version=q["profile"]["version"], kind="participation", value=value, fee_atoms=0)
            return self.call(pa, "community-submit",
                             message=dict(intent=i, sig=v2.signature(keys[3], [v2.community.DOMAIN, i])))

        first = sign(quote(anna, bela, 1000000))
        pending = self.call(pa, "submit", payment=first)
        pb = self.stop_receiver_after_hold(pa)
        self.assertEqual(self.call(pa)["reserved"][3:], [1005005, 0])
        self.assertEqual(participation(False)["status"], "occupied")
        peer, _, _ = self.start(1, [pa], port=pb)
        self.wait(pb, 1)
        self.assertEqual(self.wait(pa, 1)["balances"][3:], [3994995, 1000000])
        self.stop(peer)

        stale = sign(quote(anna, bela, 500000))
        self.assertEqual(participation(False)["status"], "pending")
        self.assertEqual(quote(anna, bela, 500000)["bps"], 50)
        self.start(1, [pa], port=pb)
        self.wait(pa, 2)
        self.assertEqual(self.call(pa, "submit", payment=stale)["status"], "not-included")
        self.assertEqual(self.call(pa, "submit", payment=first), dict(pending, status="finalized"))

        q = quote(anna, bela, 500000)
        self.assertEqual((q["bps"], q["commission"], q["ops"], q["debit"]), (0, 0, 5, 500005))
        with self.assertRaisesRegex(ValueError, "exited sender requires zero"):
            self.call(pa, "submit", payment=sign(q, 50))
        second = sign(q)
        self.call(pa, "submit", payment=second)
        self.wait(pa, 3)

        q = quote(bela, anna, 250000)
        self.assertEqual((q["bps"], q["commission"], q["ops"], q["debit"]), (50, 1250, 5, 251255))
        with self.assertRaisesRegex(ValueError, "unsupported fee"):
            self.call(pa, "submit", payment=sign(q, 0))
        back = sign(q)
        self.call(pa, "submit", payment=back)
        self.wait(pa, 4)
        participation(True)
        final = self.wait(pa, 5)
        self.assertEqual(quote(anna, bela, 500000)["bps"], 50)
        self.assertEqual(final["balances"][3:], [3744990, 1248745])
        self.assertFalse(any(final["reserved"]))

        _, pc, _ = self.start(2, [pa])
        _, reader, _ = self.start("exit-fee-reader", [pc])
        for port in (pa, pb, pc, reader):
            self.assertEqual(self.wait(port, 5), final)
            for w, expected in ((first, (5000, 5, 1005005)), (second, (0, 5, 500005)), (back, (1250, 5, 251255))):
                receipt = self.call(port, "submit", payment=w)
                self.assertEqual(receipt["status"], "finalized")
                self.assertEqual(tuple(receipt[k] for k in ("commission", "operations", "debit")), expected)
                body = self.call(port, "get", requester=keys[4], height=receipt["height"])["body"]
                self.assertEqual((body["result"]["charged"], body["result"]["operations_charged"]), expected[:2])
            self.assertEqual(self.call(port), final)

    def test_ws06_activity_expires_at_quoted_height_and_reactivates_after_finality(self):
        keys = self.enable_payments()
        config = json.loads(self.config.read_text())
        config["payments"].update(settlement=v2.settlement.NATIVE, community=v2.community.FEATURE)
        self.config.write_text(json.dumps(config))
        voter, target = map(v2.public, keys[3:])
        period = 30 * 86400
        # Skip the idle interval on every test process, including replay. Keep the
        # real 30-day rule, economic ledger, signatures and settlement certificates.
        clock = """import sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
step = v.payment.next_tick
def advance(last, unit):
    assert unit == 's'
    return 30*86400 if last == 2 else step(last, unit)
v.payment.next_tick = advance
v.main()
"""
        runner = [sys.executable, "-B", "-c", clock, str(LAB)]
        _, pa, _ = self.start(0, runner=runner)
        b, pb, _ = self.start(1, [pa], runner=runner)
        c, pc, _ = self.start(2, [pa], runner=runner)

        def info(port=pa):
            return self.call(port, "community-info", target=target, viewer=voter)

        def send(kind, value):
            q = info()
            intent = {k: q[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            key = keys[4] if kind == "publish" else keys[3]
            intent.update(sender=v2.public(key), version=q["profile"]["version"], kind=kind, value=value)
            msg = dict(intent=intent, sig=v2.signature(key, [v2.community.DOMAIN, intent]))
            return self.call(pa, "community-submit", message=msg)

        def finalized(height, expected_time):
            for port in (pa, pb, pc):
                self.wait(port, height)
                packet = self.call(port, "get", requester=keys[4], height=height)
                self.assertEqual(packet["body"]["input"]["clock"], [expected_time] * 3)

        def pay(source, destination, amount):
            witness = self.sign_payment(pa, keys[source], amount, source=source, destination=destination)
            return self.call(pa, "submit", payment=witness)

        send("publish", dict(role="charity", registry="https://example.org/org", has_tax_id=False,
                             has_registration_id=False))
        finalized(1, 1)
        self.assertFalse(info()["permissions"]["data_vote"])
        pay(3, 4, 100000)
        finalized(2, 2)
        pay(4, 3, 1000)  # Incoming funds do not refresh the voter's own activity.
        finalized(3, period)
        self.assertTrue(info()["permissions"]["data_vote"])
        send("data_vote", True)
        finalized(4, 2 + period - 1)
        old_vote = dict(yes=1, no=0, own=True)
        for port in (pa, pb, pc):
            self.assertEqual(info(port)["permissions"], dict(data_vote=False, trust_vote=True))
            self.assertEqual(info(port)["profile"]["ratings"]["data_vote"], old_vote)
        with self.assertRaisesRegex(ValueError, "recent owner activity required"):
            send("data_vote", False)
        # A trust vote can occupy that exact boundary second and does not reactivate data voting.
        send("trust_vote", True)
        finalized(5, 2 + period)
        self.stop(b)
        self.stop(c)
        pending = pay(3, 4, 100)
        self.assertEqual(pending["status"], "pending")
        self.assertFalse(info()["permissions"]["data_vote"])
        self.assertEqual(info()["profile"]["ratings"]["data_vote"], old_vote)
        _, pb, _ = self.start(1, [pa], runner=runner)
        _, pc, _ = self.start(2, [pa], runner=runner)
        finalized(6, 2 + period + 1)
        for port in (pa, pb, pc):
            self.assertTrue(info(port)["permissions"]["data_vote"])
        send("data_vote", False)
        finalized(7, 2 + period + 2)
        reader, pr, _ = self.start("activity-reader", [pb], runner=runner)
        self.wait(pr, 7)
        self.stop(reader)
        _, pr, _ = self.start("activity-reader", runner=runner)
        for port in (pa, pb, pc, pr):
            view = info(port)
            self.assertTrue(view["permissions"]["data_vote"])
            self.assertEqual(view["profile"]["ratings"]["data_vote"], dict(yes=0, no=1, own=False))
            self.assertEqual(view["prev"], info()["prev"])

    def sign_payment(self, port, key, amount, *, source=3, destination=4):
        quote = json.loads(command("node", "payment-info", "--connect", f"127.0.0.1:{port}",
                                   "--network", self.network))
        # Only the signing client opens the seed file. Node processes receive the signed envelope.
        (self.root / "quote").write_text(json.dumps(quote))
        (self.root / "external.seed").write_bytes(key.private_bytes_raw())
        return json.loads(command("node", "sign-payment", "--quote", self.root / "quote",
                                  "--key", self.root / "external.seed", "--source", source,
                                  "--destination", destination, "--amount", amount))

    def stop_receiver_after_hold(self, sender_port):
        hook = """import os, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
save = v.Node.save_settlement
def cut(node, packet):
    save(node, packet)
    proof = packet["settlement"]
    if len(proof["hold"]) >= 2:
        assert not proof["debit"] and not proof["credit"]
        os._exit(77)
v.Node.save_settlement = cut
v.main()
"""
        receiver, pb, _ = self.start(1, [sender_port], runner=[sys.executable, "-B", "-c", hook, str(LAB)])
        self.assertEqual(receiver.wait(timeout=12), 77)
        return pb

    def test_native_proposal_empty_reader_waits_for_debit_quorum(self):
        keys = self.enable_payments(settlement=True)
        # Fail the process if a producer or verifier enters the lab's proof path.
        # B's automatic push is delayed so we can reproduce each signed TCP delivery.
        guard = """import asyncio, os, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
def forbidden(*args, **kwargs):
    os._exit(79)
v.payment.Protocol.__init__ = v.payment.build = v.CheckpointReplay = forbidden
call = v.call
gated = sys.argv.pop(1) == 'gated'
async def transport(address, network, op, **args):
    if gated and op == 'settle':
        await asyncio.Event().wait()
    return await call(address, network, op, **args)
v.call = transport
v.main()
"""
        runner = [sys.executable, "-B", "-c", guard, str(LAB)]
        _, pa, _ = self.start(0, runner=[*runner, "open"])
        order = self.sign_payment(pa, keys[3], 1000000)
        pending = self.call(pa, "submit", payment=order)
        _, pb, _ = self.start(1, [pa], runner=[*runner, "gated"])

        def packet(port):
            return self.call(port, "get", requester=keys[4], height=1)

        def wait_for_evidence(port, phase, count):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                p = packet(port)
                if p and len(p.get("settlement", {}).get(phase, {})) == count:
                    return p
                time.sleep(.04)
            self.fail(f"missing {phase} signatures at {port}")

        anna, bela = map(v2.public, keys[3:])
        def check_balances(port, amounts):
            state = self.call(port)
            for owner, values in zip((anna, bela), amounts, strict=True):
                confirmed, reserved, available, incoming = values
                self.assertEqual(self.call(port, "wallet-balance", owner=owner), dict(
                    version=1, network=self.network, owner=owner, height=state["height"], checkpoint=state["checkpoint"],
                    confirmed=confirmed, reserved=reserved, available=available, pending_incoming=incoming))

        before_hold = [(5000000, 0, 5000000, 0), (0, 0, 0, 0)]
        after_hold = [(5000000, 1005005, 3994995, 0), (0, 0, 0, 1000000)]
        settled = [(3994995, 0, 3994995, 0), (1000000, 0, 1000000, 0)]
        b_hold = wait_for_evidence(pb, "hold", 1)
        check_balances(pb, before_hold)
        with self.assertRaisesRegex(ValueError, "unknown or ambiguous wallet owner"):
            self.call(pb, "wallet-balance", owner="00" * 32)
        hold = self.call(pa, "settle", packet=b_hold)
        first = self.call(pb, "settle", packet=hold)
        self.assertEqual(len(first["settlement"]["debit"]), 1)
        self.assertEqual(first["body"]["profile"], v2.settlement.NATIVE)
        self.assertNotIn("proofs", first["body"]["payload"])
        self.assertNotIn("batch", first["body"])
        self.assertFalse((self.root / "empty").exists())
        reader, pr, identity = self.start("empty", [pb], runner=[*runner, "open"])
        self.assertNotIn(identity, self.voters)
        self.assertEqual(wait_for_evidence(pr, "debit", 1), first)
        self.call(pr, "settle", packet=first)
        held = self.call(pr)
        wallets = dict(first=v2.public(keys[3]), second=v2.public(keys[4]))
        empty_history = dict(height=0, checkpoint=held["checkpoint"], transfer=None)
        self.assertEqual(self.call(pr, "prior-transfer", **wallets), empty_history)
        self.assertEqual(held["height"], 0)
        self.assertEqual(held["balances"][3:], [5000000, 0])
        self.assertEqual(held["available"][3:], [3994995, 0])
        self.assertEqual(held["reserved"][3:], [1005005, 0])
        self.assertEqual(self.call(pr, "incoming-transfers", recipient=wallets["second"])["receipts"], [])
        check_balances(pr, after_hold)
        self.stop(reader)
        _, pr, _ = self.start("empty", runner=[*runner, "open"])
        self.assertEqual(packet(pr), first)
        self.assertEqual(self.call(pr), held)
        check_balances(pr, after_hold)

        debit = self.call(pa, "settle", packet=first)
        self.assertEqual(len(debit["settlement"]["debit"]), 2)
        self.assertEqual(debit["settlement"]["credit"], {})
        self.call(pr, "settle", packet=debit)
        self.assertEqual(self.call(pr, "prior-transfer", **wallets), empty_history)
        credit = self.call(pb, "settle", packet=debit)
        self.assertEqual(len(credit["settlement"]["credit"]), 1)
        self.call(pr, "settle", packet=credit)
        self.assertEqual(self.call(pr), held)
        check_balances(pr, after_hold)
        self.assertEqual(self.call(pr, "prior-transfer", **wallets), empty_history)
        self.assertEqual(self.call(pr, "incoming-transfers", recipient=wallets["second"])["receipts"], [])
        self.assertEqual(self.call(pr, "outgoing-transfers", sender=wallets["first"])["receipts"], [])
        final = self.call(pa, "settle", packet=credit)
        self.assertEqual(len(final["settlement"]["credit"]), 2)
        for port in (pr, pb):
            self.call(port, "settle", packet=final)
            self.call(port, "settle", packet=final)
        _, pc, _ = self.start(2, [pr], runner=[*runner, "open"])
        state = self.wait(pc, 1)
        self.assertEqual(state["balances"][3:], [3994995, 1000000])
        self.assertEqual(state["available"], state["balances"])
        self.assertFalse(any(state["reserved"]))
        for port in (pa, pb, pc, pr):
            self.assertEqual(self.wait(port, 1), state)
            self.assertEqual(packet(port)["body"], final["body"])
            self.assertEqual(self.call(port, "submit", payment=order), dict(pending, status="finalized"))
            self.assertEqual(self.call(port), state)
            check_balances(port, settled)

        cli = json.loads(command("node", "wallet-balance", "--connect", f"127.0.0.1:{pr}", "--network",
                                 self.network, "--owner", bela, "--node-key", identity))
        self.assertEqual(cli, dict(node=identity, **self.call(pr, "wallet-balance", owner=bela)))

    def test_native_voters_recompute_order_work_and_economy(self):
        keys = self.enable_payments(settlement=True)
        _, port, _ = self.start(0)
        order = self.sign_payment(port, keys[3], 1000000)
        self.call(port, "submit", payment=order)
        proposed = self.call(port, "get", requester=keys[4], height=1)["body"]
        producer, other = (v2.local_key(self.root / str(i)) for i in range(2))
        with ExitStack() as stack:
            replica = v2.Node(self.root / "checking-native", self.config, stack)
            for field in ("payment", "work", "state", "proofs", "batch"):
                bad = deepcopy(proposed)
                if field == "payment":
                    bad["payload"]["payment"]["fee"] += 1
                elif field == "work":
                    bad["payload"]["work"]["anchor"] = "0"*64
                elif field == "state":
                    bad["result"]["net"]["4"] += 1
                elif field == "proofs":
                    bad["payload"]["proofs"] = []
                else:
                    bad["batch"] = {}
                root = digest(bad)
                source = v2.signature(producer, [v2.payment.DOMAIN, "candidate", replica.network, root])
                votes = [v2.rounds.ballot(k, v2.public(k), replica.network, bad) for k in (producer, other)]
                with self.subTest(field=field), self.assertRaises(ValueError):
                    replica.receive(bad, votes, source)
                self.assertEqual(replica.height, 0)
                self.assertEqual(replica.balances[3:], [5000000, 0])
                self.assertIsNone(replica.packet(1))

    def test_historical_network_v1_certificates_still_replay(self):
        keys = self.enable_payments(settlement=True)
        config = json.loads(self.config.read_bytes())
        config["payments"]["settlement"] = v2.settlement.LEGACY
        self.config.write_text(json.dumps(config))
        _, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        order = self.sign_payment(pa, keys[3], 1000000)
        self.call(pa, "submit", payment=order)
        state = self.wait(pb, 1)
        legacy = self.call(pb, "get", requester=keys[4], height=1)
        self.assertIn("proofs", legacy["body"]["payload"])
        _, reader, _ = self.start("old-reader", [pb])
        self.assertEqual(self.wait(reader, 1), state)

    def test_incoming_transfers_resume_on_recovered_and_lagging_readers(self):
        keys = self.enable_payments(settlement=True)
        recipient = v2.public(keys[4])
        _, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        _, pc, _ = self.start(2, [pa])

        def page(port, **fields):
            return self.call(port, "incoming-transfers", recipient=recipient, **fields)

        def pay(source, destination, amount):
            witness = self.sign_payment(pa, keys[source], amount, source=source, destination=destination)
            self.call(pa, "submit", payment=witness)
            for port in (pa, pb, pc):
                self.wait(port, witness["intent"]["height"])
            receipt = self.call(pb, "payment-receipt", payment=witness)
            self.assertEqual(self.call(pa, "submit", payment=witness), receipt)
            return dict(receipt, sender=v2.public(keys[source]))

        genesis = page(pa)
        self.assertEqual((genesis["receipts"], genesis["more"]), ([], False))
        first = pay(3, 4, 100000)
        reader, pr, identity = self.start("inbox-reader", [pb])
        self.wait(pr, 1)
        saved = page(pr)["cursor"]
        self.stop(reader)
        pay(4, 3, 500)  # Outgoing from the recipient.
        second = pay(2, 4, 60000)
        third = pay(3, 4, 80000)
        pay(3, 2, 1000)  # The final checkpoint contains no transfer to this recipient.
        state = self.call(pa)
        self.assertEqual(state["balances"][4], 239493)
        old, pr, restored = self.start("inbox-reader")
        self.assertEqual(restored, identity)
        self.assertEqual(page(pr)["receipts"], [first])
        with self.assertRaisesRegex(ValueError, "reader behind"):
            page(pr, cursor=page(pb)["cursor"])
        self.stop(old)
        _, pr, restored = self.start("inbox-reader", [pc])
        self.assertEqual(restored, identity)
        self.wait(pr, 5)
        for port in (pa, pb, pc, pr):
            first_page = page(port, cursor=genesis["cursor"], limit=1)
            self.assertEqual((first_page["receipts"], first_page["cursor"], first_page["more"]), ([first], saved, True))
            next_page = page(port, cursor=saved, limit=1)
            self.assertEqual((next_page["receipts"], next_page["more"]), ([second], True))
            last = page(port, cursor=next_page["cursor"], limit=1)
            self.assertEqual((last["receipts"], last["more"]), ([third], False))
            self.assertEqual((last["cursor"]["height"], last["cursor"]["checkpoint"]), (5, state["checkpoint"]))
            self.assertEqual(page(port, cursor=last["cursor"])["receipts"], [])
            self.assertEqual(page(port)["receipts"], [first, second, third])
            outgoing = dict(sender=v2.public(keys[3]), limit=1)
            for expected_height, more in ((1, True), (4, True), (5, False)):
                sent = self.call(port, "outgoing-transfers", **outgoing)
                self.assertEqual(([r["height"] for r in sent["receipts"]], sent["more"]), ([expected_height], more))
                outgoing["cursor"] = sent["cursor"]
            self.assertEqual(self.call(port), state)

        for changes in (dict(network="wrong"), dict(recipient=v2.public(keys[3])), dict(checkpoint="0"*64),
                        dict(height=-1), dict(height=True)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                page(pr, cursor=dict(saved, **changes))
        for limit in (0, 101, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                page(pr, limit=limit)
        cursor_file = self.root / "incoming-cursor.json"
        cursor_file.write_text(json.dumps(saved))
        cli = json.loads(command("node", "incoming-transfers", "--connect", f"127.0.0.1:{pr}",
                                 "--network", self.network, "--recipient", recipient, "--node-key", identity,
                                 "--cursor", cursor_file, "--limit", 1))
        self.assertEqual(cli, dict(page(pr, cursor=saved, limit=1), node=identity))
        caught_up = page(pr)["cursor"]
        fourth = pay(3, 4, 5000)
        self.wait(pr, 6)
        for port in (pa, pb, pc, pr):
            resumed = page(port, cursor=caught_up)
            self.assertEqual((resumed["receipts"], resumed["more"]), ([fourth], False))
            self.assertEqual(page(port, cursor=resumed["cursor"])["receipts"], [])


    def test_bidirectional_transfer_history_after_catchup_and_resubmission(self):
        keys = self.enable_payments(settlement=True)
        anna, bela = map(v2.public, keys[3:])
        _, pa, _ = self.start(0)
        reader, pr, identity = self.start("history-reader", [pa])
        def sent(port, sender, **kwargs):
            return self.call(port, "outgoing-transfers", sender=sender, **kwargs)

        def received(port, recipient, **kwargs):
            return self.call(port, "incoming-transfers", recipient=recipient, **kwargs)

        saved = sent(pr, anna)["cursor"]
        self.stop(reader)
        forward = self.sign_payment(pa, keys[3], 1000000)
        self.assertEqual(self.call(pa, "submit", payment=forward)["status"], "pending")
        self.assertEqual(sent(pa, anna)["receipts"], [])
        self.assertEqual(received(pa, bela)["receipts"], [])

        _, pb, _ = self.start(1, [pa])
        _, pc, _ = self.start(2, [pa, pb])
        for port in (pa, pb, pc):
            self.wait(port, 1)
        back = self.sign_payment(pb, keys[4], 250000, source=4, destination=3)
        self.call(pb, "submit", payment=back)
        state = self.wait(pa, 2)
        self.assertEqual(state["balances"][3:], [4244995, 748745])
        self.assertFalse(any(state["reserved"]))
        _, pr, restored = self.start("history-reader", [pc])
        self.assertEqual(restored, identity)
        reference = []
        for port in (pa, pb, pc, pr):
            self.assertEqual(self.wait(port, 2), state)
            pair = []
            for order, sender, recipient, height, amount, fee, debit in (
                (forward, anna, bela, 1, 1000000, 5000, 1005005),
                (back, bela, anna, 2, 250000, 1250, 251255),
            ):
                receipt = self.call(port, "payment-receipt", payment=order)
                self.assertEqual(receipt["payment"], digest([v2.payment.DOMAIN, order["intent"]]))
                self.assertEqual((receipt["status"], receipt["height"], receipt["amount"], receipt["commission"],
                                  receipt["operations"], receipt["debit"]), ("finalized", height, amount, fee, 5, debit))
                packet = self.call(port, "get", requester=keys[4], height=height)
                self.assertEqual(receipt["block"], packet["body"]["payload"]["h"])
                self.assertEqual(receipt["checkpoint"], digest(packet["body"]))
                for _ in range(2):
                    self.assertEqual(self.call(port, "submit", payment=order), receipt)
                    self.assertEqual(sent(port, sender)["receipts"], [dict(receipt, recipient=recipient)])
                    self.assertEqual(received(port, recipient)["receipts"], [dict(receipt, sender=sender)])
                pair.append(receipt)
            self.assertEqual(self.call(port), state)
            if reference:
                self.assertEqual(pair, reference)
            reference = pair
        cli = json.loads(command("node", "outgoing-transfers", "--connect", f"127.0.0.1:{pr}", "--sender", anna,
                                 "--network", self.network, "--node-key", identity))
        self.assertEqual(cli, dict(sent(pr, anna, cursor=saved), node=identity))
        self.assertEqual(sent(pr, anna, cursor=cli["cursor"])["receipts"], [])
        for bad in (received(pr, anna)["cursor"], sent(pr, bela)["cursor"]):
            with self.assertRaisesRegex(ValueError, "foreign history cursor"):
                sent(pr, anna, cursor=bad)

    def test_prior_transfer_replay_direction_and_fresh_reader(self):
        keys = self.enable_payments(settlement=True)
        a, pa, _ = self.start(0)
        first, second = map(v2.public, keys[3:])
        pair = dict(first=first, second=second)
        reverse = dict(first=second, second=first)
        genesis = self.call(pa)
        empty = dict(height=0, checkpoint=genesis["checkpoint"], transfer=None)
        self.assertEqual(self.call(pa, "prior-transfer", **pair), empty)
        for key in (first, "00" * 32):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "payment owner"):
                self.call(pa, "prior-transfer", first=first, second=key)
        order = self.sign_payment(pa, keys[3], 1000000)
        pending = self.call(pa, "submit", payment=order)
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(self.call(pa, "prior-transfer", **reverse), empty)
        self.stop(a)
        _, pa, _ = self.start(0)
        self.assertEqual(self.call(pa, "prior-transfer", **pair), empty)
        _, pb, _ = self.start(1, [pa])
        final = self.wait(pa, 1)
        self.wait(pb, 1)
        evidence = dict(height=1, checkpoint=pending["checkpoint"], block=pending["block"])
        self.assertEqual(evidence["checkpoint"], final["checkpoint"])
        self.assertEqual(evidence["block"], final["block"])
        self.assertEqual(self.call(pa, "submit", payment=order)["status"], "finalized")
        # Only B dials A. Its new proposal must reach the inbound-only second voter.
        back = self.sign_payment(pb, keys[4], 100000, source=4, destination=3)
        self.call(pb, "submit", payment=back)
        state = self.wait(pa, 2)
        _, pc, _ = self.start(2, [pa])
        reader, pr, reader_key = self.start("history-reader", [pc])
        self.wait(pr, 2)
        self.stop(reader)
        _, pr, restored_key = self.start("history-reader")
        self.assertEqual(restored_key, reader_key)
        expected = dict(height=2, checkpoint=state["checkpoint"], transfer=evidence)
        for port in (pa, pb, pc, pr):
            self.assertEqual(self.call(port, "prior-transfer", **pair), expected)
            self.assertEqual(self.call(port, "prior-transfer", **reverse), expected)
            self.assertEqual(self.call(port, "prior-transfer", first=first, second=v2.public(keys[2])),
                             dict(expected, transfer=None))
            self.assertEqual(self.call(port), state)
        response = json.loads(command("node", "prior-transfer", "--connect", f"127.0.0.1:{pr}",
                                      "--network", self.network, "--first", first, "--second", second,
                                      "--node-key", reader_key))
        self.assertEqual(response, dict(node=reader_key, **expected))

    def test_wallet_quote_and_key_bound_read_only_receipt(self):
        keys = self.enable_payments(settlement=True)
        _, port, _ = self.start(0)
        genesis = self.call(port)
        sender, recipient = map(v2.public, keys[3:])
        params = dict(sender=sender, recipient=recipient, amount=1000000)
        quote = self.call(port, "wallet-quote", **params)
        self.assertEqual((quote["commission"], quote["ops"], quote["debit"]), (5000, 5, 1005005))
        for overrides in (dict(recipient="00" * 32), dict(amount=5000000), dict(amount=True)):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.call(port, "wallet-quote", **(params | overrides))
        intent = {k: quote[k] for k in v2.payment.FIELDS - {"nonce"}}
        intent.update(source_key=sender, destination_key=recipient, nonce="01" * 16)

        def sign(i):
            return dict(intent=i, sig=v2.signature(keys[3], [v2.payment.DOMAIN, i]))

        witness = sign(intent)
        self.assertEqual(self.call(port, "payment-receipt", payment=witness)["status"], "unknown")
        for field in ("source_key", "destination_key"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "registered account"):
                self.call(port, "submit", payment=sign(intent | {field: v2.public(keys[0])}))
        self.assertEqual(self.call(port), genesis)
        pending = self.call(port, "submit", payment=witness)
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(self.call(port, "payment-receipt", payment=witness), pending)
        _, peer, _ = self.start(1, [port])
        self.wait(peer, 1)
        self.wait(port, 1)
        self.assertEqual(self.call(peer, "payment-receipt", payment=witness), dict(pending, status="finalized"))

    def test_shared_payment_and_reference(self):
        self.check_shared_reference(1000200, 5000000, 2500, 2501)

    def test_shared_thousand_ucsn_reference(self):
        atom = 100_000_000
        self.check_shared_reference(1000 * atom, 2000 * atom, 250_000_000, 250_000_000)

    def check_shared_reference(self, amount, opening, sender_fee, recipient_fee):
        keys = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        anna, bela = map(v2.public, keys)
        self.config = self.root / "shared.json"
        command("testnet", "config", "--voters", *self.voters, "--anna", anna, "--bela", bela,
                "--config", self.config, "--shared-levy", *getattr(self, "geometry_flags", ()))
        config = json.loads(self.config.read_text())
        config["genesis"]["opening"][3][1] = opening
        self.config.write_text(json.dumps(config))
        debit, credit = amount + sender_fee + 5, amount - recipient_fee
        _, port, member = self.start(0)
        quote = json.loads(command("node", "wallet-quote", "--connect", f"127.0.0.1:{port}",
                                   "--node-key", member, "--network", self.network, "--sender", anna,
                                   "--recipient", bela, "--shared", "--amount", amount))
        self.assertEqual((quote["commission"], quote["sender_levy"], quote["recipient_levy"],
                          quote["debit"], quote["credit"]), (sender_fee + recipient_fee, sender_fee, recipient_fee, debit, credit))
        params = ["--network", self.network, "--amount", amount, "--ops", 5]
        for n, label in enumerate(("anna", "bela")):
            (self.root / label).write_bytes(keys[n].private_bytes_raw())
        source = self.root / "review.json"
        source.write_text(json.dumps(quote))
        request = json.loads(command("node", "request-shared", "--key", self.root / "bela", "--input", source,
                                     "--counterparty", anna, *params))
        with self.assertRaises(ValueError):
            self.call(port, "submit", payment=request)
        self.assertEqual(self.call(port)["reserved"][3:], [0, 0])
        source.write_text(json.dumps(request))
        witness = json.loads(command("node", "approve-shared", "--key", self.root / "anna", "--input", source,
                                     "--counterparty", bela, *params))
        for changed in (dict(bps=25), dict(bps=125), dict(amount=amount+1)):
            altered = deepcopy(witness)
            altered["intent"].update(changed)
            with self.assertRaises(ValueError):
                self.call(port, "submit", payment=altered)
        self.call(port, "submit", payment=witness)
        _, peer, _ = self.start(1, [port])
        final = self.wait(peer, 1)
        self.assertEqual(self.wait(port, 1), final)
        self.assertEqual(final["balances"][3:], [opening - quote["debit"], quote["credit"]])
        _, reader, _ = self.start("shared-reader", [peer])
        self.assertEqual(self.wait(reader, 1), final)
        packet = self.call(reader, "get", requester=keys[0], height=1)
        body = packet["body"]
        phases = v2.settlement.statements(self.network, body, digest(body))
        self.assertEqual(phases["hold"][-1], [3, debit])
        self.assertEqual(phases["debit"][-1], [3, debit])
        self.assertEqual(phases["credit"][-1], [4, credit])
        self.assertTrue(v2.settlement.checked(packet["settlement"], phases, self.voters))
        for address in (port, peer, reader):
            receipt = self.call(address, "submit", payment=witness)
            self.assertEqual((receipt["status"], receipt["sender_levy"], receipt["recipient_levy"],
                              receipt["credit"], receipt["debit"]), ("finalized", sender_fee, recipient_fee, credit, debit))
            self.assertEqual(self.call(address, "wallet-economy", owner=anna)["view"]["reference_outgoing_atoms"], amount)
            self.assertEqual(self.call(address, "wallet-economy", owner=bela)["view"]["reference_incoming_atoms"], credit)

    def test_wallet_economy_discount_and_finalized_proof(self):
        from fractions import Fraction
        from v2_economic_view import DOMAIN

        keys = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        anna, bela = map(v2.public, keys)
        base = ["testnet", "config", "--voters", *self.voters, "--anna", anna, "--bela", bela]
        legacy = self.root / "legacy.json"
        old = json.loads(command(*base, "--config", legacy))
        self.config = self.root / "economy.json"
        setup = json.loads(command(*base, "--config", self.config, "--wallet-economy"))
        self.assertNotEqual(old["network"], setup["network"])
        _, _, old_policy = v2.load_config(legacy)
        _, _, policy = v2.load_config(self.config)
        self.assertNotIn("wallet_economy", old_policy)
        self.assertEqual(policy["wallet_economy"], v2.payment.WALLET_ECONOMY)
        old_owner = v2.payment.Owner(anna, old["network"], old_policy, 3)
        terms = dict(network=old["network"], prev="00"*32, height=1, producer=0, source=3,
                     destination=4, amount=1000000, ops=5, bps=25, nonce="01"*16)
        with self.assertRaisesRegex(ValueError, "invalid signed payment terms"):
            old_owner.check(dict(intent=terms, sig=v2.signature(keys[0], [v2.payment.DOMAIN, terms])))
        a, pa, _ = self.start(0)
        self.assertEqual(self.network, setup["network"])

        def check(port, owner):
            reply = self.call(port, "wallet-economy", owner=owner)
            self.assertEqual(digest(reply["binding"]), self.network)
            self.assertEqual(reply["network"], self.network)
            self.assertEqual(reply["view"]["owner"], owner)
            leaf = digest([DOMAIN, "leaf", reply["view"]])
            for side, other in reply["proof"]["path"]:
                self.assertIn(side, ("left", "right"))
                leaf = digest([DOMAIN, "branch", *([other, leaf] if side == "left" else [leaf, other])])
            self.assertEqual(leaf, reply["proof"]["root"])
            if reply["height"]:
                packet = v2.decode(base64.b64decode(reply["certificate"]))
                body, root = packet["body"], digest(packet["body"])
                self.assertEqual((root, body["height"], body["economic_root"]),
                                 (reply["checkpoint"], reply["height"], leaf))
                self.assertGreaterEqual(len({vote["member"] for vote in packet["votes"]}), 2)
                for vote in packet["votes"]:
                    v2.rounds.check(vote, sorted(self.voters), self.network, root, body)
                self.assertTrue(v2.settlement.checked(packet["settlement"],
                                v2.settlement.statements(self.network, body, root), self.voters))
            else:
                self.assertIsNone(reply["certificate"])
            view = reply["view"]
            self.assertEqual(view["earned_atoms"], view["pending_atoms"] + view["paid_atoms"])
            self.assertEqual(view["fee_earned_atoms"], view["fee_pending_atoms"] + view["fee_paid_atoms"])
            return view

        def sign(port, who, amount, bps):
            source, dest = (anna, bela) if who == 0 else (bela, anna)
            quote = self.call(port, "wallet-quote", sender=source, recipient=dest, amount=amount, bps=bps)
            self.assertEqual(quote["bps"], bps)
            intent = {k: quote[k] for k in v2.payment.FIELDS - {"nonce"}}
            intent.update(source_key=source, destination_key=dest, nonce=v2.secrets.token_hex(16))
            return dict(intent=intent, sig=v2.signature(keys[who], [v2.payment.DOMAIN, intent])), quote

        genesis = check(pa, anna)
        self.assertFalse(genesis["eligible"])
        quote_cli = json.loads(command("node", "wallet-quote", "--connect", f"127.0.0.1:{pa}",
                                       "--network", self.network, "--node-key", self.voters[0],
                                       "--sender", anna, "--recipient", bela, "--amount", 1000000, "--bps", 25))
        self.assertEqual((quote_cli["bps"], quote_cli["commission"]), (25, 2500))
        self.assertEqual(genesis["reference_atoms"], 0)
        for bps in (0, 24, 26, 49, 10001, True):
            with self.assertRaises(ValueError):
                sign(pa, 0, 1000000, bps)
        order, quote = sign(pa, 0, 1000000, 25)
        self.assertEqual((quote["commission"], quote["debit"], quote["commission_rates"]["discount"]),
                         (2500, 1002505, 25))
        self.assertEqual(self.call(pa, "submit", payment=order)["status"], "pending")
        # A speculative candidate must not leak its reference totals into a finalized read.
        self.assertEqual(check(pa, anna), genesis)
        _, pb, _ = self.start(1, [pa])
        _, pc, _ = self.start(2, [pa])
        for port in (pa, pb, pc):
            self.wait(port, 1)
        first = check(pa, anna)
        checked = json.loads(command("node", "wallet-economy", "--connect", f"127.0.0.1:{pa}",
                                     "--network", self.network, "--owner", anna, "--node-key", self.voters[0]))
        self.assertEqual(checked["verification"], "verified-checkpoint")
        changed = deepcopy(checked)
        changed["view"]["reference_atoms"] += 1
        with self.assertRaisesRegex(ValueError, "economy proof"):
            v2.check_wallet_economy(changed, self.network, anna)
        self.assertEqual(first["reference_source"], "outgoing")
        self.assertEqual(first["reference_atoms"], 1000000)
        self.assertEqual(Fraction(*first["remaining_exclusion_seconds"]), 86400)
        self.assertFalse(first["eligible"])
        for port in (pb, pc):
            self.assertEqual(check(port, anna), first)
        receipt = self.call(pb, "payment-receipt", payment=order)
        self.assertEqual((receipt["status"], receipt["commission"], receipt["debit"]),
                         ("finalized", 2500, 1002505))
        back, _ = sign(pb, 1, 250000, 50)
        self.call(pb, "submit", payment=back)
        for port in (pa, pb, pc):
            self.wait(port, 2)
        second = check(pa, anna)
        self.assertEqual((second["reference_source"], second["reference_atoms"]), ("incoming", 250000))
        third, _ = sign(pc, 0, 100000, 25)
        self.call(pc, "submit", payment=third)
        for port in (pa, pb, pc):
            self.wait(port, 3)
        final = check(pa, anna)
        self.assertEqual(Fraction(*final["excluded_until_seconds"])-Fraction(*first["excluded_until_seconds"]), 34560)
        self.assertEqual(self.call(pa)["balances"][3:], [4147240, 848745])
        self.assertEqual(self.call(pc, "submit", payment=order), receipt)
        self.assertEqual(check(pc, anna), final)
        self.stop(a)
        _, _, member = self.start(0, [pb], pa)
        self.assertEqual(member, self.voters[0])
        self.assertEqual(self.wait(pa, 3), self.wait(pb, 3))
        self.assertEqual(check(pa, anna), final)
        self.assertEqual(check(pb, anna), final)
        self.assertEqual(self.call(pa, "submit", payment=order), receipt)

    def test_native_credits_two_ws03_trial_public_keys(self):
        # Public recipient fixtures copied from two disposable accounts in the WS03 Linux key screen.
        # The S05 genesis maps public keys to numbered accounts. The WS03 label is local to the wallet.
        addresses = (
            "ws03-local-VAiQyQolLmErULOqxEYZBtEz5K6QepMcO-7qm2VTmdU=",
            "ws03-local-bvlD9h8Sb9QmSjQe4bSUAdtgXTqZp1MhlFWIhvRXUts=",
        )
        keys = self.enable_payments(settlement=True)
        config = json.loads(self.config.read_bytes())
        config["payments"]["owners"][3:] = [
            base64.urlsafe_b64decode(label.removeprefix("ws03-local-")).hex() for label in addresses]
        config["genesis"]["opening"][3:] = [[0, 0], [0, 0]]
        self.config.write_text(json.dumps(config))
        _, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        for h, amount in enumerate((100000, 250000), start=1):
            order = self.sign_payment(pa, keys[2], amount, source=2, destination=h+2)
            receipt = self.call(pa, "submit", payment=order)
            state = self.wait(pb, h)
            self.assertEqual(self.wait(pa, h), state)
            self.assertEqual(self.call(pb, "submit", payment=order), dict(receipt, status="finalized"))
        self.assertEqual(state["balances"][3:], [100000, 250000])
        _, reader, _ = self.start("ws03-reader", [pb])
        self.assertEqual(self.wait(reader, 2), state)

    def test_durable_request_recovery_at_hold_and_after_credit(self):
        keys = self.enable_payments(settlement=True)
        config = json.loads(self.config.read_text())
        config["payments"]["receiver_requests"] = v2.payment.RECEIVER_REQUESTS
        self.config.write_text(json.dumps(config))
        leader, pa, _ = self.start(0)
        owner = v2.public(keys[4])
        lookup = dict(owner=owner, amount=1000, receiver_request="ab" * 16)

        def order(port):
            i = self.sign_payment(port, keys[3], 1000)["intent"]
            i.update(source_key=v2.public(keys[3]), destination_key=owner,
                     nonce=lookup["receiver_request"], receiver_request=lookup["receiver_request"])
            return dict(intent=i, sig=v2.signature(keys[3], [v2.payment.DOMAIN, i]))

        first = order(pa)
        self.assertEqual(self.call(pa, "incoming-notice", **lookup)["status"], "idle")
        self.call(pa, "submit", payment=first)
        pb = self.stop_receiver_after_hold(pa)
        receiver, _, _ = self.start(1, port=pb)
        held = self.call(pb, "incoming-notice", **lookup)
        self.assertEqual(held["status"], "held")
        v2.check_incoming_notice(held, self.network, owner, 0)
        self.stop(leader)
        leader, _, _ = self.start(0, [pb], pa)
        self.wait(pa, 1)
        self.stop(leader)
        _, _, _ = self.start(0, port=pa)
        final = self.call(pa, "incoming-notice", **lookup)
        self.assertEqual(final["status"], "finalized")
        self.assertEqual(final["packet"]["body"]["input"]["external_payment"], first)
        self.assertEqual(self.call(pa, "submit", payment=first)["status"], "finalized")
        with self.assertRaisesRegex(ValueError, "already paid"):
            self.call(pa, "submit", payment=order(pa))
        self.assertEqual(self.call(pa)["balances"][4], 1000)

    def test_network_reservation_restart_and_exactly_once(self):
        keys = self.enable_payments(settlement=True)
        a, pa, _ = self.start(0)
        w = self.sign_payment(pa, keys[3], 1000000)
        # This second order fits the opening balance, but not the available balance after the hold.
        competing = self.sign_payment(pa, keys[3], 4000000)
        pending = self.call(pa, "submit", payment=w)
        pb = self.stop_receiver_after_hold(pa)
        held = self.call(pa)
        self.assertEqual(held["height"], 0)
        self.assertEqual(held["balances"][3:], [5000000, 0])
        self.assertEqual(held["reserved"][3:], [1005005, 0])
        self.assertEqual(held["available"][3:], [3994995, 0])
        with self.assertRaisesRegex(ValueError, "insufficient available funds"):
            self.call(pa, "submit", payment=competing)

        # Recover the stopped process without a network or a new client instruction.
        receiver, _, _ = self.start(1, port=pb)
        self.assertEqual(self.call(pb), held)
        owner = v2.public(keys[4])
        notice = self.call(pb, "incoming-notice", owner=owner, after=0)
        self.assertEqual(notice["status"], "held")
        self.assertEqual(notice["packet"]["body"]["input"]["external_payment"], w)
        self.assertEqual(len(notice["packet"]["settlement"]["hold"]), 2)
        self.assertEqual(self.call(pb, "incoming-notice", owner=v2.public(keys[3]), wait_ms=5)["status"], "idle")
        v2.check_incoming_notice(notice, self.network, owner, 0)
        with self.assertRaisesRegex(ValueError, "quorum"):
            v2.check_incoming_notice(dict(notice, status="finalized"), self.network, owner, 0)
        with self.assertRaisesRegex(ValueError, "recipient mismatch"):
            v2.check_incoming_notice(notice, self.network, v2.public(keys[3]), 0)
        incomplete = deepcopy(notice)
        incomplete["packet"]["settlement"]["hold"].popitem()
        with self.assertRaisesRegex(ValueError, "quorum"):
            v2.check_incoming_notice(incomplete, self.network, owner, 0)
        proof = self.call(pb, "get", requester=keys[4], height=1)["settlement"]
        self.assertEqual([len(proof[k]) for k in v2.settlement.PHASES], [2, 0, 0])
        self.assertEqual(self.call(pb, "submit", payment=w), pending)
        with self.assertRaisesRegex(ValueError, "insufficient available funds"):
            self.call(pb, "submit", payment=self.sign_payment(pb, keys[3], 4000000))
        # Also lose the initiating process. It recovers its own hold and resumes from the other peer.
        self.stop(a)
        a, _, _ = self.start(0, [pb], pa)
        final = self.wait(pa, 1)
        self.assertEqual(final, self.wait(pb, 1))
        self.assertEqual(final["balances"][3:], [3994995, 1000000])
        self.assertEqual(final["available"], final["balances"])
        self.assertFalse(any(final["reserved"]))
        packet = self.call(pa, "get", requester=keys[4], height=1)
        for phase in v2.settlement.PHASES:
            self.assertEqual(set(packet["settlement"][phase]), set(self.voters[:2]))

        _, pc, _ = self.start(2, [pb])
        self.assertEqual(self.wait(pc, 1), final)
        reader, pr, _ = self.start("fresh-phases", [pc])
        self.assertEqual(self.wait(pr, 1), final)
        self.stop(reader)
        _, pr, _ = self.start("fresh-phases", port=pr)
        for port in (pa, pb, pc, pr):
            notice = self.call(port, "incoming-notice", owner=owner, after=0)
            self.assertEqual((notice["status"], notice["packet"]), ("finalized", packet))
            v2.check_incoming_notice(notice, self.network, owner, 0)
            self.assertEqual(self.call(port, "incoming-notice", owner=owner, after=1)["status"], "idle")
            for _ in range(2):
                self.assertEqual(self.call(port, "submit", payment=w), dict(pending, status="finalized"))
            self.assertEqual(self.call(port, "submit", payment=competing)["status"], "not-included")
            self.assertEqual(self.call(port), final)

        # A crash after the last signature was saved but before the atomic ledger write must
        # also complete on restart, even if the restarted process cannot reach any peers.
        hook = """import os, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
save = v.Node.save_settlement
def cut(node, packet):
    save(node, packet)
    if len(packet["settlement"]["credit"]) >= 2:
        os._exit(78)
v.Node.save_settlement = cut
v.main()
"""
        runner = [sys.executable, "-B", "-c", hook, str(LAB)]
        stopped, _, _ = self.start("before-posting", [pc], runner=runner)
        self.assertEqual(stopped.wait(timeout=12), 78)
        _, resumed, _ = self.start("before-posting")
        self.assertEqual(self.call(resumed), final)
        self.assertEqual(self.call(resumed, "submit", payment=w), dict(pending, status="finalized"))

        with ExitStack() as stack:
            observer = v2.Node(self.root / "certificate-check", self.config, stack)
            def receive(evidence):
                observer.receive(packet["body"], packet["votes"], packet["source_votes"], evidence)
            evidence = packet["settlement"]
            for bad in (dict(evidence, hold={}), dict(evidence, debit={}), dict(evidence, credit=evidence["debit"]),
                        dict(evidence, hold={self.voters[2]: next(iter(evidence["hold"].values()))})):
                with self.assertRaises(ValueError):
                    receive(bad)
                self.assertEqual(observer.height, 0)
            receive({})
            self.assertEqual(observer.height, 0)
            partial = dict(evidence, credit={self.voters[0]: evidence["credit"][self.voters[0]]})
            receive(partial)
            receive(partial)
            self.assertEqual(observer.height, 0)
            self.assertEqual(observer.balances[3:], [5000000, 0])
            receive(evidence)
            self.assertEqual(observer.balances, final["balances"])
            # Replay must require these proofs even for a journal with a valid block and ledger snapshot.
            with observer.log.db:
                observer.log.db.execute("UPDATE commits SET body=? WHERE height=1",
                                        (v2.encode(dict(packet, settlement=partial)),))
            with self.assertRaisesRegex(ValueError, "missing settlement quorum"):
                observer.restore()

    def test_all_voters_restart_between_certified_debit_and_credit(self):
        keys = self.enable_payments(settlement=True)
        for voter in range(3):
            # Two independent networks with identical keys and genesis, both starting with empty journals.
            control = self.root / f"control-{voter}"
            control.mkdir()
            shutil.copyfile(self.root / str(voter) / "identity.db", control / "identity.db")
        control_a, pa, _ = self.start("control-0")
        order = self.sign_payment(pa, keys[3], 1000000)
        self.call(pa, "submit", payment=order)
        control_b, pb, _ = self.start("control-1", [pa])
        control_c, pc, _ = self.start("control-2", [pb])
        expected = self.wait(pa, 1)
        for port in (pb, pc):
            self.assertEqual(self.wait(port, 1), expected)
        reference_body = self.call(pa, "get", requester=keys[4], height=1)["body"]
        reference_receipt = self.call(pa, "submit", payment=order)
        self.assertEqual(reference_receipt["status"], "finalized")
        self.assertEqual(expected["balances"][3:], [3994995, 1000000])
        self.assertFalse(any(expected["reserved"]))
        self.assertEqual(expected["available"], expected["balances"])
        for process in (control_a, control_b, control_c):
            self.stop(process)

        a, pa, _ = self.start(0)
        c, pc, _ = self.start(2)
        pending = self.call(pa, "submit", payment=order)
        self.assertEqual(dict(pending, status="finalized"), reference_receipt)
        # B receives A's proposal over TCP. Delay B's first automatic settlement transmission.
        # The test relays the actual signed packets below; no voter or journal is edited.
        gate = """import asyncio, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
call = v.call
async def delay(address, network, op, **args):
    if op == "settle":
        await asyncio.Event().wait()
    return await call(address, network, op, **args)
v.call = delay
v.main()
"""
        b, pb, _ = self.start(1, [pa], runner=[sys.executable, "-B", "-c", gate, str(LAB)])

        def packet(port):
            return self.call(port, "get", requester=keys[4], height=1)

        deadline = time.monotonic() + 8
        proposal = packet(pb)
        while not proposal or not proposal.get("settlement", {}).get("hold"):
            self.assertLess(time.monotonic(), deadline, "B did not receive A's proposal")
            time.sleep(.04)
            proposal = packet(pb)
        hold = self.call(pc, "settle", packet=proposal)
        # C signs the first debit on seeing the certified hold. A and B independently add the second.
        behind = self.call(pc, "settle", packet=hold)
        for port, voter in ((pa, self.voters[0]), (pb, self.voters[1])):
            ahead = self.call(port, "settle", packet=behind)
            self.assertEqual(packet(port), ahead)
            self.assertEqual(ahead["body"], behind["body"])
            self.assertEqual(ahead["settlement"]["hold"], behind["settlement"]["hold"])
            debit = dict(ahead["settlement"]["debit"])
            self.assertIn(voter, debit)
            del debit[voter]
            self.assertEqual(debit, behind["settlement"]["debit"])
            self.assertEqual(ahead["settlement"]["credit"], {})
        self.assertEqual(packet(pc), behind)
        self.assertEqual(set(behind["settlement"]["hold"]), set(self.voters[1:]))
        self.assertEqual(set(behind["settlement"]["debit"]), {self.voters[2]})
        self.assertEqual(behind["settlement"]["credit"], {})
        interrupted = self.call(pc)
        self.assertEqual(interrupted["height"], 0)
        self.assertEqual(interrupted["balances"][3:], [5000000, 0])
        self.assertEqual(interrupted["reserved"][3:], [1005005, 0])
        self.assertEqual(interrupted["available"][3:], [3994995, 0])
        for port in (pa, pb):
            self.assertEqual(self.call(port), interrupted)
        for process in (a, b, c):
            self.stop(process)

        # Start the lagging voter alone, then one up-to-date voter. Use only normal peer traffic.
        _, pc, _ = self.start(2)
        self.assertEqual(packet(pc), behind)
        self.assertEqual(set(behind["settlement"]["hold"]), set(self.voters[1:]))
        self.assertEqual(self.call(pc), interrupted)
        _, pa, _ = self.start(0, [pc])
        for port in (pa, pc):
            self.assertEqual(self.wait(port, 1), expected)
        _, pb, _ = self.start(1, [pa])
        self.assertEqual(self.wait(pb, 1), expected)
        _, reader, _ = self.start("fresh-after-debit", [pb])
        self.assertEqual(self.wait(reader, 1), expected)

        # All four are already final before the first retry. A retry only reads the original receipt.
        for port in (pc, pa, pb, reader):
            final = packet(port)
            self.assertEqual(final["body"], reference_body)
            self.assertEqual(set(final["settlement"]["credit"]), {self.voters[0], self.voters[2]})
            self.assertEqual(self.call(port, "submit", payment=order), reference_receipt)
            self.assertEqual(self.call(port), expected)

    def test_finalized_voter_repairs_inbound_only_peer(self):
        keys = self.enable_payments(settlement=True)
        a, pa, _ = self.start(0)
        _, pb, _ = self.start(1, [pa])
        for amount in (1000000, 100000):
            order = self.sign_payment(pa, keys[3], amount)
            self.call(pa, "submit", payment=order)
            expected = self.wait(pb, order["intent"]["height"])
            self.assertEqual(self.wait(pa, expected["height"]), expected)
        self.stop(a)
        _, pc, _ = self.start(2)
        self.assertEqual(self.call(pc)["height"], 0)
        self.start(0, [pc], pa)
        self.assertEqual(self.wait(pc, 2), expected)

    def test_other_two_voters_finish_while_receiver_is_down(self):
        keys = self.enable_payments(settlement=True)
        _, pa, _ = self.start(0)
        w = self.sign_payment(pa, keys[3], 1000000)
        pending = self.call(pa, "submit", payment=w)
        pb = self.stop_receiver_after_hold(pa)
        _, pc, _ = self.start(2, [pa])
        final = self.wait(pc, 1)
        self.assertEqual(self.wait(pa, 1), final)
        self.assertEqual(final["balances"][3:], [3994995, 1000000])
        decision = self.call(pc, "get", requester=keys[4], height=1)
        for phase in ("debit", "credit"):
            self.assertEqual(set(decision["settlement"][phase]), {self.voters[0], self.voters[2]})
        self.start(1, [pc], pb)
        self.assertEqual(self.wait(pb, 1), final)
        self.assertEqual(self.call(pb, "submit", payment=w), dict(pending, status="finalized"))
        self.assertEqual(self.call(pb), final)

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
        # A first sees just one conflicting first vote. Delay the deciding evidence.
        self.stop(a)
        a, _, _ = self.start(0, [pb], pa)
        slot_b = sorted(self.voters).index(self.voters[1])
        deadline = time.monotonic() + 8
        while self.call(pa, "get-first", requester=keys[4], height=1, slot=slot_b)["votes"][0]["member"] != self.voters[1]:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.04)
        self.assertEqual(self.call(pa)["height"], 0)
        self.assertEqual(self.call(pa, "get", requester=keys[4], height=1)["votes"][0]["round"], 1)
        # Each payment alone is funded. The remaining voter sees B's candidate first.
        _, pc, _ = self.start(2, [pb])
        final = self.wait(pc, 1)
        self.stop(a)
        self.stop(b)
        for voter, port in ((0, pa), (1, pb)):
            self.start(voter, [pc], port)
            self.assertEqual(self.wait(port, 1), final)
        decision = self.call(pc, "get", requester=keys[4], height=1)
        self.assertEqual([v["round"] for v in decision["votes"]], [1, 1])
        self.assertEqual(final["balances"][3:], [979995, 4000000])
        for port in (pa, pb, pc):
            self.assertEqual(self.call(port, "submit", payment=wb), dict(rb, status="finalized"))
            lost = self.call(port, "submit", payment=wa)
            self.assertEqual((lost["status"], lost["payment"], lost["checkpoint"]),
                             ("not-included", ra["payment"], final["checkpoint"]))
            self.assertEqual(self.call(port), final)

    def isolated_candidates(self, height, keys):
        members = []
        receipts = {}
        for n in range(3):
            process, port, _ = self.start(n)
            self.assertEqual(self.call(port)["height"], height - 1)
            w = self.sign_payment(port, keys[3], 100000 * (n + 1))
            receipt = self.call(port, "submit", payment=w)
            self.assertEqual(receipt["status"], "pending")
            members.append((process, port))
            receipts[n] = (w, receipt)
        return members, receipts

    def check_runoff(self, port, height, receipts, keys, before):
        state = self.wait(port, height)
        packet = self.call(port, "get", requester=keys[4], height=height)
        slot = (height - 1) % 3
        expected = next(r for w, r in receipts.values() if w["intent"]["producer"] == slot)
        self.assertEqual((state["block"], state["checkpoint"]), (expected["block"], expected["checkpoint"]))
        self.assertEqual(state["balances"][3:], [before[0] - expected["debit"], before[1] + expected["amount"]])
        self.assertEqual({v["round"] for v in packet["votes"]}, {2})
        self.assertEqual(len({v["member"] for v in packet["votes"]}), 2)
        split = packet["votes"][0]["split"]
        self.assertEqual([v["member"] for v in split], sorted(self.voters))
        self.assertEqual({v["root"] for v in split}, {r["checkpoint"] for w, r in receipts.values()})
        for w, r in receipts.values():
            receipt = self.call(port, "submit", payment=w)
            self.assertEqual(receipt["status"], "finalized" if r == expected else "not-included")
        self.assertEqual(self.call(port), state)
        return state

    def test_mixed_payment_profile_vote_runoff_restart(self):
        keys = self.enable_payments(settlement=True)
        config = json.loads(self.config.read_text())
        config["payments"]["community"] = v2.community.FEATURE
        self.config.write_text(json.dumps(config))
        viewer, target = map(v2.public, keys[3:])
        roster = sorted(self.voters)
        voters = [self.voters.index(key) for key in roster]
        seed = [self.start(voters[0])]
        seed.extend(self.start(n, [seed[0][1]]) for n in voters[1:])
        ports = [p for _, p, _ in seed]

        def profile(port, version=None):
            return self.call(port, "community-info", target=target, viewer=viewer, version=version)["profile"]

        def sign_community(port, kind, value, *, version=None):
            quote = self.call(port, "community-info", target=target, viewer=viewer)
            key = keys[4] if kind == "publish" else keys[3]
            intent = {k: quote[k] for k in ("network", "system", "prev", "height", "producer", "target")}
            intent.update(kind=kind, value=value, sender=v2.public(key), version=quote["profile"]["version"] if version is None else version)
            return dict(intent=intent, sig=v2.signature(key, [v2.community.DOMAIN, intent]))

        def submit(port, kind, order):
            if kind == "payment":
                return self.call(port, "submit", payment=order)
            return self.call(port, "community-submit", message=order)

        def seed_commit(kind, order):
            receipt = submit(ports[0], kind, order)
            for port in ports:
                self.wait(port, receipt["height"])

        card = dict(role="charity", name="A", registry="https://example.org/org",
                    has_tax_id=False, has_registration_id=False)
        revised = dict(card, name="B")
        seed_commit("publish", sign_community(ports[0], "publish", card))
        seed_commit("payment", self.sign_payment(ports[0], keys[3], 100000))
        seed_commit("data_vote", sign_community(ports[0], "data_vote", False))
        base = self.call(ports[0])
        height = base["height"] + 1
        self.assertEqual(height, 4)
        kinds = ["payment", "publish", "data_vote"]
        cases = []
        for offset in range(3):
            # Height four picks slot zero. Change which operation that producer receives.
            submissions = []
            for slot, port in enumerate(ports):
                kind = kinds[(slot + offset) % 3]
                if kind == "payment":
                    order = self.sign_payment(port, keys[3], 1000000)
                else:
                    order = sign_community(port, kind, revised if kind == "publish" else True)
                submissions.append((kind, order))
            cases.append(submissions)
        for process, _, _ in seed:
            self.stop(process)

        # Pause outbound TCP only. The test delivers the three signed first ballots
        # through relay-first and reads them back while the ordinary peer loops wait.
        gate = """import asyncio, pathlib, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
gate = pathlib.Path(sys.argv.pop(1))
request = v.call
async def gated(*args, **kwargs):
    while not gate.exists():
        await asyncio.sleep(.02)
    return await request(*args, **kwargs)
v.call = gated
v.main()
"""

        def trial(submissions, restart):
            winner = submissions[0][0]
            folder = self.root / (winner + ("-restart" if restart else "-control"))
            release = folder / "release"
            runner = [sys.executable, "-B", "-c", gate, str(LAB), str(release)]

            def launch(entry=None):
                return [self.start(folder / str(slot), [ports[(slot+1) % 3]], port, runner=entry)[0]
                        for slot, port in enumerate(ports)]

            for slot, n in enumerate(voters):
                shutil.copytree(self.root / str(n), folder / str(slot))
            processes = launch(runner)
            packets = []
            for port, (kind, order) in zip(ports, submissions):
                self.assertEqual(submit(port, kind, order)["status"], "pending")
                packets.append(self.call(port, "get", requester=keys[4], height=height))
            split = [packet["votes"][0] for packet in packets]
            expected = packets[0]["body"]
            self.assertEqual(v2.rounds.winner(split, roster, self.network, height, base["checkpoint"]), digest(expected))
            for i, port in enumerate(ports):
                for slot, packet in enumerate(packets):
                    if i != slot:
                        self.call(port, "relay-first", packet=packet)
                for slot, packet in enumerate(packets):
                    self.assertEqual(self.call(port, "get-first", requester=keys[4], height=height, slot=slot), packet)
                self.assertEqual(self.call(port, "get", requester=keys[4], height=height), packets[i])
                self.assertEqual(self.call(port), base)
            if restart:
                for process in processes:
                    self.stop(process)
                processes = launch()
            else:
                release.touch()

            for port in ports:
                self.wait(port, height)
            reader, pr, _ = self.start(folder / "fresh", [ports[0]])
            self.wait(pr, height)
            observed = []
            for port in [*ports, pr]:
                state = self.call(port)
                decision = self.call(port, "get", requester=keys[4], height=height)
                self.assertEqual(decision["body"], expected)
                self.assertEqual(state["checkpoint"], digest(expected))
                self.assertEqual(state["block"], expected["payload"]["h"])
                self.assertGreaterEqual(len({v["member"] for v in decision["votes"]}), 2)
                if winner == "payment":
                    for phase in v2.settlement.PHASES:
                        self.assertGreaterEqual(len(decision["settlement"][phase]), 2)
                for vote in decision["votes"]:
                    self.assertEqual((vote["round"], vote["split"]), (2, split))
                self.assertIsNone(self.call(port, "get", requester=keys[4], height=height+1))
                self.assertFalse(any(state["reserved"]))
                sender, recipient = base["balances"][3:]
                balances = [sender-1005005, recipient+1000000] if winner == "payment" else [sender, recipient]
                self.assertEqual(state["balances"][3:], balances)
                view = profile(port)
                self.assertEqual(view["card"], revised if winner == "publish" else card)
                self.assertEqual(view["version"], 2 if winner == "publish" else 1)
                data = view["ratings"]["data_vote"]
                wanted = {"payment": (0, 1, False), "publish": (0, 0, None), "data_vote": (1, 0, True)}
                self.assertEqual((data["yes"], data["no"], data["own"]), wanted[winner])
                self.assertEqual(view["ratings"]["trust_vote"], dict(yes=0, no=0, own=None))
                if winner == "publish":
                    self.assertEqual(profile(port, 1)["ratings"]["data_vote"]["no"], 1)
                receipts = []
                for kind, order in submissions:
                    receipt = submit(port, kind, order)
                    self.assertEqual(receipt["status"], "finalized" if kind == winner else "not-included")
                    self.assertEqual(submit(port, kind, order), receipt)
                    receipts.append(receipt)
                self.assertEqual(self.call(port), state)
                self.assertEqual(profile(port), view)
                observed.append((state, view, receipts))
            self.assertEqual(observed, [observed[0]] * 4)
            if winner == "publish":
                stale = sign_community(ports[0], "data_vote", True, version=1)
                with self.assertRaisesRegex(ValueError, "stale profile version"):
                    submit(ports[0], "data_vote", stale)
                self.assertEqual(profile(ports[0]), observed[0][1])
                self.assertEqual(self.call(ports[0]), observed[0][0])
            for process in [*processes, reader]:
                self.stop(process)
            return observed[0]

        for submissions in cases:
            control = trial(submissions, restart=False)
            self.assertEqual(trial(submissions, restart=True), control, submissions[0][0])

    def test_only_runoff_winner_can_reserve_and_settle(self):
        keys = self.enable_payments(settlement=True)
        members, receipts = self.isolated_candidates(1, keys)
        ports = [port for _, port in members]
        for process, port in members:
            self.stop(process)
        for n, port in enumerate(ports):
            self.start(n, [ports[(n + 1) % 3]], port)
        for port in ports:
            state = self.check_runoff(port, 1, receipts, keys, [5000000, 0])
            self.assertEqual(state["balances"], state["available"])
            evidence = self.call(port, "get", requester=keys[4], height=1)["settlement"]
            self.assertTrue(all(len(evidence[phase]) >= 2 for phase in v2.settlement.PHASES))

    def test_rotating_runoff_on_three_consecutive_heights(self):
        keys = self.enable_payments()
        before = [5000000, 0]
        for height in (1, 2, 3):
            isolated, receipts = self.isolated_candidates(height, keys)
            ports = [port for proc, port in isolated]
            for proc, _ in isolated:
                self.stop(proc)
            # One directed link per voter; first votes must be relayed around the ring.
            live = [self.start(n, [ports[(n+1) % 3]], ports[n]) for n in range(3)]
            states = [self.check_runoff(port, height, receipts, keys, before) for port in ports]
            self.assertEqual(states, [states[0]] * 3)
            before = states[0]["balances"][3:]
            for proc, *_ in live:
                self.stop(proc)

        self.assertEqual(before, [4396985, 600000])

    def test_restart_after_split_before_second_vote(self):
        keys = self.enable_payments()
        isolated, receipts = self.isolated_candidates(1, keys)
        (a, pa), (b, pb), (c, pc) = isolated
        self.stop(a)
        # Cut power at the first event-loop turn after the third first ballot was committed.
        # The restarted executable is the normal CLI, with no hook or peer access.
        hook = """import os, sys
sys.path.insert(0, sys.argv.pop(1))
import v2_node as v
normal = v.Node.prepare_runoff
def cut(node):
    count = node.log.db.execute("SELECT COUNT(*) FROM first_ballots WHERE height=?", (node.height+1,)).fetchone()[0]
    if count == 3:
        assert node.packet(node.height+1)["votes"][0]["round"] == 1
        os._exit(77)
    normal(node)
v.Node.prepare_runoff = cut
v.main()
"""
        runner = [sys.executable, "-B", "-c", hook, str(LAB)]
        stopped, _, _ = self.start(0, [pb, pc], pa, runner=runner)
        self.assertEqual(stopped.wait(timeout=12), 77)
        a, _, _ = self.start(0, [], pa)
        pending = self.call(pa, "get", requester=keys[4], height=1)
        self.assertEqual([v["round"] for v in pending["votes"]], [2])
        self.assertEqual(self.call(pa)["balances"][3:], [5000000, 0])
        self.stop(a)
        a, _, _ = self.start(0, [], pa)
        self.assertEqual(self.call(pa, "get", requester=keys[4], height=1), pending)
        self.assertEqual(self.call(pa)["height"], 0)

        self.stop(b)
        b, _, _ = self.start(1, [pa], pb)
        final = self.check_runoff(pb, 1, receipts, keys, [5000000, 0])
        self.stop(a)
        self.stop(c)
        self.start(0, [pb], pa)
        self.start(2, [pb], pc)
        _, fresh, _ = self.start("fresh-runoff", [pc])
        for port in (pa, pc, fresh):
            self.assertEqual(self.check_runoff(port, 1, receipts, keys, [5000000, 0]), final)
        self.assertEqual(self.call(pb, "get", requester=keys[4], height=1),
                         self.call(fresh, "get", requester=keys[4], height=1))

    def test_pending_legacy_vote_upgrades_for_same_candidate(self):
        keys = self.enable_payments()
        process, port, _ = self.start(0)
        witness = self.sign_payment(port, keys[3], 100000)
        receipt = self.call(port, "submit", payment=witness)
        packet = self.call(port, "get", requester=keys[4], height=1)
        # Reconstruct the prior release's *local* storage format for this voter's own journal.
        self.stop(process)
        directory = self.root / "0"
        with ExitStack() as stack:
            old = v2.Node(directory, self.config, stack)
            raw = deepcopy(packet)
            vote = raw["votes"][0]
            raw["votes"] = [dict(member=vote["member"], signature=vote["signature"])]
            with old.log.db:
                old.log.db.execute("UPDATE own_vote SET packet=? WHERE height=1", (v2.encode(raw),))
                old.log.db.execute("DROP TABLE first_ballots")
        _, upgraded, _ = self.start(0)
        after = self.call(upgraded, "get", requester=keys[4], height=1)
        self.assertEqual(after, packet)
        self.assertEqual(self.call(upgraded, "submit", payment=witness), receipt)
        self.assertEqual(self.call(upgraded)["height"], 0)

    def test_refuse_unproven_or_mixed_rounds(self):
        self.enable_payments()
        keys = sorted([v2.local_key(self.root / str(n)) for n in range(3)], key=v2.public)
        with ExitStack() as stack:
            node = v2.Node(self.root / "checking", self.config, stack)
            bodies = [dict(height=1, prev=node.tip, input=dict(miner=i)) for i in range(3)]
            def vote(i, body, split=None):
                return v2.rounds.ballot(keys[i], node.voters[i], node.network, body, split)
            firsts = [vote(i, body) for i, body in enumerate(bodies)]
            winner = bodies[0]
            root = digest(winner)
            seconds = [vote(i, winner, firsts) for i in (0, 1)]
            node.quorum(root, seconds)
            # Round one still accepts its historical root-only signatures.
            legacy = [{"member": firsts[0]["member"], "signature": firsts[0]["signature"]},
                      vote(1, winner)]
            node.quorum(root, legacy)
            with self.assertRaisesRegex(ValueError, "mixed vote rounds"):
                node.quorum(root, [legacy[0], seconds[1]])
            with self.assertRaisesRegex(ValueError, "missing voter quorum"):
                node.quorum(root, seconds[:1])
            with self.assertRaisesRegex(ValueError, "wrong runoff winner"):
                node.votes(digest(bodies[1]), [vote(1, bodies[1], firsts)], bodies[1])
            bad_sig = dict(firsts[2], context_signature="00" * 64)
            cases = [firsts[:2], [firsts[0], firsts[0], firsts[2]], firsts[::-1],
                     [*firsts[:2], vote(2, winner)], [*firsts[:2], bad_sig],
                     [*firsts[:2], vote(2, dict(bodies[2], height=2))],
                     [*firsts[:2], vote(2, dict(bodies[2], prev="0"*64))]]
            for split in cases:
                with self.subTest(split=split), self.assertRaises(ValueError):
                    node.quorum(root, [vote(i, winner, split) for i in (0, 1)])
            with self.assertRaises(ValueError):
                node.votes(root, [dict(firsts[0], round=2, split=firsts)])

    def test_owner_proof_required_on_peer_replay(self):
        self.prepare_wire()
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
        self.prepare_wire()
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
        self.prepare_wire()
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
