"""S02 Q10: stop before order certification, resume, and replay the durable result."""
import argparse
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from contextlib import closing
from copy import deepcopy
import json
import os
from pathlib import Path
from shutil import copytree
import sqlite3
import subprocess
import sys
from unittest.mock import patch

from partial_order import (EXIT, PublicationProbe, VARIANTS, agreement, audit_credits, batch,
                           execute, old, require, scenario, trial, NoticeProtocol)

HERE = Path(__file__).resolve()
CUTS = ("pending", "opening", "R", "A", "B", "first_A", "first_B")


def crash(out, variant, cut):
    probe = PublicationProbe("overlap")
    original_save = batch.Node.save
    original_mark = probe.mark

    def stop():
        require("first_block" in probe.events and "last_block" not in probe.events
                and "settle4" not in probe.events, "cut outside propagation")
        os._exit(EXIT)

    def mark(name, tick):
        original_mark(name, tick)
        if cut == "pending" and name == "first_block":
            stop()

    def save(node, state):
        original_save(node, state)
        r = state["rounds"].get("4")
        if r and state["epoch"] == 3:
            if cut == "opening" or cut == "first_" + r["phase"] or (
                    cut == r["phase"] and len(r["responses"]) == 1):
                stop()

    probe.mark = mark
    with patch.object(batch.Node, "save", save):
        trial(out / "original", variant, True, "burst", probe=probe)
    raise AssertionError("stop missed")


def inspect_cut(out, cut):
    root = out / "original"
    states = [agreement(root / "state", n) for n in old.MEMBERS]
    require(not (root / "state/window4").exists(), "premature financial execution")
    rounds = [s["rounds"].get("4") for s in states]
    for n, s in enumerate(states):
        require(s["epoch"] == 3 and "4" not in s["certs"] and len(s["pending"]) == 3,
                "unexpected certificate or missing requests")
        with closing(sqlite3.connect(root / f"audit/replica{n}.db")) as db:
            require(db.execute("SELECT height FROM commits ORDER BY height").fetchall() == [(1,), (2,)],
                    "wrong journal height")
    if cut == "pending":
        require(not any(rounds), "vote already started")
    elif cut == "opening":
        require(sum(bool(r) for r in rounds) == 1, "wrong local start count")
    elif cut.startswith("first_"):
        require(all(rounds) and sum(r["phase"] == cut[-1] for r in rounds) == 1,
                "expected replicas at different phases")
    else:
        require(any(r and r["phase"] == cut and len(r["responses"]) == 1 for r in rounds),
                "partial response not persisted")
    return states


def jobs(folder):
    return [(folder / f"{v}-{cut}", v, cut) for cut in CUTS for v in VARIANTS]


def stop(job):
    out, variant, cut = job
    out.mkdir()
    cmd = [sys.executable, "-B", str(HERE), str(out), "--child", variant, cut]
    require(subprocess.run(cmd).returncode == EXIT, "missing process stop")
    inspect_cut(out, cut)
    print("STOP", variant, cut, flush=True)


def reject_controls(protocol, epoch, requests, states, resume):
    failures = []

    def reject(name, n, change):
        altered = deepcopy(states)
        change(altered[n])
        with patch.object(protocol.mesh.cpu, "add", side_effect=AssertionError("premature scheduling")):
            try:
                resume(protocol, epoch, requests, altered)
            except ValueError:
                failures.append(name)
            else:
                raise AssertionError("accepted " + name)

    reject("wrong_parent", 2, lambda s: s.update(root="0"*64))
    reject("wrong_history", 2, lambda s: s["done"].pop())
    reject("missing_pending", 2, lambda s: s["pending"].popitem())
    reject("bad_signature", 2, lambda s: next(iter(s["pending"].values())).update(signature="0"*64))
    active = [n for n, s in states.items() if "4" in s["rounds"]]
    if active:
        for field, value in (("phase", "unknown"), ("token", 0), ("decided", True), ("v", "[]")):
            reject("wrong_" + field, active[-1], lambda s: s["rounds"]["4"].update({field: value}))
        reject("wrong_snapshot", active[-1], lambda s: s["rounds"]["4"]["R"].append([0, "[]"]))
    require(all(node.load() == states[n] for n, node in protocol.replicas.items()), "altered store")
    return failures


def retry_cut(out, variant):
    state = copytree(out / "original/state", out / "retry-state")
    save = batch.Node.save

    def halt(node, data):
        before = node.load()["rounds"].get("4")
        save(node, data)
        if before and data["epoch"] == 3 and data["rounds"]["4"]["token"] > before["token"]:
            os._exit(EXIT)

    with patch.object(batch.Node, "save", halt), \
         patch("network.request_proof", side_effect=AssertionError("re-sign")):
        execute(scenario(variant), variant, out / "interrupted", False, notice_state=state)
    raise AssertionError("second cut missed")


def recover(job):
    out, variant, cut = job
    data = scenario(variant)
    before = inspect_cut(out, cut)
    active = {n: s["rounds"]["4"] for n, s in enumerate(before) if "4" in s["rounds"]}
    info = dict(variant=variant, cut=cut, phases=[s["rounds"].get("4", {}).get("phase") for s in before],
                responses=sum(len(r["responses"]) for r in active.values()))
    baseline = json.loads(HERE.with_name("publication_overlap.json").read_text())
    ref = next(x for x in baseline if x["variant"] == variant and x["load"] == "burst"
               and x["schedule"] == "overlap")
    state = copytree(out / "original/state", out / "state")
    resume = NoticeProtocol.resume_unfinished_order
    save = batch.Node.save
    renewed = set()
    delayed = []

    def check_save(node, current):
        save(node, current)
        n = node.node
        if n not in active or n in renewed or current["epoch"] != 3:
            return
        old_round = active[n]
        r = node.load()["rounds"]["4"]
        require(r == dict(old_round, token=old_round["token"]+1, responses={}),
                "restart discarded history or retained responses")
        renewed.add(n)
        for msg in old_round["responses"].values():
            require(not node.receive(msg) and node.load() == current, "stale response changed state")
            delayed.append(n)

    def checked(protocol, epoch, requests, states):
        require(epoch == 4 and "rejected_controls" not in info, "unexpected retry")
        info["rejected_controls"] = reject_controls(protocol, epoch, requests, states, resume)
        with patch.object(batch.Node, "save", check_save):
            return resume(protocol, epoch, requests, states)

    with patch("network.request_proof", side_effect=AssertionError("payment re-signed")), \
         patch.object(NoticeProtocol, "resume_unfinished_order", checked):
        for attempt in ("resume", "repeat"):
            row = execute(data, variant, out / attempt, False, notice_state=state)
            m = row["metrics"]
            require(row["balances"] == ref["balances"] and
                    all(row["replay"][k] == ref[k] for k in ("order", "state")) and
                    all(m[k] == ref[k] for k in ("accepted", "rejected")), "economic divergence")
            ids = audit_credits(state, out / attempt, data)
            stores = [agreement(state, n) for n in old.MEMBERS]
            require(all(s["epoch"] == 4 and s["root"] == ref["order"] and not s["pending"]
                        and len(s["done"]) == len(set(s["done"])) == 12 for s in stores), "bad order")
            if attempt == "resume":
                require(renewed == set(active) and len(delayed) == info["responses"]
                        and m.get("order_rounds_resumed", 0) == len(active)
                        and m.get("order_late_starts", 0) == 3-len(active), "retry coverage")
                info.update(resumed=len(active), late_starts=3-len(active), stale_ignored=len(delayed),
                            accepted=m["accepted"], rejected=m["rejected"], credited=ids,
                            order=row["replay"]["order"], state=row["replay"]["state"],
                            balances=row["balances"])
                prior = stores
            else:
                require(stores == prior and ids == info["credited"] and not m.get("notice_primary", 0),
                        "repeat changed order or credits")
                info["repeat_unchanged"] = True

    if cut == "B":
        cmd = [sys.executable, "-B", str(HERE), str(out), "--retry-child", variant]
        require(subprocess.run(cmd).returncode == EXIT, "retry process did not stop")
        saved = copytree(out / "retry-state", out / "second-state")
        interrupted = [agreement(saved, n) for n in old.MEMBERS]
        require(all(s["epoch"] == 3 and "4" not in s["certs"] for s in interrupted)
                and sum(a != b for a, b in zip(before, interrupted, strict=True)) == 1,
                "unexpected partial token renewal")
        with patch("network.request_proof", side_effect=AssertionError("payment re-signed")):
            row = execute(data, variant, out / "second", False, notice_state=saved)
        require(row["balances"] == ref["balances"] and all(row["replay"][k] == ref[k]
                for k in ("state", "order")) and audit_credits(saved, out / "second", data) == info["credited"],
                "repeat interruption changed result")
        info["second_restart"] = True
    (out / "result.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    print("PASS", variant, cut, info["phases"], info["stale_ignored"], flush=True)
    return info


def recover_all(folder, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(recover, jobs(folder)))
    with (folder / "unfinished_order.json").open("x") as f:
        json.dump(results, f, indent=2, sort_keys=True)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--child", nargs=2)
    mode.add_argument("--retry-child", choices=VARIANTS)
    mode.add_argument("--cuts-only", action="store_true")
    mode.add_argument("--resume-only", action="store_true")
    args = parser.parse_args()
    if args.retry_child:
        return retry_cut(args.folder, args.retry_child)
    if args.child:
        return crash(args.folder, *args.child)
    if not args.resume_only:
        args.folder.mkdir()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(stop, jobs(args.folder)))
    if not args.cuts_only:
        recover_all(args.folder, args.workers)


if __name__ == "__main__":
    main()
