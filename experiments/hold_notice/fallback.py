"""Paired, deterministic failover trials. No live messaging or real keys."""
from functools import partial
import hashlib
import hmac
from pathlib import Path
from unittest.mock import patch

import networkx as nx

from notice import (COLLECTOR, GATEWAY, USER, SYSTEM, POLL, RECEIVE, VARIANTS,
                    valid, decision_ref, persist, reload, encode, old, require,
                    experiment, workload, run)
from network import fragment, reassemble

CASES = ("off", "direct", "healthy", "short", "drop", "late", "ack_loss",
         "both", "shared", "bypass", "repair", "isolated")
WAIT = 16
DELAY = 40
SECOND_WAIT = 44


def edges(path):
    return {frozenset(pair) for pair in zip(path, path[1:])}


def paths(mesh, endpoint, legacy=False):
    # The normal relay uses exactly the stages of Mesh.message(SYSTEM,0,1).
    base = mesh.base
    primary = nx.shortest_path(base, COLLECTOR, endpoint)
    graph = base.copy()
    if not legacy:
        graph.remove_edges_from(zip(primary, primary[1:]))
    legs = [COLLECTOR, 10 + COLLECTOR, 20 + (COLLECTOR + GATEWAY) % 2, GATEWAY]
    system = legs if mesh.separate else [COLLECTOR] + [
        n for a, b in zip(legs, legs[1:]) for n in nx.shortest_path(graph, a, b)[1:]]
    last = nx.shortest_path(graph, GATEWAY, endpoint)
    ack = nx.shortest_path(graph, endpoint, COLLECTOR)
    if not legacy:
        require(not edges(primary) & (edges(system) | edges(last) | edges(ack)), "shared edge")
    return primary, system, last, ack


def transmit(mesh, kind, path, body, callback):
    """Same framing, queues, endpoint CPU and limits as Mesh.message, explicit path."""
    pieces = fragment(body)
    received = []

    def accept(frame):
        received.append(frame)
        if len(received) == len(pieces):
            decoded = reassemble(received)
            require(decoded == body, "receipt reassembly")
            callback(decoded)
    for frame in pieces:
        mesh.cpu.add(path[0], "poll", POLL, partial(mesh.packet, kind, path, frame, accept))


def receipt_ack(key, dest, root, ref):
    fields = dict(domain="hold-stored-v1", recipient=dest, batch=root, decision=ref)
    return dict(fields, sig=hmac.digest(key, encode(fields), hashlib.sha256).hex())


def authentic(message, key, dest, root, ref):
    expected = receipt_ack(key, dest, root, ref)
    return isinstance(message, dict) and hmac.compare_digest(encode(expected), encode(message))


class Delivery:
    def __init__(self, protocol, output, case):
        self.p, self.output, self.case = protocol, output, case
        self.mesh = protocol.mesh
        self.timers = {}
        # Observe ticks without inserting a blocking sleep into ledger settlement.
        tick = self.mesh.cpu.tick

        def timed(now, subticks):
            tick(now, subticks)
            for fn in self.timers.pop(now, []):
                fn()
        self.mesh.cpu.tick = timed

    def drop_peer(self, tx):
        return self.case == "isolated"

    def after(self, ticks, callback):
        self.timers.setdefault(self.mesh.t + ticks, []).append(callback)

    def start(self, packet, dest, endpoint, event):
        p, mesh, case = self.p, self.mesh, self.case
        root, ref = packet["root"], decision_ref(packet["hold"])
        primary, relay, last, ack_path = paths(mesh, endpoint, case == "shared")
        begin = p.start
        wait = 6 if case == "short" else WAIT
        event.update(attempts=1, duplicates=0, acks=0)
        failed_edge = edges(primary[-2:])

        def now():
            return mesh.t - begin

        def confirm(ack):
            if not authentic(ack, old.OWNERS[dest], dest, root, ref):
                event["invalid_ack"] = now()
                return
            event["acks"] += 1
            event.setdefault("ack", now())

        def reply(backup):
            ack = receipt_ack(old.OWNERS[dest], dest, root, ref)

            def arrived(msg):
                if case == "ack_loss" and not backup:
                    event["ack_dropped"] = now()
                    return
                mesh.cpu.add(COLLECTOR, "receive", RECEIVE, partial(confirm, msg))
            if backup:
                transmit(mesh, USER, ack_path, ack, arrived)
            else:
                mesh.message(USER, endpoint, COLLECTOR, ack, arrived)

        def store(msg, backup):
            require(root == p.root, "unexpected expired batch")
            if "notice" in event:
                require(valid(msg, dest, root, p.order), "bad late copy")
                db = self.output / f"wallet-{dest}.db"
                require(not persist(db, msg) and reload(db, ref) == msg, "duplicate changed proof")
                event["duplicates"] += 1
            else:
                p.notify(msg, dest, endpoint, event)
                event["route"] = "backup" if backup else "direct"
            # Only a committed receipt (or an identical durable copy) can be ACKed.
            mesh.cpu.add(endpoint, "poll", POLL, partial(reply, backup))

        def arrival(msg, backup):
            # Lose full notice at receive boundary after charging all hops.
            route = (edges(relay) | edges(last)) if backup else edges(primary)
            if (case == "both" or (case in ("drop", "repair", "isolated") and not backup)
                    or (case in ("shared", "bypass") and failed_edge & route)):
                event["backup_lost" if backup else "primary_lost"] = now()
                return
            def ready():
                mesh.cpu.add(endpoint, "receive", RECEIVE, partial(store, msg, backup))
            if case == "late" and not backup:
                self.after(DELAY, ready)
            else:
                ready()

        def expire():
            if "ack" not in event:
                event["unconfirmed"] = now()

        def timeout():
            if "ack" in event:
                return
            event.update(attempts=2, retry=now())
            self.after(SECOND_WAIT, expire)
            transmit(mesh, SYSTEM, relay, packet,
                     lambda msg: transmit(mesh, USER, last, msg, partial(arrival, backup=True)))

        mesh.message(USER, COLLECTOR, endpoint, packet, partial(arrival, backup=False))
        self.after(wait, timeout)


def trial(variant, case, parent):
    dest = parent / variant / case
    dest.mkdir(parents=True)
    traces = {}
    transport = None if case in ("off", "direct") else partial(Delivery, case=case)
    mode = "direct_recover" if case in ("repair", "isolated") else "off" if case == "off" else "direct"
    cls = experiment(mode, dest, traces, transport)
    with patch.object(run, "Protocol", cls):
        row = run.execute(workload(), variant, dest / "journals", faults=False)
    row.update(events=traces, case=case)
    (dest / "row.json").write_bytes(encode(row))
    print(variant, case, row["metrics"]["ticks"], traces[0], flush=True)


if __name__ == "__main__":
    import sys
    if not __debug__:
        raise RuntimeError("Run without -O")
    v, case, out = sys.argv[1:]
    require(v in VARIANTS and case in CASES, "unknown variant/case")
    trial(v, case, Path(out))
