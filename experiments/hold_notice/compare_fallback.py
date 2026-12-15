"""Run or audit all matched direct/relay scenarios. Uses isolated worker processes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json

from compare import check_receipts, interval, negative_controls, FIELDS
from fallback import (CASES, VARIANTS, WAIT, SECOND_WAIT, DELAY, authentic,
                      receipt_ack, require, run, trial, workload, paths, edges)
from network import Mesh
from h3_wallet_replica import digest


def controls():
    args = (b"fixture", 1, "batch", "hold")
    ack = receipt_ack(*args)
    require(authentic(ack, *args), "valid ACK")
    for pos, wrong in enumerate((b"other", 2, "stale", "other")):
        altered = list(args)
        altered[pos] = wrong
        require(not authentic(ack, *altered), "wrong ACK context")
    require(not authentic(dict(ack, sig="bad"), *args), "forged ACK")
    for variant in VARIANTS:
        mesh = Mesh(variant, False)
        for endpoint in range(32, 37):
            primary, system, final, ack = paths(mesh, endpoint)
            shared = paths(mesh, endpoint, legacy=True)[2]
            require(primary[-2:] == shared[-2:], "shared-hop control changed")
            require(not (edges(primary) & (edges(system) | edges(final) | edges(ack))),
                    "route independence")


def check_event(case, t, baseline):
    require(t["hold"] < t["credit"] < t["block"], "ledger timing")
    if case == "off":
        require("notice" not in t, "notice sent when disabled")
        return
    if case != "direct":
        retry = case != "healthy"
        require(t["attempts"] == 1 + retry and ("retry" in t) == retry, "retry count")
        if retry:
            require(t["retry"] - t["hold"] == (6 if case == "short" else WAIT), "timeout")
        if case in ("shared", "both"):
            require("notice" not in t and "ack" not in t and t["acks"] == 0
                    and t["unconfirmed"] == t["retry"] + SECOND_WAIT
                    and "primary_lost" in t and "backup_lost" in t, "false confirmation")
            return
        expect_backup = case in ("drop", "late", "bypass", "repair", "isolated")
        require(t["route"] == ("backup" if expect_backup else "direct"), "wrong winning path")
        require(t["duplicates"] == int(case in ("short", "late", "ack_loss")), "duplicates")
        require(t["acks"] == (2 if case in ("short", "late") else 1)
                and t["notice"] <= t["ack"] and "unconfirmed" not in t, "ACK state")
        require(("ack_dropped" in t) == (case == "ack_loss"), "ACK loss")
        require(("primary_lost" in t) == (case in ("drop", "bypass", "repair", "isolated")),
                "primary loss")
        if case in ("repair", "isolated"):
            require(t["hold"] < t["repair"] < t["credit"], "repair timing")
            if case == "isolated":
                require(t["peer_filtered"] and t["repair_source"] == "recipient"
                        and t["notice"] < t["repair"], "no recipient repair")
            elif t["repair_source"] == "peer":
                require(t["repair"] <= t["proof_checked"], "late replay")
    require(t["hold"] < t["notice"] < min(t["credit"], baseline["credit"]),
            "notification did not beat control credit")


def audit(folder):
    controls()
    rows = {(v, c): json.loads((folder / v / c / "row.json").read_bytes())
            for v in VARIANTS for c in CASES}
    for case in CASES:
        run.compare([rows[v, case] for v in VARIANTS])
    summary = []
    for v in VARIANTS:
        base = rows[v, "off"]
        negative_controls(folder / v / "healthy", v)
        for case in CASES:
            row = rows[v, case]
            require(row["case"] == case and row["variant"] == v
                    and row["scenario_hash"] == digest(workload()), "wrong workload")
            for key in ("results", "balances", "supply_cap"):
                require(row[key] == base[key], f"{case} changed {key}")
            require(all(row["replay"][key] == base["replay"][key] for key in ("order", "state")),
                    "restored outcome diverged")
            events, m = row["events"], row["metrics"]
            require(events.keys() == base["events"].keys() and len(events) == m["accepted"] == 28
                    and m["rejected"] == m["blocks"] == 14, "trial coverage")
            check_receipts(folder / v / case, events)
            for tx, event in events.items():
                check_event(case, event, base["events"][tx])
            def delta(control):
                return {k: m[k] - rows[v, control]["metrics"][k] for k in FIELDS}
            entry = dict(variant=v, case=case, example=events["0"],
                         total={k: m[k] for k in FIELDS}, vs_off=delta("off"),
                         vs_direct=delta("direct"), vs_healthy=delta("healthy"))
            for key in ("notice", "retry", "ack", "unconfirmed"):
                entry[key + "_count"] = sum(key in t for t in events.values())
            entry["duplicates"] = sum(t.get("duplicates", 0) for t in events.values())
            if entry["notice_count"]:
                entry["delivery"] = interval([t["notice"] - t["hold"] for t in events.values()])
                entry["lead_vs_off"] = interval([base["events"][tx]["credit"] - t["notice"]
                                                  for tx, t in events.items()])
            if entry["ack_count"]:
                entry["round_trip"] = interval([t["ack"] - t["hold"] for t in events.values()])
            if case in ("repair", "isolated"):
                require(any(t["b_reply_lost"] for t in events.values()), "no B loss")
                entry["repairs"] = {source: sum(t["repair_source"] == source for t in events.values())
                                    for source in ("peer", "recipient")}
                entry["lost_vote_rounds"] = sum(t["b_reply_lost"] for t in events.values())
            summary.append(entry)
    return dict(seed=402, scenario=base["scenario_hash"], state=base["replay"]["state"],
                order=base["replay"]["order"], first_timeout=WAIT, second_timeout=SECOND_WAIT,
                extra_delay=DELAY, intervals=["min", "median", "max"], trials=summary)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if not args.audit_only:
        args.folder.mkdir(parents=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = [pool.submit(trial, v, case, args.folder) for case in CASES for v in VARIANTS]
            for job in jobs:
                job.result()
    data = audit(args.folder)
    (args.folder / "fallback.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    print("PASS", len(data["trials"]), data["state"])


if __name__ == "__main__":
    main()
