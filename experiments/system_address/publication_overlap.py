"""S02: overlap locally validated batch voting with serialized block propagation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from payment_overlap import PaymentProbe, VARIANTS, trial, require, opening
from catchup import READER
from hold_notices import final_credit
from network import USER, SYSTEM, old, batch, clock, request_ref, decision_ref

MODES = ("control", "publish", "overlap")


class PublicationProbe(PaymentProbe):
    def __init__(self, schedule):
        super().__init__("local_chain")
        self.schedule = schedule
        self.query_outstanding = 0
        self.query_samples = {}

    def instrument(self, data):
        base = super().instrument(data)
        fourth = data["blocks"][3]
        probe = self
        events = self.events
        early = self.schedule == "overlap"

        class ObservedPublication(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                mesh, ledger = self.mesh, self.blocks
                self.stage = None
                self.views = {n: {} for n in self.replicas}
                self.times = {}
                self.inflight = 0
                self.third = ledger.initial + 2
                send, drain, mark = mesh.message, mesh.drain, ledger.mark

                def message(kind, src, dst, body, deliver):
                    # Only the read replica's independent USER exchanges may outlive
                    # the current stage. Explicit notice paths are guarded by ACKs.
                    if kind == USER and READER in (src, dst):
                        if "query" in body:
                            if dst == READER:
                                probe.query_outstanding += 1
                            else:
                                def received(packet):
                                    probe.query_outstanding -= 1
                                    deliver(packet)
                                return send(kind, src, dst, body, received)
                        return send(kind, src, dst, body, deliver)
                    if (kind == SYSTEM and body.get("protocol") == batch.DOMAIN
                            and body.get("epoch") == 4 and body.get("kind") == "req"):
                        probe.mark(f"vote.{src}", mesh.t)
                        probe.mark("first_vote", mesh.t)
                        probe.query_samples.setdefault("first_vote", probe.query_outstanding)
                    self.inflight += 1

                    def received(packet):
                        self.inflight -= 1
                        deliver(packet)
                    return send(kind, src, dst, body, received)

                def idle():
                    return (not self.inflight and not self.pending_notices and not self.admissions
                            and not any(mesh.cpu.has(n, "poll") for n in self.replicas))

                def advance():
                    if probe.schedule == "control":
                        return drain()
                    if self.stage == "publication":
                        return drain(until=lambda: self.third in ledger.all_time)
                    if self.stage in ("settlement", "clock", "ordering"):
                        return drain(until=idle)
                    if "published" in events and "journal" not in events:
                        # The reader pull queued by catchup.py continues on this same mesh.
                        return
                    return drain()

                def accepted(n, k, t):
                    mark(n, k, t)
                    if k != self.third:
                        return
                    probe.mark("first_block", t)
                    if n in self.replicas:
                        probe.mark(f"block.{n}", t)
                        if early:
                            self.send_clock(4, fourth["clock"], n, self.views, self.ready)
                    if k in ledger.all_time:
                        probe.mark("last_block", t)
                        probe.query_samples["last_block"] = probe.query_outstanding

                mesh.message, mesh.drain, ledger.mark = message, advance, accepted
                for n, node in self.replicas.items():
                    def save(state, n=n, original=node.save):
                        original(state)
                        if state["epoch"] == 4:
                            probe.mark(f"cert.{n}", mesh.t)
                    node.save = save

            def ready(self, n):
                # Before starting a round, check only this replica's signed samples,
                # local block and durable pending membership. No balance is advanced.
                require(n not in self.times and self.blocks.peers[n].raw(self.third) is not None,
                        "local predecessor missing or repeated vote")
                t = clock(self.previous, list(self.views[n].values()))
                prepared = opening(data).requests(fourth, t)
                saved = self.replicas[n].load()
                require(saved["epoch"] == 3 and saved["root"] == self.root
                        and set(saved["pending"]) == {request_ref(r) for r in prepared.values()}
                        and all(self.requests[j] == r for j, r in prepared.items()),
                        "wrong local batch, parent or fee")
                self.times[n] = t
                probe.mark(f"clock.{n}", self.mesh.t)
                probe.mark("order_start", self.mesh.t)
                self.enqueue_vote(4, n)

            def synchronize(self, epoch, previous, votes):
                if epoch != 4:
                    times = super().synchronize(epoch, previous, votes)
                    if epoch == 3:
                        self.previous = times[0]
                    return times
                self.stage = "clock"
                if not early:
                    return super().synchronize(epoch, previous, votes)
                require(previous == self.previous and votes == fourth["clock"], "changed clock input")
                self.mesh.drain()
                times = [self.times[n] for n in old.MEMBERS]
                require(len(set(times)) == 1 and times[0] == clock(previous, votes), "clock mismatch")
                return times

            def settle(self, epoch, balances, certs):
                self.stage = "settlement" if epoch == 3 else None
                if epoch == 4:
                    require("journal" in events, "premature financial execution")
                    probe.mark("settle4", self.mesh.t)
                result = super().settle(epoch, balances, certs)
                if epoch == 3:
                    require(not self.inflight and not self.pending_notices, "unfinished financial traffic")
                    probe.mark("settled", self.mesh.t)
                return result

            def publish(self, producer, results):
                self.stage = "publication" if self.epoch == 3 else None
                payload = super().publish(producer, results)
                self.stage = None
                if self.epoch == 4:
                    probe.mark("published4", self.mesh.t)
                return payload

            def remember_final_credit(self, record):
                super().remember_final_credit(record)
                if self.epoch == 3:
                    for db in self.ack_logs.values():
                        for proof in record["body"]["payload"]["proofs"]:
                            ref = decision_ref(proof["hold"])
                            dest = proof["request"]["request"]["destination"]
                            require(final_credit(db, self.root, ref, dest) == record, "lost previous credit")
                    probe.mark("journal", self.mesh.t)

            def agree(self, epoch, requests):
                if epoch != 4:
                    return super().agree(epoch, requests)
                self.stage = "ordering"
                if not early:
                    return super().agree(epoch, requests)
                require("journal" in events and not self.admissions and
                        all(self.requests[j] == r for j, r in requests.items()), "changed payment")
                self.parent = self.root
                return self.read_order(epoch, requests)

        return ObservedPublication

    def check(self, row, start, credits):
        super().check(row, start, credits)
        e = self.events
        require(not self.query_outstanding, "missing profile response")
        require(e["settled"] <= e["first_block"] <= e["last_block"] <= e["published"]
                <= e["journal"] <= e["settle4"] <= e["published4"], "invalid publication order")
        for n in old.MEMBERS:
            require(e[f"block.{n}"] <= e[f"vote.{n}"] <= e[f"cert.{n}"] <= e["settle4"],
                    "vote without local block or early settlement")
            if self.schedule == "overlap":
                require(e[f"block.{n}"] <= e[f"clock.{n}"] <= e[f"vote.{n}"], "clock dependency")
            else:
                require(e["journal"] <= e[f"vote.{n}"], "unexpected early vote")
        self.checkpoint = row["replay"]["checkpoint"]


def measure(job):
    variant, load, schedule = job
    probe = PublicationProbe(schedule)
    with TemporaryDirectory() as work:
        row = trial(Path(work) / "run", variant, True, load, probe=probe)
    times = probe.events
    # The archived control uses JSON object keys for the transaction IDs.
    row["credits_after_start"] = {str(k): v for k, v in row["credits_after_start"].items()}
    return dict(row, schedule=schedule, timeline=dict(sorted(times.items(), key=lambda p:p[1])),
                checkpoint=probe.checkpoint, outstanding=probe.query_samples,
                overlap_ticks=max(0, times["last_block"]-times["first_vote"]),
                order_complete=max(times[f"cert.{n}"] for n in old.MEMBERS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    baseline = json.loads(Path(__file__).with_name("payment_overlap.json").read_text())
    jobs = [(v, load, s) for load in ("burst", "quiet", "steady")
            for s in ("overlap", "publish", "control") for v in VARIANTS]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as workers:
        for row in workers.map(measure, jobs):
            ref = next(x for x in baseline if x["mode"] == "local_chain" and
                       (x["load"], x["variant"]) == (row["load"], row["variant"]))
            for k in ("accepted", "rejected", "balances", "order", "state", "credits_after_start"):
                require(row[k] == ref[k], f"{k} differs from control: {row[k]} vs {ref[k]}")
            t = row["timeline"]
            if row["schedule"] == "control":
                require(all(t[k] == v for k,v in ref["timeline"].items()), "control timing drift")
            rows.append(row)
            print(row["variant"], row["load"], row["schedule"], t["first_block"], t["last_block"],
                  t["first_vote"], row["order_complete"], t["settle4"], t["published4"], flush=True)
    with args.output.open("x") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
