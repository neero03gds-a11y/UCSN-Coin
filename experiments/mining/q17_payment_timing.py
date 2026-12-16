"""Supplementary live L2 settlement on the same loaded transport, plus one actual payment."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import product
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from q17_multipool import BurstFeed, NEW_SEEDS, REPEATS, TrialMesh, WARM, fixture, make_pools, previous, require, stats
from q17_cpu import Q17_RESERVATION_PERIOD
from q17_system_transport import LAB
from network import Protocol
from h3_transfer_proofs import payment_network
from system_address import identity


def settle(block, start, pools, manifest):
    mesh = TrialMesh(period=Q17_RESERVATION_PERIOD)
    feed = BurstFeed(mesh, block, start, pools)
    latency = settle_on_feed(mesh, feed, start, manifest)
    require(latency > previous.DEADLINE and len(feed.probes) == len(pools), "incomplete schedule")
    feed.background.check()
    mesh.audit()
    return latency


def settle_on_feed(mesh, feed, start, manifest, *, payment_pending=None):
    mesh.t = start - WARM
    while mesh.t < start:
        feed.step()
    native_drain = mesh.drain

    def loaded_drain(*, until=None):
        if until is not None:
            return native_drain(until=until)
        def pending():
            return mesh.cpu.pending() or any(mesh.queues.values())

        wait_for = payment_pending if payment_pending is not None else pending
        while wait_for():
            feed.step()

    with tempfile.TemporaryDirectory() as work, ExitStack() as stack:
        stack.enter_context(payment_network(manifest))
        with patch("network.Mesh", return_value=mesh):
            protocol = Protocol(stack, Path(work), "r2_v2", 1, False, 3)
        request = dict(tx=999, source=0, destination=1, amount=100000, bps=50, fee=500, ops=0)
        with patch.object(mesh, "drain", loaded_drain):
            order = protocol.agree(1, {999:request})
            results, rejections, states = protocol.settle(1, [90000000]*3, order)
        require(results == {999:True} and not rejections, "live payment did not settle")
        require(states[0]["balance"] == 89899500 and states[1]["balance"] == 90100000,
                "wrong final balances")
        require(set(protocol.proofs[999]) == {"request", "hold", "debit", "credit"},
                "missing certified payment stages")
        latency = mesh.t - start
    return latency


def paired(block, manifest, seed, trial):
    start, pools = make_pools(seed, trial)
    by_count = [settle(block, start, pools[:n], manifest) for n in (0,1,2,3)]
    return dict(seed=seed, trial=trial, latency=by_count,
                delta=[value-by_count[0] for value in by_count])


def measure():
    block = fixture()
    config = json.loads((LAB/"scenario.json").read_text())
    config["blocks"] = config["blocks"][:1]
    manifest = identity(config, "r2_v2")
    with ProcessPoolExecutor(max_workers=3) as executor:
        tasks = [executor.submit(paired, block, manifest, seed, trial)
                 for seed,trial in product(previous.SEEDS + NEW_SEEDS, range(REPEATS))]
        rows = [task.result() for task in tasks]
    return dict(pools=[0,1,2,3], latency=[stats([r["latency"][n] for r in rows]) for n in range(4)],
                paired_delta=[stats([r["delta"][n] for r in rows]) for n in range(4)], runs=rows)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
