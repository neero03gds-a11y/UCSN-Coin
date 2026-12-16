"""Timestamp durable receiver credits while replaying the archived v2 return-load trial."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
import json

import q17_return_payments as trial
from h3_l2_replica import Replica, verify_certificate
from network import Protocol


def measure_case(block, manifest, seed, path, archived):
    phases = {kind: {} for kind in ("hold", "debit", "credit")}
    stamps = {}
    settle = trial.settle_on_feed
    save = Replica.save
    agree = Protocol.agree

    def observed_settle(mesh, feed, start, manifest):
        def observed_save(replica, data):
            save(replica, data)
            state = data["state"]
            cert = data["certs"].get(str(state["height"]))
            if cert is None:
                return
            cmd = cert["command"]
            kind = cmd["kind"]
            if cmd["tx"] != 999 or kind not in phases or replica.node in phases[kind]:
                return
            trial.require(replica.wallet == (1 if kind == "credit" else 0), "wrong wallet")
            trial.require(verify_certificate(cert, replica.members, replica.keys), "invalid proof")
            if kind == "credit":
                committed = replica.state()
                trial.require(committed["credits"].get("999") == 100000 and
                              committed["balance"] == 90100000, "missing durable credit")
            phases[kind][replica.node] = mesh.t - start

        def observed_agree(protocol, *args):
            result = agree(protocol, *args)
            stamps["ordered"] = mesh.t - start
            return result

        with patch.object(Replica, "save", observed_save), patch.object(Protocol, "agree", observed_agree):
            return settle(mesh, feed, start, manifest)

    with patch.object(trial, "settle_on_feed", observed_settle):
        replay = trial.run(block, manifest, seed, path, archived["block_slots"])
    trial.require(replay == archived, "observer changed archived outcome or network timing")
    for times in phases.values():
        trial.require(set(times) == {0, 1, 2}, "missing replica event")
    for n in phases["credit"]:
        trial.require(stamps["ordered"] <= phases["hold"][n] <= phases["debit"][n] <=
                      phases["credit"][n] <= replay["settlement"], "phase timing order")
    first = min(phases["credit"].values())
    last = max(phases["credit"].values())
    return dict(**stamps, first_hold=min(phases["hold"].values()), first_debit=min(phases["debit"].values()),
                first_credit=first, last_credit=last, verified=replay["settlement"],
                after_first=replay["settlement"]-first, after_last=replay["settlement"]-last,
                by_replica=phases)


def main():
    archived = json.loads(Path(__file__).with_name("q17_return_payments.json").read_text())
    block = trial.fixture()
    config = json.loads((trial.LAB/"scenario.json").read_text())
    config["blocks"] = config["blocks"][:1]
    manifest = trial.identity(config, "r2_v2")
    records = []
    with ProcessPoolExecutor(max_workers=3) as executor:
        tasks = [(r, {case: executor.submit(measure_case, block, manifest, r["seed"], r["path"], r[case])
                      for case in ("normal", "surge")}) for r in archived["runs"]]
        for r, pair in tasks:
            records.append(dict(seed=r["seed"], path=r["path"],
                                **{case: task.result() for case, task in pair.items()}))
    summary = {}
    for key in ("ordered", "first_hold", "first_debit", "first_credit", "last_credit",
                "verified", "after_first", "after_last"):
        normal = [r["normal"][key] for r in records]
        surge = [r["surge"][key] for r in records]
        delta = [b-a for a,b in zip(normal, surge, strict=True)]
        summary[key] = dict(normal=trial.stats(normal), surge=trial.stats(surge),
                            delta=trial.stats(delta), slower_pairs=sum(x > 0 for x in delta))
    print(json.dumps(dict(summary=summary, runs=records), indent=2))


if __name__ == "__main__":
    main()
