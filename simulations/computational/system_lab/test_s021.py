"""S02.1 regressions for the common lab runner and its durable restart path."""
from contextlib import ExitStack, closing
from copy import deepcopy
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from model import HERE
from checkpoint import opening, attest, recover
from run import execute, compare
from network import VARIANTS, batch, i1, old, request_proof, request_ref
from system_address import identity, sign_message
from notice_transport import receipt_ack, authentic
from h3_wallet_replica import encode, decode, digest
from h3_transfer_proofs import payment_network, ProofVerifier
from h3_l2_replica import verify_certificate


def sample():
    data = decode((HERE / "scenario.json").read_bytes())
    data["blocks"] = data["blocks"][:1]
    return data


def first_record(path):
    with closing(sqlite3.connect(path / "replica0.db")) as db:
        return decode(db.execute("SELECT body FROM commits WHERE height=1").fetchone()[0])


class Payment(unittest.TestCase):
    def test_owner_domain_and_exact_terms(self):
        data = sample()
        with ExitStack() as stack:
            runtime = i1.Runtime(len(data["opening"]), 1)
            verifier = ProofVerifier(runtime.roster, old.KEYS, runtime.owners, lambda _: True)
            request = dict(tx=0, source=0, destination=1, amount=100, bps=25, fee=0, ops=0)
            legacy = dict(request)
            del legacy["bps"]
            key = runtime.owners[0]
            historical = request_proof(key, legacy)
            self.assertEqual(verifier.request(historical), legacy)
            signatures = set()
            for variant in VARIANTS:
                manifest = identity(data, variant)
                with payment_network(manifest):
                    proof = request_proof(key, request)
                    self.assertEqual(verifier.request(proof), request)
                    signatures.add(decode(proof)["signature"])
                    ack = receipt_ack(key, 0, "root", "ref")
                    self.assertTrue(authentic(ack, key, 0, "root", "ref"))
                    self.assertIsNone(verifier.request(historical))
                    for invalid in (legacy, dict(request, fee=1), dict(request, bps=49),
                                    dict(request, bps=True), dict(request, bps=10001)):
                        self.assertIsNone(verifier.request(request_proof(key, invalid)))
                    changed = decode(proof)
                    changed["request"]["bps"] = 50
                    self.assertIsNone(verifier.request(encode(changed)))
                    for field, value in (("network", "other"), ("genesis", "0"*64),
                                         ("version", 2), ("variant", "other")):
                        with payment_network(dict(manifest, **{field: value})):
                            self.assertIsNone(verifier.request(proof))
                            self.assertFalse(authentic(ack, key, 0, "root", "ref"))
                    self.assertEqual(verifier.request(proof), request)
                self.assertIsNone(verifier.request(proof))
            self.assertEqual(len(signatures), 3)
            with self.assertRaises(ValueError):
                request_proof(key, request)

    def test_rounding_and_financial_votes(self):
        data = sample()
        block = data["blocks"][0]
        controls = {}
        with TemporaryDirectory() as work:
            for rate in (25, 50):
                block["payments"] = [[0, 0, 1, 100, rate]]
                rows = []
                for variant in VARIANTS:
                    path = Path(work) / f"{rate}-{variant}"
                    row = execute(data, variant, path, False)
                    rows.append(row)
                    proof = first_record(path)["body"]["payload"]["proofs"][0]
                    req = proof["request"]["request"]
                    self.assertEqual((req["bps"], req["fee"]), (rate, 0))
                    self.assertEqual(proof["hold"]["command"]["proof"], request_ref(req))
                    for target in VARIANTS:
                        with payment_network(identity(data, target)):
                            for kind in ("hold", "debit", "credit"):
                                self.assertEqual(verify_certificate(proof[kind], old.MEMBERS, old.KEYS),
                                                 target == variant)
                    engine = opening(data)
                    event = engine.apply(block, [0], {0: True})
                    self.assertEqual(event["state"], row["replay"]["state"])
                    self.assertEqual(engine.wallets[0].eligible(event["time"]), rate == 50)
                compare(rows)
                controls[rate] = rows[0]
        self.assertEqual(controls[25]["balances"], controls[50]["balances"])
        for field in ("order", "state"):
            self.assertNotEqual(controls[25]["replay"][field], controls[50]["replay"][field])


class Cut(Exception):
    pass


class EmptyBatches(unittest.TestCase):
    def test_restart_after_first_vote(self):
        save = batch.Node.save

        def interrupt(node, state):
            save(node, state)
            if state["epoch"] == 0 and "1" in state["rounds"]:
                raise Cut()

        for profile in (False, True):
            for reject in (False, True):
                data = sample()
                block = data["blocks"][0]
                block["payments"] = block["payments"][2:] if reject else []
                if profile:
                    owners = {0: b"l2-test-owner-0"}
                    block["system_messages"] = {
                        v: [sign_message(identity(data, v)["system_address"], owners,
                                         "profile", 0, 0, 1, "Névjegy")] for v in VARIANTS}
                rows = []
                for variant in VARIANTS:
                    with self.subTest(variant=variant, profile=profile, reject=reject), TemporaryDirectory() as work:
                        path = Path(work)
                        control = execute(data, variant, path / "control", False, notice_state=path / "clean")
                        state = path / "state"
                        with patch.object(batch.Node, "save", interrupt), self.assertRaises(Cut):
                            execute(data, variant, path / "cut", False, notice_state=state)
                        with patch("network.request_proof", side_effect=AssertionError("re-signed")):
                            row = execute(data, variant, path / "resumed", False, notice_state=state)
                        rows.append(row)
                        # Restart can change the vote token and its witnesses. execute()
                        # independently verifies each quorum and its full checkpoint.
                        for field in ("results", "balances"):
                            self.assertEqual(control[field], row[field])
                        for field in ("order", "state", "heights"):
                            self.assertEqual(control["replay"][field], row["replay"][field])
                        m = row["metrics"]
                        self.assertEqual((m["accepted"], m["rejected"], m["blocks"]), (0, int(reject), int(profile)))
                        body = first_record(path / "resumed")["body"]
                        self.assertEqual(body["payload"] is not None, profile)
                        self.assertEqual(len(body["rejected"]), int(reject))
                        self.assertEqual(body["result"]["height"], int(profile))
                        if not profile:
                            self.assertEqual(body["result"]["normal"], 0)
                            self.assertEqual(row["balances"], opening(data).balances())
                        for n in old.MEMBERS:
                            with closing(sqlite3.connect(state / f"acks{n}.db")) as db:
                                self.assertEqual(db.execute("SELECT count(*) FROM final_credits").fetchone()[0], 0)
                compare(rows)

    def test_empty_then_rejected_then_paid(self):
        data = sample()
        block = data["blocks"][0]
        for i, payments in enumerate(([], block["payments"][2:], block["payments"][:1])):
            data["blocks"][i:] = [dict(block, clock=[100+i]*3, payments=payments)]
        rows = []
        for variant in VARIANTS:
            with TemporaryDirectory() as work:
                path = Path(work)
                row = execute(data, variant, path / "audit", True)
                rows.append(row)
                self.assertEqual([x["height"] for x in row["results"]], [0, 0, 1])
                self.assertEqual(row["metrics"]["financial_slots"], 4)
                self.assertEqual(row["replay"]["heights"], 3)
                with closing(sqlite3.connect(path / "audit/replica0.db")) as db:
                    logs = list(db.execute("SELECT height,root,body FROM commits ORDER BY height"))
                # Even two matching, re-attested journals cannot omit the rejection.
                record = decode(logs[1][2])
                record["body"]["rejected"].clear()
                root = digest(record["body"])
                record["votes"] = [attest(n, root) for n in old.MEMBERS]
                logs[1] = (2, root, encode(record))
                with self.assertRaisesRegex(ValueError, "terminal conflict"):
                    recover([logs, deepcopy(logs)], data, variant, path / "invalid")
        compare(rows)
