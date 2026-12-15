"""S02 Q10: stop with unequal pending queues before any vote, then restart."""
import argparse
from concurrent.futures import ProcessPoolExecutor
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
from network import Mesh, USER, encode, decode

HERE = Path(__file__).resolve()
TX = (30, 27, 33)
CUTS = ("none", "one", "two", "split", "pairs", "covered", "eight")


def crash(out, variant, cut):
    probe = PublicationProbe("overlap")
    send, save = Mesh.message, batch.Node.save
    copies = set()
    originals = {}

    def stop():
        require(set(originals) == set(TX) and "settled" not in probe.events, "wrong stop")
        # External client fixture. The network has no access to this file.
        (out / "client.json").write_bytes(encode([originals[tx] for tx in TX]))
        os._exit(EXIT)

    def filter_packet(mesh, kind, src, dst, body, deliver):
        envelope = body if kind == USER else body.get("body", {}) if body.get("kind") == "request" else {}
        if isinstance(envelope, dict) and "signature" in envelope and "request" in envelope:
            tx = envelope["request"]["tx"]
            if tx in TX:
                if kind == USER:
                    originals[tx] = envelope
                if cut == "none":
                    if len(originals) == 3:
                        stop()
                    return
                if cut in ("one", "two", "split", "pairs"):
                    # Drop both direct packets and relays outside the test pattern.
                    index = TX.index(tx)
                    if cut == "pairs":
                        if dst == index:
                            return
                    elif dst != index or index >= {"one": 1, "two": 2, "split": 3}[cut]:
                        return
        return send(mesh, kind, src, dst, body, deliver)

    def after_save(node, state):
        save(node, state)
        if state["epoch"] != 3 or not state["pending"]:
            return
        for item in state["pending"].values():
            copies.add((node.node, item["request"]["tx"]))
        if cut == "covered" and len({tx for n, tx in copies}) == 3:
            stop()
        if len(copies) == {"one": 1, "two": 2, "split": 3, "pairs": 6, "eight": 8}.get(cut):
            stop()

    with patch.object(Mesh, "message", filter_packet), patch.object(batch.Node, "save", after_save):
        trial(out / "original", variant, True, "burst", probe=probe)
    raise AssertionError("cut missed")


def stores(state):
    return [agreement(state, n) for n in old.MEMBERS]


def inspect(out, cut):
    root = out / "original"
    state = root / "state"
    before = stores(state)
    require((state / "submitted-4").is_file() and not (state / "window4").exists(), "wrong boundary")
    for n, s in enumerate(before):
        require(s["epoch"] == 3 and "4" not in s["certs"] and "4" not in s["rounds"]
                and not s["deferred"], "unexpected vote")
        with closing(sqlite3.connect(root / f"audit/replica{n}.db")) as db:
            require(db.execute("SELECT height FROM commits ORDER BY height").fetchall() == [(1,), (2,)],
                    "wrong journal height")
    pending = [sorted(p["request"]["tx"] for p in s["pending"].values()) for s in before]
    counts = [sum(tx in row for row in pending) for tx in TX]
    expected = {"none": [0, 0, 0], "one": [1, 0, 0], "two": [1, 1, 0],
                "split": [1]*3, "pairs": [2]*3}
    if cut in expected:
        require(counts == expected[cut] and max(map(len, pending)) <= 2, "wrong delivery filter")
    elif cut == "covered":
        require(min(counts) == 1 and sum(counts) < 9, "missed first complete union")
    else:
        require(sum(counts) == 8, "wrong near-complete cut")
    return before, pending


def child(out, *args):
    cmd = [sys.executable, "-B", str(HERE), str(out), *args]
    require(subprocess.run(cmd).returncode == EXIT, "process stop missed")


def interrupt(out, variant):
    state = copytree(out / "original/state", out / "retry-state")
    save = batch.Node.save

    def halt(node, data):
        save(node, data)
        if data["epoch"] == 3 and len(data["pending"]) == 2:
            os._exit(EXIT)

    with patch.object(batch.Node, "save", halt), no_sign():
        execute(scenario(variant), variant, out / "interrupted", False, notice_state=state)
    raise AssertionError("relay stop missed")


def no_sign():
    return patch("network.request_proof", side_effect=AssertionError("new client signature"))


def controls(protocol, epoch, requests, states, repair):
    rejected = []

    def reject(name, edit):
        changed = deepcopy(states)
        edit(changed[2])
        with patch.object(protocol, "dispatch", side_effect=AssertionError("sent before validation")):
            try:
                repair(protocol, epoch, requests, changed)
            except ValueError:
                rejected.append(name)
            else:
                raise AssertionError("accepted " + name)

    reject("wrong_parent", lambda s: s.update(root="0"*64))
    reject("wrong_history", lambda s: s["done"].pop())
    reject("unexpected_round", lambda s: s["rounds"].update({"4": {}}))
    reject("deferred_vote", lambda s: s["deferred"].append({}))
    reject("extra_id", lambda s: s["pending"].update({"foreign": next(iter(s["pending"].values()))}))
    reject("invalid_signature", lambda s: next(iter(s["pending"].values())).update(signature="0"*64))
    reject("missing_request", lambda s: s["pending"].clear())
    require(all(node.load() == states[n] for n, node in protocol.replicas.items()), "modified store")
    return rejected


def recover(job):
    out, variant, cut = job
    data = scenario(variant)
    before, pending = inspect(out, cut)
    missing = [tx for tx in TX if all(tx not in row for row in pending)]
    result = dict(variant=variant, cut=cut, pending=pending, missing=missing)
    baseline = json.loads(HERE.with_name("publication_overlap.json").read_text())
    ref = next(x for x in baseline if x["variant"] == variant and x["load"] == "burst"
               and x["schedule"] == "overlap")
    state = copytree(out / "original/state", out / "state")
    repair, agree = NoticeProtocol.recover_admission, NoticeProtocol.agree

    def checked(protocol, epoch, requests, states):
        if cut == "split":
            result["rejected_controls"] = controls(protocol, epoch, requests, states, repair)
        return repair(protocol, epoch, requests, states)

    if missing:
        with no_sign():
            try:
                execute(data, variant, out / "blocked", False, notice_state=state)
            except ValueError as exc:
                require(str(exc) == "missing original signed request", "unexpected rejection")
            else:
                raise AssertionError("unsigned completion")
        require(stores(state) == before and not (state / "window4").exists(), "premature execution")
        for n in old.MEMBERS:
            with closing(sqlite3.connect(out / f"blocked/replica{n}.db")) as db:
                require(db.execute("SELECT height FROM commits ORDER BY height").fetchall()
                        == [(1,), (2,), (3,)], "previous settlement did not finish")
        result["stopped_before_vote"] = True

    def resend(protocol, epoch, requests):
        if epoch == 4 and missing:
            # Explicit client action only after the network-only attempt stopped.
            protocol.requests.update(requests)
            packets = decode((out / "client.json").read_bytes())
            sent = []
            for p in packets:
                tx = p["request"]["tx"]
                if tx in missing:
                    src = (32 + p["request"]["source"]) % len(protocol.mesh.base)
                    node = protocol.replicas[0]
                    protocol.mesh.message(USER, src, 0, p, lambda body:
                        protocol.dispatch(protocol.replicas, node.ingest(body)))
                    sent.append(tx)
            protocol.mesh.drain()
            require(sent == missing, "wrong client retry")
            result["client_retry"] = sent
        return agree(protocol, epoch, requests)

    def verify(path, attempt):
        row = execute(data, variant, out / attempt, False, notice_state=path)
        m = row["metrics"]
        require(row["balances"] == ref["balances"] and
                all(row["replay"][k] == ref[k] for k in ("order", "state")) and
                all(m[k] == ref[k] for k in ("accepted", "rejected")), "economic divergence")
        ids = audit_credits(path, out / attempt, data)
        after = stores(path)
        for prior, current in zip(before, after, strict=True):
            require(all(current["certs"][k] == v for k, v in prior["certs"].items())
                    and current["epoch"] == 4 and current["root"] == ref["order"]
                    and not current["pending"] and len(current["done"]) == len(set(current["done"])) == 12,
                    "unexpected order history")
        if attempt == "resume":
            count = sum(sum(tx in row for row in pending) for tx in TX
                        if not all(tx in row for row in pending))
            require(m.get("admission_reannouncements", 0) == count, "wrong relay count")
            result.update(reannouncements=count, accepted=m["accepted"], rejected=m["rejected"],
                          credited=ids, order=row["replay"]["order"], state=row["replay"]["state"],
                          balances=row["balances"])
        else:
            require(ids == result["credited"], "credits changed")
            if attempt == "repeat":
                require(not m.get("notice_primary", 0) and not m.get("admission_reannouncements", 0),
                        "repeat sent new notices or admissions")
        return after

    with no_sign():
        with patch.object(NoticeProtocol, "agree", resend), \
             patch.object(NoticeProtocol, "recover_admission", checked):
            completed = verify(state, "resume")
        require(verify(state, "repeat") == completed, "repeat changed order")
        result["repeat_unchanged"] = True
        if cut == "split":
            child(out, "--retry-child", variant)
            retry = out / "retry-state"
            partial = stores(retry)
            require(sum(len(s["pending"]) for s in partial) == 4 and all(
                    s["epoch"] == 3 and "4" not in s["rounds"] for s in partial), "wrong relay cut")
            verify(retry, "second")
            result["second_restart"] = True
    print("PASS", variant, cut, missing, result["reannouncements"], flush=True)
    return result


def stop(job):
    out, variant, cut = job
    out.mkdir()
    child(out, "--child", variant, cut)
    print("STOP", variant, cut, inspect(out, cut)[1], flush=True)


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
    if args.child:
        return crash(args.folder, *args.child)
    if args.retry_child:
        return interrupt(args.folder, args.retry_child)
    jobs = [(args.folder / f"{v}-{c}", v, c) for c in CUTS for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        if not args.resume_only:
            args.folder.mkdir()
            list(pool.map(stop, jobs))
        if not args.cuts_only:
            rows = list(pool.map(recover, jobs))
            with (args.folder / "admission_recovery.json").open("x") as f:
                json.dump(rows, f, indent=2, sort_keys=True)
                f.write("\n")


if __name__ == "__main__":
    main()
