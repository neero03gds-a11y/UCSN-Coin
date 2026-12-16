"""Opt-in S01 laboratory settlement. The durable HOLD is the intent for both jobs."""
import sqlite3
from contextlib import closing, ExitStack
from functools import partial

from checkpoint import quorum, validate_transfers
from h3_wallet_replica import digest
from model import require
from network import (Protocol, POLL, USER, SYSTEM, old, i1, batch, encode,
                     decode, request_ref, decision_ref)
from h3_l2_replica import valid_wire, verify_certificate
from h3_transfer_proofs import ProofVerifier
from notice_transport import paths, transmit, receipt_ack, authentic


def lock_run(stack, folder, scenario, variant):
    folder.mkdir(parents=True, exist_ok=True)
    db = stack.enter_context(closing(sqlite3.connect(folder / "run.db", timeout=0)))
    db.execute("CREATE TABLE IF NOT EXISTS identity(id INTEGER PRIMARY KEY, value BLOB NOT NULL)")
    identity = encode(["S01-payments-v2", scenario, variant])
    with db:
        db.execute("INSERT OR IGNORE INTO identity VALUES(1,?)", (identity,))
    db.execute("BEGIN IMMEDIATE")  # Single simulation writer until all replica stores close.
    require(db.execute("SELECT value FROM identity WHERE id=1").fetchone() == (identity,),
            "notice state belongs to another scenario or variant")


def verified_hold_request(packet, recipient, epoch, parent, root, runtime):
    """Use only the received witnesses, a trusted preceding order root and lab roster."""
    try:
        order, hold = packet["batch"], packet["hold"]
        # The quorum's signed batch authorizes the ordered request and its fee terms.
        verifier = ProofVerifier(runtime.roster, old.KEYS, runtime.owners, lambda _: True)
        verify = lambda body: verifier.request(encode(body))
        if (order["epoch"] != epoch or order["prev"] != parent or
                not batch.verify_cert(order, old.MEMBERS, old.KEYS, verify, epochs=runtime.epochs) or
                batch.batch_root(parent, epoch, order["value"], verify) != root):
            return None
        command = hold["command"]
        if command["kind"] != "hold" or not verify_certificate(hold, runtime.roster[hold["wallet"]], old.KEYS):
            return None
        for body in decode(order["value"]):
            request = verify(body)
            if (request["destination"] == recipient and command["proof"] == request_ref(request)
                    and verifier.source_match(command, request)):
                return request
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        pass
    return None


def verify_notice(packet, recipient, epoch, parent, root, runtime):
    if verified_hold_request(packet, recipient, epoch, parent, root, runtime) is not None:
        return decision_ref(packet["hold"])
    return None


def recipient_payments(receipts, checkpoint_db, recipient, epoch, parent, root, runtime):
    """Snapshot for a wallet reading a trusted batch; consuming it never mutates balances."""
    payments = {entry["hold"]: entry for entry in confirmed_credits(checkpoint_db, recipient, root=root)}
    if receipts is None or receipts.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='receipts'").fetchone() is None:
        return list(payments.values())
    for ref, raw in receipts.execute("SELECT hold, packet FROM receipts WHERE root=? ORDER BY rowid", (root,)):
        if ref in payments:
            continue
        packet = decode(raw)
        request = verified_hold_request(packet, recipient, epoch, parent, root, runtime)
        if request is not None and decision_ref(packet["hold"]) == ref:
            payments[ref] = dict(status="guaranteed_pending", tx=request["tx"], amount=request["amount"],
                                 recipient=recipient, root=root, hold=ref)
    return list(payments.values())


def final_credit(db, root, ref, recipient):
    """Return a quorum-attested posting for a reconnecting recipient."""
    row = db.execute("SELECT c.record FROM final_credits f JOIN final_blocks c ON c.hash=f.block "
                     "WHERE f.root=? AND f.hold=? AND f.recipient=?", (root, ref, recipient)).fetchone()
    if row is None:
        return None
    record = decode(row[0])
    body = record["body"]
    quorum(digest(body), record["votes"])
    cert = body["batch"]
    # The checkpoint attests the batch and the block containing this proof.
    ids = [request_ref(item["request"]) for item in decode(cert["value"])]
    require(digest([batch.DOMAIN, cert["prev"], cert["epoch"], ids]) == root, "wrong final batch")
    for tx, proof in zip(body["payload"]["tx"], body["payload"]["proofs"], strict=True):
        request = proof["request"]["request"]
        if (decision_ref(proof["hold"]) == ref and request["destination"] == recipient
                and request["tx"] == tx and proof["credit"]["command"]["kind"] == "credit"):
            return record
    raise ValueError("final checkpoint does not contain requested credit")


def confirmed_credits(db, recipient, *, root=None):
    """Reconnect using only a wallet ID, including when its hold notice never arrived."""
    require(type(recipient) is int and recipient >= 0, "invalid recipient")
    query = "SELECT root,hold FROM final_credits WHERE recipient=?"
    args = (recipient,)
    if root is not None:
        query += " AND root=?"
        args += (root,)
    for root, ref in db.execute(query + " ORDER BY rowid", args):
        record = final_credit(db, root, ref, recipient)
        for proof in record["body"]["payload"]["proofs"]:
            if decision_ref(proof["hold"]) == ref:
                request = proof["request"]["request"]
                yield dict(status="credited", tx=request["tx"], amount=request["amount"],
                           recipient=recipient, root=root, hold=ref, checkpoint=record)
                break


class NoticeActor(i1.Local):
    def __init__(self, node, directory, protocol):
        super().__init__(node, directory, protocol.runtime, protocol.window_balances)
        self.protocol = protocol
        self.scheduled = set()
        self.reopened = True

    def launch(self, cert):
        ref = decision_ref(cert)
        if ref in self.scheduled:
            return []
        require(self.v.valid_decision(cert), "invalid stored hold")
        self.scheduled.add(ref)
        self.protocol.queue_notice(self, cert)
        # planned() resolves the dependency from this replica's persistent state.
        choice = self.planned()
        if choice is None:
            return []
        wallet, cmd = choice
        if cmd["kind"] != "debit" or cmd["proof"] != ref:
            return []
        replica = self.wallets[wallet]
        slot = replica.state()["height"] + 1
        if str(slot) in replica.load()["rounds"]:
            return []
        self.stats["starts"] += 1
        messages = replica.start(cmd)
        self.protocol.after_launch(self)
        return messages

    def process(self, message):
        replies = super().process(message)
        if message["kind"] == "wallet_cert":
            cert = message["cert"]
        elif message["kind"] == "resp" and message["phase"] == "B":
            cert = self.wallets[message["wallet"]].certificate(message["slot"])
        else:
            return replies
        if cert and cert["command"]["kind"] == "hold":
            replies += self.launch(cert)
        return replies

    def tick(self):
        replies = []
        if self.reopened:
            self.reopened = False
            for wallet in self.wallets.values():
                state = wallet.load()
                slot = state["state"]["height"] + 1
                pending = state["rounds"].get(str(slot))
                if pending and not pending["decided"]:
                    replies += wallet.broadcast(slot, pending)
                    wallet.save(state)
                for n in range(1, slot):
                    cert = wallet.certificate(n)
                    if cert["command"]["kind"] == "hold":
                        replies += self.launch(cert)
        return replies + super().tick()


class NoticeProtocol(Protocol):
    def __init__(self, stack, *args, settlement_path):
        super().__init__(stack, *args, settlement_path=settlement_path)
        self.returning = None
        self.receipt_path = settlement_path
        self.pending_notices = {}
        self.ack_logs = {}
        for node in old.MEMBERS:
            db = stack.enter_context(closing(sqlite3.connect(settlement_path / f"acks{node}.db")))
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS acks(root TEXT, hold TEXT, ack BLOB NOT NULL,"
                       " PRIMARY KEY(root,hold))")
            db.executescript("CREATE TABLE IF NOT EXISTS final_blocks(hash TEXT PRIMARY KEY, record BLOB);"
                             "CREATE TABLE IF NOT EXISTS final_credits(root TEXT, hold TEXT, recipient INTEGER,"
                             "block TEXT NOT NULL, PRIMARY KEY(root,hold));")
            self.ack_logs[node] = db

    def remember_final_credit(self, record):
        body = record["body"]
        if body["payload"] is None:
            return
        block_hash = digest(body)
        quorum(block_hash, record["votes"])
        raw = encode(record)
        for db in self.ack_logs.values():
            with db:
                db.execute("INSERT OR IGNORE INTO final_blocks VALUES(?,?)", (block_hash, raw))
                for proof in body["payload"]["proofs"]:
                    ref = decision_ref(proof["hold"])
                    dest = proof["request"]["request"]["destination"]
                    db.execute("INSERT OR IGNORE INTO final_credits VALUES(?,?,?,?)",
                               (self.root, ref, dest, block_hash))

    def repair_partial_order(self, epoch, requests, states):
        """Reannounce a quorum order, including after a paired financial start."""
        key = str(epoch)
        saved = {n: s["certs"][key] for n, s in states.items() if key in s["certs"]}
        require(0 < len(saved) < len(states), "expected partial order")
        ids = sorted(map(request_ref, requests.values()))
        previous = sorted(request_ref(r) for tx, r in self.requests.items() if tx not in requests)
        # One durable copy is useful only if it already contains a full signed quorum.
        # Check every source and recipient before transmitting anything.
        for cert in saved.values():
            require(batch.verify_cert(cert, old.MEMBERS, old.KEYS, self.verify)
                    and cert["prev"] == self.root and cert["epoch"] == epoch
                    and batch.batch_ids(cert["value"], self.verify) == ids,
                    "invalid saved order or membership")
        require(len({c["value"] for c in saved.values()}) == 1, "conflicting saved orders")
        value = next(iter(saved.values()))["value"]
        pending = dict(zip(ids, decode(value), strict=True))
        root = batch.batch_root(self.root, epoch, value, self.verify)
        returning = self.partition_peer(epoch, root, saved)
        require(returning is not None or not (self.path / f"window{epoch}").exists(),
                "unexpected partial order with open wallets")
        gaps = {}
        for n, state in states.items():
            complete = n in saved
            height = epoch if complete else epoch - 1
            local = state["pending"]
            if not complete and encode(local) != encode(pending):
                # A peer isolated before voting may never have seen the full batch.
                # A peer with voting history must still have its complete proposal.
                require(key not in state["rounds"] and not state["deferred"]
                        and set(local) < set(pending)
                        and all(encode(body) == encode(pending[ref]) for ref, body in local.items()),
                        "invalid returning admission")
                gaps[n] = sorted(set(pending) - set(local))
            require(state["epoch"] == height and state["root"] == (root if complete else self.root)
                    and set(state["certs"]) == {str(k) for k in range(1, height + 1)}
                    and sorted(state["done"]) == (sorted(previous + ids) if complete else previous)
                    and (not complete or local == {}), "inconsistent order store")
        if gaps:
            # Relay only owner-signed originals contained in the verified decision.
            # Finish normal ingestion on every returning peer before certificate replay.
            for src in saved:
                for dst, missing in gaps.items():
                    messages = [self.replicas[src].packet(dst, "request", body=pending[ref])
                                for ref in missing]
                    self.dispatch(self.replicas, messages)
            self.mesh.drain()
            for n in gaps:
                require(self.replicas[n].load() == dict(states[n], pending=pending),
                        "incomplete returning admission")
            self.mesh.stats["returning_requests"] += sum(map(len, gaps.values()))
        for n, cert in saved.items():
            self.dispatch(self.replicas, self.replicas[n].all("cert", cert=cert))
        self.mesh.drain()
        for node in self.replicas.values():
            state = node.load()
            require(state["epoch"] == epoch and state["root"] == root
                    and not state["pending"] and sorted(state["done"]) == sorted(previous + ids),
                    "order recovery incomplete")
        self.mesh.stats["order_reannouncements"] += len(saved)
        self.mesh.stats["order_copies_restored"] += len(states) - len(saved)

    def mark_submission(self, epoch):
        # A lab restart must not act as a fresh client if all packets were in flight.
        # This marker is neither evidence of admission nor an authorization to pay.
        (self.path / f"submitted-{epoch}").touch()

    def recover_admission(self, epoch, requests, states):
        """Restore incomplete queues without modifying an existing proposal."""
        require(set(states) == set(self.replicas), "missing admission store")
        require(self.relay_admission(epoch, requests, states, self.replicas),
                "missing original signed request")
        return {n: node.load() for n, node in self.replicas.items()}

    def relay_admission(self, epoch, requests, states, nodes):
        """Exchange originals only within the reachable group. False means wait."""
        key = str(epoch)
        expected = set(map(request_ref, requests.values()))
        previous = sorted(request_ref(r) for tx, r in self.requests.items() if tx not in requests)
        require(0 < len(expected) == len(requests) <= batch.CAP
                and not (self.path / f"window{epoch}").exists()
                and set(states) == set(nodes), "unexpected admission window")
        # A second interruption may leave full proposals on the connected side
        # and a partial queue on a peer that has not voted. Never change a proposal.
        started = {n: s for n, s in states.items() if key in s["rounds"]}
        if started:
            require(set(nodes) == set(self.replicas)
                    and all(s["rounds"][key] for s in started.values()), "invalid mixed recovery")
            self.validate_unfinished_order(epoch, requests, started)
        holders = {ref: [] for ref in expected}
        for n, state in states.items():
            require(state["epoch"] == epoch - 1 and state["root"] == self.root
                    and set(state["certs"]) == {str(k) for k in range(1, epoch)}
                    and sorted(state["done"]) == previous and not state["deferred"],
                    "wrong admission history or deferred vote")
            pending = state["pending"]
            ids = sorted(pending)
            value = encode([pending[ref] for ref in ids]).decode()
            require(expected.issuperset(ids) and batch.batch_ids(value, self.verify) == ids,
                    "invalid signed admission")
            for ref in ids:
                holders[ref].append(n)
        if not all(holders.values()):
            return False
        # No elected sender. Each holder can relay its own copy using the existing
        # wire signature, receiver validation, deduplication and forwarding rules.
        for ref, sources in sorted(holders.items()):
            if len(sources) < len(states):
                for n in sources:
                    body = states[n]["pending"][ref]
                    self.dispatch(nodes, nodes[n].all("request", body=body))
                    self.mesh.stats["admission_reannouncements"] += 1
        self.mesh.drain()
        return True

    def advance_partition(self, epoch, requests, reachable):
        """Try ordering on the connected side before rejoin. Never open settlement."""
        members = set(reachable)
        require(members and members < set(self.replicas) and all(type(n) is int for n in members),
                "expected a proper partition")
        if len(members) < 2:
            return False
        nodes = {n: node for n, node in self.replicas.items() if n in members}
        self.requests.update(requests)
        states = {n: node.load() for n, node in nodes.items()}
        if not self.relay_admission(epoch, requests, states, nodes):
            return False
        ids = sorted(map(request_ref, requests.values()))
        for node in nodes.values():
            pending = node.load()["pending"]
            value = encode([pending[ref] for ref in sorted(pending)]).decode()
            if sorted(pending) != ids or batch.batch_ids(value, self.verify) != ids:
                return False
        # The L2 roster and quorum are unchanged. Only dispatch is restricted.
        for n, node in nodes.items():
            self.mesh.cpu.add(n, "poll", POLL,
                              lambda node=node: self.dispatch(nodes, node.tick(50 * epoch)))
        self.mesh.drain()
        for node in nodes.values():
            state = node.load()
            cert = state["certs"].get(str(epoch))
            require(cert and batch.verify_cert(cert, old.MEMBERS, old.KEYS, self.verify)
                    and cert["prev"] == self.root and cert["epoch"] == epoch
                    and batch.batch_ids(cert["value"], self.verify) == ids
                    and {m["src"] for m in cert["responses"]} == members
                    and state["root"] == batch.batch_root(self.root, epoch, cert["value"], self.verify)
                    and not state["pending"], "incomplete partition order")
        return True

    def validate_unfinished_order(self, epoch, requests, states):
        """Validate complete queues and saved voting history without sending."""
        key = str(epoch)
        ids = sorted(map(request_ref, requests.values()))
        previous = sorted(request_ref(r) for tx, r in self.requests.items() if tx not in requests)
        require(len(ids) <= batch.CAP and not (self.path / f"window{epoch}").exists(),
                "unexpected unfinished financial window")
        # Validate all stores before scheduling even the first retransmission.
        for n, state in states.items():
            require(state["epoch"] == epoch - 1 and state["root"] == self.root
                    and set(state["certs"]) == {str(k) for k in range(1, epoch)}
                    and sorted(state["done"]) == previous and sorted(state["pending"]) == ids,
                    "incomplete admission or wrong order history")
            value = encode([state["pending"][ref] for ref in ids]).decode()
            require(batch.batch_ids(value, self.verify) == ids, "invalid signed pending requests")
            r = state["rounds"].get(key)
            if r is not None:
                require(r["prev"] == self.root and r["done"] == state["done"]
                        and r["decided"] is False and r["v"] == value
                        and r["phase"] in ("R", "A", "B")
                        and type(r["rank"]) is int and r["rank"] >= 0
                        and type(r["token"]) is int and r["token"] > 0
                        and (r["phase"] != "B" or type(r.get("flag")) is bool),
                        "invalid unfinished round")
                require(all(type(rank) is int and rank >= 0 and v == value for rank, v in r["R"])
                        and all(v == value for group in r["A"].values() for v in group)
                        and all(type(flag) is bool and v == value
                                for group in r["B"].values() for flag, v in group),
                        "inconsistent saved vote history")
            for msg in state["deferred"]:
                require(r is None and msg["protocol"] == batch.DOMAIN and msg["kind"] == "req"
                        and msg["epoch"] == epoch and msg["prev"] == self.root and msg["dst"] == n
                        and valid_wire(old.KEYS, old.MEMBERS, msg), "unexpected deferred vote")

        return previous, ids

    def resume_unfinished_order(self, epoch, requests, states):
        """Continue a fixed, fully admitted batch with no durable decision yet."""
        key = str(epoch)
        previous, ids = self.validate_unfinished_order(epoch, requests, states)

        def resume(node):
            state = node.load()
            if state["epoch"] == epoch:
                return
            r = state["rounds"].get(key)
            if r is None:
                # The local replica never opened this round. tick also drains its inbox.
                messages = node.tick(50 * epoch)
                self.mesh.stats["order_late_starts"] += 1
            else:
                # Keep the accepted R/A/B history and rank. broadcast renews the
                # token and empties the previous response set before any send.
                messages = node.broadcast(epoch, r)
                node.save(state)
                self.mesh.stats["order_rounds_resumed"] += 1
            self.dispatch(self.replicas, messages)

        for n, node in self.replicas.items():
            self.mesh.cpu.add(n, "poll", POLL, partial(resume, node))
        self.mesh.drain()
        for node in self.replicas.values():
            state = node.load()
            require(key in state["certs"] and sorted(state["done"]) == sorted(previous + ids),
                    "unfinished voting after recovery")
        return self.read_order(epoch, requests)

    def agree(self, epoch, requests):
        self.parent = self.root
        states = {n: node.load() for n, node in self.replicas.items()}
        have = [str(epoch) in state["certs"] for state in states.values()]
        if any(have) or (self.path / f"window{epoch}").exists():
            self.requests.update(requests)
            if not all(have):
                self.repair_partial_order(epoch, requests, states)
            return self.read_order(epoch, requests, replay=True)
        submitted = (self.path / f"submitted-{epoch}").exists()
        if submitted or any(s["pending"] or str(epoch) in s["rounds"] or s["deferred"]
                            for s in states.values()):
            self.requests.update(requests)
            if any(len(s["pending"]) != len(requests) for s in states.values()):
                states = self.recover_admission(epoch, requests, states)
            return self.resume_unfinished_order(epoch, requests, states)
        if requests:
            self.mark_submission(epoch)
        return super().agree(epoch, requests)

    def partition_peer(self, epoch, root, certs):
        """A local restart hint. Require both authenticated orders independently."""
        markers = list(self.path.glob(f"isolated-{epoch}-*"))
        if not markers:
            return None
        peers = [n for n in old.MEMBERS if markers == [self.path / f"isolated-{epoch}-{n}-{root}"]]
        require(len(peers) == 1, "wrong partition marker")
        live = set(old.MEMBERS) - set(peers)
        require(live <= set(certs) and all({r["src"] for r in certs[n]["responses"]} == live
                                           for n in live), "missing paired orders")
        return peers[0]

    def settle_partition(self, epoch, requests, balances, reachable):
        """From intact admission queues to durable L2 decisions, before rejoin."""
        self.returning = None
        live = tuple(reachable)
        if not self.advance_partition(epoch, requests, live):
            return None
        self.parent = self.root
        self.epoch = epoch
        self.certs = {n: replica.load()["certs"][str(epoch)]
                      for n, replica in self.replicas.items() if n in live}
        values = {cert["value"] for cert in self.certs.values()}
        require(len(values) == 1, "partition order mismatch")
        root = batch.batch_root(self.parent, epoch, values.pop(), self.verify)
        offline, = set(old.MEMBERS) - set(self.certs)
        # Bind the restart path before the first wallet write. The ordinary
        # three-replica order cursor stays on its parent until rejoin.
        (self.path / f"isolated-{epoch}-{offline}-{root}").touch(exist_ok=False)
        directory = self.path / f"window{epoch}"
        directory.mkdir()
        self.pending_notices.clear()
        self.root = root
        start = self.mesh.t
        try:
            with ExitStack() as stack:
                live_nodes = self.open_window(stack, directory, balances, self.certs)
                self.drive_wallets(live_nodes)
                outcomes = self.check_pair(live_nodes)
                self.finish_notices()
                self.mesh.stats["partition_settlement_ticks"] += self.mesh.t - start
                return outcomes
        finally:
            self.root = self.parent

    def check_pair(self, active):
        """Replay both sets of witnesses from opening balances, without peer DB copies."""
        require(len(active) == 2, "lost settlement quorum")
        reference = None
        for n, node in active.items():
            bodies = decode(self.certs[n]["value"])
            requests, proofs, rejected = {}, {}, {}
            for body in bodies:
                r = self.verify(body)
                tx, src, dst = r["tx"], r["source"], r["destination"]
                requests[tx] = r
                reject = node.find_cert(src, tx, "reject")
                if reject:
                    rejected[str(tx)] = reject
                else:
                    proofs[tx] = dict(request=body, hold=node.find_cert(src, tx, "hold"),
                                      debit=node.find_cert(src, tx, "debit"),
                                      credit=node.find_cert(dst, tx, "credit"))
            payload = dict(tx=list(proofs), proofs=list(proofs.values()))
            result = validate_transfers(self.runtime, self.window_balances, requests,
                                        bodies, payload, rejected)
            require(result[1] == node.states() and (reference is None or result == reference),
                    "divergent partition settlement")
            reference = result
        return reference[0]

    def process_window(self, epoch, nodes, reopening):
        if self.returning is None:
            return super().process_window(epoch, nodes, reopening)
        active = {n: node for n, node in nodes.items() if n != self.returning}
        # A hard stop may have interrupted a vote on the pair. Resume the
        # original participants only. The late actor never votes or sends HOLD.
        if any(node.planned() is not None for node in active.values()):
            self.drive_wallets(active)
        else:
            self.active_wallets = active
            for node in active.values():
                for wallet in node.wallets.values():
                    for slot in range(1, wallet.state()["height"] + 1):
                        cert = wallet.certificate(slot)
                        require(cert and node.v.valid_decision(cert), "invalid stored partition proof")
                        if cert["command"]["kind"] == "hold":
                            node.launch(cert)
        self.check_pair(active)
        late = nodes[self.returning]
        # A previous interruption may have persisted a prefix on the returnee.
        # Check its local proofs against the independently replayed decisions.
        source = next(iter(active.values()))
        for w, wallet in late.wallets.items():
            local = wallet.load()
            require(not local["rounds"] and len(local["certs"]) == local["state"]["height"],
                    "invalid passive wallet history")
            for slot in range(1, local["state"]["height"] + 1):
                cert = wallet.certificate(slot)
                ref = source.wallets[w].certificate(slot)
                require(cert and ref and late.v.valid_decision(cert)
                        and decision_ref(cert) == decision_ref(ref), "invalid passive wallet proof")
        start = self.mesh.t
        self.replay_wallet(late, active, receipts=False)
        self.mesh.stats["partition_repair_ticks"] += self.mesh.t - start
        self.mesh.stats["partition_applied"] += late.stats["network_catchup"]
        self.mesh.stats["partition_duplicates"] += late.stats["cert_replay"]

    def open_actor(self, node, directory):
        if node == self.returning:
            return super().open_actor(node, directory)
        return NoticeActor(node, directory, self)

    def settle(self, epoch, balances, certs):
        self.epoch, self.certs = epoch, dict(zip(old.MEMBERS, certs, strict=True))
        self.pending_notices.clear()
        self.returning = self.partition_peer(epoch, self.root, self.certs)
        result = super().settle(epoch, balances, certs)
        self.finish_notices()
        return result

    def finish_notices(self):
        # The first route and ACK have drained. Retry only still-unacknowledged
        # notices on the separate route. Financial progress never waits for ACK.
        for retry in list(self.pending_notices.values()):
            retry()
        self.mesh.drain()
        self.mesh.stats["notice_unconfirmed"] += len(self.pending_notices)

    def after_launch(self, actor):
        # Additional S01 fault: the first notifier loses connectivity after
        # scheduling both jobs. The other replicas keep their original roles.
        if (self.mesh.fault and len(self.active_wallets) == 3 and self.epoch == 3 and actor.node == 0 and
                actor.node in self.active_wallets):
            self.active_wallets.pop(actor.node)
            actor.inbox.clear()
            self.mesh.stats["notifier_outages_after_launch"] += 1

    def queue_notice(self, actor, hold):
        node, ref = actor.node, decision_ref(hold)
        body = actor.v.request(hold["command"]["proof"])
        dest = body["destination"]
        key = (node, ref)
        packet = dict(batch=self.certs[node], hold=hold)
        endpoint = (32 + dest) % len(self.mesh.base)
        gateway = (node + 1) % len(old.MEMBERS)
        if gateway not in self.active_wallets and (len(self.certs) == 2 or self.returning is not None):
            gateway = next(n for n in self.active_wallets if n != node)
        root = self.root
        ack_key = self.runtime.owners[dest]

        log = self.ack_logs[node]
        if final_credit(log, root, ref, dest) is not None:
            self.mesh.stats["notice_final_restored"] += 1
            return
        saved = log.execute("SELECT ack FROM acks WHERE root=? AND hold=?", (root, ref)).fetchone()
        if saved:
            require(authentic(decode(saved[0]), ack_key, dest, root, ref), "invalid saved ACK")
            self.mesh.stats["notice_ack_restored"] += 1
            return
        primary, relay, last, ack_path = paths(self.mesh, endpoint, source=node, gateway=gateway)

        def confirm(ack):
            require(authentic(ack, ack_key, dest, root, ref), "invalid receipt ACK")
            with log:
                log.execute("INSERT OR IGNORE INTO acks VALUES(?,?,?)", (root, ref, encode(ack)))
            self.pending_notices.pop(key, None)
            self.mesh.stats["notice_acks"] += 1

        def receive(msg, backup):
            if node not in self.active_wallets:
                self.mesh.stats["offline_notices"] += 1
                return
            ack = self.receive_notice(msg, dest, self.epoch, self.parent, root, backup)
            if ack is None:
                return
            if backup:
                transmit(self.mesh, USER, ack_path, ack, confirm)
            else:
                self.mesh.message(USER, endpoint, node, ack, confirm)

        def retry():
            self.mesh.stats["notice_backup"] += 1
            transmit(self.mesh, SYSTEM, relay, packet, lambda msg:
                     transmit(self.mesh, USER, last, msg, partial(receive, backup=True)))

        self.pending_notices[key] = retry
        self.mesh.stats["notice_primary"] += 1
        transmit(self.mesh, USER, primary, packet, partial(receive, backup=False))

    def repair_from_receipt(self, actor, command, cert):
        if command["kind"] != "hold":
            return
        dest = actor.v.request(command["proof"])["destination"]
        endpoint = (32 + dest) % len(self.mesh.base)
        ref = decision_ref(cert)
        epoch, parent, root = self.epoch, self.parent, self.root

        def respond(query):
            path = self.receipt_path / f"recipient{dest}.db"
            if not path.is_file():
                return
            with closing(sqlite3.connect(path)) as db:
                row = db.execute("SELECT packet FROM receipts WHERE root=? AND hold=?",
                                 (query["root"], query["hold"])).fetchone()
            if row:
                self.mesh.message(USER, endpoint, actor.node, decode(row[0]), apply)

        def apply(packet):
            require(verify_notice(packet, dest, epoch, parent, root, self.runtime) == ref, "invalid returned receipt")
            proof = packet["hold"]
            require(proof["command"] == command and actor.v.insert_decision(proof),
                    "wrong recovery dependency")
            wallet = actor.wallets[command["wallet"]]
            existing = wallet.certificate(proof["slot"])
            if existing is None:
                require(actor.planned() == (command["wallet"], command) and wallet.catch_up(proof),
                        "recipient recovery failed")
                actor.stats["network_catchup"] += 1
                self.mesh.stats["recipient_repairs"] += 1
            else:
                require(decision_ref(existing) == ref and not wallet.catch_up(proof),
                        "late recipient recovery conflict")
                self.mesh.stats["recipient_replays"] += 1

        self.mesh.message(USER, actor.node, endpoint, dict(root=root, hold=ref), respond)

    def receive_notice(self, packet, recipient, epoch, parent, root, backup):
        ref = verify_notice(packet, recipient, epoch, parent, root, self.runtime)
        require(ref is not None, "invalid recipient evidence")
        with closing(sqlite3.connect(self.receipt_path / f"recipient{recipient}.db")) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS receipts(root TEXT, hold TEXT, packet BLOB NOT NULL,"
                       " PRIMARY KEY(root,hold))")
            added = db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?,?)",
                               (root, ref, encode(packet))).rowcount
        self.mesh.stats["notice_stored" if added else "notice_duplicate"] += 1
        return receipt_ack(self.runtime.owners[recipient], recipient, root, ref)
