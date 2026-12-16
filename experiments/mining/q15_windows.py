"""Finite-window sensitivity for the Q15 recent-activity experiment."""
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import sys

import numpy as np

from q15_multi_capacity import PHASE_BLOCKS, SEEDS, phase_traces

WINDOWS = (4, 8, 12, 16, 24, 32, 36, 40, 44, 48, 64, 96, 128)
# Before-shock weak capacity, on/after-shock weak capacity, constant strong
# capacity, online BTC capacity, weak lane (1 GPU, 2 CPU). 1 unit = reference
# home capacity in the unchanged baseline, not a physical hash/s rate.
CASES = {
    "baseline": (.4, .4, .6, 9, 2),
    "cpu10": (.1, .1, .9, 9, 2),
    "cpu01": (.01, .01, .99, 9, 2),
    "gpu01": (.01, .01, .99, 9, 1),
    "cpu01_pool27": (.01, .01, .99, 27, 2),
    "cpu_drop100": (.4, .004, .6, 9, 2),
    "gpu_drop100": (.4, .004, .6, 9, 1),
}
# Compare stationary-capacity candidates using all four 9x cases. Require
# <=1% false inactive over the last 256 blocks and <=5% over the first 128
# of BOTH transitions, and weak share within 1 percentage point at settlement.
# Then minimize worst confirmed recovery height, time as tiebreaker.
PRIMARY = ("baseline", "cpu10", "cpu01", "gpu01")


def recover(gaps):
    # Paths are independent. Evaluate the ensemble, not individual miner luck.
    bin_mean = gaps.mean(axis=1).reshape(-1, 8).mean(axis=1)
    within = (bin_mean >= .9) & (bin_mean <= 1.1)
    hits = np.where(within[:-2] & within[1:-1] & within[2:])[0]
    if not hits.size:
        return None, None
    end = int(8 * (hits[0] + 3))
    return end, round(float(gaps[:end].sum(axis=0).mean()), 3)


def percent(mask):
    return round(float(100 * mask.mean()), 4)


def metrics(gaps, wins, missing, weak, phase):
    end, elapsed = recover(gaps)
    weak_won = wins == weak
    assert np.all(gaps > 0) and (phase == "online" or not np.any(wins == 0))
    has_win = weak_won.any(axis=0)
    # Right-censored paths count as infinity for the unconditional p95.
    first = np.where(has_win, weak_won.argmax(axis=0) + 1, np.inf)
    p95 = np.quantile(first, .95, method="inverted_cdf")
    return dict(confirm_blocks=end, confirm_T=elapsed,
                first8_mean_T=round(float(gaps[:8].mean()), 5),
                settled_mean_T=round(float(gaps[-256:].mean()), 5),
                weak_missing_first128_pct=percent(missing[:128]),
                weak_missing_settled_pct=percent(missing[-256:]),
                weak_first128_pct=percent(weak_won[:128]),
                weak_settled_pct=percent(weak_won[-256:]),
                p95_first_weak_block=int(p95) if np.isfinite(p95) else None,
                no_weak_win_paths_pct=percent(~has_win))


def evaluate(args):
    case, window, seeds = args
    before, during, strong, pool, weak = CASES[case]
    phases = []
    for phase, extra, local in (("before", 0, before), ("online", pool, during),
                                ("after", 0, during)):
        rates = [extra, strong, strong]
        rates[weak] = local
        phases.append((phase, rates))
    traces = [phase_traces(seed, "recent64", 1/3, phases, window, PHASE_BLOCKS, weak)
              for seed in seeds]
    rows = []
    for group in zip(*traces):
        phase = group[0][0]
        if phase != "before":
            gaps, wins, missing = [np.concatenate([g[n] for g in group], axis=1)
                                   for n in (1, 2, 3)]
            rows.append(dict(case=case, window=window, phase=phase,
                             **metrics(gaps, wins, missing, weak, phase)))
    return rows


def ranking(rows):
    results = []
    for window in WINDOWS:
        sample = [r for r in rows if r["window"] == window and r["case"] in PRIMARY]
        if all(r["weak_missing_settled_pct"] <= 1 and r["weak_missing_first128_pct"] <= 5
               and abs(r["weak_settled_pct"] - (100/3 if r["phase"] == "online" else 50)) <= 1
               and r["confirm_blocks"] is not None for r in sample):
            results.append((max(r["confirm_blocks"] for r in sample),
                            max(r["confirm_T"] for r in sample), window))
    return sorted(results)


if __name__ == "__main__":
    holdout = sys.argv[1:] == ["--holdout"]
    if sys.argv[1:] and not holdout:
        raise SystemExit("usage: q15_windows.py [--holdout]")
    seeds = (602, 603, 604, 605) if holdout else SEEDS
    cases = CASES
    with ProcessPoolExecutor(max_workers=3) as executor:
        rows = [r for pair in executor.map(evaluate, product(cases, WINDOWS, [seeds])) for r in pair]
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    print("Eligible (worst confirmation blocks, worst mean elapsed T, window):",
          ranking(rows), file=sys.stderr)
