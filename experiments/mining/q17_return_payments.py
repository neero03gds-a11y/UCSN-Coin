"""Replay paired 8T mining traces on the v2 settlement lab at 240 mesh slots/T."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from q17_multipool import BurstFeed, TrialMesh, WARM, fixture, make_pools, previous, require, stats
from q17_cpu import Q17_RESERVATION_PERIOD
from q17_payment_timing import LAB, identity, settle_on_feed
from q17_telemetry import SEEDS, TRIALS


def mining_schedules(seed, outage):
    # Use the first eight paths from the original ensemble. A draw at each
    # height spans the return boundary, with unchanged target until acceptance.
    rng = np.random.default_rng(seed)
    t = np.zeros(8)
    blocks = [[] for _ in t]
    for height in range(512):
        target = np.exp2((t - height) / 8)
        work = rng.exponential(size=TRIALS)[:len(t)] / target
        slow_work = np.minimum(work, .1 * np.maximum(64 - t, 0)) if outage else 0
        t += slow_work / .1 + (work - slow_work)
        for i in np.flatnonzero((t >= 64) & (t < 72)):
            blocks[i].append(int((t[i] - 64) * previous.T))
        if np.all(t >= 72):
            return blocks
    raise RuntimeError("uncompleted 8T mining window")


class ReturnFeed(BurstFeed):
    def __init__(self, mesh, block, start, pools, slots):
        super().__init__(mesh, block, start, pools)
        self.slots = Counter(slots)

    def inject_background(self, offset):
        load = "heavy_l2" if offset <= previous.DEADLINE else "idle"
        self.background.inject(offset + WARM, load, blocks=self.slots[offset])


def run(block, manifest, seed, index, slots):
    start, pools = make_pools(seed, index)
    mesh = TrialMesh(period=Q17_RESERVATION_PERIOD)
    feed = ReturnFeed(mesh, block, start, pools[:1], slots)
    latency = settle_on_feed(mesh, feed, start, manifest)
    while mesh.t < start + 8 * previous.T:
        feed.step()
    mesh.drain()
    feed.background.check()
    require((feed.background.transfers, feed.background.control_sent, feed.background.broadcasts)
            == (85, 296, len(slots)), "background mismatch")
    mesh.audit()
    probe = feed.probes[0][0]
    reply = probe.events.get("observer_reply")
    return dict(block_slots=slots, settlement=latency, q17_status=probe.verdict or "unresolved",
                q17_arrival=None if reply is None else reply-start,
                multicast_ticks=mesh.delays.get("BLOCK", []))


def main():
    block = fixture()
    config = json.loads((LAB/"scenario.json").read_text())
    config["blocks"] = config["blocks"][:1]
    manifest = identity(config, "r2_v2")
    records = []
    with ProcessPoolExecutor(max_workers=3) as executor:
        tasks = []
        for seed in SEEDS:
            normal, surge = (mining_schedules(seed, flag) for flag in (False, True))
            for i in range(len(normal)):
                tasks.append((seed, i, [executor.submit(run, block, manifest, seed, i, slots)
                                        for slots in (normal[i], surge[i])]))
        for seed, i, pair in tasks:
            normal, surge = (task.result() for task in pair)
            records.append(dict(seed=seed, path=i, normal=normal, surge=surge,
                                delta=surge["settlement"]-normal["settlement"]))
    summary = {}
    for case in ("normal", "surge"):
        rows = [r[case] for r in records]
        summary[case] = dict(settlement=stats([r["settlement"] for r in rows]),
                             block_count=stats([len(r["block_slots"]) for r in rows]),
                             multicast=stats([v for r in rows for v in r["multicast_ticks"]]),
                             q17=dict(Counter(r["q17_status"] for r in rows)),
                             q17_received=stats([r["q17_arrival"] for r in rows if r["q17_arrival"] is not None]))
    print(json.dumps(dict(slots_per_T=previous.T, half_life_T=8, return_at_T=64,
                          paired_delta=stats([r["delta"] for r in records]),
                          summary=summary, runs=records), indent=2))


if __name__ == "__main__":
    main()
