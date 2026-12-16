"""Factorial trial: isolate unrelated work at barriers and route L2 payment messages separately."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from unittest.mock import patch
import json

import networkx as nx
import q17_return_payments as trial
from h3_l2_replica import Replica
from network import Mesh, SYSTEM

POLICIES = {"v2": (False, False), "route": (False, True),
            "payment_wait": (True, False), "both": (True, True)}


class PaymentWork:
    """Track only work descended from the live protocol; probes and replay stay concurrent."""
    def __init__(self):
        self.active = True
        self.pending = 0

    @contextmanager
    def scope(self, active):
        old = self.active
        self.active = active
        try:
            yield
        finally:
            self.active = old

    def track(self, callback):
        if not self.active:
            return callback
        self.pending += 1

        @wraps(callback)
        def finish(*args):
            with self.scope(True):
                try:
                    return callback(*args)
                finally:
                    self.pending -= 1
        return finish


class PaymentMesh(trial.TrialMesh):
    def __init__(self, fourth):
        super().__init__(period=trial.Q17_RESERVATION_PERIOD)
        self.fourth = fourth
        self.payment_hops = 0
        self.work = PaymentWork()

    def message_path(self, kind, s, d, body):
        # The only non-Q17 SYSTEM messages in this workload are foreground
        # and background L2 payment protocol messages. Keep their port quota.
        if self.fourth and kind == SYSTEM and "q17" not in body:
            return nx.shortest_path(self.base, s, d)
        return super().message_path(kind, s, d, body)

    def packet(self, kind, path, raw, deliver):
        if self.fourth and kind == SYSTEM and len(path) > 1 and tuple(path[:2]) not in self.extra:
            trial.require(raw not in self.probe_frames, "probe left its v2 route")
            self.payment_hops += 1
            return Mesh.packet(self, kind, path, raw, deliver)
        return super().packet(kind, path, raw, deliver)

    def message(self, kind, s, d, body, deliver):
        return super().message(kind, s, d, body, self.work.track(deliver))


class IndependentFeed(trial.ReturnFeed):
    def step(self):
        with self.mesh.work.scope(False):
            super().step()


def run_case(block, manifest, seed, path, archived, policy):
    local_wait, fourth = POLICIES[policy]
    mesh = PaymentMesh(fourth)
    start, pools = trial.make_pools(seed, path)
    slots = archived["block_slots"]
    feed = IndependentFeed(mesh, block, start, pools[:1], slots)
    ticks = {}
    add = mesh.cpu.add
    save = Replica.save

    def add_job(n, kind, cost, callback):
        add(n, kind, cost, mesh.work.track(callback))

    def observe_save(replica, data):
        save(replica, data)
        state = data["state"]
        proof = data["certs"].get(str(state["height"]))
        if proof and proof["command"]["tx"] == 999:
            kind = proof["command"]["kind"]
            if kind in ("hold", "credit"):
                if kind == "credit":
                    trial.require(replica.state()["credits"]["999"] == 100000, "missing durable credit")
                ticks.setdefault(kind, mesh.t - start)

    with patch.object(mesh.cpu, "add", add_job), patch.object(Replica, "save", observe_save):
        wait = (lambda: mesh.work.pending) if local_wait else None
        settled = trial.settle_on_feed(mesh, feed, start, manifest, payment_pending=wait)
    trial.require(mesh.work.pending == 0, "unfinished live protocol work")
    while mesh.t < start + 8 * trial.previous.T:
        feed.step()
    mesh.drain()
    feed.background.check()
    mesh.audit()
    trial.require((feed.background.transfers, feed.background.control_sent, feed.background.broadcasts)
                  == (85, 296, len(slots)), "background changed")
    probe = feed.probes[0][0]
    arrival = probe.events.get("observer_reply")
    q17 = arrival-start if arrival is not None else None
    blocks = mesh.delays["BLOCK"]
    if policy == "v2":
        trial.require((blocks, settled, q17, probe.verdict) == (archived["multicast_ticks"],
                      archived["settlement"], archived["q17_arrival"], archived["q17_status"]), "control drift")
    trial.require((mesh.payment_hops > 0) == fourth, "unexpected fourth-route use")
    return dict(**ticks, settlement=settled, q17=q17, q17_status=probe.verdict or "unresolved",
                multicast=blocks, fourth_hops=mesh.payment_hops)


def main():
    archive = json.loads(Path(__file__).with_name("q17_return_payments.json").read_text())
    block = trial.fixture()
    config = json.loads((trial.LAB/"scenario.json").read_text())
    config["blocks"] = config["blocks"][:1]
    manifest = trial.identity(config, "r2_v2")
    records = []
    with ProcessPoolExecutor(max_workers=3) as executor:
        tasks = [(r, case, {p:executor.submit(run_case, block, manifest, r["seed"], r["path"], r[case], p)
                            for p in POLICIES}) for r in archive["runs"] for case in ("normal", "surge")]
        for r, case, futures in tasks:
            records.append(dict(seed=r["seed"], path=r["path"], case=case,
                                policies={p:f.result() for p,f in futures.items()}))
    summary = {}
    for case in ("normal", "surge"):
        group = [r["policies"] for r in records if r["case"] == case]
        summary[case] = {}
        for p in POLICIES:
            rows = [r[p] for r in group]
            summary[case][p] = dict(credit=trial.stats([r["credit"] for r in rows]),
                credit_delta=trial.stats([r[p]["credit"]-r["v2"]["credit"] for r in group]),
                settlement=trial.stats([r["settlement"] for r in rows]),
                multicast=trial.stats([t for r in rows for t in r["multicast"]]),
                q17_on_time=sum(r["q17_status"]=="on_time" for r in rows),
                q17_latest=max(r["q17"] for r in rows if r["q17"] is not None))
    print(json.dumps(dict(summary=summary, runs=records), indent=2))


if __name__ == "__main__":
    main()
