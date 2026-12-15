"""S02: measure payment admission, wallet message queues and the debit-to-credit barrier."""
import argparse
from hashlib import sha256
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from catchup import LAB, VARIANTS, NoticeProtocol, NoticeActor, trial, require
from checkpoint import opening
from network import (ClassQueue, SYSTEM, USER, POLL, old, i1, request_proof,
                     request_ref, decision_ref, decode, encode)

MODES = ("staged", "admit", "local_credit", "local_chain")


class PaymentProbe:
    def __init__(self, mode):
        self.mode = mode
        self.events = {}
        self.frame_wait = []
        self.message_times = []

    def mark(self, name, tick):
        self.events.setdefault(name, tick)

    def instrument(self, data):
        fourth = json.loads((LAB / "scenario.json").read_text())["blocks"][3]
        data["blocks"].append(fourth)
        # Prepare client signatures once. The normal runner recomputes transaction
        # validity, fees and membership at the fourth epoch before ordering.
        proposed = opening(data).requests(fourth, fourth["clock"][1])
        probe = self

        class Queue(ClassQueue):
            def __init__(self, mesh):
                super().__init__(lambda kind: kind)
                self.mesh = mesh
                self.enqueued = {}

            def append(self, item):
                if item[0] == SYSTEM and decode(item[2])["id"] in wallet_frames:
                    self.enqueued[id(item)] = self.mesh.t
                super().append(item)

            def pop(self, kind):
                item = super().pop(kind)
                stamp = self.enqueued.pop(id(item), None)
                if stamp is not None:
                    probe.frame_wait.append(self.mesh.t - stamp)
                return item

        wallet_frames = set()

        class TracedActor(NoticeActor):
            def process(self, message):
                replies = super().process(message)
                if message["kind"] == "wallet_cert":
                    cert = message["cert"]
                elif message["kind"] == "resp" and message["phase"] == "B":
                    cert = self.wallets[message["wallet"]].certificate(message["slot"])
                else:
                    return replies
                if not cert:
                    return replies
                command = cert["command"]
                tx, phase = command["tx"], command["kind"]
                key = f"{phase}.{tx}.{self.node}"
                if key in probe.events:
                    return replies
                probe.mark(key, self.protocol.mesh.t)
                if phase == "debit" and probe.mode in ("local_credit", "local_chain"):
                    self.protocol.mesh.cpu.add(self.node, "poll", POLL,
                        partial(self.start_credit, tx, decision_ref(cert)))
                if phase in ("credit", "reject") and probe.mode == "local_chain":
                    self.protocol.mesh.cpu.add(self.node, "poll", POLL, self.advance)
                return replies

            def advance(self):
                # Respect the certified local order, including rejections.
                if self.planned() is not None:
                    self.protocol.dispatch(self.protocol.active_wallets, self.tick())

            def start_credit(self, tx, debit):
                if f"credit.{tx}.{self.node}" in probe.events:
                    return  # A peer's verified certificate arrived before this poll.
                choice = self.planned()
                require(choice is not None, "missing local credit")
                dest, command = choice
                require(command["kind"] == "credit" and command["tx"] == tx
                        and command["proof"] == debit, "wrong local credit dependency")
                self.stats["starts"] += 1
                self.protocol.dispatch(self.protocol.active_wallets, self.wallets[dest].start(command))

        class Measured(NoticeProtocol):
            def __init__(self, stack, *args, **kwargs):
                super().__init__(stack, *args, **kwargs)
                mesh = self.mesh
                mesh.queues = defaultdict(partial(Queue, mesh))
                original_message = mesh.message
                original_start = i1.Replica.start
                original_tick = mesh.cpu.tick
                self.admissions = {}

                def message(kind, src, dst, body, deliver):
                    if (getattr(self, "epoch", None) == 3 and "start" in probe.events
                            and "published" not in probe.events and kind == SYSTEM
                            and ("wallet" in body or body.get("kind") == "wallet_cert")):
                        wallet_frames.add(sha256(encode(body)).hexdigest())
                        sent = mesh.t
                        def timed(packet):
                            probe.message_times.append(mesh.t - sent)
                            deliver(packet)
                        original_message(kind, src, dst, body, timed)
                    else:
                        original_message(kind, src, dst, body, deliver)

                def start(replica, command):
                    if self.epoch == 3 and command["kind"] == "credit":
                        probe.mark(f'credit_start.{command["tx"]}.{replica.node}', mesh.t)
                    return original_start(replica, command)

                def tick(now, subticks):
                    request = self.admissions.pop(now, None)
                    if request is not None:
                        self.offer(request)
                    original_tick(now, subticks)

                mesh.message = message
                mesh.cpu.tick = tick
                stack.enter_context(patch.object(i1.Replica, "start", start))

            def open_actor(self, node, directory):
                if self.epoch != 3:
                    return super().open_actor(node, directory)
                return TracedActor(node, directory, self)

            def queue_notice(self, actor, hold):
                if self.epoch == 3 and "start" not in probe.events:
                    probe.mark("start", self.mesh.t)
                    if probe.mode != "staged":
                        for delay, tx in ((1, 30), (5, 27), (9, 33)):
                            self.admissions[self.mesh.t + delay] = proposed[tx]
                super().queue_notice(actor, hold)

            def offer(self, request):
                tx, src = request["tx"], request["source"]
                probe.mark(f"offer.{tx}", self.mesh.t)
                require(tx not in self.requests, "reused payment ID")
                self.requests[tx] = request
                signed = decode(request_proof(self.runtime.owners[src], request))
                self.mark_submission(4)
                for n, node in self.replicas.items():
                    def accept(packet, node=node, n=n):
                        replies = node.ingest(packet)
                        require(request_ref(request) in node.load()["pending"], "not durably admitted")
                        probe.mark(f"pending.{tx}.{n}", self.mesh.t)
                        self.dispatch(self.replicas, replies)
                    self.mesh.message(USER, (32 + src) % len(self.mesh.base), n, signed, accept)

            def agree(self, epoch, requests):
                if epoch != 4 or probe.mode == "staged":
                    return super().agree(epoch, requests)
                self.parent = self.root
                require(requests == proposed and not self.admissions, "changed fourth batch")
                expected = {request_ref(r) for r in requests.values()}
                for node in self.replicas.values():
                    require(set(node.load()["pending"]) == expected, "admitted batch incomplete")
                probe.mark("order_start", self.mesh.t)
                return self.vote_order(epoch, requests)

            def publish(self, producer, results):
                payload = super().publish(producer, results)
                if self.epoch == 3:
                    probe.mark("published", self.mesh.t)
                return payload

        return Measured

    def check(self, row, start, credits):
        require(row["metrics"]["accepted"] == 8 and row["metrics"]["rejected"] == 4,
                "unexpected transaction counts")
        require(self.events["start"] == start and self.frame_wait and self.message_times, "trace gap")
        if self.mode != "staged":
            for tx in (27, 30, 33):
                for n in old.MEMBERS:
                    require(self.events[f"pending.{tx}.{n}"] < self.events["order_start"], "late admission")
            require(max(self.events[f"pending.30.{n}"] for n in old.MEMBERS) < min(credits.values()),
                    "no overlap before first credit")
        self.events = {k: t - start for k, t in self.events.items()}

    def report(self):
        ticks = self.events
        first = min((ticks[f"credit.{tx}.{n}"], tx, n) for tx in (20, 23) for n in old.MEMBERS)
        end, tx, n = first
        debit = ticks[f"debit.{tx}.{n}"]
        begin = ticks[f"credit_start.{tx}.{n}"]
        require(0 <= debit <= begin <= end, "inconsistent credit timeline")
        return dict(first_credit=end, first_tx=tx, first_replica=n, debit_at=debit,
                    before_credit_poll=begin-debit, credit_round=end-begin,
                    wallet_frames=len(self.frame_wait), max_edge_wait=max(self.frame_wait),
                    total_edge_wait=sum(self.frame_wait), max_wallet_message=max(self.message_times),
                    timeline=dict(sorted(ticks.items(), key=lambda item: item[1])))


def measure(job):
    variant, load, mode = job
    probe = PaymentProbe(mode)
    with TemporaryDirectory() as work:
        row = trial(Path(work) / "run", variant, True, load, probe=probe)
    return dict(row, mode=mode, **probe.report())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    jobs = [(v, load, mode) for load in ("burst", "quiet", "steady")
            for mode in MODES for v in VARIANTS]
    baseline = json.loads(Path(__file__).with_name("catchup.json").read_text())
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as workers:
        for row in workers.map(measure, jobs):
            if rows:
                require(all(row[k] == rows[0][k] for k in ("order", "state", "balances", "accepted", "rejected")),
                        "financial or ordering divergence")
            if row["mode"] == "staged":
                old_run = next(r for r in baseline if r["offline"] and r["variant"] == row["variant"]
                               and r["load"] == row["load"])
                require(min(old_run["credits_after_start"].values()) == row["first_credit"],
                        "failed to reproduce Q62")
            rows.append(row)
            print(*(row[k] for k in ("variant","load","mode","debit_at","before_credit_poll",
                                     "credit_round","first_credit","max_edge_wait")), flush=True)
    with args.output.open("x") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
