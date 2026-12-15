"""Verified immutable daily source and reproducible research estimates."""
import csv
import hashlib
import io
import json
from bisect import bisect_left
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import median

from ucsn_units import ATOMS

DAY = timedelta(days=1)
COLUMNS = ("time", "BlkCnt", "IssTotNtv", "SplyCur", "AdrBalCnt", "AdrActCnt",
           "TxCnt", "TxTfrCnt", "FeeTotNtv", "estimated_transaction_volume_btc",
           "network_status", "volume_status")
PIN = "fa156acbad6aa88283c554668c52a9d3469845df64b05270c06b0b97526c5732"
GENESIS = date(2009, 1, 3)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def number(text, scale):
    if not text:
        return None
    value = Decimal(text)
    if not value.is_finite() or value < 0 or (scale == 1 and value != int(value)):
        raise ValueError(f"Value outside supported precision: {text}")
    return int(value) if scale == 1 else value


@dataclass(frozen=True)
class Day:
    time: date
    blocks: int | None
    issued: Decimal | None
    stock: Decimal | None
    wallets: int | None
    active: int | None
    tx: int | None
    transfers: int | None
    fees: Decimal | None
    volume: Decimal | None
    network_status: str
    volume_status: str


def load(root: Path, expected_hash: str | None):
    payload = (root / "manifest.json").read_bytes()
    fingerprint = digest(payload)
    if expected_hash is not None and fingerprint != expected_hash:
        raise ValueError("Manifest SHA-256 mismatch")
    manifest = json.loads(payload)
    if tuple(manifest["columns"]) != COLUMNS:
        raise ValueError("Manifest schema mismatch")
    rows = []
    sizes = 0
    names = set()
    for part in manifest["parts"]:
        name = part["filename"]
        path = root / name
        if path.name != name or path.suffix != ".csv" or name in names:
            raise ValueError("Invalid or duplicate part name")
        names.add(name)
        data = path.read_bytes()
        if len(data) != part["bytes"] or digest(data) != part["sha256"]:
            raise ValueError(f"Part integrity mismatch: {name}")
        sizes += len(data)
        reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""))
        if tuple(next(reader)) != COLUMNS:
            raise ValueError(f"Part schema mismatch: {name}")
        start = len(rows)
        for row in reader:
            if len(row) != len(COLUMNS):
                raise ValueError(f"Invalid record in {name}")
            timestamp = date.fromisoformat(row[0])
            if timestamp != (rows[-1].time + DAY if rows else GENESIS):
                raise ValueError(f"Calendar discontinuity: {timestamp}")
            values = [number(value, ATOMS if i in (2, 3, 8, 9) else 1)
                      for i, value in enumerate(row[1:10], start=1)]
            required = [values[i] for i in (0, 2, 3, 4, 5, 6, 7)]
            if all(value is None for value in values[:8]):
                network = "missing"
            elif any(value is None for value in required):
                raise ValueError(f"Unsupported partial network row: {timestamp}")
            else:
                network = "partial" if values[1] is None else "observed"
            if row[10] != network or row[11] not in (
                "observed", "before_coverage", "source_gap", "after_coverage"
            ) or (values[8] is None) == (row[11] == "observed"):
                raise ValueError(f"Inconsistent source flags: {timestamp}")
            rows.append(Day(timestamp, *values, *row[10:]))
        if (len(rows) - start, rows[start].time.isoformat(), rows[-1].time.isoformat()) != (
            part["rows"], part["first"], part["last"]
        ):
            raise ValueError(f"Part coverage mismatch: {name}")
    stats = manifest["stats"]
    network = [row for row in rows if row.blocks is not None]
    both = sum(row.volume is not None for row in network)
    missing = [row for row in network if row.volume is None]
    actual = dict(rows=len(rows), both=both,
                  volumeOnly=sum(row.blocks is None and row.volume is not None for row in rows),
                  networkOnly=len(missing),
                  neither=sum(row.blocks is None and row.volume is None for row in rows),
                  networkPartial=sum(row.network_status == "partial" for row in rows),
                  missingBefore=sum(row.volume_status == "before_coverage" for row in rows),
                  missingInternal=sum(row.volume_status == "source_gap" for row in rows),
                  zeroTxMissingVolume=sum(row.tx == 0 for row in missing),
                  txPositiveMissingVolume=sum(row.tx > 0 for row in missing))
    if (sizes != manifest["bytes"] or any(stats[key] != value for key, value in actual.items())
            or manifest["first"] != rows[0].time.isoformat()
            or manifest["last"] != rows[-1].time.isoformat()):
        raise ValueError("Manifest totals mismatch")
    return tuple(rows), {**actual, "dataset": manifest["dataset_id"], "sha256": fingerprint,
                         "parts": len(names), "bytes": sizes}


class Flow:
    """Median BTC atoms per transaction from nearby days with both source series."""

    def __init__(self, rows, window=90, early_samples=30, causal=False):
        if window < 1 or early_samples < 1:
            raise ValueError("Calibration windows must be positive")
        self.points = [(row.time, Fraction(row.volume) * ATOMS / row.tx) for row in rows
                       if row.volume is not None and row.tx]
        self.dates = [point[0] for point in self.points]
        self.window, self.early_samples, self.causal = window, early_samples, causal

    def estimate(self, day, factor):
        if day.tx is None or day.tx <= 0:
            raise ValueError(f"No positive TxCnt for imputation on {day.time}")
        pivot = bisect_left(self.dates, day.time)
        if pivot == 0 and self.dates and day.time < self.dates[0] and not self.causal:
            neighbors = self.points[:self.early_samples]
        else:
            lo = bisect_left(self.dates, day.time - self.window * DAY)
            hi = pivot if self.causal else bisect_left(self.dates, day.time + (self.window + 1) * DAY)
            neighbors = [point for point in self.points[lo:hi] if point[0] != day.time]
        if not neighbors:
            raise ValueError(f"No admissible calibration observations on {day.time}")
        return int(median(value for _, value in neighbors) * day.tx * factor)

    def value(self, day, factor):
        if day.volume is not None:
            return round(Fraction(day.volume) * ATOMS), "source_estimate"
        if day.tx == 0:
            return 0, "derived_zero_tx"
        return self.estimate(day, factor), "imputed"

    def backtest(self, rows, factors):
        count = actual = 0
        errors = [0] * len(factors)
        hits = 0
        for day in rows[::17]:
            if not day.tx or day.volume is None:
                continue
            estimates = [self.estimate(day, factor) for factor in factors]
            count += 1
            target = round(Fraction(day.volume) * ATOMS)
            actual += target
            errors = [error + abs(estimate - target)
                      for error, estimate in zip(errors, estimates)]
            hits += min(estimates) <= target <= max(estimates)
        return dict(samples=count, absolute_error_atoms=errors, observed_volume_atoms=actual,
                    within_range=hits, protocol="masked single UTC day, every 17th day")
