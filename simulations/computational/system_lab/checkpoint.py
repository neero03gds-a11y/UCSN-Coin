"""Authenticated journal and quorum recovery for isolated, honest crash simulations."""
import sqlite3
from collections import Counter
from contextlib import ExitStack
from unittest.mock import patch

from model import EconomyState, clock, require, plain
from system_address import SystemState, identity, block_messages, verify_graph_data
from network import old, i1, batch, SEED, VARIANTS, configure
from h3_transfer_proofs import payment_network
from h3_wallet_replica import encode, decode, digest, initial_state, transition
from h3_l2_replica import wire_sign
from h3_l2_canonical import RefVerifier, request_ref
from h3_i3b3_local_blocks import ProofObjects, LocalBlocks
from h3_transfer_proofs import ProofVerifier
from adaptive_sim import initial_blocks

DOMAIN = "UCSN-system-lab-v1"


def sign(n, value):
    return wire_sign(old.KEYS, n, [DOMAIN, value])


def attest(n, value):
    return dict(member=n, signature=sign(n, value))


def quorum(value, signatures):
    members = set()
    for s in signatures:
        n = s["member"]
        require(type(n) is int and n in old.MEMBERS and n not in members and
                s["signature"] == sign(n, value), "bad or duplicate attestation")
        members.add(n)
    require(len(members) >= 2, "missing quorum")


def opening(scenario):
    return EconomyState(scenario["policy"], scenario["opening"])


def anchor(scenario, variant):
    return digest([DOMAIN, variant, scenario])


def validate_transfers(balances, requests, bodies, payload, rejected):
    """Replay certificate commands using the prior committed balances only."""
    verifier = RefVerifier(old.ROSTER, old.KEYS, old.OWNERS,
                           lambda r: requests.get(r["tx"]) == r, ProofObjects())
    states = {w: initial_state(w, b) for w, b in enumerate(balances)}
    if payload is None:
        payload = dict(tx=[], proofs=[])
    proofs = dict(zip(payload["tx"], payload["proofs"], strict=True))
    results = {}
    for body in bodies:
        ref = verifier.insert_request(body)
        require(ref is not None, "invalid owner proof")
        r = verifier.request(ref)
        j = r["tx"]
        require(j not in results and (j in proofs) != (str(j) in rejected), "terminal conflict")
        results[j] = j in proofs
        if results[j]:
            proof = proofs[j]
            require(proof["request"] == body, "wrong request")
            phases = ["hold", "debit", "credit"]
        else:
            proof, phases = {"reject": rejected[str(j)]}, ["reject"]
        for phase in phases:
            cert = proof[phase]
            command = cert["command"]
            require(command["kind"] == phase and command["proof"] == ref, "broken dependency")
            ref = verifier.insert_decision(cert)
            require(ref is not None, "invalid decision")
            w = cert["wallet"]
            state = transition(states[w], cert["slot"], command, verifier)
            require(state is not None, "wallet replay failure")
            states[w] = state
    require(payload["tx"] == [j for j in results if results[j]] and
            len(rejected) == len(results) - len(proofs), "missing or extra result")
    require(not any(s["holds"] for s in states.values()), "unresolved hold")
    return results, states


def read_balances(db):
    """New journals use big-endian uint64. Historical journals used signed INTEGER."""
    result = []
    for (value,) in db.execute("SELECT balance FROM accounts ORDER BY wallet"):
        if isinstance(value, bytes):
            require(len(value) == 8, "bad balance width")
            value = int.from_bytes(value, "big")
        require(type(value) is int and value >= 0, "invalid wallet balance")
        result.append(value)
    return result


class Journal:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS commits(
             height INTEGER PRIMARY KEY, root TEXT UNIQUE, body BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS accounts(
             wallet INTEGER PRIMARY KEY, balance BLOB NOT NULL CHECK(typeof(balance)='blob' AND length(balance)=8));
        """)

    def close(self):
        self.db.close()

    def records(self):
        return list(self.db.execute("SELECT height,root,body FROM commits ORDER BY height"))

    def commit(self, record, snapshot, fail=False):
        body = record["body"]
        h = body["height"]
        root = digest(body)
        quorum(root, record["votes"])
        require(body["result"]["state"] == digest(snapshot), "unbound snapshot")
        with self.db:
            row = self.db.execute("SELECT height,root FROM commits ORDER BY height DESC LIMIT 1").fetchone()
            require((not row and h == 1) or (row and row == (h-1, body["prev"])), "stale append")
            self.db.execute("INSERT INTO commits VALUES(?,?,?)", (h, root, encode(record)))
            # Net wallet changes only. Preserve every individual request in the journal.
            for wallet in snapshot["wallets"]:
                self.db.execute("""INSERT INTO accounts VALUES(?,?) ON CONFLICT(wallet)
                 DO UPDATE SET balance=excluded.balance WHERE balance<>excluded.balance""",
                                (wallet["identifier"], wallet["balance"].to_bytes(8, "big")))
                if fail:
                    raise InterruptedError("simulated failure before atomic commit")
        return root

    def balances(self):
        return read_balances(self.db)


def recover(journals, scenario, variant, dest):
    """Rebuild a new ledger from two matching independent logs. Never overwrite sources."""
    require(len(journals) in (2, 3) and len({id(j) for j in journals}) == len(journals), "independent logs required")
    require(variant in VARIANTS and not dest.exists(), "recovery target must be new")
    dest.mkdir()
    mode = "dag2" if variant == "dag2" else "r2"
    engine = opening(scenario)
    prev, order_root = anchor(scenario, variant), batch.GENESIS
    requests = {}
    def verify(p):
        return verifier.request(encode(p).decode())
    with ExitStack() as stack:
        stack.enter_context(payment_network(identity(scenario, variant)))
        configure(stack, len(scenario["opening"]))
        verifier = ProofVerifier(old.ROSTER, old.KEYS, old.OWNERS, lambda r: requests.get(r["tx"]) == r)
        stack.enter_context(patch.object(batch, "EPOCHS", len(scenario["blocks"])))
        stack.enter_context(patch.object(i1.batch, "REQUESTS", requests))
        genesis = initial_blocks("dag2" if mode == "dag2" else "3D")
        peer = LocalBlocks(dest / "blocks.db", mode, SEED, tuple(genesis))
        stack.callback(peer.close)
        target = Journal(dest / "recovered.db")
        stack.callback(target.close)
        system_state = SystemState(identity(scenario, variant)["system_address"], old.OWNERS)
        peer.check_system = lambda k, pkt: verify_graph_data(peer, k, pkt, system_state.address, old.OWNERS)
        system_seen = False
        for h, block in enumerate(scenario["blocks"], 1):
            options = Counter(j[h-1] for j in journals if len(j) >= h)
            require(options and options.most_common(1)[0][1] >= 2, "no matching journal quorum")
            height, root, raw = options.most_common(1)[0][0]
            record = decode(raw)
            body = record["body"]
            require(height == body["height"] == h and digest(body) == root and
                    body["prev"] == prev and body["input"] == block, "checkpoint chain")
            quorum(root, record["votes"])
            if "system_messages" in block:
                messages = block_messages(block, variant)
                expected = dict(address=system_state.address, messages=messages, state=system_state.apply(messages))
                require(isinstance(body["payload"], dict) and body["payload"].get("system") == expected and expected["state"] == body.get("system_root"),
                        "unverified system state")
                system_seen = True
            else:
                require("system_root" not in body and "system" not in (body["payload"] or {}), "unexpected system state")
            now = clock(engine.last, block["clock"])
            req = engine.requests(block, now)
            requests.update(req)
            cert = body["batch"]
            require(batch.verify_cert(cert, old.MEMBERS, old.KEYS, verify) and
                    cert["prev"] == order_root and cert["epoch"] == h and
                    batch.batch_ids(cert["value"], verify) == sorted(map(request_ref, req.values())),
                    "invalid order certificate")
            order_root = batch.batch_root(order_root, h, cert["value"], verify)
            payload = body["payload"]
            if payload is not None:
                require(payload["root"] == block["miner"] and peer.accept(encode(payload)) == "accepted",
                        "invalid serialized block")
            start = engine.balances()
            results, states = validate_transfers(start, req, decode(cert["value"]),
                                                 payload, body["rejected"])
            require(digest(plain(states)) == body["transfer_root"], "wallet root mismatch")
            require(body["result"] == engine.apply_step(block, results, payload is not None), "replay mismatch")
            require(all(states[k]["balance"] == b + body["result"]["net"].get(str(k), 0)
                        for k, b in enumerate(start)), "recovered net mismatch")
            prev = target.commit(record, engine.snapshot())
        require(target.balances() == engine.balances(), "recovery net mismatch")
        if system_seen:
            (dest / "system_state.json").write_bytes(encode(dict(address=system_state.address,
                    entries=system_state.entries, publisher_bytes=system_state.publisher_bytes)))
        return dict(checkpoint=prev, order=order_root, state=digest(engine.snapshot()),
                    heights=len(target.records()))
