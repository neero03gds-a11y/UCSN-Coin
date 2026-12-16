"""Simultaneous independent pool queries sharing one borrowable 6.25% CPU budget."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from q17_cpu_trial import TimedBackground, TrialMesh, stats
from q17_v2_load import WARM, fixture, previous, require
from q17_cpu import Q17_RESERVATION_PERIOD
from q17_system_transport import SystemProbe

COUNTS = range(7)
NEW_SEEDS = (405, 406, 407)
REPEATS = 4


def make_pools(seed, trial):
    pools = []
    for n in range(max(COUNTS)):
        key = previous.KEY if n == 0 else previous.Ed25519PrivateKey.from_private_bytes(
            sha256(f"Q17 multi-pool lab {n}".encode()).digest())
        pool_id = key.public_key().public_bytes_raw()
        run = trial + n * 4096
        ident = (seed << 32) + run
        phase, shares = previous.trace(seed, run, signing_key=key)
        if n == 0:
            start, original_request = previous.episode(
                "on_demand_only", phase, shares, ident, send_query=lambda t, r: (t, r))
        request = previous.REQUEST.pack(1, pool_id, ident, start // 40 + 1)
        if n == 0:
            require(request == original_request, "first pool request changed")
        pools.append((pool_id, ident, request, shares))
    require(len({p[0] for p in pools}) == len(pools), "pool key collision")
    return start, pools


class BurstFeed:
    def __init__(self, mesh, block, start, pools):
        self.mesh = mesh
        self.background = TimedBackground(mesh, block)
        self.start = start
        self.pools = pools
        self.probes = []

    def inject_background(self, offset):
        if offset <= previous.DEADLINE:
            self.background.inject(offset + WARM, "heavy_l2")

    def step(self):
        mesh, start = self.mesh, self.start
        self.inject_background(mesh.t - start)
        if mesh.t <= start + previous.DEADLINE:
            if mesh.t == start:
                for key, ident, request, shares in self.pools:
                    probe = SystemProbe(mesh, request, lambda t: t // 40, ident, expected_pool=key)
                    probe.launch()
                    self.probes.append((probe, shares))
            for probe, shares in self.probes:
                for _, _, sample in shares.get(mesh.t, ()):
                    probe.offer(sample)
        mesh.step()


def burst(block, start, pools):
    mesh = TrialMesh(period=Q17_RESERVATION_PERIOD)
    feed = BurstFeed(mesh, block, start, pools)
    mesh.t = start - WARM
    while mesh.t <= start + previous.DEADLINE:
        feed.step()
    mesh.drain()
    feed.background.check()
    require(mesh.stats["system_hops"] == sum(mesh.system_edges.values()) + mesh.control_hops,
            "incomplete Q17 accounting")
    mesh.audit()
    rows = []
    for probe, _ in feed.probes:
        reply = probe.events.get("observer_reply")
        rows.append(dict(status=probe.verdict or "unresolved", request_id=probe.trial_id,
                         arrival=None if reply is None else reply-start,
                         stages={k:v-start for k,v in probe.events.items()}))
    timings = dict(mesh.delays)
    require({k:len(v) for k,v in timings.items()} == {"L2":296, "USER":255, "BLOCK":15},
            "different background")
    # Three ingress deliveries of the same payment are enqueued consecutively.
    user = timings["USER"]
    timings["all_three_receivers"] = [max(user[i:i+3]) for i in range(0,len(user),3)]
    return dict(pools=rows, drained=mesh.t-start, jobs=mesh.q17_jobs), timings


def paired(block, seed, trial, archived):
    start, pools = make_pools(seed, trial)
    results, timings = [], []
    for n in COUNTS:
        row, latency = burst(block, start, pools[:n])
        row.update(seed=seed, trial=trial, trigger=start)
        if n == 1 and archived is not None:
            probe = row["pools"][0]
            require((probe["stages"], probe["status"], row["jobs"], row["drained"], start) ==
                    (archived["stages"], archived["status"], archived["q17_jobs"],
                     archived["drained_at"], archived["trigger"]), "one-pool replay mismatch")
        results.append(row)
        timings.append(latency)
    return results, timings


def summarize(rows, timings, controls):
    pools = [p for row in rows for p in row["pools"]]
    all_ok = [all(p["status"] == "on_time" for p in row["pools"]) for row in rows]
    arrivals = [p["arrival"] for p in pools if p["arrival"] is not None]
    delays = {}
    for c in controls:
        values = timings[c]
        diffs = [b-a for a,b in zip(controls[c], values, strict=True)]
        delays[c] = dict(latency=stats(values), paired_delta=stats(diffs),
                         mean_change_pct=round(100*sum(diffs)/sum(controls[c]),3))
    return dict(bursts=len(rows), all_on_time=sum(all_ok), outcomes=dict(Counter(p["status"] for p in pools)),
                latest_arrival=max(arrivals, default=None), delays=delays)


def measure():
    block = fixture()
    old = json.loads(Path(__file__).with_name("q17_cpu_trial.json").read_text())
    archive = {(r["seed"],r["trial"]):r for r in old["runs"]["reserve_6.25"]}
    runs = [[] for _ in COUNTS]
    timings = [{k:[] for k in ("USER","all_three_receivers","L2","BLOCK")} for _ in COUNTS]
    with ProcessPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(paired, block, s, i, archive.get((s,i)))
                   for s,i in product(previous.SEEDS + NEW_SEEDS, range(REPEATS))]
        for task in futures:
            result, delays = task.result()
            for n in COUNTS:
                runs[n].append(result[n])
                for k, values in delays[n].items():
                    timings[n][k].extend(values)
    summaries = [summarize(runs[n], timings[n], timings[0]) for n in COUNTS]
    return dict(cpu_percent=6.25, deadline=previous.DEADLINE, archived_seeds=previous.SEEDS,
                extra_seeds=NEW_SEEDS, pools_tested=list(COUNTS), summary=summaries, runs=runs)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
