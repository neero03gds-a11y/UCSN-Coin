"""Illustrative Q17 capacity step, in baseline intervals. No protocol parameters."""
from random import Random
from math import log1p


def simulate(seed=402, count=10000):
    rng = Random(seed)
    rows = []
    # Constant direct rate 1. One external source joins at 9x that rate.
    # A hypothetical perfect adjustment then lags one phase on exit.
    for phase, extra, difficulty in (("direct", 0, 1), ("join", 9, 1),
                                     ("adjusted", 9, 10), ("exit", 0, 10),
                                     ("restored", 0, 1)):
        times = []
        merged = 0
        for _ in range(count):
            direct = -log1p(-rng.random()) * difficulty
            aux = -log1p(-rng.random()) * difficulty / extra if extra else float("inf")
            times.append(min(direct, aux))
            merged += aux < direct
        rows.append(dict(phase=phase, extra_rate=extra, difficulty=difficulty,
                         expected_interval=difficulty/(1+extra),
                         mean_interval=round(sum(times)/count, 5),
                         p95=round(sorted(times)[int(.95*count)-1], 5),
                         merged_wins=merged, direct_wins=count-merged))
    return dict(seed=seed, blocks_per_phase=count, phases=rows)


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
