"""Poisson race at matched effective capacities, independent of hash implementation."""
import json
from pathlib import Path

import numpy as np

from capacity import simulate as manual_control

SEEDS = (402, 403, 404, 405)
PATHS = 192
PHASE_BLOCKS = 512
SCALE = 1 << 20  # ticks per target interval T; every threshold is in units of T
NAMES = ("aux", "gpu", "cpu")


def phase_traces(seed, mode, aux_weight, phases, window=64, phase_blocks=PHASE_BLOCKS, observed_lane=None):
    rng = np.random.default_rng(seed)
    separate = mode in ("separate", "recent64")
    weights = np.array([aux_weight, (1 - aux_weight) / 2, (1 - aux_weight) / 2])
    if not separate:
        weights = np.ones(1)
    elapsed = np.zeros(PATHS)
    last = np.zeros((PATHS, len(weights)))
    last[:] = np.nan
    error = np.zeros_like(last)
    ids = np.arange(PATHS)
    last_height = np.full((PATHS, 3), -1000)
    height = 0
    for phase, capacities in phases:
        raw = np.asarray(capacities)
        gaps = []
        winners = []
        inactive_trace = []
        for _ in range(phase_blocks):
            # Q17-style quantization, 8 expected intervals half-life and gap cap.
            # Only a block on a lane can update its target. No external pool signal.
            multipliers = np.exp2(np.clip(np.floor(error * 32) / 256, -240, 12))
            rates = raw * multipliers
            total = rates.sum(axis=1)
            gap = rng.exponential(size=PATHS) / total
            u = rng.random(PATHS) * total
            winner = (u >= rates[:, 0]).astype(int) + (u >= rates[:, :2].sum(axis=1))
            elapsed += gap
            lane = winner if separate else np.zeros(PATHS, dtype=int)
            now = np.rint(elapsed * SCALE) / SCALE
            previous = last[ids, lane]
            known = np.isfinite(previous)
            effective_weight = weights[lane]
            if mode == "recent64":
                # Only pre-block history determines the denominator. A dormant
                # lane can always submit; there is no turn-taking or pool signal.
                active = height - last_height <= window
                if observed_lane is not None:
                    inactive_trace.append(~active[:, observed_lane])
                active_weight = (active * weights).sum(axis=1)
                effective_weight = effective_weight / np.where(active_weight > 0, active_weight, 1)
            credit = np.minimum((now[known] - previous[known]) * effective_weight[known], 8)
            error[ids[known], lane[known]] += credit - 1
            last[ids, lane] = now
            last_height[ids, winner] = height
            height += 1
            gaps.append(gap)
            winners.append(winner)
        yield phase, np.array(gaps), np.array(winners), np.array(inactive_trace)


def run(seed, mode, aux_weight, gpu_fraction, pool_rate):
    phases = [(phase, [extra, gpu_fraction, 1 - gpu_fraction])
              for phase, extra in (("before", 0), ("online", pool_rate), ("after", 0))]
    rows = []
    for phase, gaps, winners, _ in phase_traces(seed, mode, aux_weight, phases):
        for label, selection in (("first", slice(0, 1)), ("first8", slice(0, 8)),
                                 ("settled", slice(-256, None))):
            rows.append((phase, label, gaps[selection], winners[selection]))
    return rows


def summary(mode, weight, gpu, pool):
    paths = [run(seed, mode, weight, gpu, pool) for seed in SEEDS]
    result = {}
    for group in zip(*paths):
        phase, label = group[0][:2]
        gaps = np.concatenate([r[2] for r in group], axis=1)
        wins = np.concatenate([r[3] for r in group], axis=1)
        counts = np.bincount(wins.ravel(), minlength=3)
        assert sum(counts) == gaps.size and np.all(gaps > 0)
        if phase != "online":
            assert counts[0] == 0
        home = (wins != 0).mean(axis=0)
        interval = gaps.mean(axis=0)
        def sem(values):
            return round(float(values.std(ddof=1) / np.sqrt(len(values))), 6)
        row = dict(sample=gaps.size, mean_T=round(float(interval.mean()), 5),
                   mean_se_T=sem(interval), p95_T=round(float(np.quantile(gaps, .95)), 5),
                   home_pct=round(float(100 * home.mean()), 3), home_se_pp=sem(100 * home))
        if mode == "control":
            row["wins"] = dict(aux=int(counts[0]), direct=int(counts[1:].sum()))
        else:
            row["wins"] = dict(zip(NAMES, map(int, counts)))
        result[f"{phase}_{label}"] = row
    return result


def main():
    old = manual_control()
    assert old == json.loads(Path(__file__).with_name("capacity.json").read_text())
    cases = {}
    for mode, weight, gpu, pool in [
        ("control", 1/3, .6, 9), ("shared", 1/3, .6, 9),
        ("separate", 1/3, .6, 9), ("separate", .2, .6, 9),
        ("separate", 1/3, .9, 9), ("separate", 1/3, .6, 3),
        ("separate", 1/3, .6, 27), ("recent64", 1/3, .6, 9)]:
        key = f"{mode}_aux{weight:.3f}_gpu{gpu}_pool{pool}"
        cases[key] = summary(mode, weight, gpu, pool)
    control, shared = list(cases.values())[:2]
    for phase in control:
        assert all(control[phase][k] == shared[phase][k] for k in ("mean_T", "home_pct", "p95_T"))
    for key, rows in cases.items():
        if key.startswith(("separate", "recent64")):
            settled = rows["online_settled"]
            weight = .2 if "_aux0.200_" in key else 1/3
            assert abs(settled["wins"]["aux"] / settled["sample"] - weight) < .01
            for lane in ("gpu", "cpu"):
                assert abs(settled["wins"][lane] / settled["sample"] - (1 - weight) / 2) < .01
            expected_gap = 1 if key.startswith("recent64") else 1 / (1 - weight)
            assert abs(rows["after_settled"]["mean_T"] - expected_gap) < .03
    return dict(seeds=SEEDS, paths_per_seed=PATHS, blocks_per_phase=PHASE_BLOCKS,
                manual_control_exact=True, cases=cases)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
