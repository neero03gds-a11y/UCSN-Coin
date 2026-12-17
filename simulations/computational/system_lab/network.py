"""Small, deterministic common workload using the repository's L2 and M1 code."""
from collections import Counter, defaultdict
from contextlib import ExitStack
from functools import partial
import networkx as nx

from model import require, clock
from system_address import VARIANTS
import execution as i1
import h3_lab_config as old
import h3_l2_batch_agreement as batch
from h3_lab_config import address_edges
from h3_i3a2a_endpoint_cpu import EndpointCPU, POLL, RECEIVE
from h3_i3b3_serialized_stage import SerializedLedger
from h3_i3b1_certified_blocks import topology, SELECTION, BLOCK_RECEIVE
from h3_message_adapter import fragment, reassemble
from h3_wallet_replica import encode, decode
from h3_l2_replica import signed, valid_wire
from h3_transfer_proofs import request_proof
from h3_l2_canonical import request_ref, decision_ref
from three_modes import ClassQueue, serve_classes, USER, SYSTEM, BLOCK
from t01_multipath import NODE_CAP, EDGE_CAP, PACKET_BYTES

SEED = 402


class Mesh:
    def __init__(self, variant, fault):
        self.base = topology(SEED, "fcc")[0]
        self.extra = address_edges()
        self.separate = variant == "r2_v2"
        self.cpu = EndpointCPU()
        self.queues = defaultdict(lambda: ClassQueue(lambda kind: kind))
        self.stats = Counter()
        self.t = 0
        self.fault = fault
        self.stats["directed_edges"] = 2 * len(self.base.edges) + (len(self.extra) if self.separate else 0)
        require(len(self.extra) == 20 and not any(self.base.has_edge(*e) for e in self.extra),
                "unexpected physical registry")

    def frame_job(self, node, stage, cost, callback, raw):
        self.cpu.add(node, stage, cost, callback)

    def packet(self, kind, path, raw, deliver):
        require(0 < len(raw) <= PACKET_BYTES, "frame size")
        if len(path) == 1:
            self.frame_job(path[0], "receive", RECEIVE, partial(deliver, raw), raw)
        else:
            edge = tuple(path[:2])
            require(self.base.has_edge(*edge) or (self.separate and kind == SYSTEM and
                    edge in self.extra), "unregistered edge")
            self.queues[edge].append((kind, path, raw, deliver))

    def message_path(self, kind, s, d, body):
        if s == d:
            path = [s]
        elif kind == SYSTEM:
            # Same logical relay stages. V1 maps each leg onto FCC, V2 has direct legs.
            legs = [s, 10 + s, 20 + (s + d) % 2, d]
            path = legs if self.separate else [s] + [
                v for a, b in zip(legs, legs[1:]) for v in nx.shortest_path(self.base, a, b)[1:]]
        else:
            path = nx.shortest_path(self.base, s, d)
        return path

    def message(self, kind, s, d, body, deliver):
        path = self.message_path(kind, s, d, body)
        pieces = fragment(body)
        received = []

        def accept(raw):
            received.append(raw)
            if len(received) == len(pieces):
                decoded = reassemble(received)
                require(decoded == body, "reassembly")
                deliver(decoded)
        for raw in pieces:
            self.frame_job(s, "poll", POLL, partial(self.packet, kind, path, raw, accept), raw)

    def drain(self, *, until=None):
        def send(edge, item, kind):
            _, path, raw, deliver = item
            self.stats[("user", "system", "block")[kind] + "_hops"] += 1
            self.stats["hop_bytes"] += len(raw)
            if len(path) == 2:
                cost = BLOCK_RECEIVE if kind == BLOCK else RECEIVE
                self.frame_job(edge[1], "receive", cost, partial(deliver, raw), raw)
            else:
                self.frame_job(edge[1], "receive", RECEIVE,
                               partial(self.packet, kind, path[1:], raw, deliver), raw)

        start = self.t
        while self.cpu.pending() or any(self.queues.values()):
            if until is not None and until():
                break
            self.t += 1
            require(self.t - start < 100000, "transport timeout")
            self.cpu.tick(self.t, subticks=1)
            active = sorted(e for e, q in self.queues.items() if q)
            if not active:
                continue
            if self.fault and self.t <= 12:
                self.stats["paused_edge_slots"] += len(active)
                continue
            tx, rx, ec, _, _ = serve_classes(self.queues, active, NODE_CAP, EDGE_CAP, self.t, send)
            self.stats["max_port"] = max(self.stats["max_port"], max(tx), max(rx))
            self.stats["max_edge"] = max(self.stats["max_edge"], max(ec.values(), default=0))

    def audit(self):
        cpu = self.cpu.report()
        require(self.stats["max_port"] <= NODE_CAP and self.stats["max_edge"] <= EDGE_CAP,
                "physical limit")
        return dict(self.stats, ticks=self.t, cpu_peak=cpu["cpu_max_node_slot_msu"],
                    cpu_used=cpu["cpu_used_msu"])


class Protocol:
    time_unit = "s"
    order_type = batch.Node

    def __init__(self, stack, path, variant, epochs, fault, wallet_count, voter_dir=None, *, settlement_path=None, owners=None):
        require(variant in VARIANTS, "unknown variant")
        self.runtime = i1.Runtime(wallet_count, epochs, owners=owners)
        self.mesh = Mesh(variant, fault)
        self.path = path if settlement_path is None else settlement_path
        self.requests = self.runtime.requests
        self.records, self.proofs = {}, {}
        self.success = []
        self.root = batch.GENESIS
        self.slots = 0
        self.verify = self.runtime
        self.replicas = {}
        for n in old.MEMBERS:
            replica = self.order_type(n, self.path / f"agreement{n}.db", old.MEMBERS, old.KEYS, self.verify)
            self.replicas[n] = replica
            stack.callback(replica.close)
        mode = "dag2" if variant == "dag2" else "r2"
        self.blocks = SerializedLedger(mode, SEED, self.mesh.base, self.records,
                                       self.block_send, path, self.proofs, self.mesh.stats, parallel_blocks=variant=="r2_v2", voter_dir=voter_dir)
        stack.callback(self.blocks.close)
        for peer in self.blocks.peers:
            peer.runtime = self.runtime

    def receive_system_messages(self, messages, states):
        views = {n: [] for n in self.replicas}
        for msg in messages:
            source = msg.get("source") if isinstance(msg, dict) else None
            require(type(source) is int and source in self.runtime.owners, "unknown system message sender")
            for n in self.replicas:
                self.mesh.message(USER, (32 + source) % len(self.mesh.base), n, msg, views[n].append)
        self.mesh.drain()
        roots = [state.apply(views[n]) for n, state in zip(self.replicas, states, strict=True)]
        require(len(set(roots)) == 1, "system message state divergence")
        return roots

    def block_send(self, s, d, raw):
        self.blocks.block_messages += 1
        self.mesh.packet(BLOCK, [s, d], raw,
                         lambda r: self.blocks.receive_bytes(d, r, self.mesh.t))

    def dispatch(self, nodes, messages):
        def deliver(msg, dst):
            if dst in nodes:
                self.dispatch(nodes, nodes[dst].receive(msg))
            else:
                self.mesh.stats["unavailable_replies"] += 1

        for m in messages:
            dst = m["dst"]
            if dst not in nodes or m["src"] not in nodes:
                self.mesh.stats["unavailable_replies"] += 1
                continue
            self.mesh.message(SYSTEM, m["src"], dst, m,
                              partial(deliver, dst=dst))

    def send_clock(self, epoch, votes, source, views, on_ready=None):
        """One replica sends its sample, bound to the current certified order."""
        parent = self.root
        domain = "system-lab-time-ms-v2" if self.time_unit == "ms" else "system-lab-time-v1"

        def receive(msg, dst):
            require(valid_wire(old.KEYS, old.MEMBERS, msg) and msg["dst"] == dst and
                    msg["protocol"] == domain and
                    msg["epoch"] == epoch and msg["parent"] == parent == self.root and
                    msg["src"] == source and source not in views[dst], "invalid clock message")
            views[dst][source] = msg["time"]
            if on_ready is not None and len(views[dst]) == len(old.MEMBERS):
                on_ready(dst)

        for d in old.MEMBERS:
            body = dict(protocol=domain, epoch=epoch, parent=parent,
                        time=votes[source], src=source, dst=d)
            self.mesh.message(SYSTEM, source, d, signed(old.KEYS, source, body),
                              lambda msg, d=d: receive(msg, d))

    def synchronize(self, epoch, previous, votes):
        """Exchange three signed logical time samples and use the local median."""
        views = {n: {} for n in old.MEMBERS}
        for n in old.MEMBERS:
            self.send_clock(epoch, votes, n, views)
        self.mesh.drain()
        times = [clock(previous, list(view.values()), self.time_unit) for view in views.values()]
        require(len(set(times)) == 1, "clock divergence")
        return times

    def agree(self, epoch, requests, *, witnesses=None):
        self.requests.update(requests)
        for j, r in requests.items():
            body = (dict(request=r, signature=witnesses[j]) if witnesses is not None else
                    decode(request_proof(self.runtime.owners[r["source"]], r)))
            for n in old.MEMBERS:
                self.mesh.message(USER, (32 + r["source"]) % len(self.mesh.base), n, body,
                                  lambda p, n=n: self.dispatch(self.replicas, self.replicas[n].ingest(p)))
        self.mesh.drain()
        return self.vote_order(epoch, requests)

    def enqueue_vote(self, epoch, n):
        node = self.replicas[n]
        self.mesh.cpu.add(n, "poll", POLL,
                          lambda: self.dispatch(self.replicas, node.tick(50 * epoch)))

    def vote_order(self, epoch, requests):
        for n in self.replicas:
            self.enqueue_vote(epoch, n)
        self.mesh.drain()
        return self.read_order(epoch, requests)

    def read_order(self, epoch, requests, *, replay=False):
        certs = []
        for node in self.replicas.values():
            state = node.load()
            cert = state["certs"][str(epoch)]
            require(batch.verify_cert(cert, old.MEMBERS, old.KEYS, self.verify) and
                    cert["prev"] == self.root and cert["epoch"] == epoch and
                    (replay or (not state["pending"] and state["epoch"] == epoch)), "batch certificate")
            require(batch.batch_ids(cert["value"], self.verify) ==
                    sorted(map(request_ref, requests.values())), "batch membership")
            certs.append(cert)
        require(len({c["value"] for c in certs}) == 1, "conflicting orders")
        self.root = batch.batch_root(self.root, epoch, certs[0]["value"], self.verify)
        return certs

    def repair_from_receipt(self, actor, command, cert):
        """The control uses only the existing replica-to-replica repair."""

    def open_actor(self, node, directory):
        return i1.Local(node, directory, self.runtime, self.window_balances)

    def open_window(self, stack, directory, balances, orders):
        self.window_balances = tuple(balances)
        nodes = {}
        for n, cert in orders.items():
            node = nodes[n] = self.open_actor(n, directory)
            stack.callback(node.close)
            node.order = [node.v.insert_request(p) for p in decode(cert["value"])]
            require(all(node.order), "unverified order")
            node.root = self.root
        return nodes

    def drive_wallets(self, active):
        self.active_wallets = active
        for _ in range(32):
            for n, node in active.items():
                self.mesh.cpu.add(n, "poll", POLL, lambda node=node: self.dispatch(active, node.tick()))
            self.mesh.drain()
            if all(node.planned() is None and not node.inbox for node in active.values()):
                break
        else:
            raise RuntimeError("unsettled transfer")

    def replay_wallet(self, saved, active, *, receipts=True):
        """Apply verified dependencies in local order, then redeliver each witness."""
        missing = saved.node
        for _ in range(3 * len(saved.order)):
            planned = saved.planned()
            if planned is None:
                break
            wallet, command = planned
            sender = next(iter(active))
            cert = active[sender].find_cert(wallet, command["tx"], command["kind"])
            require(cert and cert["command"] == command, "no matching catch-up")
            msg = signed(old.KEYS, sender, dict(protocol=i1.DOMAIN, src=sender,
                         dst=missing, kind="wallet_cert", cert=cert))
            if receipts:
                self.repair_from_receipt(saved, command, cert)
            self.mesh.message(SYSTEM, sender, missing, msg, saved.receive)
            self.mesh.drain()
            require(saved.wallets[wallet].certificate(cert["slot"]) is not None,
                    "undelivered wallet certificate")
            before = saved.states()
            self.mesh.message(SYSTEM, sender, missing, msg, saved.receive)
            self.mesh.drain()
            require(saved.states() == before and not saved.inbox, "replay changed wallets")
            self.mesh.stats["replayed_certificates"] += 1
        require(saved.planned() is None and not saved.inbox, "incomplete catch-up")

    def process_window(self, epoch, nodes, reopening):
        # Lose one wallet actor after order certification, process with a
        # majority, then deliver certified dependencies in canonical order.
        missing = (epoch - 1) % 3 if nodes[0].order and self.mesh.fault and not reopening and epoch in (1, 2, 5) else None
        active = {n: node for n, node in nodes.items() if n != missing}
        self.drive_wallets(active)
        missing = next((n for n in nodes if n not in active), None)
        if missing is not None:
            saved = nodes[missing]
            if epoch in (1, 2, 5):
                require(all(s["height"] == 0 for s in saved.states().values()), "paused actor ran")
            self.replay_wallet(saved, active)
            require(saved.stats["network_catchup"] > 0, "missing repair")
            self.mesh.stats["healed_actors"] += 1
            active[missing] = saved

    def settle(self, epoch, balances, certs):
        directory = self.path / f"window{epoch}"
        reopening = directory.is_dir()
        directory.mkdir(exist_ok=True)
        # Each financial window starts from the preceding quorum checkpoint.
        with ExitStack() as stack:
            nodes = self.open_window(stack, directory, balances, dict(zip(old.MEMBERS, certs, strict=True)))
            self.process_window(epoch, nodes, reopening)
            states = [node.states() for node in nodes.values()]
            require(all(x == states[0] for x in states), "wallet divergence")
            require(not any(x["holds"] for x in states[0].values()), "open hold")
            self.slots += sum(x["height"] for x in states[0].values())
            results, rejections = {}, {}
            for body in decode(certs[0]["value"]):
                r = self.verify(body)
                j, s, d = r["tx"], r["source"], r["destination"]
                origin = j % 3
                node = nodes[origin]
                good = states[0][s]["terminal"][str(j)] == "debit"
                require(good == (str(j) in states[0][d]["credits"]), "partial settlement")
                results[j] = good
                if not good:
                    reject = node.find_cert(s, j, "reject")
                    require(node.v.valid_decision(reject), "unauthorized rejection")
                    rejections[j] = reject
                    continue
                proof = dict(request=body)
                for phase in ("hold", "debit", "credit"):
                    cert = node.find_cert(d if phase == "credit" else s, j, phase)
                    require(node.v.valid_decision(cert), "invalid transfer proof")
                    proof[phase] = cert
                self.proofs[j] = proof
                self.records[j] = (self.mesh.t, s, d, r["amount"], r["fee"], r["ops"],
                                   origin, decision_ref(proof["credit"]))
                self.blocks.settled(j, self.mesh.t)
                self.success.append(j)
            return results, rejections, states[0]

    def publish(self, producer, results):
        require(any(results.values()) or (getattr(self.blocks, "system_payload", None) or {}).get("messages"),
                "test block requires a transfer or a system publication")
        require(all(j % 3 == producer for j in results), "mixed block producers")
        ledger = self.blocks
        k = len(ledger.blocks)
        self.mesh.cpu.add(producer, "poll", SELECTION[ledger.mode],
                          lambda: require(ledger.propose_node(producer, self.mesh.t), "selection"))
        self.mesh.drain()
        require(ledger.finished() and len(ledger.blocks) == k + 1 and
                list(ledger.blocks[k].tx) == [j for j in results if results[j]], "publication")
        return decode(ledger.payloads[k])

    def sync_siblings(self, siblings):
        """Catch up receivers missing a sibling agreed by the checkpoint voters."""
        peers = self.blocks.peers
        before = self.mesh.stats["block_hops"]
        for block in siblings:
            k, block_hash = block["k"], block["h"]
            missing = [n for n, peer in enumerate(peers) if peer.raw(k, block_hash) is None]
            if not missing:
                continue
            for receiver in missing:
                def accept(body, peer=peers[receiver]):
                    require(peer.accept(encode(body)) in ("accepted", "duplicate"), "invalid sibling catch-up")
                self.mesh.message(BLOCK, block["root"], receiver, block, accept)
            self.mesh.drain()
        self.mesh.stats["checkpoint_fetch_hops"] += self.mesh.stats["block_hops"] - before

    def audit(self):
        ledger = self.blocks
        ledger.audit_durable(self.success)
        require(ledger.block_messages == self.mesh.stats["block_hops"] - self.mesh.stats["checkpoint_fetch_hops"] ==
                ledger.block_fragments * (len(ledger.peers) - 1), "multicast audit")
        require(ledger.exact_audits == (len(ledger.payloads) if ledger.mode == "r2" else 0),
                "P9 differential")
        self.mesh.stats.setdefault("serialized_local_accept", 0)
        return dict(self.mesh.audit(), financial_slots=self.slots, accepted=len(self.success),
                    rejected=len(self.requests) - len(self.success), p9_checks=ledger.exact_audits,
                    blocks=len(ledger.payloads), peers=len(ledger.peers), order_root=self.root)
