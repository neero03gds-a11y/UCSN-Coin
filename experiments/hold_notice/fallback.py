"""Paired, deterministic failover trials. No live messaging or real keys."""
from functools import partial
from pathlib import Path
from unittest.mock import patch


from notice import (COLLECTOR, GATEWAY, USER, SYSTEM, POLL, RECEIVE, VARIANTS,
                    valid, decision_ref, persist, reload, encode, old, require,
                    experiment, workload, run)

CASES = ("off", "direct", "healthy", "short", "drop", "late", "ack_loss",
         "both", "shared", "bypass", "repair", "isolated")
WAIT = 16
DELAY = 40
SECOND_WAIT = 44


from notice_transport import edges, paths, transmit, receipt_ack, authentic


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
            if not authentic(ack, p.runtime.owners[dest], dest, root, ref):
                event["invalid_ack"] = now()
                return
            event["acks"] += 1
            event.setdefault("ack", now())

        def reply(backup):
            ack = receipt_ack(p.runtime.owners[dest], dest, root, ref)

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
                require(valid(msg, dest, root, p.order, p.runtime), "bad late copy")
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
