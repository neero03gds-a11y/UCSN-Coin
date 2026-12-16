"""Measure the S01 recipient inbox during the archived 8T v2 mining return wave."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import json
import sqlite3

import q17_payment_timing
import q17_return_payments as trial
from h3_l2_replica import Replica
from hold_notices import NoticeProtocol, recipient_payments


def measured_run(block, manifest, seed, index, slots):
    times = {}
    original_save = Replica.save

    class ObservedProtocol(NoticeProtocol):
        def __init__(self, stack, work, *args):
            super().__init__(stack, work, *args, settlement_path=work)
            times["start"] = self.mesh.t
            times["mesh"] = self.mesh

        def receive_notice(self, packet, recipient, epoch, parent, root, backup):
            ack = super().receive_notice(packet, recipient, epoch, parent, root, backup)
            with closing(sqlite3.connect(self.receipt_path / f"recipient{recipient}.db")) as db:
                entries = recipient_payments(db, self.ack_logs[0], recipient, epoch, parent, root, self.runtime)
                trial.require(len(entries) == 1, "wallet must show exactly one payment")
                entry = entries[0]
                trial.require((entry["tx"], entry["recipient"], entry["amount"], entry["status"]) ==
                              (999, 1, 100000, "guaranteed_pending"), "incorrect wallet notice")
                trial.require(not recipient_payments(db, self.ack_logs[0], 2, epoch, parent, root, self.runtime),
                              "notice exposed to wrong recipient")
                times.setdefault("notice", self.mesh.t - times["start"])
            return ack

    def observe_save(replica, data):
        original_save(replica, data)
        state = data["state"]
        proof = data["certs"].get(str(state["height"]))
        if proof and proof["command"]["tx"] == 999:
            kind = proof["command"]["kind"]
            if kind in ("hold", "credit"):
                if kind == "credit":
                    trial.require(replica.state()["credits"]["999"] == 100000, "credit not durable")
                times.setdefault(kind, times["mesh"].t - times["start"])

    with patch.object(q17_payment_timing, "Protocol", ObservedProtocol), patch.object(Replica, "save", observe_save):
        network = trial.run(block, manifest, seed, index, slots)
    result = {k: times[k] for k in ("notice", "hold", "credit")}
    trial.require(result["hold"] <= result["notice"] <= network["settlement"], "invalid timing")
    return dict(**result, from_hold=result["notice"]-result["hold"],
                lead=result["credit"]-result["notice"], settlement=network["settlement"],
                q17=network["q17_status"])


def main():
    archive = json.loads(Path(__file__).with_name("q17_return_payments.json").read_text())
    block = trial.fixture()
    config = json.loads((trial.LAB/"scenario.json").read_text())
    config["blocks"] = config["blocks"][:1]
    manifest = trial.identity(config, "r2_v2")
    rows = []
    with ProcessPoolExecutor(max_workers=3) as executor:
        tasks = [(r, {k:executor.submit(measured_run, block, manifest, r["seed"], r["path"], r[k]["block_slots"])
                      for k in ("normal", "surge")}) for r in archive["runs"]]
        for r, pair in tasks:
            rows.append(dict(seed=r["seed"], path=r["path"], **{k:f.result() for k,f in pair.items()}))
    summary = {}
    for case in ("normal", "surge"):
        results = [r[case] for r in rows]
        metrics = {k:trial.stats([r[k] for r in results])
                   for k in ("hold", "notice", "from_hold", "credit", "lead", "settlement")}
        summary[case] = dict(**metrics, notice_before_credit=sum(r["lead"]>0 for r in results),
                             q17_on_time=sum(r["q17"]=="on_time" for r in results))
    print(json.dumps(dict(summary=summary, runs=rows), indent=2))


if __name__ == "__main__":
    main()
