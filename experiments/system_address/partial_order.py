"""S02: hard process stops between durable copies of the fourth order certificate."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from shutil import copytree
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest.mock import patch

from publication_overlap import PublicationProbe, VARIANTS, trial, require
from catchup import workload, LAB
from network import batch, old, decode
from run import execute
from hold_notices import NoticeProtocol, confirmed_credits

EXIT = 73
HERE = Path(__file__).resolve()


def scenario(variant):
    data = workload(variant)
    data["blocks"].append(json.loads((LAB / "scenario.json").read_text())["blocks"][3])
    return data


def crash(out, variant, count):
    class StopAfterSave(PublicationProbe):
        def mark(self, name, tick):
            super().mark(name, tick)
            if name.startswith("cert.") and sum(k.startswith("cert.") for k in self.events) == count:
                require("settle4" not in self.events and "last_block" not in self.events, "late stop")
                (out / "cut.json").write_text(json.dumps({k: v-self.events["start"]
                    for k, v in self.events.items() if k.startswith("cert.")}))
                os._exit(EXIT)

    trial(out / "original", variant, True, "burst", probe=StopAfterSave("overlap"))
    raise AssertionError("certificate stop missed")


def agreement(state, n):
    path = state / f"agreement{n}.db"
    require(path.is_file(), "missing order store")
    with closing(sqlite3.connect(path)) as db:
        return decode(db.execute("SELECT v FROM data WHERE k='state'").fetchone()[0])


def inspect_cut(out, variant, count):
    root = out / "original"
    state = root / "state"
    cut = json.loads((out / "cut.json").read_text())
    stores = [agreement(state, n) for n in old.MEMBERS]
    saved = [n for n, s in enumerate(stores) if "4" in s["certs"]]
    require(len(saved) == count and set(cut) == {f"cert.{n}" for n in saved}, "wrong cut")
    require(not (state / "window4").exists(), "premature financial window")
    for n, s in enumerate(stores):
        require((s["epoch"], len(s["pending"])) == ((4, 0) if n in saved else (3, 3)),
                "unexpected durable membership")
        with closing(sqlite3.connect(root / f"audit/replica{n}.db")) as db:
            require(db.execute("SELECT height FROM commits ORDER BY height").fetchall() == [(1,), (2,)],
                    "wrong interrupted journal")
    return dict(variant=variant, saved=saved, cut=cut, journal_height=2)


def stop(job):
    out, variant, count = job
    out.mkdir()
    cmd = [sys.executable, "-B", str(HERE), str(out), "--child", variant, str(count)]
    result = subprocess.run(cmd)
    require(result.returncode == EXIT, "child did not stop after SQLite commit")
    return inspect_cut(out, variant, count)


def jobs(folder):
    return [(folder / f"{v}-{c}", v, c) for v in VARIANTS for c in (1, 2)]


def rejection_checks(protocol, epoch, requests, states, repair):
    holders = [n for n, s in states.items() if "4" in s["certs"]]
    missing = next(n for n in states if n not in holders)
    checked = []

    def reject(name, change):
        altered = deepcopy(states)
        change(altered[holders[-1]], altered[missing])
        with patch.object(protocol, "dispatch", side_effect=AssertionError("premature transmission")):
            try:
                repair(protocol, epoch, requests, altered)
            except ValueError:
                checked.append(name)
            else:
                raise AssertionError("accepted " + name)

    reject("one_vote", lambda s, _: s["certs"]["4"]["responses"].pop())
    reject("bad_signature", lambda s, _: s["certs"]["4"]["responses"][0].update(sig="0"*64))
    reject("old_order", lambda s, _: s["certs"].update({"4": s["certs"]["3"]}))
    reject("wrong_parent", lambda _, m: m.update(root="0"*64))
    reject("incomplete_pending", lambda _, m: m["pending"].popitem())
    reject("different_history", lambda _, m: m["done"].pop())
    require(all(node.load() == states[n] for n, node in protocol.replicas.items()), "mutated control")
    return checked


def audit_credits(state, directory, data):
    with closing(sqlite3.connect(directory / "replica0.db")) as db:
        records = [decode(raw)["body"] for raw, in db.execute("SELECT body FROM commits ORDER BY height")]
    require([r["height"] for r in records] == [1, 2, 3, 4], "incorrect journal heights")
    accepted = sorted(tx for r in records for tx in r["payload"]["tx"])
    expected = sorted((tx, d, amount) for block in data["blocks"]
                      for tx, _, d, amount, _ in block["payments"] if tx in accepted)
    require(len(accepted) == len(set(accepted)) == len(expected) == 8, "duplicate or missing execution")
    for n in old.MEMBERS:
        with closing(sqlite3.connect(state / f"acks{n}.db")) as db:
            credits = sorted((e["tx"], d, e["amount"]) for d in range(len(data["opening"]))
                             for e in confirmed_credits(db, d))
            require(credits == expected, "wrong final credits")
    return accepted


def interrupt_repair(out, variant):
    # A second crash after the first missing node saves the relayed proof.
    state = copytree(out / "original/state", out / "interrupted-state")
    save = batch.Node.save

    def halt(node, data):
        previous = node.load()["epoch"]
        save(node, data)
        if previous == 3 and data["epoch"] == 4:
            os._exit(EXIT)

    with patch.object(batch.Node, "save", halt), \
         patch("network.request_proof", side_effect=AssertionError("payment re-signed")), \
         patch.object(batch.Node, "start", side_effect=AssertionError("order restarted")):
        execute(scenario(variant), variant, out / "interrupted-repair", False, notice_state=state)
    raise AssertionError("repair stop missed")


def check_second_restart(out, variant, info, data):
    state = copytree(out / "interrupted-state", out / "second-state")
    holders = [n for n in old.MEMBERS if "4" in agreement(state, n)["certs"]]
    require(len(holders) == 2 and info["saved"][0] in holders and not (state / "window4").exists(),
            "wrong second crash position")
    with patch("network.request_proof", side_effect=AssertionError("payment re-signed")), \
         patch.object(batch.Node, "start", side_effect=AssertionError("order restarted")):
        row = execute(data, variant, out / "second-resume", False, notice_state=state)
    require(row["metrics"]["order_copies_restored"] == 1 and row["balances"] == info["balances"]
            and all(row["replay"][k] == info[k] for k in ("order", "state"))
            and audit_credits(state, out / "second-resume", data) == info["credited"],
            "second restart changed execution")
    info["second_restart"] = dict(saved=holders, copies_restored=1, matched=True)


def resume(out, variant, count):
    info = inspect_cut(out, variant, count)
    state = copytree(out / "original/state", out / "state")
    data = scenario(variant)
    baseline = json.loads(HERE.with_name("publication_overlap.json").read_text())
    ref = next(r for r in baseline if r["variant"] == variant and r["load"] == "burst"
               and r["schedule"] == "overlap")
    require(all(t == ref["timeline"][k] for k, t in info["cut"].items()), "control cut drift")
    repair = NoticeProtocol.repair_partial_order

    def checked(protocol, epoch, requests, states):
        require(epoch == 4 and "rejected_controls" not in info, "unexpected repair")
        info["rejected_controls"] = rejection_checks(protocol, epoch, requests, states, repair)
        return repair(protocol, epoch, requests, states)

    with patch.object(NoticeProtocol, "repair_partial_order", checked), \
         patch("network.request_proof", side_effect=AssertionError("payment re-signed")), \
         patch.object(batch.Node, "start", side_effect=AssertionError("order restarted")):
        for attempt in ("resume", "repeat"):
            row = execute(data, variant, out / attempt, False, notice_state=state)
            m = row["metrics"]
            require(row["balances"] == ref["balances"] and
                    all(row["replay"][k] == ref[k] for k in ("order", "state")) and
                    all(m[k] == ref[k] for k in ("accepted", "rejected")), "financial divergence")
            require(m.get("order_reannouncements", 0) == (count if attempt == "resume" else 0)
                    and m.get("order_copies_restored", 0) == (3-count if attempt == "resume" else 0),
                    "wrong recovery coverage")
            ids = audit_credits(state, out / attempt, data)
            stores = [agreement(state, n) for n in old.MEMBERS]
            require(all(s["epoch"] == 4 and s["root"] == ref["order"] and not s["pending"]
                        and len(set(s["done"])) == len(s["done"]) == 12 for s in stores),
                    "unfinished or duplicate order")
            if attempt == "resume":
                info.update(copies_restored=3-count, accepted=m["accepted"], rejected=m["rejected"],
                            order=row["replay"]["order"], state=row["replay"]["state"],
                            balances=row["balances"], credited=ids)
                prior = stores
            else:
                require(stores == prior and ids == info["credited"] and not m.get("notice_primary", 0),
                        "non-idempotent replay")
                info["repeat_unchanged"] = True
    if count == 1:
        check_second_restart(out, variant, info, data)
    (out / "result.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")


def run_case(job):
    stop(job)
    out, variant, count = job
    if count == 1:
        result = subprocess.run([sys.executable, "-B", str(HERE), str(out), "--interrupt-repair", variant])
        require(result.returncode == EXIT, "repair interruption failed")
    subprocess.run([sys.executable, "-B", str(HERE), str(out), "--resume", variant, str(count)], check=True)
    return json.loads((out / "result.json").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--child", nargs=2)
    mode.add_argument("--resume", nargs=2)
    mode.add_argument("--interrupt-repair", choices=VARIANTS)
    args = parser.parse_args()
    if args.interrupt_repair:
        return interrupt_repair(args.folder, args.interrupt_repair)
    if args.child or args.resume:
        v, c = args.child or args.resume
        return (crash if args.child else resume)(args.folder, v, int(c))
    args.folder.mkdir()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(run_case, jobs(args.folder)))
    (args.folder / "partial_order.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    for row in results:
        print(row["variant"], row["saved"], row["copies_restored"], row["repeat_unchanged"])


if __name__ == "__main__":
    main()
