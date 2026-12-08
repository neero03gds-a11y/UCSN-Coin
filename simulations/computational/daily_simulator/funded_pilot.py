"""Run a bounded V1 research pilot against verified SIM-013 input."""
import argparse
import csv
import json
import os
import re
import shutil
import time
import tracemalloc
from dataclasses import asdict
from datetime import date
from fractions import Fraction
from pathlib import Path

from economy import Config
from funded import Actors, Funded
from history import Flow, PIN, digest, load
from simulate import encode, free_space, source_identity, write_json

METRICS = ("demand_atoms", "fulfilled_atoms", "unfulfilled_atoms", "fees", "operations",
           "normal", "activity_miner", "activity_community", "remint_miner", "remint_community",
           "paid", "fulfilled", "unfulfilled")


def run(days, models, market, writer, settings):
    origins = {}
    totals = {model.config.name: dict.fromkeys(METRICS, 0) for model in models}
    terminal = {}
    external = settings.get("external", {})
    for index, day in enumerate(days):
        for model in models:
            cfg = model.config
            volume, origin = market.value(day, Fraction(cfg.gap_factor))
            if model is models[0]:
                origins[origin] = origins.get(origin, 0) + 1
            date_key = day.time.isoformat()
            values = external.get(date_key, {})
            row = model.advance(index, day, volume, origin, reports=values.get("food_reports"),
                                price=Fraction(values["price_per_atom"]) if "price_per_atom" in values else None,
                                cost=Fraction(values["cost"]) if "cost" in values else None)
            for key in METRICS:
                totals[cfg.name][key] += row[key]
            writer.writerow(dict(scenario=cfg.name, **{
                key: encode(value) if isinstance(value, (list, tuple, dict)) else value
                for key, value in row.items()
            }))
            terminal[cfg.name] = row
    return dict(totals=totals, terminal=terminal, volume_origins=origins, days=len(days),
                wallets={model.config.name: [
                    dict(id=w.identifier, created=w.created, balance=w.balance,
                         incoming=w.reference.received, outgoing=w.reference.sent,
                         earned=w.earned, pending=w.pending, paid_at=w.paid_at,
                         last_owner_activity=w.last_owner_activity, excluded_until=w.excluded_until)
                    for w in model.wallets.values()
                ] for model in models})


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
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", args.run_id):
        parser.error("Invalid run ID")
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
    for name in ("funded.py", "wallet.py", "demand.py", "funded_pilot.py"):
        code[name] = digest(Path(__file__).with_name(name).read_bytes())
    path = args.results / args.run_id
    path.mkdir()
    shutil.copyfile(args.test_report, path / "tests.log")
    write_json(path / "manifest.json", dict(
        run_id=args.run_id, mode="R2-pilot", code=code, code_revision=os.environ.get("UCSN_SIM_REVISION"),
        dataset=provenance, config=settings, end=args.end, test_report_sha256=digest(
            (path / "tests.log").read_bytes()),
    ))
    write_json(path / "status.json", dict(state="running", run_id=args.run_id))
    wall, cpu = time.perf_counter(), time.process_time()
    tracemalloc.start()

    class DailyWriter:
        def __init__(self, stream):
            self.stream = stream
            self.writer = None

        def writerow(self, record):
            if self.writer is None:
                self.writer = csv.DictWriter(self.stream, list(record))
                self.writer.writeheader()
            self.writer.writerow(record)

    try:
        temporary = path / "daily_r2.part"
        with temporary.open("x", encoding="utf-8", newline="") as stream:
            summary = run(days, models, market, DailyWriter(stream), settings)
        temporary.rename(path / "daily_r2.csv")
        write_json(path / "summary.json", summary)
        write_json(path / "checksums.json", {item.name: digest(item.read_bytes())
                   for item in path.iterdir() if item.name != "status.json"})
        write_json(path / "status.json", dict(state="complete", run_id=args.run_id,
            days=len(days), scenarios=len(models), elapsed_seconds=round(time.perf_counter() - wall, 3),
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
