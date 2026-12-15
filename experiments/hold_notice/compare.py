"""Run or audit the entire isolated receipt matrix, including negative controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack, closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
from statistics import median
import tempfile
from unittest.mock import patch

from notice import (MODES, REPAIRS, VARIANTS, COLLECTOR, trial, run, encode, decode,
                    valid, persist, old, i1, signed, require, workload)
from network import configure
from system_address import identity
from h3_transfer_proofs import payment_network
from h3_wallet_replica import digest

FIELDS = ("ticks", "hop_bytes", "cpu_used")


def check_receipts(directory, events):
    seen = set()
    for path in directory.glob("wallet-*.db"):
        dest = int(path.stem.split("-")[1])
        with closing(sqlite3.connect(path)) as db:
            for (blob,) in db.execute("SELECT packet FROM receipts"):
                packet = decode(blob)
                tx = str(packet["owner"]["request"]["tx"])
                require(tx not in seen and events[tx]["payload"] == len(blob), "receipt size/identity")
                require(packet["owner"]["request"]["destination"] == dest, "misdelivery")
                seen.add(tx)
    require(seen == {tx for tx, t in events.items() if "notice" in t}, "durable receipts")


def negative_controls(directory, variant):
    with closing(sqlite3.connect(directory / "wallet-1.db")) as db:
        packet = next(p for (b,) in db.execute("SELECT packet FROM receipts")
                      if (p := decode(b))["owner"]["request"]["tx"] == 0)
    with ExitStack() as stack:
        stack.enter_context(payment_network(identity(workload(), variant)))
        configure(stack, 5)
        r = packet["owner"]["request"]
        require(r["amount"] == 5 * run.ATOMS and r["fee"] == 2_500_000, "5 UCSN case")
        stack.enter_context(patch.object(i1.batch, "REQUESTS", {0: r}))
        root = packet["root"]
        order = [packet["hold"]["command"]["proof"]]
        require(valid(packet, 1, root, order), "positive control")
        require(not valid(packet, 0, root, order) and not valid(packet, 1, "other", order)
                and not valid(packet, 1, root, []), "wrong destination, root or order")
        for fault in ("amount", "vote", "owner", "envelope", "quorum"):
            copy = deepcopy(packet)
            if fault == "amount":
                copy["hold"]["command"]["amount"] += 1
            if fault == "vote":
                copy["hold"]["responses"][0]["sig"] = ""
            if fault == "owner":
                copy["owner"]["signature"] = ""
            if fault == "quorum":
                copy["hold"]["responses"].pop()
            if fault == "envelope":
                copy["sig"] = ""
            else:
                del copy["sig"]
                copy = signed(old.KEYS, COLLECTOR, copy)
            require(not valid(copy, 1, root, order), "accepted " + fault)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "copy.db"
            require(persist(path, packet) and not persist(path, packet), "duplicate notice")


def interval(values):
    return [min(values), median(values), max(values)]


def compare(parent):
    rows = {(v, m): json.loads((parent / v / m / "row.json").read_bytes())
            for v in VARIANTS for m in MODES}
    for mode in MODES:
        run.compare([rows[v, mode] for v in VARIANTS])
    summary = []
    for v in VARIANTS:
        base = rows[v, "off"]
        negative_controls(parent / v / "system", v)
        for mode in MODES:
            r = rows[v, mode]
            require(r["variant"] == v and r["scenario_hash"] == digest(workload()), "wrong input")
            for key in ("results", "balances", "supply_cap"):
                require(r[key] == base[key], f"{v} {mode} different {key}")
            require(all(r["replay"][k] == base["replay"][k] for k in ("order", "state")),
                    "restored order or balances changed")
            ev = r["events"]
            check_receipts(parent / v / mode, ev)
            require(ev.keys() == base["events"].keys() and len(ev) == 28, "wrong transfers")
            m = r["metrics"]
            require(m["accepted"] == 28 and m["rejected"] == m["blocks"] == 14, "counts")
            def delta(control):
                ref = rows[v, control]["metrics"]
                return {k: m[k] - ref[k] for k in FIELDS}
            entry = dict(variant=v, mode=mode, totals={k: m[k] for k in FIELDS},
                         vs_off=delta("off"), example=ev["0"], checkpoint=r["replay"]["checkpoint"])
            if mode in REPAIRS:
                entry["vs_peer"] = delta("peer")
                entry["vs_notice"] = delta("direct" if mode == "direct_recover" else "system")
            if mode in REPAIRS + ("peer",):
                require(all(t["hold"] < t["repair"] < t["credit"] for t in ev.values()),
                        "wrong repair order")
                entry["repairs"] = len(ev)
            if mode == "lost":
                require(all("lost" in t and "notice" not in t for t in ev.values()), "loss coverage")
            if mode in REPAIRS + ("direct", "system"):
                require(all(t["hold"] < t["notice"] < t.get("repair", t["credit"]) <=
                            t["credit"] < t["block"] for t in ev.values()), "late notice")
                entry["receipts"] = len(ev)
                entry["payload_bytes"] = sum(t["payload"] for t in ev.values())
                entry["delivery"] = interval([t["notice"] - t["hold"] for t in ev.values()])
                entry["lead"] = interval([t["credit"] - t["notice"] for t in ev.values()])
                entry["lead_vs_off"] = interval([base["events"][tx]["credit"] - t["notice"]
                                                  for tx, t in ev.items()])
                require(entry["lead_vs_off"][0] > 0, "lead depends on delaying settlement")
            summary.append(entry)
    return dict(seed=402, input_hash=base["scenario_hash"], order=base["replay"]["order"],
                financial_state=base["replay"]["state"], per_trial=dict(blocks=14, accepted=28,
                rejected=14), intervals=["min", "median", "max"], trials=summary)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if not args.audit_only:
        args.folder.mkdir(parents=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = [pool.submit(trial, v, m, args.folder) for m in MODES for v in VARIANTS]
            for job in jobs:
                job.result()
    data = compare(args.folder)
    (args.folder / "summary.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                                              encoding="utf-8")
    print("PASS", len(data["trials"]), data["financial_state"])


if __name__ == "__main__":
    main()
