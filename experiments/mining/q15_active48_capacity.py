"""Poisson race driven by the actual v2 integer targets, with paired shared-target control."""
import json
from pathlib import Path
import sys

import numpy as np

from .q15_active48 import MODES, TARGET, Retarget, WINDOW
from .q17_work import GAP_CAP_MS, INTERVAL_MS, HALF_LIFE_MS, EXPONENT_STEPS, scaled_target

# Reuse the earlier capacity experiment's seed set and recovery statistic.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from q15_windows import recover
from q15_multi_capacity import PATHS, PHASE_BLOCKS, SEEDS

CASES = {"baseline": (.6, .4, 9), "weak_cpu": (.99, .01, 9), "weak_gpu": (.01, .99, 9)}


def run(seed, gpu, cpu, pool, shared):
    rng = np.random.default_rng(seed)
    states = [Retarget() for _ in range(PATHS)]
    times = np.zeros(PATHS)
    common_error = [0] * PATHS
    last = [None] * PATHS
    targets = np.ones((PATHS, 3))
    phases = []
    for extra in (0, pool, 0):
        gaps = np.empty((PHASE_BLOCKS, PATHS))
        winners = np.empty(gaps.shape, dtype=np.uint8)
        for row in range(PHASE_BLOCKS):
            rates = targets * (extra, gpu, cpu)
            total = rates.sum(axis=1)
            gaps[row] = rng.exponential(size=PATHS) / total
            u = rng.random(PATHS) * total
            winners[row] = (u >= rates[:, 0]).astype(int) + (u >= rates[:, :2].sum(axis=1))
            times += gaps[row]
            for i, (stamp, lane) in enumerate(zip(np.rint(times * INTERVAL_MS), winners[row])):
                now = int(stamp)
                if shared:
                    if last[i] is not None:
                        common_error[i] += min(now - last[i], GAP_CAP_MS) - INTERVAL_MS
                    last[i] = now
                    exponent = common_error[i] * EXPONENT_STEPS // HALF_LIFE_MS
                    target = scaled_target(TARGET, exponent)
                    targets[i, :] = (target + 1) / (TARGET + 1)
                else:
                    mode = MODES[lane]
                    states[i].accept(mode, now)
                    target = states[i].lanes[mode].target
                    targets[i, lane] = (target + 1) / (TARGET + 1)
        phases.append((gaps, winners))
    return phases


def measure(case, shared=False):
    runs = [run(seed, *case, shared) for seed in SEEDS]
    result = {}
    for phase, group in zip(("before", "online", "after"), zip(*runs)):
        gaps, wins = (np.concatenate(values, axis=1) for values in zip(*group))
        assert np.all(gaps > 0) and (phase == "online" or not np.any(wins == 0))
        end, elapsed = recover(gaps)
        rows = result[phase] = dict(recovery_blocks=end, recovery_T=elapsed)
        for name, bins in (("first", slice(1)), ("first8", slice(8)), ("settled", slice(-256, None))):
            counts = np.bincount(wins[bins].ravel(), minlength=3)
            rows[name] = dict(mean_T=round(float(gaps[bins].mean()), 5), blocks=int(counts.sum()),
                              wins=dict(zip(MODES, map(int, counts))))
        # Test the two post-change steady windows. Cold start includes discovery
        # of a weak lane that has never submitted a proof.
        if phase != "before":
            settled = rows["settled"]
            capacities = np.array([case[2] if phase == "online" else 0, *case[:2]])
            weights = capacities if shared else capacities > 0
            observed = np.array([settled["wins"][m] for m in MODES]) / settled["blocks"]
            assert np.max(np.abs(observed - weights / weights.sum())) < .01
            assert abs(settled["mean_T"] - 1) < .03 and end is not None
    return result


if __name__ == "__main__":
    print(json.dumps(dict(window=WINDOW, seeds=SEEDS, paths_per_seed=PATHS, blocks_per_phase=PHASE_BLOCKS,
                          interval_ms=INTERVAL_MS, capacities_gpu_cpu_pool=CASES,
                          cases={k: measure(v) for k, v in CASES.items()},
                          shared_baseline=measure(CASES["baseline"], shared=True)), indent=2))
