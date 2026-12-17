"""Authenticated journal and quorum recovery for isolated, honest crash simulations."""
import sqlite3
from collections import Counter
from contextlib import ExitStack, closing, contextmanager

from model import EconomyState, clock, require, plain
from system_address import SystemState, identity, block_messages, work_profile
from system_index import SystemIndex
from network import old, i1, batch, SEED, VARIANTS
from h3_transfer_proofs import payment_network
from h3_wallet_replica import encode, decode, digest, initial_state, transition
from h3_l2_replica import wire_sign
from h3_l2_canonical import RefVerifier, request_ref, decision_ref
from h3_i3b3_local_blocks import ProofObjects, LocalBlocks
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


def opening(scenario, *, indexed=False, variant=None):
    return EconomyState(scenario["policy"], scenario["opening"],
                        unit=scenario.get("time_unit", "s"), indexed=indexed, split_operations=variant == "r2_v2")


def anchor(scenario, variant):
    if variant == "r2_v2":
        return digest([DOMAIN, variant, identity(scenario, variant)["genesis"]])
    return digest([DOMAIN, variant, scenario])


def validate_transfers(runtime, balances, requests, bodies, payload, rejected):
    """Replay certificate commands using the prior committed balances only."""
    verifier = RefVerifier(runtime.roster, old.KEYS, runtime.owners,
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


def derive_work(body, peer, members, unit):
    transition = getattr(peer.work_rules, "transition", None)
    if transition is not None:
        now_ms = body["result"]["time"] * (1000 if unit == "s" else 1)
        body["q17"] = transition(members, body["payload"], now_ms)


def payment_refs(block):
    if block is None:
        return {}
    return {j: (request_ref(p["request"]["request"]), decision_ref(p["credit"]))
            for j, p in zip(block["tx"], block["proofs"], strict=True)}


class Finalized:
    """Projection of verified, committed journal records; rebuilt during recovery."""
    def __init__(self):
        self.hashes = set()
        self.payments = {}

    def record(self, body):
        payload = body["payload"]
        self.payments.update(payment_refs(payload))
        if payload is not None:
            self.hashes.add(payload["h"])
        self.hashes.update(b["h"] for b in body.get("siblings", []))


def checkpoint_blocks(payload, siblings, variant, miner, finalized):
    """Check all reward identities against this replica's committed prefix."""
    require(isinstance(siblings, list), "invalid sibling list")
    members = list(siblings)
    if payload is not None:
        require(payload["root"] == miner, "wrong publication producer")
        members.append(payload)
    hashes = [b["h"] for b in members]
    require(len(hashes) == len(set(hashes)) and finalized.hashes.isdisjoint(hashes),
            "repeated block reward")
    if siblings:
        require(variant == "r2_v2" and siblings == sorted(siblings, key=lambda b: b["h"]),
                "unexpected or unordered siblings")
        current = payment_refs(payload)
        for block in siblings:
            require("system" not in block, "unexpected sibling system transition")
            for tx, refs in payment_refs(block).items():
                require(current.get(tx, finalized.payments.get(tx)) == refs,
                        "sibling payment is not certified in the current or committed batch")
    return sorted(members, key=lambda b: (b["k"], b["h"]))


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


@contextmanager
def lock_voters(directory):
    with closing(sqlite3.connect(directory / "startup-lock.db")) as db:
        db.execute("BEGIN IMMEDIATE")
        yield


class Journal:
    def __init__(self, path, *, verify_quorum=quorum):
        self.verify_quorum = verify_quorum
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS commits(
             height INTEGER PRIMARY KEY, root TEXT UNIQUE, body BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS pending_checkpoint(
             singleton INTEGER PRIMARY KEY CHECK(singleton=1), body BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS accounts(
             wallet INTEGER PRIMARY KEY, balance BLOB NOT NULL CHECK(typeof(balance)='blob' AND length(balance)=8));
        """)

    def close(self):
        self.db.close()

    def records(self):
        return list(self.db.execute("SELECT height,root,body FROM commits ORDER BY height"))

    def pending(self):
        row = self.db.execute("SELECT body FROM pending_checkpoint WHERE singleton=1").fetchone()
        return decode(row[0]) if row else None

    def prepare_list(self, context, batch_hash, keys, evidence=None):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            checkpoint = self.pending()
            if checkpoint is None:
                tip = self.db.execute("SELECT height,root FROM commits ORDER BY height DESC LIMIT 1").fetchone()
                prev, height, _ = context
                require((tip is None and height == 1) or tip == (height-1, prev), "stale pending checkpoint")
                checkpoint = dict(context=context, batch=batch_hash, initial=keys, agreed=None)
                if evidence is not None:
                    require(digest(evidence["batch"]) == batch_hash, "wrong startup batch")
                    checkpoint["evidence"] = evidence
                self.db.execute("INSERT INTO pending_checkpoint VALUES(1,?)", (encode(checkpoint),))
            require(checkpoint["context"] == context and checkpoint["batch"] == batch_hash,
                    "another checkpoint is pending")
            return [tuple(key) for key in checkpoint["initial"]]

    def prepare_revote(self, context, keys):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            checkpoint = self.pending()
            require(checkpoint is not None and checkpoint["context"] == context, "missing pending checkpoint")
            keys = [list(key) for key in keys]
            require(set(map(tuple, checkpoint["initial"])).issubset(map(tuple, keys)), "lost proposed block")
            if checkpoint["agreed"] is None:
                checkpoint["agreed"] = keys
                self.db.execute("UPDATE pending_checkpoint SET body=? WHERE singleton=1", (encode(checkpoint),))
            else:
                require(checkpoint["agreed"] == keys, "changed pending revote")

    def commit(self, record, snapshot, fail=False, *, peer_records=None):
        body = record["body"]
        h = body["height"]
        root = digest(body)
        self.verify_quorum(root, record["votes"])
        require(body["result"]["state"] == digest(snapshot), "unbound snapshot")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            pending = self.pending()
            if pending is not None:
                primary = body["payload"]
                keys = sorted([b["k"], b["h"]] for b in body.get("siblings", []))
                voted = pending["agreed"] if pending["agreed"] is not None else pending["initial"]
                # A tentative list may lag the list already finalized by two
                # independently opened peer journals. Keep the epoch and batch bound.
                adopted = (peer_records is not None and len(peer_records) == 2
                           and all(row == (h, root, encode(record)) for row in peer_records))
                require(pending["context"] == [body["prev"], h, primary["h"] if primary else None]
                        and pending["batch"] == digest(body["batch"]) and (adopted or voted == keys),
                        "commit disagrees with pending checkpoint")
                self.db.execute("DELETE FROM pending_checkpoint WHERE singleton=1")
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


class CheckpointReplay:
    """Derive the checkpoint body from signed inputs and a verified local prefix."""
    def __init__(self, scenario, variant, path, stack, *, original=None, owners=None):
        self.scenario, self.variant = scenario, variant
        self.legacy_anchor = digest([DOMAIN, variant, original or scenario])
        self.engine = opening(scenario, variant=variant)
        self.prev, self.order_root = anchor(scenario, variant), batch.GENESIS
        self.runtime = i1.Runtime(len(scenario["opening"]), max(1, len(scenario["blocks"])), owners=owners)
        self.finalized = Finalized()
        manifest = identity(scenario, variant)
        mode = "dag2" if variant == "dag2" else "r2"
        genesis = initial_blocks("dag2" if mode == "dag2" else "3D")
        self.peer = LocalBlocks(path, mode, SEED, tuple(genesis), runtime=self.runtime, parallel_blocks=variant=="r2_v2")
        stack.callback(self.peer.close)
        profile = work_profile(scenario, variant)
        if profile:
            self.peer.work_rules = profile.Rules(manifest, encode)
        self.system = SystemState(manifest["system_address"], self.runtime.owners)
        SystemIndex(self.peer, self.system.address, self.runtime.owners)

    def check_parent(self, h, prev):
        if h == 1 and self.variant == "r2_v2" and prev == self.legacy_anchor:
            self.prev = prev
        require(self.prev == prev, "wrong checkpoint predecessor")

    def derive(self, h, payload, siblings, cert, rejected, *, block=None):
        if block is None:
            block = self.scenario["blocks"][h-1]
        else:
            # Streaming nodes learn the next input only after receiving its envelope.
            self.runtime.epochs = h
        e, verifier = self.engine, self.runtime
        body = dict(height=h, prev=self.prev, input=block, payload=payload, batch=cert, rejected=rejected)
        if "system_messages" in block:
            messages = block_messages(block, self.variant)
            expected = dict(address=self.system.address, messages=messages, state=self.system.apply(messages))
            require(isinstance(payload, dict) and payload.get("system") == expected, "unverified system state")
            body["system_root"] = expected["state"]
        else:
            require("system" not in (payload or {}), "unexpected system state")
        req = e.requests(block, e.seconds(clock(e.last, block["clock"], e.unit)))
        verifier.requests.update(req)
        require(batch.verify_cert(cert, old.MEMBERS, old.KEYS, verifier)
                and cert["prev"] == self.order_root and cert["epoch"] == h
                and batch.batch_ids(cert["value"], verifier) == sorted(map(request_ref, req.values())),
                "invalid order certificate")
        self.order_root = batch.batch_root(self.order_root, h, cert["value"], verifier)
        group = checkpoint_blocks(payload, siblings, self.variant, block["miner"], self.finalized)
        for member in group:
            require(self.peer.accept(encode(member)) == "accepted", "invalid serialized block")
        start = e.balances()
        outcomes, states = validate_transfers(verifier, start, req, decode(cert["value"]), payload, rejected)
        body["transfer_root"] = digest(plain(states))
        body["result"] = e.apply_step(block, outcomes, bool(group), members=group)
        require(all(states[k]["balance"] == b + body["result"]["net"].get(str(k), 0)
                    for k, b in enumerate(start)), "recovered net mismatch")
        if siblings:
            body["siblings"] = siblings
        derive_work(body, self.peer, group, e.unit)
        self.finalized.record(body)
        self.prev = digest(body)
        if "q17" in body:
            self.peer.work_rules.commit(body, self.prev)
        return body

    def check_record(self, h, row):
        height, root, raw = row
        record = decode(raw)
        body = record["body"]
        require(height == h and digest(body) == root, "checkpoint chain")
        self.check_parent(h, body["prev"])
        quorum(root, record["votes"])
        require(body == self.derive(h, body["payload"], body.get("siblings", []),
                                    body["batch"], body["rejected"]), "replay mismatch")
        require(self.prev == root and encode(record) == raw, "noncanonical checkpoint")
        return record


def recover(journals, scenario, variant, dest, *, original=None):
    """Rebuild a new ledger from two matching independent logs. Never overwrite sources."""
    require(len(journals) in (2, 3) and len({id(j) for j in journals}) == len(journals), "independent logs required")
    require(variant in VARIANTS and not dest.exists(), "recovery target must be new")
    dest.mkdir()
    with ExitStack() as stack:
        stack.enter_context(payment_network(identity(scenario, variant)))
        replay = CheckpointReplay(scenario, variant, dest / "blocks.db", stack, original=original)
        target = Journal(dest / "recovered.db")
        stack.callback(target.close)
        system_seen = False
        for h, block in enumerate(scenario["blocks"], 1):
            options = Counter(j[h-1] for j in journals if len(j) >= h)
            require(options and options.most_common(1)[0][1] >= 2, "no matching journal quorum")
            record = replay.check_record(h, options.most_common(1)[0][0])
            target.commit(record, replay.engine.snapshot())
            system_seen |= "system_root" in record["body"]
        require(target.balances() == replay.engine.balances(), "recovery net mismatch")
        system_state = replay.system
        if system_seen:
            (dest / "system_state.json").write_bytes(encode(dict(address=system_state.address,
                    entries=system_state.entries, publisher_bytes=system_state.publisher_bytes)))
        return dict(checkpoint=replay.prev, order=replay.order_root, state=digest(replay.engine.snapshot()),
                    heights=len(target.records()))
