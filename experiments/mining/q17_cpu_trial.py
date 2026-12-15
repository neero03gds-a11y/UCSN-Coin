"""Measure Q17 deadlines and paired collateral delays on the archived heavy L2 workload."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
import json
from math import ceil
from pathlib import Path
from statistics import median, mean

from q17_v2_load import Background, BLOCK, drive, fixture, previous, require
from q17_cpu import TrialMesh

POLICIES = {
    "fifo": {}, "reserve_3.125": {"period": 16}, "reserve_6.25": {"period": 8},
    "reserve_12.5": {"period": 4}, "reserve_25": {"period": 2},
    "reserve_50": {"period": 1}, "q17_first": {"period": 0},
    "system_first": {"period": 0, "system_first": True}, "own_route": {"own_route": True},
}


class TimedBackground(Background):
    def __init__(self, mesh, block):
        super().__init__(mesh, block)
        self.starts = []
        self.remaining = []

    def admit(self, source, raw):
        require(source == self.root, "broadcast must start at source")
        index = self.broadcasts
        if index == len(self.starts):
            self.starts.append(self.mesh.t)
            self.mesh.delays["BLOCK"].append(None)
            self.remaining.append(len(self.frames) * (len(self.mesh.base) - 1))
        self.emit(index, source, raw)

    def emit(self, index, source, raw):
        for dest in self.children[source]:
            self.mesh.packet(BLOCK, [source, dest], raw, partial(self.hop, index, dest))

    def hop(self, index, dest, raw):
        self.received += 1
        self.remaining[index] -= 1
        if self.remaining[index] == 0:
            self.mesh.delays["BLOCK"][index] = self.mesh.t - self.starts[index]
        self.emit(index, dest, raw)


def stats(values):
    ordered = sorted(values)
    return dict(mean=round(mean(values), 3), median=median(values),
                p95=ordered[ceil(.95 * len(values)) - 1], maximum=ordered[-1])


def paired(block, seed, index, archived):
    ident = (seed << 32) + index
    phase, trace = previous.trace(seed, index)
    t, req = previous.episode("on_demand_only", phase, trace, ident, send_query=lambda t, r: (t, r))
    rows, records = {}, {}
    for key, options in POLICIES.items():
        mesh = TrialMesh(**options)
        row = drive(mesh, TimedBackground(mesh, block), trace, t, req, ident, "heavy_l2")
        if key == "fifo":
            require(dict(seed=seed, trial=index, trigger=t, **row) == archived, "baseline mismatch")
        timing = dict(mesh.delays)
        require({k:len(v) for k,v in timing.items()} == {"L2":296, "USER":255, "BLOCK":15},
                "unmatched deliveries")
        require(all(all(isinstance(x, int) for x in v) for v in timing.values()), "missing deliveries")
        records[key] = timing
        cpu = mesh.cpu.report()
        rows[key] = dict(seed=seed, trial=index, trigger=t, **row, drained_at=mesh.t-t,
                         cpu_work=cpu["cpu_used_msu"], q17_jobs=mesh.q17_jobs)
    return rows, records


def measure():
    block = fixture()
    old = json.loads(Path(__file__).with_name("q17_v2_load.json").read_text())
    archives = {(r["seed"], r["trial"]):r for r in old["runs"]["heavy_l2"]["r2_v2"]}
    totals = {k: [] for k in POLICIES}
    times = {k: {c: [] for c in ("USER", "L2", "BLOCK")} for k in POLICIES}
    with ProcessPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(paired, block, s, i, archives[s,i])
                   for s,i in product(previous.SEEDS, range(4))]
        for f in futures:
            rows, records = f.result()
            for policy, r in rows.items():
                totals[policy].append(r)
                for c, delays in records[policy].items():
                    times[policy][c].extend(delays)
    summary = {}
    for policy, rows in totals.items():
        arrivals = [r["latency"] for r in rows if r["latency"] is not None]
        classes = {}
        for c, values in times[policy].items():
            baseline = times["fifo"][c]
            diffs = [new-old for new,old in zip(values, baseline, strict=True)]
            classes[c] = dict(latency=stats(values), paired_delta=stats(diffs),
                              mean_change_pct=round(100*sum(diffs)/sum(baseline), 3),
                              slower=sum(x>0 for x in diffs), count=len(diffs))
        summary[policy] = dict(status=dict(Counter(r["status"] for r in rows)),
                               arrivals=stats(arrivals) if arrivals else None,
                               background=classes, drain_delta=stats([r["drained_at"]-b["drained_at"]
                                   for r,b in zip(rows, totals["fifo"], strict=True)]))
    return dict(deadline=previous.DEADLINE, policy=POLICIES, summary=summary, runs=totals)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
