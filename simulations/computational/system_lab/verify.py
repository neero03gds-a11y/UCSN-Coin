"""Reopen the run directory read-only and independently reconstruct all three ledgers."""
import argparse
import json
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing

from model import require
from network import VARIANTS
from h3_wallet_replica import digest
from checkpoint import recover, read_balances, opening
from run import compare


def verify_split(folder):
    scenario = json.loads((folder / "input.json").read_text())
    cap = opening(scenario).cfg.total_atoms
    rows = []
    for v in VARIANTS:
        row = json.loads((folder / f"{v}.json").read_text())
        require(row["variant"] == v and row["supply_cap"] == cap, "variant or supply mismatch")
        require(row["scenario_hash"] == digest(scenario), "scenario mismatch")
        logs = []
        for n in range(3):
            source = folder / v / f"replica{n}.db"
            if not source.exists():
                continue
            with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                logs.append(list(db.execute("SELECT height,root,body FROM commits ORDER BY height")))
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work) / "replay"
            restored = recover(logs, scenario, v, dest)
            require(restored == row["replay"], "summary mismatch")
            with closing(sqlite3.connect(dest / "recovered.db")) as db:
                postings = read_balances(db)
                events = [json.loads(x[0])["body"] for x in
                          db.execute("SELECT body FROM commits ORDER BY height")]
            require(row["balances"] == postings and [x["result"] for x in events] == row["results"],
                    "incorrect balance or event report")
            require(row["metrics"]["accepted"] == sum(len(x["payload"]["tx"]) for x in events if x["payload"] is not None)
                    and row["metrics"]["rejected"] == sum(len(x["rejected"]) for x in events),
                    "incorrect reported transfer counts")
        rows.append(row)
    compare(rows)
    return rows


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--control", type=Path)
    args = p.parse_args()
    rows = verify_split(args.directory)
    if args.control:
        controls = verify_split(args.control)
        for a, b in zip(rows, controls):
            require(a["faults"] != b["faults"] and a["results"] == b["results"] and
                    a["scenario_hash"] == b["scenario_hash"] and a["balances"] == b["balances"]
                    and a["replay"]["order"] == b["replay"]["order"], "control mismatch")
        print("Fault/clean parity PASS")
    print("Verified all three variants. State", rows[0]["replay"]["state"])


if __name__ == "__main__":
    main()
