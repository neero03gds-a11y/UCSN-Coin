"""Model full mining pauses at an equilibrium tip. T is the target interval."""
import json

import numpy as np

from q17_telemetry import SEEDS, TRIALS, rounded


def advance(error, gap, cap):
    # error is effective elapsed time minus accepted height, both in units of T.
    elapsed = gap if cap is None else np.minimum(gap, cap)
    return error + (elapsed - 1)


def simulate(seed, pause, capacity, half_life, cap):
    rng = np.random.default_rng(seed)
    since_return = np.zeros(TRIALS)
    error = np.zeros(TRIALS)
    first = None
    blocks8 = np.zeros(TRIALS, dtype=int)
    blocks64 = np.zeros(TRIALS, dtype=int)
    height = 0
    while since_return.min() < 64:
        multiplier = np.exp2(error / half_life)
        gap = rng.exponential(size=TRIALS) / (capacity * multiplier)
        since_return += gap
        blocks8 += since_return <= 8
        blocks64 += since_return <= 64
        if height == 0:
            first = gap.copy()
            # No work during the pause. The old tip's target remains in effect
            # until the first returning block, which records the whole gap.
            gap = gap + pause
        error = advance(error, gap, cap)
        height += 1
        if height > 2048:
            raise RuntimeError("observation window did not finish")
    return first, blocks8, blocks64


def replay_check(half_life, cap):
    # A follower joins from stored accepted timestamps at a different local
    # wall time, once before the returning block and once after it.
    timestamps = [0, 0.75, 2.5, 3.125, 260.5, 261.125, 262.75, 269.25]
    targets = [1.0]
    error = 0
    for previous, accepted in zip(timestamps, timestamps[1:]):
        error = advance(error, accepted-previous, cap)
        targets.append(float(np.exp2(error / half_life)))
    for tip in (3, 4):
        # Independent reconstruction from the prefix rather than a saved timer.
        credited = [b-a if cap is None else min(b-a, cap)
                    for a,b in zip(timestamps[:tip], timestamps[1:tip+1])]
        restored = sum(credited)-tip
        assert float(np.exp2(restored/half_life)) == targets[tip]
        for h in range(tip+1, len(timestamps)):
            restored = advance(restored, timestamps[h]-timestamps[h-1], cap)
            assert float(np.exp2(restored/half_life)) == targets[h]


def summary(parts):
    first, blocks8, blocks64 = map(np.concatenate, zip(*parts))
    return dict(first_mean_T=rounded(first.mean()), first_p95_T=rounded(np.quantile(first, .95)),
                blocks8_mean=rounded(blocks8.mean()),
                blocks8_p95=int(np.quantile(blocks8, .95, method="higher")),
                blocks64_mean=rounded(blocks64.mean()))


def main():
    report = dict(seeds=SEEDS, paths_per_seed=TRIALS, cases=[])
    for pause in (0, 64, 256):
        for capacity in (1, .1):
            controls = {}
            for half_life in (8, 32):
                for cap in (None, 8):
                    replay_check(half_life, cap)
                    parts = [simulate(seed, pause, capacity, half_life, cap) for seed in SEEDS]
                    for seed, (first, _, _) in zip(SEEDS, parts):
                        if seed in controls:
                            assert np.array_equal(first, controls[seed])
                        controls[seed] = first
                    report["cases"].append(dict(pause_T=pause, return_capacity=capacity,
                                                half_life_T=half_life, gap_cap_T=cap,
                                                pooled=summary(parts), by_seed=[summary([p]) for p in parts]))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
