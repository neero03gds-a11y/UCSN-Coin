"""S01 isolated parallel launch. No changes to the common runner or wallet rules."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import fallback
from fallback import Delivery, VARIANTS, run, workload, experiment, require
from notice import i1, COLLECTOR, POLL, encode
from compare_fallback import check_receipts

CASES = ("off", "healthy", "drop", "ack_loss", "both", "healthy21", "drop21")


class TimedDelivery(Delivery):
    def start(self, packet, dest, endpoint, event):
        super().start(packet, dest, endpoint, event)
        event["notice_queued"] = self.mesh.t - self.p.start


def parallel(case, dest, events):
    parent = experiment("direct", dest, events, partial(TimedDelivery, case=case))

    class Concurrent(parent):
        def settle(self, epoch, balances, certs):
            protocol = self

            queued = {}

            class Local(i1.Local):
                def __init__(self, *args):
                    super().__init__(*args)
                    self.scheduled = set()

                def process(self, message):
                    replies = super().process(message)
                    if message["kind"] == "resp" and message["phase"] == "B":
                        wallet = self.wallets[message["wallet"]]
                        proof = wallet.certificate(message["slot"])
                        if proof and proof["command"]["kind"] == "hold":
                            tx = proof["command"]["tx"]
                            if tx not in self.scheduled:
                                self.scheduled.add(tx)
                                # Only this replica's certified hold can trigger its debit.
                                # Queue work during the same event, before drain() returns.
                                if self.node == COLLECTOR:
                                    queued[tx] = protocol.mesh.t - protocol.start
                                protocol.mesh.cpu.add(self.node, "poll", POLL, partial(self.resume, tx))
                    return replies

                def resume(self, tx):
                    choice = self.planned()
                    require(choice is not None, "no pending debit")
                    w, cmd = choice
                    require(cmd["kind"] == "debit" and cmd["tx"] == tx, "wrong local dependency")
                    messages = self.wallets[w].start(cmd)
                    self.stats["starts"] += 1
                    if self.node == COLLECTOR:
                        events[tx].update(debit_queued=queued[tx], debit_started=protocol.mesh.t - protocol.start)
                    protocol.dispatch(protocol.actors, messages)

            with patch.object(i1, "Local", Local):
                return super().settle(epoch, balances, certs)

    return Concurrent

def trial(root, variant, case):
    dest = root / variant / case
    dest.mkdir(parents=True)
    events = {}
    timeout = 21 if case.endswith("21") else 16
    runner = (experiment("off", dest, events) if case == "off"
              else parallel(case.removesuffix("21"), dest, events))
    with patch.object(run, "Protocol", runner), patch.object(fallback, "WAIT", timeout):
        row = run.execute(workload(), variant, dest / "journals", faults=False)
    row.update(events=events, case=case, timeout=timeout)
    (dest / "row.json").write_bytes(encode(row))
    print(variant, case, events[0], flush=True)


def audit(folder):
    baseline = json.loads(Path(__file__).with_name("fallback.json").read_text())
    rows = {(v, c): json.loads((folder / v / c / "row.json").read_bytes())
            for v in VARIANTS for c in CASES}
    summary = []
    for case in CASES:
        run.compare([rows[v, case] for v in VARIANTS])
        for v in VARIANTS:
            row, off = rows[v, case], rows[v, "off"]
            events, m = row["events"], row["metrics"]
            require(row["case"] == case and row["variant"] == v and
                    row["scenario_hash"] == baseline["scenario"], "input mismatch")
            require(row["timeout"] == (21 if case.endswith("21") else 16), "retry setting")
            require(row["results"] == off["results"] and row["balances"] == off["balances"]
                    and all(row["replay"][k] == baseline[k] for k in ("order", "state")),
                    "accounting or replay changed")
            require(events.keys() == off["events"].keys() and len(events) == m["accepted"] == 28
                    and m["rejected"] == m["blocks"] == 14, "successful transfers only")
            check_receipts(folder / v / case, events)
            starts, delivery = [], []
            for t in events.values():
                require(t["hold"] < t["credit"] < t["block"], "settlement order")
                if case == "off":
                    require("notice_queued" not in t and "notice" not in t, "control")
                    continue
                require(t["notice_queued"] == t["hold"] == t["debit_queued"], "queue barrier")
                delay = t["debit_started"] - t["hold"]
                require(0 <= delay <= 1 and t["debit_started"] < t["credit"], "late start")
                starts.append(delay)
                require(t["attempts"] == 1 + int("retry" in t), "unexpected repeats")
                if case not in ("healthy", "healthy21"):
                    require("retry" in t, "fault did not trigger retry")
                if "retry" in t:
                    require(t["retry"] - t["hold"] == row["timeout"], "wrong timer")
                if case == "both":
                    require("notice" not in t and "ack" not in t and t["acks"] == 0
                            and t["debit_started"] < t["primary_lost"] < t["backup_lost"]
                            and "unconfirmed" in t, "lost both paths")
                    continue
                require(t["acks"] == 1 + int("retry" in t and case.startswith("healthy")),
                        "missing or unexpected acknowledgement")
                require(t["debit_started"] < t["notice"] <= t["ack"]
                        and t["notice"] < t["credit"], "payment waited for delivery")
                if case.startswith("drop"):
                    require("primary_lost" in t and t["route"] == "backup", "fallback")
                else:
                    require(t["route"] == "direct", "direct route")
                require(("ack_dropped" in t) == (case == "ack_loss"), "ACK loss")
                require(t["duplicates"] == t["attempts"] - 1 - int(case.startswith("drop")),
                        "duplicate count")
                delivery.append(t["notice"] - t["hold"])
            summary.append(dict(variant=v, case=case, accepted=m["accepted"],
                                rejected=m["rejected"], same_slot=starts.count(0),
                                next_slot=starts.count(1), delivered=len(delivery),
                                median_delivery=median(delivery) if delivery else None,
                                retries=sum("retry" in t for t in events.values()),
                                duplicates=sum(t.get("duplicates", 0) for t in events.values()),
                                hop_bytes=m["hop_bytes"], cpu=m["cpu_used"], ticks=m["ticks"],
                                example=events["0"]))
    report = dict(scenario=baseline["scenario"], order=baseline["order"],
                  state=baseline["state"], trials=summary)
    (folder / "parallel.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("S01 PASS", len(summary), "trials")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    require(__debug__, "use Python without -O")
    if not args.audit_only:
        args.folder.mkdir(parents=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = [pool.submit(trial, args.folder, v, case) for case in CASES for v in VARIANTS]
            for job in jobs:
                job.result()
    audit(args.folder)


if __name__ == "__main__":
    main()
