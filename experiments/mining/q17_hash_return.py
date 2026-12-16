"""Block-only Q17 target adjustment after a 90% loss of mining capacity."""
import json

import numpy as np

from q17_telemetry import SEEDS, TRIALS, rounded


HORIZON = 256  # target intervals after the transition of interest


def simulate(seed, half_life, return_at):
    rng = np.random.default_rng(seed)
    t = np.zeros(TRIALS)
    multiplier = np.ones(TRIALS)
    first = np.full(TRIALS, np.nan)
    recovered = np.full(TRIALS, np.nan)
    streak = np.zeros(TRIALS, dtype=int)
    start = np.zeros(TRIALS)
    count = np.zeros(TRIALS, dtype=int)
    transition = return_at or 0
    capacity = 0.1 if return_at is None else 1.0

    def observe(when, active, target):
        good = (1 / (capacity * target) >= 0.8) & (1 / (capacity * target) <= 1.2)
        start[active & good & (streak == 0)] = when[active & good & (streak == 0)]
        streak[active & good] += 1
        streak[active & ~good] = 0
        confirmed = active & (streak == 3) & np.isnan(recovered)
        recovered[confirmed] = start[confirmed] - transition

    observe(t, np.full(TRIALS, transition == 0), multiplier)
    height = 0
    while t.min() < transition + HORIZON:
        work = rng.exponential(size=TRIALS) / multiplier
        if return_at is None:
            gap = work / 0.1
        else:
            before = np.minimum(work, 0.1 * np.maximum(return_at - t, 0))
            gap = before / 0.1 + (work - before)
            crossing = (t < return_at) & (t + gap >= return_at)
            observe(np.full(TRIALS, return_at), crossing, multiplier)
        t += gap
        height += 1
        after = t >= transition
        first_after = after & np.isnan(first)
        first[first_after] = t[first_after] - transition
        count += after & (t < transition + 8)
        if half_life is not None:
            multiplier = np.exp2((t - height) / half_life)
        observe(t, after & (t <= transition + HORIZON), multiplier)
    assert np.isfinite(first).all()
    return first, count, recovered


def summary(parts):
    first, count, recovered = map(np.concatenate, zip(*parts))
    finite = recovered[np.isfinite(recovered)]
    return dict(first_mean_T=rounded(first.mean()), first_p95_T=rounded(np.quantile(first, .95)),
                blocks_8T_mean=rounded(count.mean()), blocks_8T_p95=int(np.quantile(count, .95, method="higher")),
                recovery_fraction=rounded(len(finite) / len(first)),
                recovery_median_T=rounded(np.median(finite)) if len(finite) else None)


def main():
    report = dict(seeds=SEEDS, paths_per_seed=TRIALS, horizon_T=HORIZON, cases={})
    for scenario, return_at in (("loss", None), ("return_8T", 8), ("return_64T", 64),
                                ("full_capacity_control", 0)):
        report["cases"][scenario] = {}
        for label, half_life in (("fixed", None), ("8T", 8), ("32T", 32)):
            parts = [simulate(seed, half_life, return_at) for seed in SEEDS]
            report["cases"][scenario][label] = dict(pooled=summary(parts),
                                                    by_seed=[summary([part]) for part in parts])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
