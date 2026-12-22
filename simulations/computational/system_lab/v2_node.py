"""Standalone R2-P9 v2 development node. One process, identity and journal per peer."""
import argparse
import base64
from bisect import bisect_right
import asyncio
from contextlib import ExitStack, closing
import json
import logging
import os
from pathlib import Path
import secrets
import sqlite3
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from checkpoint import CheckpointReplay, Journal, anchor, quorum as check_lab_finality
from h3_transfer_proofs import payment_network
from h3_wallet_replica import decode, digest, encode
from model import check_commission_rate, require
from system_address import identity
import v2_community as community
import v2_economic_view as economic
from v2_peers import PeerBook
import v2_payment as payment
import v2_proposal as proposal
import v2_rounds as rounds
import v2_settlement as settlement
from v2_rounds import VERSION, signature, verify

LIMIT = 4 * 1024 * 1024
INVALID = (ValueError, KeyError, TypeError, IndexError, AssertionError, OverflowError, AttributeError)


def local_key(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "identity.db"
    require(path.is_file() or not (directory / "node.db").exists(), "missing identity for an existing journal")
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS identity(id INTEGER PRIMARY KEY CHECK(id=1), seed BLOB NOT NULL)")
        row = db.execute("SELECT seed FROM identity WHERE id=1").fetchone()
        if row:
            return Ed25519PrivateKey.from_private_bytes(row[0])
        key = Ed25519PrivateKey.generate()
        db.execute("INSERT INTO identity VALUES(1,?)", (key.private_bytes_raw(),))
        return key


def public(key):
    return key.public_key().public_bytes_raw().hex()


def load_config(path):
    config = decode(path.read_bytes())
    require({"version", "genesis", "voters"} <= set(config) <= {"version", "genesis", "voters", "payments"} and config["version"] == VERSION,
            "wrong v2 configuration")
    voters = config["voters"]
    require(isinstance(voters, list) and len(voters) == len(set(voters)) == 3, "three distinct voters required")
    for voter in voters:
        require(bytes.fromhex(voter).hex() == voter and len(voter) == 64, "invalid voter key")
    genesis = config["genesis"]
    require({"policy", "opening"} <= genesis.keys() <= {"policy", "opening", "work_profile", "time_unit"},
            "expected genesis parameters without future blocks")
    if "payments" in config:
        policy = config["payments"]
        payment.check_policy(policy, genesis)
        if policy.get("q18"):
            require(policy["owners"][:3] == sorted(voters), "Q18 miner accounts must match voter keys")
        if policy.get("community") == "ws06-v2":
            # Consensus changes get a distinct genesis binding. An explicitly legacy
            # configuration reconstructs the exact policy hashed by older journals.
            if policy.get("exit_commission") == "legacy":
                del policy["exit_commission"]
            else:
                policy["exit_commission"] = payment.EXIT_COMMISSION
    return dict(genesis, blocks=[]), sorted(voters), config.get("payments")


def network_binding(scenario, voters, policy):
    binding = [VERSION, identity(scenario, "r2_v2"), voters]
    if policy is not None:
        binding.extend([payment.DOMAIN, policy])
    return binding


def check_incoming_notice(reply, network, owner, after):
    """Check settlement attestations against the wallet's pinned network and intended account."""
    status, packet, height = reply["status"], reply["packet"], reply["height"]
    require(type(height) is int and height >= after, "invalid notice height")
    if status == "idle":
        require(packet is None, "unexpected idle notice packet")
        return
    binding = reply["binding"]
    require(digest(binding) == network and len(binding) == 5 and binding[0] == VERSION
            and binding[3] == payment.DOMAIN, "wrong notice network binding")
    voters, policy = binding[2], binding[4]
    require(status in ("held", "finalized") and height > after and policy["settlement"] == settlement.NATIVE,
            "invalid notice state")
    body = packet["body"]
    require(body["height"] == height and body["profile"] == settlement.NATIVE, "wrong notice block")
    witness = body["input"]["external_payment"]
    source = witness["intent"]["source"]
    signed = payment.Owner(policy["owners"][source], network, policy, source).check(witness)
    require(signed == body["payload"]["payment"] and policy["owners"][signed["destination"]] == owner,
            "notice payment or recipient mismatch")
    messages = settlement.statements(network, body, digest(body))
    evidence = packet["settlement"]
    final = settlement.checked(evidence, messages, voters)
    require(len(evidence.get("hold", {})) >= 2 and final == (status == "finalized"),
            "notice lacks the claimed settlement quorum")


def check_wallet_economy(reply, network, owner):
    binding, view = reply["binding"], reply["view"]
    require(reply["network"] == network == digest(binding) and binding[4].get("wallet_economy") == payment.WALLET_ECONOMY,
            "wrong wallet economy network")
    owners = binding[4]["owners"]
    require(view["owner"] == owner and view["account"] == owners.index(owner), "wrong wallet economy owner")
    height, certificate = reply["height"], reply["certificate"]
    require(type(height) is int and height >= 0, "invalid wallet economy height")
    if height == 0:
        require(certificate is None, "unexpected genesis certificate")
        return "genesis-node-report"
    packet = decode(base64.b64decode(certificate, validate=True))
    body, votes = packet["body"], packet["votes"]
    root = digest(body)
    require(root == reply["checkpoint"] and height == body["height"]
            and body["profile"] == settlement.NATIVE, "wrong wallet economy checkpoint")
    roster = binding[2]
    require(2 <= len(votes) <= 3 and len({v["member"] for v in votes}) == len(votes),
            "missing wallet economy voting quorum")
    for vote in votes:
        rounds.check(vote, roster, network, root, body)
        require(vote["round"] == votes[0]["round"] and vote.get("split") == votes[0].get("split"),
                "inconsistent wallet economy ballots")
    if "external_payment" in body["input"]:
        require(settlement.checked(packet["settlement"], settlement.statements(network, body, root), roster),
                "incomplete payment certificate")
    leaf = digest([economic.DOMAIN, "leaf", view])
    for side, other in reply["proof"]["path"]:
        require(side in ("left", "right"), "invalid economy proof direction")
        pair = (other, leaf) if side == "left" else (leaf, other)
        leaf = digest([economic.DOMAIN, "branch", *pair])
    require(leaf == reply["proof"]["root"] == body["economic_root"], "invalid wallet economy proof")
    return "verified-checkpoint"


class Node:
    def __init__(self, directory, config, stack):
        self.key = local_key(directory)
        self.member = public(self.key)
        self.scenario, self.voters, self.policy = load_config(config)
        self.binding = network_binding(self.scenario, self.voters, self.policy)
        self.network = digest(self.binding)
        manifest = self.binding[1]
        self.system = manifest["system_address"]
        self.owners = None if self.policy is None else {
            n: payment.Owner(key, self.network, self.policy, n) for n, key in enumerate(self.policy["owners"])}
        profile = self.policy.get("settlement") if self.policy else None
        self.network_settlement = profile in (settlement.LEGACY, settlement.NATIVE)
        self.native_proposals = profile == settlement.NATIVE
        self.notice_changed = asyncio.Event()
        self.submission = asyncio.Lock()
        self.peer_book = None
        self.pool_db = None
        self.q18_peer = None
        self.mine_siblings = False
        self.late_q18 = bool(self.policy and self.policy.get("q18_late") == payment.Q18_LATE)
        self.static_peers = ()
        self.active_connections = 0
        self.last_route_probe = float("-inf")
        self.neighbour_samples = {}
        self.sibling_wait = 8.0
        self.sibling_requests = set()
        self.sibling_work = asyncio.Lock()
        self.last_sibling = None
        if not self.native_proposals:
            stack.enter_context(payment_network(manifest))
        lock = stack.enter_context(closing(sqlite3.connect(directory / "running.lock", timeout=0)))
        lock.execute("BEGIN EXCLUSIVE")
        self.log = stack.enter_context(closing(Journal(directory / "node.db", verify_quorum=self.quorum)))
        db = self.log.db
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS binding(id INTEGER PRIMARY KEY CHECK(id=1), network, owner)")
            db.execute("INSERT OR IGNORE INTO binding VALUES(1,?,?)", (self.network, self.member))
            require(db.execute("SELECT network,owner FROM binding").fetchone() == (self.network, self.member),
                    "journal belongs to a different network or key")
            if self.late_q18:
                db.execute("""CREATE TABLE IF NOT EXISTS mined_siblings(
                    height INTEGER, job TEXT, miner INTEGER, entry BLOB NOT NULL, PRIMARY KEY(height, job, miner))""")
            db.execute("CREATE TABLE IF NOT EXISTS settling(height INTEGER PRIMARY KEY, packet BLOB NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS own_vote(height INTEGER PRIMARY KEY, packet BLOB NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS first_ballots(
                          height INTEGER, member TEXT, packet BLOB NOT NULL, PRIMARY KEY(height,member))""")
        self.cache = ExitStack()
        stack.callback(self.cache.close)
        self.restore()
        pending = self.packet(self.height + 1)
        if pending:
            body = pending["body"]
            root = digest(body)
            self.check_source(body, root, pending["source_votes"])
            members = self.votes(root, pending["votes"], body)
            if "settlement" in pending:
                require(self.network_settlement and len(members) >= 2, "invalid saved settlement selection")
                settlement.checked(pending["settlement"], settlement.statements(self.network, body, root), self.voters)
            else:
                require(members == {self.member}, "invalid saved ballot")
            self.stage(body, root)
            if "settlement" in pending and len(pending["settlement"].get("credit", {})) >= 2:
                self.receive(body, pending["votes"], pending["source_votes"], pending["settlement"])

    def votes(self, root, votes, body=None):
        require(isinstance(votes, list) and 1 <= len(votes) <= 3, "invalid vote count")
        members = set()
        number = votes[0].get("round", 1)
        for vote in votes:
            member = vote["member"]
            require(member in self.voters and member not in members, "unknown or duplicate voter")
            require(vote.get("round", 1) == number, "mixed vote rounds")
            if "round" in vote:
                require(self.owners is not None, "unexpected payment ballot")
                rounds.check(vote, self.voters, self.network, root, body)
                if number == 2:
                    require(vote["split"] == votes[0]["split"], "different split certificates")
            else:
                require(set(vote) == {"member", "signature"}, "invalid legacy vote")
                verify(member, [VERSION, "vote", self.network, root], vote["signature"])
            members.add(member)
        return members

    def quorum(self, root, votes):
        require(len(self.votes(root, votes)) >= 2, "missing voter quorum")

    def restore(self):
        self.cache.close()
        if self.native_proposals:
            self.replay = proposal.Replay(self.scenario, self.owners)
        else:
            self.replay = CheckpointReplay(self.scenario, "r2_v2", ":memory:", self.cache, owners=self.owners)
        self.height, self.tip, self.block = 0, anchor(self.scenario, "r2_v2"), None
        self.balances = self.replay.engine.balances()
        self.community = getattr(self.replay, "community", None)
        if self.community is not None:
            engine = self.replay.engine
            self.activity = [w.last_owner_activity for w in engine.wallets.values()]
            self.next_vote_time = engine.seconds(payment.next_tick(engine.last, engine.unit))
        self.committed_economy = None
        self.cache_economy()
        self.staged = None
        self.first_transfers = {}
        self.incoming_heights = {}
        self.paid_requests = {}
        self.outgoing_heights = {}
        for height, root, raw in self.log.records():
            record = decode(raw)
            require(height == self.height + 1 and root == digest(record["body"]), "invalid local journal")
            self.check_source(record["body"], root, record["source_votes"])
            require(len(self.votes(root, record["votes"], record["body"])) >= 2, "missing voter quorum")
            if self.network_settlement and "system_message" not in record["body"]["input"]:
                messages = settlement.statements(self.network, record["body"], root)
                require(settlement.checked(record["settlement"], messages, self.voters), "missing settlement quorum")
            self.derive(record["body"], root)
            self.advance(record["body"], root)
        require(not self.height or self.balances == self.log.balances(), "local balances differ from replay")

    @staticmethod
    def request_key(intent):
        if "receiver_request" in intent:
            return (intent["destination"], intent["amount"], intent["receiver_request"])
        return None

    def check_request_available(self, intent):
        require(self.request_key(intent) not in self.paid_requests, "receiver request already paid")

    def derive(self, body, root):
        require(type(body["height"]) is int and body["height"] == self.height + 1 and body["prev"] == self.tip,
                "disconnected checkpoint")
        if self.native_proposals:
            require(body.get("profile") == settlement.NATIVE and isinstance(body.get("payload"), dict),
                    "expected network payment proposal")
            is_system = "system_message" in body["input"]
            if not is_system:
                self.check_request_available(body["input"]["external_payment"]["intent"])
            expected = self.replay.derive(body["input"]["system_message" if is_system else "external_payment"],
                                          payload=body["payload"], system=is_system, siblings=proposal.saved_siblings(body),
                                          late=body.get("q18_late", []))
            require(encode(expected) == encode(body) and self.replay.prev == root, "invalid network checkpoint")
            return
        if self.owners is not None:
            witness = body["input"]["external_payment"]
            expected_input = payment.block_input(witness, self.replay.engine.last, self.replay.engine.unit)
            require(encode(body["input"]) == encode(expected_input) and not body.get("siblings")
                    and body["payload"] is not None and not body["rejected"], "invalid direct payment block")
            req = self.authorize(witness)
            batch = decode(body["batch"]["value"])
            require(batch == [dict(request=req, signature=witness)], "payment differs from signed order")
        expected = self.replay.derive(body["height"], body["payload"], body.get("siblings", []),
                                      body["batch"], body["rejected"], block=body["input"])
        require(encode(expected) == encode(body) and self.replay.prev == root, "invalid v2 checkpoint")

    def advance(self, body, root):
        self.height, self.tip = body["height"], root
        if self.native_proposals:
            self.first_transfers = self.replay.first_transfers
            payment_order = body["input"].get("external_payment")
            if payment_order is not None:
                intent = payment_order["intent"]
                key = self.request_key(intent)
                if key is not None:
                    self.paid_requests[key] = self.height
                self.incoming_heights.setdefault(intent["destination"], []).append(self.height)
                self.outgoing_heights.setdefault(intent["source"], []).append(self.height)
        if body["payload"] is not None:
            self.block = body["payload"]["h"]
        self.balances = self.replay.engine.balances()
        self.community = getattr(self.replay, "community", None)
        if self.community is not None:
            engine = self.replay.engine
            self.activity = [w.last_owner_activity for w in engine.wallets.values()]
            self.next_vote_time = engine.seconds(payment.next_tick(engine.last, engine.unit))
        self.cache_economy()
        self.staged = None
        self.signal_notice()

    def cache_economy(self):
        if self.policy and self.policy.get("wallet_economy") == payment.WALLET_ECONOMY:
            self.committed_economy = economic.views(self.replay.engine, self.policy["owners"])
            self.economic_tree = economic.ProofTree(self.committed_economy)
            self.economic_accounts = {row["owner"]: row["account"] for row in self.committed_economy}

    def packet(self, height):
        require(type(height) is int and 0 < height < 2**63, "invalid height")
        db = self.log.db
        row = db.execute("SELECT body FROM commits WHERE height=?", (height,)).fetchone()
        if not row and self.network_settlement:
            row = db.execute("SELECT packet FROM settling WHERE height=?", (height,)).fetchone()
        if not row:
            row = db.execute("SELECT packet FROM own_vote WHERE height=?", (height,)).fetchone()
        return decode(row[0]) if row else None

    def remember_first(self, packet):
        vote, = packet["votes"]
        if vote.get("round") != 1:
            return
        height, member = vote["height"], vote["member"]
        db = self.log.db
        row = db.execute("SELECT packet FROM first_ballots WHERE height=? AND member=?",
                         (height, member)).fetchone()
        if row:
            require(decode(row[0])["votes"] == [vote], "conflicting first ballot from one voter")
        else:
            db.execute("INSERT INTO first_ballots VALUES(?,?,?)", (height, member, encode(packet)))

    def stage(self, body, root):
        if self.staged != root:
            if self.staged is not None:
                self.restore()
            try:
                self.derive(body, root)
                self.staged = root
            except Exception:
                self.restore()
                raise

    def persist_vote(self, body, source, split=None):
        if self.owners is None:
            own = dict(member=self.member, signature=signature(self.key, [VERSION, "vote", self.network, digest(body)]))
        else:
            own = rounds.ballot(self.key, self.member, self.network, body, split)
        packet = dict(body=body, source_votes=source, votes=[own])
        with self.log.db:
            self.remember_first(packet)
            self.log.db.execute("INSERT OR REPLACE INTO own_vote VALUES(?,?)", (body["height"], encode(packet)))
        return own

    def prepare_runoff(self):
        if self.owners is None or self.member not in self.voters:
            return
        height = self.height + 1
        pending = self.packet(height)
        if pending is None or "settlement" in pending or pending["votes"][0].get("round") == 2:
            return
        if "round" not in pending["votes"][0]:
            # Upgrade a durable pre-rounds first vote for exactly its original candidate.
            self.persist_vote(pending["body"], pending["source_votes"])
        rows = self.log.db.execute("SELECT packet FROM first_ballots WHERE height=? ORDER BY member",
                                   (height,)).fetchall()
        packets = [decode(row[0]) for row in rows]
        split = [packet["votes"][0] for packet in packets]
        for packet in packets:
            root = packet["votes"][0]["root"]
            majority = [vote for vote in split if vote["root"] == root]
            if len(majority) >= 2:
                self.receive(packet["body"], majority, packet["source_votes"])
                return
        if len(packets) < 3:
            return
        root = rounds.winner(split, self.voters, self.network, height, self.tip)
        chosen = next(p for p in packets if p["votes"][0]["root"] == root)
        self.check_source(chosen["body"], root, chosen["source_votes"])
        self.stage(chosen["body"], root)
        self.persist_vote(chosen["body"], chosen["source_votes"], split)

    def signal_notice(self):
        changed = self.notice_changed
        self.notice_changed = asyncio.Event()
        changed.set()

    def save_settlement(self, packet):
        with self.log.db:
            self.log.db.execute("INSERT OR REPLACE INTO settling VALUES(?,?)",
                                (packet["body"]["height"], encode(packet)))

        if len(packet["settlement"].get("hold", {})) >= 2:
            self.signal_notice()

    def settle(self, packet, pending, evidence, root):
        messages = settlement.statements(self.network, packet["body"], root)
        settlement.checked(evidence, messages, self.voters)
        saved = pending.get("settlement", {}) if pending else {}
        combined = settlement.merge(saved, evidence)
        packet["settlement"] = combined
        if not pending or pending.get("settlement") != combined:
            self.save_settlement(packet)
        if self.member in self.voters:
            before = encode(combined)
            settlement.attest_next(combined, messages, self.member, self.key)
            if encode(combined) != before:
                self.save_settlement(packet)
        return len(combined["credit"]) >= 2

    def receive(self, body, votes, source_votes, evidence=None, *, local=False):
        require(len(encode(body)) <= LIMIT - 8192, "checkpoint exceeds S05 frame limit")
        root = digest(body)
        self.check_source(body, root, source_votes)
        members = set() if local else self.votes(root, votes, body)
        if body["height"] <= self.height:
            row = self.log.db.execute("SELECT root FROM commits WHERE height=?", (body["height"],)).fetchone()
            require(row == (root,), "conflicting finalized checkpoint")
            return
        require(body["height"] == self.height + 1 and body["prev"] == self.tip, "missing predecessor")
        pending = self.packet(self.height + 1)
        number = votes[0].get("round", 1) if votes else 1
        selected = pending is not None and "settlement" in pending
        if selected:
            if len(members) < 2:
                return
            require(digest(pending["body"]) == root, "conflicting selected checkpoint")
        if evidence is not None:
            require(self.network_settlement and "system_message" not in body["input"] and len(members) >= 2, "unselected settlement evidence")
        prior = pending["votes"][0] if pending and not selected else None
        if prior and len(members) < 2 and number == 1:
            if prior.get("round") == 2 or digest(pending["body"]) != root:
                require(not local and self.owners is not None, "already voted for a different candidate")
                if prior.get("round") != 2:
                    with self.log.db:
                        self.remember_first(dict(body=body, votes=votes, source_votes=source_votes))
                return
        if self.member not in self.voters and len(members) < 2:
            return
        if number == 1 and prior and prior.get("round") == 2:
            raise ValueError("first-round quorum contradicts the saved split")
        if number == 2 and prior:
            split = votes[0]["split"]
            original = split[self.voters.index(self.member)]
            if prior.get("round") == 2:
                require(prior["split"] == split, "runoff disagrees with durable certificate")
            else:
                require(original["root"] == digest(pending["body"]), "split disagrees with durable first vote")
        self.stage(body, root)
        try:
            if len(members) < 2 and self.member not in members:
                if prior and prior.get("round", 1) == number:
                    own = prior
                else:
                    split = votes[0]["split"] if number == 2 else None
                    own = self.persist_vote(body, source_votes, split)
                votes = [*votes, own]
            if len(votes) >= 2:
                packet = dict(body=body, source_votes=source_votes, votes=sorted(votes, key=lambda v: v["member"]))
                if self.network_settlement and "system_message" not in body["input"]:
                    if not self.settle(packet, pending, {} if evidence is None else evidence, root):
                        return
                self.log.commit(packet, self.replay.engine.snapshot())
                self.advance(body, root)
                with self.log.db:
                    if self.late_q18:
                        self.log.db.execute("DELETE FROM mined_siblings WHERE height<?", (self.height,))
                    self.log.db.execute("DELETE FROM settling WHERE height<=?", (self.height,))
                    self.log.db.execute("DELETE FROM own_vote WHERE height<=?", (self.height,))
                    self.log.db.execute("DELETE FROM first_ballots WHERE height<=?", (self.height,))
        except Exception:
            self.restore()
            raise

    def authorize(self, witness):
        require(self.owners is not None, "direct payments are disabled on this network")
        source = witness["intent"]["source"]
        require(type(source) is int and source in self.owners, "unknown payment owner")
        return self.owners[source].check(witness)

    def check_source(self, body, root, proof):
        if self.owners is None:
            check_lab_finality(root, proof)
            return
        if "system_message" in body["input"]:
            require(self.community is not None, "WS06 disabled")
            intent = community.verify_message(body["input"]["system_message"], self.network, self.system, self.policy)
            require((intent["prev"], intent["height"]) == (body["prev"], body["height"]), "system anchor mismatch")
            verify(self.voters[intent["producer"]], [community.DOMAIN, "candidate", self.network, root], proof)
            return
        witness = body["input"]["external_payment"]
        self.authorize(witness)
        intent = witness["intent"]
        require(intent["prev"] == body["prev"] and intent["height"] == body["height"], "payment anchor mismatch")
        verify(self.voters[intent["producer"]], [payment.DOMAIN, "candidate", self.network, root], proof)

    def commission_exempt(self, sender):
        return self.policy.get("exit_commission") == payment.EXIT_COMMISSION and sender in self.community.opted_out

    def payment_accounts(self, first, second):
        owners = self.policy["owners"]
        require(first != second and owners.count(first) == owners.count(second) == 1,
                "unknown, identical or ambiguous payment owner")
        return owners.index(first), owners.index(second)

    def incoming_transfers(self, recipient, cursor, limit):
        return self.transfer_history(recipient, cursor, limit, outgoing=False)

    def transfer_history(self, owner, cursor, limit, *, outgoing):
        if outgoing:
            role, other_role, other_index = "sender", "recipient", "destination"
            index = self.outgoing_heights
        else:
            role, other_role, other_index = "recipient", "sender", "source"
            index = self.incoming_heights
        require(self.native_proposals, "network-v2 required")
        owners = self.policy["owners"]
        require(owners.count(owner) == 1, f"unknown or ambiguous {role}")
        require(type(limit) is int and 1 <= limit <= 100, "invalid history page size")
        after = 0
        if cursor is not None:
            require(type(cursor) is dict and cursor.get("network") == self.network
                    and cursor.get(role) == owner and other_role not in cursor, "foreign history cursor")
            after = cursor.get("height")
            require(type(after) is int and 0 <= after < 2**63, "invalid history height")
            require(after <= self.height, "reader behind history cursor")
            if after == 0:
                root = anchor(self.scenario, "r2_v2")
            else:
                root, = self.log.db.execute("SELECT root FROM commits WHERE height=?", (after,)).fetchone()
            require(cursor.get("checkpoint") == root, "history checkpoint mismatch")

        heights = index.get(owners.index(owner), [])
        start = bisect_right(heights, after)
        receipts = []
        for height in heights[start:start + limit]:
            body = self.packet(height)["body"]
            counterparty = body["input"]["external_payment"]["intent"][other_index]
            entry = payment.receipt(body, "finalized")
            entry[other_role] = owners[counterparty]
            receipts.append(entry)
        more = start + len(receipts) < len(heights)
        end = receipts[-1] if more else dict(height=self.height, checkpoint=self.tip)
        next_cursor = {role: owner, "network": self.network, "height": end["height"], "checkpoint": end["checkpoint"]}
        return {role: owner, "height": self.height, "checkpoint": self.tip, "receipts": receipts,
                "more": more, "cursor": next_cursor}

    def previous_receipt(self, witness):
        height = witness["intent"]["height"]
        packet = self.packet(height)
        if packet is None:
            return None
        body = packet["body"]
        if body["input"].get("external_payment", {}).get("intent") != witness["intent"]:
            require(height <= self.height, "another payment occupies this height")
            return dict(status="not-included", height=height, checkpoint=digest(body),
                        payment=digest([payment.DOMAIN, witness["intent"]]))
        return payment.receipt(body, "finalized" if height <= self.height else "pending")

    def held_payment(self):
        packet = self.packet(self.height + 1)
        if packet and len(packet.get("settlement", {}).get("hold", {})) >= 2:
            return payment.terms(packet["body"]["input"]["external_payment"]["intent"])
        return None

    def reserved(self):
        amounts = [0] * len(self.balances)
        r = self.held_payment()
        if r:
            amounts[r["source"]] = settlement.debit_amount(r)
        return amounts

    async def incoming_notice(self, request):
        require(request.get("network") == self.network and self.native_proposals, "wrong notice network")
        owner = request.get("owner")
        keys = self.policy["owners"]
        require(type(owner) is str and keys.count(owner) == 1, "unknown or ambiguous wallet owner")
        account = keys.index(owner)
        if "receiver_request" in request:
            require(self.policy.get("receiver_requests") == payment.RECEIVER_REQUESTS, "unsupported receiver request")
            nonce, amount = request["receiver_request"], request.get("amount")
            require(type(nonce) is str and len(nonce) == 32 and bytes.fromhex(nonce).hex() == nonce
                    and type(amount) is int and 0 < amount < 2**64, "invalid receiver request lookup")
            key = (account, amount, nonce)
            height = self.paid_requests.get(key)
            if height is not None:
                return dict(status="finalized", height=height, packet=self.packet(height), binding=self.binding)
            if self.held_payment():
                packet = self.packet(self.height + 1)
                if self.request_key(packet["body"]["input"]["external_payment"]["intent"]) == key:
                    return dict(status="held", height=self.height + 1, packet=packet, binding=self.binding)
            return dict(status="idle", height=self.height, packet=None, receiver_requests=payment.RECEIVER_REQUESTS)
        after = request.get("after", 0)
        require(type(after) is int and 0 <= after <= self.height, "invalid finalized cursor")
        wait_ms = request.get("wait_ms", 0)
        require(type(wait_ms) is int and 0 <= wait_ms <= 5000, "invalid notice wait")
        deadline = asyncio.get_running_loop().time() + wait_ms / 1000
        while True:
            changed = self.notice_changed
            heights = self.incoming_heights.get(account, ())
            pos = bisect_right(heights, after)
            if pos < len(heights):
                height = heights[pos]
                return dict(status="finalized", height=height, packet=self.packet(height), binding=self.binding)
            held = self.held_payment()
            if held and held["destination"] == account:
                return dict(status="held", height=self.height + 1, packet=self.packet(self.height + 1), binding=self.binding)
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                return dict(status="idle", height=self.height, packet=None)
            try:
                await asyncio.wait_for(changed.wait(), remaining)
            except TimeoutError:
                return dict(status="idle", height=self.height, packet=None)

    def wallet_balance(self, owner):
        require(self.native_proposals, "network-v2 required")
        keys = self.policy["owners"]
        require(type(owner) is str and keys.count(owner) == 1, "unknown or ambiguous wallet owner")
        account = keys.index(owner)
        confirmed = self.balances[account]
        held = self.held_payment()
        reserved = incoming = 0
        if held and held["source"] == account:
            reserved = settlement.debit_amount(held)
        if held and held["destination"] == account:
            incoming = settlement.credit_amount(held)
        capabilities = {"receiver_requests": payment.RECEIVER_REQUESTS} if self.policy.get("receiver_requests") else {}
        return dict(version=1, network=self.network, owner=owner, height=self.height, checkpoint=self.tip, **capabilities,
                    confirmed=confirmed, reserved=reserved, available=confirmed-reserved, pending_incoming=incoming)

    def remember_sibling(self, witness, entry):
        intent = witness["intent"]
        height = intent["height"]
        if height == self.height:
            if self.packet(height)["body"]["input"].get("external_payment") != witness:
                return
        elif height != self.height + 1 or intent["prev"] != self.tip:
            return
        with self.log.db:
            self.log.db.execute("INSERT OR IGNORE INTO mined_siblings VALUES(?,?,?,?)",
                                (height, digest(witness), entry["block"]["root"], encode(entry)))

    async def sibling_job(self, request):
        require(self.mine_siblings and self.policy.get("q18") == payment.Q18
                and request["network"] == self.network, "sibling production disabled")
        witness = request["payment"]
        order = self.authorize(witness)
        intent = witness["intent"]
        leader = self.voters[intent["producer"]]
        job = digest(witness)
        require(leader != self.member, "primary cannot claim a sibling")
        verify(leader, [payment.Q18, "job", self.network, job], request["authorization"])
        async with self.sibling_work:
            require(intent["prev"] == self.tip and intent["height"] == self.height + 1, "stale sibling job")
            check_commission_rate(order["bps"], self.commission_exempt(self.policy["owners"][order["source"]]))
            require(settlement.debit_amount(order) <= self.balances[order["source"]], "insufficient funds")
            if self.last_sibling and self.last_sibling[0] == job:
                return self.last_sibling[1]
            _, block = await asyncio.to_thread(proposal.prepare_mined_payment, self.scenario, self.owners,
                                               self.log.records(), witness, self.voters.index(self.member), self.pool_db)
            moved = self.tip != intent["prev"]
            if moved:
                require(self.late_q18 and self.height == intent["height"] and
                        self.packet(self.height)["body"]["input"].get("external_payment") == witness,
                        "sibling job expired while mining")
            reply = dict(block=block, signature=signature(self.key, proposal.sibling_message(witness, block)))
            if self.late_q18:
                self.remember_sibling(witness, reply)
            self.last_sibling = (job, reply)
            return reply

    async def request_sibling(self, witness):
        authorization = signature(self.key, [payment.Q18, "job", self.network, digest(witness)])
        try:
            member, entry = await call(self.q18_peer, self.network, "sibling-job",
                                       payment=witness, authorization=authorization)
            require(member in self.voters and member != self.member
                    and entry["block"]["root"] == self.voters.index(member), "unexpected sibling miner")
            verify(member, proposal.sibling_message(witness, entry["block"]), entry["signature"])
            if self.late_q18:
                self.remember_sibling(witness, entry)
            return [entry]
        except (OSError, EOFError, *INVALID) as exc:
            logging.info("No sibling for this checkpoint: %s", exc)
            return []

    async def collect_sibling(self, witness):
        task = asyncio.create_task(self.request_sibling(witness))
        self.sibling_requests.add(task)
        task.add_done_callback(self.sibling_requests.discard)
        try:
            # The first ballot has a deadline. An eligible reply can still be
            # journaled afterwards without changing that ballot or its receipt.
            return await asyncio.wait_for(asyncio.shield(task) if self.late_q18 else task, self.sibling_wait)
        except TimeoutError:
            return []

    def mined_offers(self, height, job):
        require(self.late_q18 and type(height) is int and 0 < height < 2**63 and
                isinstance(job, str) and len(job) == 64, "invalid late sibling query")
        rows = self.log.db.execute("SELECT entry FROM mined_siblings WHERE height=? AND job=? ORDER BY miner", (height, job))
        return [decode(raw) for raw, in rows]

    async def collect_late(self, rows):
        if not self.late_q18 or not rows:
            return []
        height, _, raw = rows[-1]
        previous = decode(raw)["body"]["input"].get("external_payment")
        if previous is None:
            return []
        job = digest(previous)
        offers = self.mined_offers(height, job)
        peers = set(self.static_peers)
        if self.q18_peer:
            peers.add(self.q18_peer)
        if self.peer_book:
            peers.update(addr for k in self.voters if k != self.member and (addr := self.peer_book.address(k)))

        async def fetch(addr):
            try:
                _, data = await call(addr, self.network, "q18-mined", height=height, job=job)
                entries = data["entries"]
                require(type(entries) is list and len(entries) <= 2, "invalid sibling inventory")
                return entries
            except (OSError, EOFError, *INVALID):
                return []
        for batch in await asyncio.gather(*(fetch(addr) for addr in peers)):
            offers.extend(batch)
        return offers

    async def build_payment(self, witness):
        rows = self.log.records()
        if not self.native_proposals:
            return await asyncio.to_thread(payment.build, self.scenario, self.owners, rows, witness)
        if not self.q18_peer:
            offers = await self.collect_late(rows)
            return await asyncio.to_thread(proposal.build, self.scenario, self.owners, rows, witness,
                                           pool_db=self.pool_db, offers=offers)
        # Mine independently against one committed prefix, before casting any ballot.
        (replay, primary), siblings, offers = await asyncio.gather(
            asyncio.to_thread(proposal.prepare_mined_payment, self.scenario, self.owners, rows,
                              witness, self.voters.index(self.member), self.pool_db),
            self.collect_sibling(witness), self.collect_late(rows))
        late = replay.choose_late(offers)
        try:
            return await asyncio.to_thread(replay.derive, witness, payload=primary, siblings=siblings, late=late)
        except INVALID:
            if not siblings:
                raise
            logging.warning("Rejected optional sibling; using verified primary", exc_info=True)
            return await asyncio.to_thread(proposal.build, self.scenario, self.owners, rows, witness, payload=primary, offers=offers)

    async def submit(self, request):
        require(request["network"] == self.network, "foreign network")
        witness = request["payment"]
        r = self.authorize(witness)
        intent = witness["intent"]
        async with self.submission:
            if self.network_settlement and intent["height"] == self.height + 1:
                reserved = self.reserved()[r["source"]]
                if reserved and self.packet(intent["height"])["body"]["input"]["external_payment"]["intent"] != intent:
                    require(settlement.debit_amount(r) <= self.balances[r["source"]] - reserved,
                            "insufficient available funds after reservation")
            prior = self.previous_receipt(witness)
            if prior:
                return prior
            self.check_request_available(intent)
            require(self.member == self.voters[intent["producer"]], "submit to the signed producer")
            require(intent["prev"] == self.tip and intent["height"] == self.height + 1, "stale payment anchor")
            check_commission_rate(r["bps"], self.commission_exempt(self.policy["owners"][r["source"]]))
            require(settlement.debit_amount(r) <= self.balances[r["source"]], "insufficient funds")
            body = await self.build_payment(witness)
            # Other peers can finalize while work is in progress.
            prior = self.previous_receipt(witness)
            if prior:
                return prior
            proof = signature(self.key, [payment.DOMAIN, "candidate", self.network, digest(body)])
            self.receive(body, [], proof, local=True)
            return self.previous_receipt(witness)

    def community_receipt(self, witness):
        height = witness["intent"]["height"]
        packet = self.packet(height)
        status = "unknown"
        if packet:
            same = packet["body"]["input"].get("system_message") == witness
            if same:
                status = "finalized" if height <= self.height else "pending"
            else:
                status = "not-included" if height <= self.height else "occupied"
        return dict(status=status, message=digest(witness), height=height)

    async def submit_community(self, request):
        require(self.community is not None and request["network"] == self.network, "WS06 disabled or foreign network")
        witness = request["message"]
        event = community.verify_message(witness, self.network, self.system, self.policy)
        async with self.submission:
            receipt = self.community_receipt(witness)
            if receipt["status"] != "unknown":
                return receipt
            require(self.member == self.voters[event["producer"]] and
                    (event["prev"], event["height"]) == (self.tip, self.height+1), "stale system quote")
            rows = self.log.records()
            offers = await self.collect_late(rows)
            body = await asyncio.to_thread(proposal.build, self.scenario, self.owners, rows, witness,
                                           system=True, pool_db=self.pool_db, offers=offers)
            receipt = self.community_receipt(witness)
            if receipt["status"] == "unknown":
                proof = signature(self.key, [community.DOMAIN, "candidate", self.network, digest(body)])
                self.receive(body, [], proof, local=True)
            return self.community_receipt(witness)

    def handle(self, request):
        require(request["network"] == self.network, "foreign network")
        op = request["op"]
        if op == "q18-mined":
            return dict(entries=self.mined_offers(request["height"], request["job"]))
        if op == "peer-exchange":
            require(self.peer_book is not None, "peer discovery disabled")
            self.peer_book.accept(request["contacts"])
            return list(self.peer_book.contacts.values())
        if op in ("community-info", "community-receipt"):
            require(self.community is not None, "WS06 disabled")
            keys = self.policy["owners"]
            if op == "community-receipt":
                witness = request["message"]
                community.verify_message(witness, self.network, self.system, self.policy)
                return self.community_receipt(witness)
            target, viewer = request["target"], request["viewer"]
            require(target in keys and viewer in keys, "unknown WS06 account")
            view = self.community.summary(target, viewer, request.get("version"))
            branch = community.proof(self.community, keys, target, request.get("version"))
            packet = self.packet(self.height) if self.height else None
            certificate = None if packet is None else dict(body=base64.b64encode(encode(packet["body"])).decode("ascii"), votes=packet["votes"])
            participates = viewer not in self.community.opted_out
            participation = {"participating": participates} if self.policy["community"] == "ws06-v2" else {}
            return dict(**participation, network=self.network, system=self.system, target=target, viewer=viewer,
                        binding=self.binding, proof=branch, certificate=certificate,
                        permissions=dict(data_vote=participates and community.recently_active(self.next_vote_time, self.activity[keys.index(viewer)]),
                                         trust_vote=participates and tuple(sorted((keys.index(target), keys.index(viewer)))) in self.first_transfers),
                        producer=self.voters.index(self.member) if self.member in self.voters else None,
                        prev=self.tip, height=self.height+1,
                        profile=view)
        if op == "wallet-balance":
            return self.wallet_balance(request["owner"])
        if op == "wallet-economy":
            require(self.committed_economy is not None, "wallet economy proof not enabled")
            owner = request["owner"]
            require(type(owner) is str and owner in self.economic_accounts, "unknown wallet owner")
            account = self.economic_accounts[owner]
            proof = self.economic_tree.proof(account)
            packet = self.packet(self.height) if self.height else None
            if packet:
                require(packet["body"]["economic_root"] == proof["root"], "economic view differs from checkpoint")
            return dict(version=1, network=self.network, height=self.height, checkpoint=self.tip,
                        binding=self.binding, view=self.committed_economy[account], proof=proof,
                        certificate=None if packet is None else base64.b64encode(encode(packet)).decode("ascii"))
        if op == "status":
            state = dict(height=self.height, checkpoint=self.tip, block=self.block, balances=self.balances)
            if self.network_settlement:
                held = self.reserved()
                state.update(reserved=held, available=[balance - hold for balance, hold in zip(self.balances, held)])
            return state
        if op == "community-final":
            packet = request["packet"]
            require("system_message" in packet["body"]["input"] and len(packet["votes"]) >= 2,
                    "finalized community block required")
            self.receive(packet["body"], packet["votes"], packet["source_votes"])
            return dict(height=self.height)
        if op == "relay-first":
            require(self.native_proposals and self.member in self.voters, "network-v2 voter required")
            packet = request["packet"]
            require(type(packet) is dict and set(packet) == {"body", "votes", "source_votes"},
                    "expected first ballot packet")
            votes = packet["votes"]
            require(type(votes) is list and len(votes) == 1 and type(votes[0]) is dict
                    and votes[0].get("round") == 1, "expected one first-round ballot")
            self.receive(packet["body"], votes, packet["source_votes"])
            return {}
        if op == "settle":
            require(self.network_settlement, "network settlement disabled")
            packet = request["packet"]
            require(len(packet["votes"]) >= 2, "missing checkpoint quorum")
            self.receive(packet["body"], packet["votes"], packet["source_votes"], packet["settlement"])
            return self.packet(packet["body"]["height"])
        if op == "payment-receipt":
            require(self.native_proposals, "network-v2 required")
            witness = request["payment"]
            self.authorize(witness)
            receipt = self.previous_receipt(witness)
            return receipt or dict(status="unknown", height=witness["intent"]["height"],
                                   payment=digest([payment.DOMAIN, witness["intent"]]))
        if op == "incoming-transfers":
            return self.incoming_transfers(request["recipient"], request.get("cursor"), request.get("limit", 25))
        if op == "outgoing-transfers":
            return self.transfer_history(request["sender"], request.get("cursor"), request.get("limit", 25), outgoing=True)
        if op == "prior-transfer":
            require(self.native_proposals, "network-v2 required")
            accounts = self.payment_accounts(request["first"], request["second"])
            transfer = self.first_transfers.get(tuple(sorted(accounts)))
            return dict(height=self.height, checkpoint=self.tip, transfer=transfer)
        if op == "wallet-quote":
            require(self.native_proposals and self.member in self.voters, "network-v2 producer required")
            sender, recipient = request["sender"], request["recipient"]
            source, destination = self.payment_accounts(sender, recipient)
            amount = request["amount"]
            require(type(amount) is int and 0 < amount < 2**64, "invalid payment amount")
            quote = self.handle(dict(network=self.network, op="payment-info"))
            exempt = self.commission_exempt(sender)
            bps = request.get("bps", 0 if exempt else 50)
            require(type(bps) is int, "invalid commission rate")
            check_commission_rate(bps, exempt)
            feature = self.policy.get("wallet_economy") == payment.WALLET_ECONOMY
            require(bps != 25 or feature, "discount commission not enabled")
            quote.update(sender=sender, recipient=recipient, source=source, destination=destination,
                         amount=amount, bps=bps)
            if feature:
                quote["commission_rates"] = {"discount": None if exempt else 25,
                                             "normal": 0 if exempt else 50,
                                             "custom_max": None if exempt else 10000}
            if "levy_split" in request:
                require(self.policy.get("shared_levy") == payment.SHARED_LEVY == request["levy_split"]
                        and bps == 50, "shared levy disabled or invalid terms")
                quote["levy_split"] = payment.SHARED_LEVY
            order = payment.terms(quote)
            commission = order["fee"]
            total = settlement.debit_amount(order)
            if "recipient_fee" in order:
                quote.update(sender_levy=commission-order["recipient_fee"], recipient_levy=order["recipient_fee"],
                             credit=settlement.credit_amount(order))
            require(total <= self.balances[source] - self.reserved()[source], "insufficient available funds")
            return dict(quote, commission=commission, debit=total)
        if op == "route-probe":
            now = time.monotonic()
            require(now - self.last_route_probe >= .25, "route probe rate limit")
            self.last_route_probe = now
            neighbours = [dict(member=k, rtt_us=rtt, age_ms=int((now-at)*1000))
                          for k, (at, rtt) in self.neighbour_samples.items()
                          if now-at <= 2 and k != self.member]
            return dict(network=self.network, member=self.member, height=self.height,
                        checkpoint=self.tip, active_other=max(0, self.active_connections-1),
                        neighbours=neighbours)
        if op == "payment-info":
            require(self.policy is not None and self.member in self.voters, "no direct payment producer here")
            return dict(network=self.network, height=self.height + 1, prev=self.tip,
                        producer=self.voters.index(self.member), ops=self.policy["ops"])
        if op == "get-first":
            height, slot = request["height"], request["slot"]
            require(type(height) is int and 0 < height < 2**63 and type(slot) is int and 0 <= slot < 3,
                    "invalid first ballot request")
            verify(request["requester"], [VERSION, op, self.network, request["nonce"], height, slot],
                   request["signature"])
            packet = self.packet(height)
            if packet and "settlement" not in packet and height > self.height and packet["votes"][0].get("round") == 1:
                row = self.log.db.execute("SELECT packet FROM first_ballots WHERE height=? AND member=?",
                                          (height, self.voters[slot])).fetchone()
                if row:
                    return decode(row[0])
            return packet
        if op == "get":
            verify(request["requester"], [VERSION, "get", self.network, request["nonce"], request["height"]],
                   request["signature"])
            return self.packet(request["height"])
        if op == "offer":
            require(self.owners is None, "this network requires owner-signed payments")
            require(self.member in self.voters, "only configured voters propose")
            record = request["record"]
            body = record["body"]
            verify(self.member, [VERSION, "offer", self.network, digest(record)], request["signature"])
            self.receive(body, [], record["votes"], local=True)
            return self.handle(dict(network=self.network, op="status"))
        raise ValueError("unknown request")


def endpoint(value):
    host, sep, port = value.rpartition(":")
    if not sep or not host or not port.isdecimal() or not 0 <= int(port) <= 65535:
        raise argparse.ArgumentTypeError("expected HOST:PORT")
    return host, int(port)


async def close_writer(writer):
    writer.close()
    try:
        await writer.wait_closed()
    except OSError:
        pass


async def call(address, network, op, *, requester=None, expected_member=None, **args):
    nonce = secrets.token_hex(16)
    request = dict(network=network, nonce=nonce, op=op, **args)
    if requester is not None:
        message = [VERSION, op, network, nonce, args["height"]]
        if op == "get-first":
            message.append(args["slot"])
        request.update(requester=public(requester), signature=signature(requester, message))
    async with asyncio.timeout(120 if op in ("submit", "community-submit", "sibling-job") else 8):
        reader, writer = await asyncio.open_connection(*address, limit=LIMIT)
        try:
            writer.write(encode(request) + b"\n")
            await writer.drain()
            reply = decode(await reader.readline())
            if "error" in reply:
                raise ValueError(reply["error"])
            require(expected_member is None or reply["member"] == expected_member, "unexpected peer identity")
            data = reply["data"]
            verify(reply["member"], [VERSION, "reply", digest(request), digest(data)], reply["signature"])
            return reply["member"], data
        finally:
            await close_writer(writer)


async def serve(node, listen, peers, *, discover=False, advertise=None):
    node.static_peers = tuple(peers)

    async def connected(reader, writer):
        node.active_connections += 1
        try:
            async with asyncio.timeout(120):
                try:
                    request = decode(await asyncio.wait_for(reader.readline(), timeout=8))
                    if request["op"] == "incoming-notice":
                        data = await node.incoming_notice(request)
                    elif request["op"] == "community-submit":
                        data = await node.submit_community(request)
                    elif request["op"] == "sibling-job":
                        data = await node.sibling_job(request)
                    elif request["op"] == "submit":
                        data = await node.submit(request)
                    else:
                        data = node.handle(request)
                    msg = [VERSION, "reply", digest(request), digest(data)]
                    reply = dict(member=node.member, data=data, signature=signature(node.key, msg))
                except INVALID as exc:
                    reply = dict(error=str(exc))
                writer.write(encode(reply) + b"\n")
                await writer.drain()
        except (TimeoutError, OSError):
            pass
        finally:
            node.active_connections -= 1
            await close_writer(writer)

    async def exchange(address, expected):
        try:
            _, records = await call(address, node.network, "peer-exchange", expected_member=expected,
                                    contacts=list(node.peer_book.contacts.values()))
            node.peer_book.accept(records)
        except (OSError, *INVALID) as exc:
            logging.debug("peer exchange %s: %s", address, exc)

    async def discover_peers():
        while True:
            targets = dict.fromkeys(peers)
            for member in node.voters:
                address = node.peer_book.address(member)
                if member != node.member and address:
                    targets[address] = member
            await asyncio.gather(*(exchange(address, expected) for address, expected in targets.items()))
            await asyncio.sleep(1)

    async def follow(address=None, member=None):
        turn = 0
        while True:
            try:
                if member is not None:
                    address = node.peer_book.address(member)
                    if address is None:
                        await asyncio.sleep(.2)
                        continue
                height = node.height + 1
                node.prepare_runoff()
                query = {}
                op = "get"
                if turn and node.log.db.execute("SELECT count(*) FROM first_ballots WHERE height=?",
                                                (height,)).fetchone()[0] >= 2:
                    op, query = "get-first", {"slot": turn - 1}
                turn = (turn + 1) % 4
                started = time.monotonic()
                peer, packet = await call(address, node.network, op, expected_member=member,
                                          requester=node.key, height=height, **query)
                if peer in node.voters:
                    now = time.monotonic()
                    node.neighbour_samples[peer] = (now, round((now-started)*1e6))
                if packet and node.height < height:
                    require(packet["body"]["height"] == height, "wrong response height")
                    node.receive(packet["body"], packet["votes"], packet["source_votes"], packet.get("settlement"))
                if node.network_settlement:
                    send_height = height
                    # A peer accepting only inbound connections cannot pull a final certificate
                    # that reached us on another link. Repair its first gap using the signed tip.
                    if not packet and node.height and turn == 0:
                        _, state = await call(address, node.network, "status", expected_member=member)
                        peer_height = state["height"]
                        require(type(peer_height) is int and 0 <= peer_height < 2**63, "invalid peer height")
                        send_height = min(height, peer_height + 1)
                    ours = node.packet(send_height)
                    if ours and "system_message" in ours["body"]["input"] and send_height <= node.height and len((packet or {}).get("votes", [])) < 2:
                        await call(address, node.network, "community-final", packet=ours, expected_member=member)
                    elif ours and "settlement" in ours and (packet or {}).get("settlement") != ours["settlement"]:
                        _, reply = await call(address, node.network, "settle", packet=ours, expected_member=member)
                        if node.height < send_height:
                            require(reply["body"]["height"] == send_height, "wrong settlement height")
                            node.receive(reply["body"], reply["votes"], reply["source_votes"], reply["settlement"])
                    elif (node.native_proposals and peer in node.voters and op == "get" and packet is None
                          and send_height == height and ours and "settlement" not in ours
                          and ours["votes"][0].get("round") == 1):
                        # The peer cannot pull our first ballot on an inbound-only connection.
                        await call(address, node.network, "relay-first", packet=ours, expected_member=member)
                if node.height >= height:
                    continue
            except (OSError, *INVALID) as exc:
                logging.debug("peer %s: %s", address, exc)
            await asyncio.sleep(.2)

    node.prepare_runoff()
    server = await asyncio.start_server(connected, *listen, limit=LIMIT)
    async with server, asyncio.TaskGroup() as group:
        host, port = server.sockets[0].getsockname()[:2]
        saved = node.log.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='voter_contacts'").fetchone()
        if discover or advertise or saved:
            node.peer_book = PeerBook(node)
            if node.member in node.voters:
                node.peer_book.publish(node.member, node.key, advertise or (host, port))
            group.create_task(discover_peers())
            for member in node.voters:
                if member != node.member:
                    group.create_task(follow(member=member))
        else:
            for peer in peers:
                group.create_task(follow(peer))
        print(json.dumps(dict(node=node.member, network=node.network, port=port)), flush=True)
        await server.serve_forever()


def main(argv=None):
    if not __debug__:
        raise RuntimeError("v2 verification requires normal Python mode")
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    init = sub.add_parser("key", help="initialize or print this node's public identity")
    init.add_argument("--dir", type=Path, required=True)
    start = sub.add_parser("serve")
    start.add_argument("--dir", type=Path, required=True)
    start.add_argument("--config", type=Path, required=True)
    start.add_argument("--listen", type=endpoint, default=("127.0.0.1", 0))
    start.add_argument("--peer", type=endpoint, action="append", default=[])
    start.add_argument("--pool-db", type=Path, help="Q19 local pool database for this network-v2 producer")
    start.add_argument("--q18-peer", type=endpoint, help="ask this independent miner for work on the same payment before voting")
    start.add_argument("--q18-wait-ms", type=int, default=8000, help="first-ballot wait for optional sibling work (1–8000 ms)")
    start.add_argument("--mine-siblings", action="store_true", help="mine authenticated sibling jobs on a Q18 network")
    start.add_argument("--discover", action="store_true", help="enable and remember signed voter discovery")
    start.add_argument("--advertise", type=endpoint, help="reachable numeric IP:PORT for this discovery voter")
    sign = sub.add_parser("sign-payment", help="sign the producer quote offline using a raw Ed25519 seed file")
    sign.add_argument("--key", type=Path, required=True)
    sign.add_argument("--quote", type=Path, required=True)
    for field in ("source", "destination", "amount"):
        sign.add_argument("--" + field, type=int, required=True)
    sign.add_argument("--bps", type=int, default=50)
    for name in ("request-shared", "approve-shared"):
        action = sub.add_parser(name, help="offline recipient request or sender approval")
        action.add_argument("--key", type=Path, required=True)
        action.add_argument("--input", type=Path, required=True)
        action.add_argument("--network", required=True)
        action.add_argument("--counterparty", required=True, help="expected other owner public key")
        action.add_argument("--amount", type=int, required=True, help="gross amount in atoms")
        action.add_argument("--ops", type=int, required=True, help="approved operating fee in atoms")
    for action in ("status", "wallet-quote", "incoming-notice", "wallet-balance", "wallet-economy", "offer", "payment-info", "submit", "prior-transfer", "incoming-transfers", "outgoing-transfers"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--connect", type=endpoint, required=True)
        cmd.add_argument("--network", required=True)
        if action in ("incoming-notice", "wallet-balance", "wallet-economy"):
            cmd.add_argument("--owner", required=True, help="registered wallet public key")
        if action == "wallet-quote":
            cmd.add_argument("--sender", required=True)
            cmd.add_argument("--recipient", required=True)
            cmd.add_argument("--amount", type=int, required=True)
            cmd.add_argument("--shared", action="store_true")
            cmd.add_argument("--bps", type=int, help="community levy in basis points (25 for a discounted transfer)")
            cmd.add_argument("--node-key", required=True)
        if action == "incoming-notice":
            cmd.add_argument("--after", type=int, default=0)
            cmd.add_argument("--wait-ms", type=int, default=0)
        if action == "prior-transfer":
            cmd.add_argument("--first", required=True, help="first registered owner public key")
            cmd.add_argument("--second", required=True, help="second registered owner public key")
        if action in ("incoming-transfers", "outgoing-transfers"):
            role = "sender" if action == "outgoing-transfers" else "recipient"
            cmd.add_argument("--" + role, required=True, help=f"registered {role} public key")
            cmd.add_argument("--cursor", type=Path, help="JSON cursor from the preceding response")
            cmd.add_argument("--limit", type=int, default=25)
        if action in ("incoming-notice", "wallet-balance", "wallet-economy", "prior-transfer", "incoming-transfers", "outgoing-transfers"):
            cmd.add_argument("--node-key", help="expected responding node public key")
        if action == "offer":
            cmd.add_argument("--dir", type=Path, required=True)
            cmd.add_argument("record", type=Path)
        if action == "submit":
            cmd.add_argument("payment", type=Path)
    args = cli.parse_args(argv)
    if args.action == "key":
        print(public(local_key(args.dir)))
    elif args.action in ("request-shared", "approve-shared"):
        raw = decode(args.input.read_bytes())
        key = Ed25519PrivateKey.from_private_bytes(args.key.read_bytes())
        recipient = args.action == "request-shared"
        if recipient:
            intent = {k: raw[k] for k in payment.FIELDS - {"nonce"}}
            intent.update(source_key=raw["sender"], destination_key=raw["recipient"],
                          levy_split=raw["levy_split"], nonce=secrets.token_hex(16))
        else:
            require(set(raw) == {"intent", "recipient_sig"}, "invalid shared request")
            intent = raw["intent"]
        require(set(intent) == payment.FIELDS | {"source_key", "destination_key", "levy_split"}
                and intent["levy_split"] == payment.SHARED_LEVY and intent["bps"] == 50
                and (intent["network"], intent["amount"], intent["ops"]) == (args.network, args.amount, args.ops)
                and intent["source_key"] == (args.counterparty if recipient else public(key))
                and intent["destination_key"] == (public(key) if recipient else args.counterparty)
                and intent["source_key"] != intent["destination_key"], "shared request terms differ")
        approval = [payment.SHARED_LEVY, "recipient", intent]
        if recipient:
            result = dict(intent=intent, recipient_sig=signature(key, approval))
        else:
            verify(intent["destination_key"], approval, raw["recipient_sig"])
            result = dict(raw, sig=signature(key, [payment.DOMAIN, intent]))
        print(encode(result).decode())
    elif args.action == "sign-payment":
        quote = decode(args.quote.read_bytes())
        require("levy_split" not in quote, "use the shared payment approval commands")
        intent = {k: quote[k] for k in ("network", "height", "prev", "ops", "producer")}
        intent.update(source=args.source, destination=args.destination, amount=args.amount,
                      bps=args.bps, nonce=secrets.token_hex(16))
        key = Ed25519PrivateKey.from_private_bytes(args.key.read_bytes())
        print(encode(dict(intent=intent, sig=signature(key, [payment.DOMAIN, intent]))).decode())
    elif args.action == "serve":
        with ExitStack() as stack:
            node = Node(args.dir, args.config, stack)
            if args.mine_siblings or args.q18_peer:
                require(node.native_proposals and node.policy.get("q18") == payment.Q18 and node.member in node.voters,
                        "sibling mining requires a configured Q18 voter")
            require(1 <= args.q18_wait_ms <= 8000, "Q18 wait must be 1..8000 ms")
            node.sibling_wait = args.q18_wait_ms / 1000
            node.mine_siblings, node.q18_peer = args.mine_siblings, args.q18_peer
            node.pool_db = args.pool_db
            if node.pool_db:
                require(node.native_proposals and node.member in node.voters,
                        "S05 pool production requires a network-v2 voter")
            elif node.native_proposals and node.member in node.voters:
                node.pool_db = os.environ.get("UCSN_Q19_POOL_DB")
            asyncio.run(serve(node, args.listen, args.peer,
                              discover=args.discover, advertise=args.advertise))
    else:
        fields = {}
        if args.action in ("incoming-notice", "wallet-balance", "wallet-economy"):
            fields["owner"] = args.owner
        if args.action == "wallet-quote":
            fields.update(sender=args.sender, recipient=args.recipient, amount=args.amount)
            if args.bps is not None:
                fields["bps"] = args.bps
            if args.shared:
                fields["levy_split"] = payment.SHARED_LEVY
        if args.action == "incoming-notice":
            fields.update(after=args.after, wait_ms=args.wait_ms)
        if args.action == "prior-transfer":
            fields.update(first=args.first, second=args.second)
        if args.action in ("incoming-transfers", "outgoing-transfers"):
            role = "sender" if args.action == "outgoing-transfers" else "recipient"
            fields = {role: getattr(args, role), "limit": args.limit}
            if args.cursor:
                fields["cursor"] = decode(args.cursor.read_bytes())
        if args.action == "submit":
            fields["payment"] = decode(args.payment.read_bytes())
        if args.action == "offer":
            record = decode(args.record.read_bytes())
            key = local_key(args.dir)
            fields = dict(record=record, signature=signature(key, [VERSION, "offer", args.network, digest(record)]))
        member, data = asyncio.run(call(args.connect, args.network, args.action, **fields))
        if args.action in ("wallet-quote", "incoming-notice", "wallet-balance", "wallet-economy", "prior-transfer", "incoming-transfers", "outgoing-transfers") and args.node_key:
            require(member == args.node_key, "unexpected responding node")
        if args.action == "incoming-notice":
            check_incoming_notice(data, args.network, args.owner, args.after)
        if args.action == "wallet-economy":
            data["verification"] = check_wallet_economy(data, args.network, args.owner)
        print(json.dumps(dict(node=member, **data)))
