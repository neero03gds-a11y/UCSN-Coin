"""Local CLI, transactional day checkpoints, and reproducible exports."""
import argparse
import csv
import json
import os
import re
import shutil
import sqlite3
import time
import tracemalloc
from dataclasses import asdict
from datetime import date
from fractions import Fraction
from itertools import product
from pathlib import Path
from uuid import uuid4

from economy import Batch, Config, Economy, Ledger
from history import ATOMS, Flow, PIN, digest, load

HALVINGS = {210000: "2012-11-28", 420000: "2016-07-09",
            630000: "2020-05-11", 840000: "2024-04-20"}
HALVING_SOURCE = "https://www.blockchain.com/explorer/blocks/btc/"


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(encode(value) + "\n", encoding="utf-8")
    temp.replace(path)


def reference(day, height, stock):
    end = height + day.blocks
    issuance = 0
    boundary = []
    first = height + 1
    while first <= end:
        epoch = first // 210_000
        last = min(end, (epoch + 1) * 210_000 - 1)
        issuance += (last - first + 1) * ((50 * ATOMS) >> epoch)
        if first in HALVINGS:
            boundary.append(dict(height=first, time=day.time.isoformat(),
                                 reference=HALVINGS[first], source=HALVING_SOURCE + str(first),
                                 matches=day.time.isoformat() == HALVINGS[first]))
        first = last + 1
    stock += issuance
    return end, stock, dict(observed=asdict(day), inferred_height=end, halving_checks=boundary,
                            synthetic_subsidy_atoms=issuance, synthetic_supply_atoms=stock,
                            supply_delta_atoms=stock - round(Fraction(day.stock) * ATOMS),
                            issuance_delta_atoms=None if day.issued is None else
                            issuance - round(Fraction(day.issued) * ATOMS))


def source_identity():
    root = Path(__file__).parent
    files = ("history.py", "economy.py", "simulate.py")
    return {name: digest((root / name).read_bytes()) for name in files}


def free_space(destination, system_drive):
    for path, minimum in ((destination, 50_000_000_000), (system_drive, 75_000_000_000)):
        if shutil.disk_usage(path).free < minimum + 100_000_000:
            raise OSError(f"Storage reserve would be breached on {path}")


def restore(config, value):
    value["batches"] = [Batch(**batch) for batch in value["batches"]]
    return Economy(config, Ledger(**value))


def summaries(database, configs):
    fields = ("demand_atoms", "fee_atoms", "normal_issued", "activity_miner",
              "activity_community", "remined_miner", "remined_community")
    totals = {cfg.name: dict.fromkeys(fields, 0) for cfg in configs}
    cycles = {cfg.name: {"calendar": [], "blocks": []} for cfg in configs}
    ending = {}
    checks = []
    for _, encoded_reference, encoded_rows in database.execute(
        "SELECT * FROM daily ORDER BY day"
    ):
        checks.extend(json.loads(encoded_reference)["halving_checks"])
        for name, row in json.loads(encoded_rows).items():
            for field in fields:
                totals[name][field] += row[field]
            if row["calendar_closed"] is not None:
                cycles[name]["calendar"].append([row["time"], *row["calendar_closed"]])
            cycles[name]["blocks"].extend(dict(time=row["time"], **cycle)
                                          for cycle in row["block_closed"])
            ending[name] = {key: row[key] for key in ("circulating_atoms", "pending_atoms",
                            "renewable_atoms", "normal_remaining", "activity_remaining")}
    return dict(totals=totals, terminal=ending, cycles=cycles, halving_checks=checks,
                halving_reference=HALVING_SOURCE, genesis_height=0,
                btc_genesis_subsidy_spendable=False)


def export(database, path):
    with (path / "daily_btc_reference.csv").open("w", newline="", encoding="utf-8") as btc, (
        path / "daily_r1.csv"
    ).open("w", newline="", encoding="utf-8") as r1:
        reference_writer = scenario_writer = None
        for _, encoded_reference, encoded_rows in database.execute("SELECT * FROM daily ORDER BY day"):
            record = json.loads(encoded_reference)
            observed = record.pop("observed")
            observed.update(record)
            if reference_writer is None:
                reference_writer = csv.DictWriter(btc, fieldnames=list(observed))
                reference_writer.writeheader()
            reference_writer.writerow(observed)
            for name, row in json.loads(encoded_rows).items():
                row = dict(scenario=name, **row)
                if scenario_writer is None:
                    scenario_writer = csv.DictWriter(r1, fieldnames=list(row))
                    scenario_writer.writeheader()
                scenario_writer.writerow(row)


def replay(database, days, configs, flow, identity, limit=None):
    """One SQLite transaction commits both common outputs and every world state."""
    database.executescript("""
        CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY CHECK(id=1),
            identity TEXT, cursor INTEGER, state TEXT);
        CREATE TABLE IF NOT EXISTS daily (day INTEGER PRIMARY KEY, btc TEXT, worlds TEXT);
    """)
    height = stock = cursor = 0
    models = {cfg.name: Economy(cfg) for cfg in configs}
    prior = database.execute("SELECT identity, cursor, state FROM checkpoint").fetchone()
    if prior:
        if prior[0] != encode(identity):
            raise ValueError("Checkpoint source/code/config identity mismatch")
        cursor = prior[1]
        height, stock, ledgers = json.loads(prior[2])
        models = {cfg.name: restore(cfg, ledgers[cfg.name]) for cfg in configs}
    stop = len(days) if limit is None else min(len(days), cursor + limit)
    factors = {cfg.name: Fraction(cfg.gap_factor) for cfg in configs}
    for index in range(cursor, stop):
        day = days[index]
        height, stock, btc = reference(day, height, stock)
        values = {factor: flow.value(day, factor) for factor in set(factors.values())}
        worlds = {name: model.advance(index, day, *values[factors[name]])
                  for name, model in models.items()}
        state = (height, stock, {name: asdict(model.ledger) for name, model in models.items()})
        with database:
            database.execute("INSERT INTO daily VALUES (?, ?, ?)", (index, encode(btc), encode(worlds)))
            database.execute("INSERT OR REPLACE INTO checkpoint VALUES (1, ?, ?, ?)",
                             (encode(identity), index + 1, encode(state)))
    return stop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--manifest-sha256", default=PIN)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 5, 23))
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("scenarios.json"))
    parser.add_argument("--system-drive", type=Path, default=Path("C:/"))
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--test-report", type=Path)
    args = parser.parse_args()
    rows, provenance = load(args.data, args.manifest_sha256)
    if args.validate:
        print(encode(provenance))
        return
    if args.results is None or (args.resume and not args.run_id) or not args.test_report:
        parser.error("--results and --test-report required, --resume also requires --run-id")
    rules = json.loads(args.config.read_text(encoding="utf-8-sig"))
    matrix = rules["matrix"]
    configs = [Config(name=f"n{normal}-m{miner}-f{bps}-{label}", normal_percent=normal,
                      miner_percent=miner, fee_bps=bps, gap_factor=factor, **rules["parameters"])
               for normal, miner, bps, (label, factor) in product(
                   matrix["normal_percent"], matrix["miner_percent"], matrix["fee_bps"],
                   matrix["gap_factors"].items())]
    if not 1 <= len(configs) <= 64 or len({cfg.name for cfg in configs}) != len(configs):
        raise ValueError("Scenario names must be unique and scenario count between 1 and 64")
    days = tuple(day for day in rows if day.time <= args.end)
    if not days or days[-1].time != args.end or any(day.blocks is None for day in days):
        raise ValueError("Requested end outside complete block-count horizon")
    if days[0].blocks != 0:
        raise ValueError("Source must exclude genesis from daily block count")
    flow = Flow(days, **rules["calibration"])
    identity = dict(dataset=provenance, code=source_identity(), end=args.end.isoformat(),
                    configs=[asdict(cfg) for cfg in configs], calibration=rules["calibration"],
                    test_report_sha256=digest(args.test_report.read_bytes()), mode="R1",
                    code_revision=os.environ.get("UCSN_SIM_REVISION"))
    run_id = args.run_id or uuid4().hex
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", run_id):
        raise ValueError("Invalid run ID")
    free_space(args.results, args.system_drive)
    path = args.results / run_id
    if not args.resume:
        path.mkdir()
        shutil.copyfile(args.test_report, path / "tests.log")
        write_json(path / "manifest.json", identity)
    elif not (path / "checkpoint.sqlite").is_file() or json.loads(
        (path / "manifest.json").read_text(encoding="utf-8")
    ) != identity or digest((path / "tests.log").read_bytes()) != identity["test_report_sha256"]:
        raise ValueError("Resume identity mismatch")
    wall, cpu = time.perf_counter(), time.process_time()
    tracemalloc.start()
    write_json(path / "status.json", dict(state="running", run_id=run_id))
    try:
        with sqlite3.connect(path / "checkpoint.sqlite") as db:
            cursor = replay(db, days, configs, flow, identity)
            result = summaries(db, configs)
            export(db, path)
        result["imputation_backtest"] = flow.backtest(days, [
            Fraction(value) for value in matrix["gap_factors"].values()
        ])
        result["imputation_factors"] = list(matrix["gap_factors"].items())
        result["processed_days"] = cursor
        write_json(path / "summary.json", result)
        artifacts = ("daily_btc_reference.csv", "daily_r1.csv", "summary.json",
                     "manifest.json", "checkpoint.sqlite", "tests.log")
        write_json(path / "checksums.json", {name: digest((path / name).read_bytes()) for name in artifacts})
        write_json(path / "status.json", dict(
            state="complete", run_id=run_id, days=cursor, scenarios=len(configs),
            elapsed_seconds=round(time.perf_counter() - wall, 3),
            cpu_seconds=round(time.process_time() - cpu, 3),
            traced_peak_bytes=tracemalloc.get_traced_memory()[1],
            output_bytes=sum(item.stat().st_size for item in path.iterdir()),
        ))
    except (Exception, KeyboardInterrupt) as error:
        write_json(path / "status.json", dict(state="paused" if isinstance(error, KeyboardInterrupt)
                                             else "failed", run_id=run_id, error=str(error)))
        raise
    print(path)


if __name__ == "__main__":
    main()
