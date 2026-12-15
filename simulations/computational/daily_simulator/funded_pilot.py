"""Run a resumable V1 research pilot against verified SIM-013 input."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import time
import tracemalloc
from contextlib import closing
from datetime import date
from fractions import Fraction
from pathlib import Path

from economy import Config
from funded import Actors, Funded
from funded_checkpoint import Journal
from history import Flow, PIN, digest, load
from simulate import encode, free_space, source_identity, write_json

METRICS = ("demand_atoms", "fulfilled_atoms", "unfulfilled_atoms", "fees", "operations",
           "normal", "activity_miner", "activity_community", "remint_miner", "remint_community",
           "paid", "fulfilled", "unfulfilled")
SAVE_INTERVAL = 7


def replay(days, models, market, journal, settings, stop_after_days=None, space_check=None, on_checkpoint=None):
    begin, models = journal.resume(models)
    end = len(days) if stop_after_days is None else min(len(days), begin + stop_after_days)
    external = settings.get("external", {})
    for chunk in range(begin, end, SAVE_INTERVAL):
        if space_check is not None:
            space_check()
        next_day = min(end, chunk + SAVE_INTERVAL)
        with journal.database:
            for index in range(chunk, next_day):
                day = days[index]
                values = external.get(day.time.isoformat(), {})
                price = Fraction(values["price_per_atom"]) if "price_per_atom" in values else None
                cost = Fraction(values["cost"]) if "cost" in values else None
                for model in models:
                    cfg = model.config
                    volume, origin = market.value(day, Fraction(cfg.gap_factor))
                    def on_transfer(sequence, result, weight):
                        journal.record_event(index, cfg.name, sequence, result, weight)
                    row = model.advance(index, day, volume, origin, reports=values.get("food_reports"),
                                        price=price, cost=cost, on_transfer=on_transfer)
                    journal.record_day(index, cfg.name, row)
            journal.commit(next_day, models)
        if on_checkpoint is not None:
            on_checkpoint(next_day)
    return end, models


def export(journal, models, path, days):
    totals = {model.config.name: dict.fromkeys(METRICS, 0) for model in models}
    origins = {model.config.name: {} for model in models}
    terminal = {}
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = None
        for scenario, row in journal.rows():
            for key in METRICS:
                totals[scenario][key] += row[key]
            series = origins[scenario]
            origin = row["origin"]
            series[origin] = series.get(origin, 0) + 1
            terminal[scenario] = row
            if writer is None:
                writer = csv.DictWriter(stream, ["scenario", *row])
                writer.writeheader()
            writer.writerow(dict(scenario=scenario, **{
                key: encode(value) if isinstance(value, (list, tuple, dict)) else value
                for key, value in row.items()
            }))
    temporary.replace(path)
    return dict(totals=totals, terminal=terminal, volume_origins=origins, days=days,
                wallets={model.config.name: [
                    dict(id=w.identifier, created=w.created, balance=w.balance,
                         incoming=w.reference.received, outgoing=w.reference.sent,
                         earned=w.earned, pending=w.pending, paid_at=w.paid_at,
                         fee_earned=w.fee_earned, fee_pending=w.fee_pending,
                         last_owner_activity=w.last_owner_activity, excluded_until=w.excluded_until)
                    for w in model.wallets.values()
                ] for model in models})


def hash_file(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--settings", type=Path, default=Path(__file__).with_name("funded_pilot.json"))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2010, 12, 31))
    parser.add_argument("--system-drive", type=Path, default=Path("C:/"))
    parser.add_argument("--manifest-sha256", default=PIN)
    parser.add_argument("--test-report", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--stop-after-days", type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", args.run_id):
        parser.error("Invalid run ID")
    if args.stop_after_days is not None and args.stop_after_days <= 0:
        parser.error("--stop-after-days must be positive")
    free_space(args.results, args.system_drive)
    source, provenance = load(args.data, args.manifest_sha256)
    history = tuple(row for row in source if row.blocks is not None)
    if args.end < history[0].time or args.end > history[-1].time:
        parser.error("Requested end outside observed network coverage")
    days = tuple(row for row in history if row.time <= args.end)
    settings = json.loads(args.settings.read_text(encoding="utf-8-sig"))
    actors = Actors(**settings["actors"])
    models = [Funded(Config(**scenario), actors) for scenario in settings["scenarios"]]
    if not 1 <= len(models) <= 16 or len({model.config.name for model in models}) != len(models):
        parser.error("Use 1–16 distinct scenario names")
    market = Flow(history if not settings["calibration"].get("causal") else days,
                  **settings["calibration"])
    code = source_identity()
    for name in ("funded.py", "wallet.py", "demand.py", "funded_pilot.py", "funded_checkpoint.py"):
        code[name] = digest(Path(__file__).with_name(name).read_bytes())
    path = args.results / args.run_id
    identity = dict(run_id=args.run_id, mode="R2-pilot", code=code,
                    code_revision=os.environ.get("UCSN_SIM_REVISION"), dataset=provenance,
                    config=settings, end=args.end.isoformat(),
                    test_report_sha256=digest(args.test_report.read_bytes()))
    database = path / "funded.sqlite"
    if args.resume:
        prior = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        if prior != identity or not database.is_file() or digest(
            (path / "tests.log").read_bytes()
        ) != identity["test_report_sha256"]:
            raise ValueError("Resume identity mismatch")
    else:
        path.mkdir()
        shutil.copyfile(args.test_report, path / "tests.log")
        write_json(path / "manifest.json", identity)
    write_json(path / "status.json", dict(state="running", run_id=args.run_id))
    wall, cpu = time.perf_counter(), time.process_time()
    tracemalloc.start()

    try:
        with closing(sqlite3.connect(database)) as connection:
            journal = Journal(connection, identity)
            cursor, models = replay(days, models, market, journal, settings, args.stop_after_days,
                                    lambda: free_space(args.results, args.system_drive),
                                    lambda index: write_json(path / "status.json", dict(
                                        state="running", run_id=args.run_id, days=index,
                                        target_days=len(days))))
            if cursor == len(days):
                summary = export(journal, models, path / "daily_r2.csv", cursor)
                write_json(path / "summary.json", summary)
        complete = cursor == len(days)
        if complete:
            artifacts = ("daily_r2.csv", "summary.json", "manifest.json", "funded.sqlite", "tests.log")
            write_json(path / "checksums.json", {name: hash_file(path / name) for name in artifacts})
        write_json(path / "status.json", dict(state="complete" if complete else "paused",
            run_id=args.run_id, days=cursor, target_days=len(days), scenarios=len(models),
            elapsed_seconds=round(time.perf_counter() - wall, 3),
            cpu_seconds=round(time.process_time() - cpu, 3),
            traced_peak_bytes=tracemalloc.get_traced_memory()[1],
            output_bytes=sum(item.stat().st_size for item in path.iterdir())))
    except (Exception, KeyboardInterrupt) as error:
        write_json(path / "status.json", dict(state="paused" if isinstance(error, KeyboardInterrupt)
                                             else "failed", error=str(error), run_id=args.run_id))
        raise
    print(path)


if __name__ == "__main__":
    main()
