"""S03. Apply the existing shared budget to the S02 bounded workload."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import partial
import json
from pathlib import Path
import sys
from unittest.mock import patch

import networkx as nx

from budget import Budget, network, require
from run import compare
from h3_wallet_replica import digest
from h3_i3a2a_endpoint_cpu import CAP

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"system_address"))
import sustained
import bounded

GRAPH_SEEDS = {"fcc": 402, "free": 403}
TOPOLOGY = network.topology
SOURCE = sustained.workload
VARIANTS = sustained.VARIANTS


@contextmanager
def shared(variant, graph="fcc", phase=0):
    """The graph changes only physical routes. Preserve block and payment domains."""
    seed = GRAPH_SEEDS[graph]
    require(variant in VARIANTS, "unknown variant")
    base, base_count, swaps = TOPOLOGY(seed, graph)
    extra = set(network.address_edges())
    common = set(base.to_directed().edges)
    require(len(base) == 64 and len(common) == 536 and len(extra) == 20
            and not common & extra and nx.is_connected(base), "invalid topology")
    require((network.NODE_CAP, network.EDGE_CAP, network.PACKET_BYTES, CAP) == (4, 2, 1000, 8000),
            "different resources")
    reduced = Budget(common | extra, phase) if variant == "r2_v2" else None
    serve = reduced.serve if reduced else network.serve_classes
    report = dict(graph=graph, graph_seed=seed, swaps=swaps,
                  base_digest=digest(sorted(common)), diameter=nx.diameter(base),
                  directed_edges=len(common)+(len(extra) if reduced else 0), budget_slots=1072)
    with patch.object(network, "topology", return_value=(base, base_count, swaps)), \
            patch.object(network, "serve_classes", serve):
        yield report
    if reduced:
        report.update(reduced.report())


def stored(folder):
    return sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())


class Measured(bounded.Bounded):
    def audit(self):
        metrics = super().audit()
        payloads = list(self.blocks.payloads.values())
        sizes = list(map(len, payloads))
        parents = Counter(len(network.decode(b)["parents"]) for b in payloads)
        require(metrics["serialized_missing_parent_control"] == len(sizes)
                and metrics["cpu_peak"] <= CAP, "missing parent probe or CPU overrun")
        self.report["resources"] = dict(block_store=stored(self.blocks.path),
            payment_store=stored(self.path), journal_store=stored(self.path.parent/"journal"),
            block_bytes=sum(sizes), block_range=[min(sizes), max(sizes)],
            parents=dict(parents), cpu=metrics["cpu_used"], cpu_peak=metrics["cpu_peak"],
            repair_ticks=metrics.get("partition_repair_ticks", 0), p9_checks=metrics["p9_checks"],
            missing_parent_checks=metrics["serialized_missing_parent_control"])
        return metrics


def trial(job):
    folder, variant, mode, count, graph, phase = job
    folder.mkdir(exist_ok=True, parents=True)
    with shared(variant, graph, phase) as budget:
        name = sustained.run((folder, variant, mode, count), Measured)
    path = folder/(name+".json")
    info = json.loads(path.read_bytes())
    info["budget"] = budget
    path.write_bytes(network.encode(info)+b"\n")
    return name


def series(folder, count, graph="fcc", phase=0):
    return [(folder, v, m, count, graph, phase) for m in bounded.MODES for v in VARIANTS]


def pool_run(jobs, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(trial, jobs))


def workload(count, interval, extra):
    """Only change the initial 24 arrival times or one opening balance."""
    data, arrivals = SOURCE(count)
    if interval is not None:
        for i, j in enumerate(list(arrivals)[:24]):
            arrivals[j] = 1 + i*interval
    if extra:
        # Keep test owners and re-sign the profile stream against the changed genesis.
        data["opening"][2] = [0, data["opening"][2][1]+extra]
        keys = {w: f"l2-test-owner-{w}".encode() for w in range(5)}
        for block in data["blocks"]:
            for v, messages in block.get("system_messages", {}).items():
                addr = sustained.identity(data, v)["system_address"]
                block["system_messages"][v] = [
                    sustained.sign_message(addr, keys, m["kind"], m["source"], m["subject"],
                                           m["sequence"], m["value"]) for m in messages]
    return data, arrivals


# graph, first-24 spacing, extra opening atoms, rotation offset
CASES = {"standard": ("fcc", 60, 0, 0), "alternate": ("free", 60, 0, 0),
         "light": ("fcc", 260, 0, 0), "burst": ("fcc", 4, 0, 0),
         "opening": ("fcc", 60, 12345, 0), "rotation": ("fcc", 60, 0, 139)}
SHORT = 16


def sensitivity(job):
    folder, label, v, mode = job
    graph, interval, extra, phase = CASES[label]
    source = partial(workload, interval=interval, extra=extra)
    with patch.object(sustained, "workload", source):
        return trial((folder/label, v, mode, SHORT, graph, phase))


def short_jobs(folder):
    return [(folder, label, v, mode) for label in CASES for mode in bounded.MODES for v in VARIANTS
            if label != "rotation" or v == "r2_v2"]


def run_short(folder, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(sensitivity, short_jobs(folder)))


def verify_group(raw):
    """Match all three inputs, arrival times, final decisions and resource limits."""
    require(len(raw) == 3, "missing variant")
    compare([i["row"] for i in raw])
    first = raw[0]
    def outcome(info):
        return {j: (t["offered"], t["epoch"], "credit" in t, "reject" in t)
                for j, t in info["trace"].items()}
    for info in raw:
        b, m = info["budget"], info["row"]["metrics"]
        require(b["base_digest"] == first["budget"]["base_digest"] and b["budget_slots"] == 1072
                and b["directed_edges"] == m["directed_edges"], "unmatched graphs")
        require(outcome(info) == outcome(first), "different arrivals or outcomes")
        require(all(info["resources"][k] > 0 for k in ("block_store", "payment_store", "journal_store")),
                "missing storage sample")
        require(m["max_port"] <= 4 and m["max_edge"] <= 2 and m["cpu_peak"] <= CAP,
                "budget violation")
        if m["directed_edges"] == 556:
            require(b["budget_limited_sent"] > 0, "unexercised restriction")
        require(info["mode"] == first["mode"] and
                info["resources"]["missing_parent_checks"] == m["blocks"], "inconsistent run")


def result(info, row):
    resource = info["resources"]
    resource["total_store"] = sum(resource[k] for k in ("block_store", "payment_store", "journal_store"))
    row.update(input=info["row"]["scenario_hash"], budget=info["budget"], resources=resource)
    trace = list(info["trace"].values())
    row["arrival_hash"] = digest(sorted((int(j), t["offered"]) for j, t in info["trace"].items()))
    row["first24_posted_by_gap"] = sum(t["posted"] < 12000 for t in trace)
    row["first24_latency"] = sustained.percentiles([
        t["posted"]-t["offered"] for t in trace if t["offered"] < 12000])
    return row


def read(folder, v, mode):
    return json.loads((folder/f"{v}-{mode}.json").read_bytes())


def summarize_full(folder):
    control = json.loads((HERE.parent/"system_address"/"bounded"/"summary.json").read_text())
    rows = bounded.summarize(folder, 240)
    for mode in bounded.MODES:
        raw = [read(folder, v, mode) for v in VARIANTS]
        verify_group(raw)
        for v, info in zip(VARIANTS, raw, strict=True):
            row = next(r for r in rows if r["mode"] == mode and r["variant"] == v)
            ref = next(r for r in control if r["mode"] == mode and r["variant"] == v)
            if v != "r2_v2":
                # Epoch keys become strings in the checked-in JSON.
                require(json.loads(json.dumps(row)) == ref, "unchanged control drift")
            for key in ("terminal_ids", "results", "state", "order", "balances"):
                require(row[key] == ref[key], "changed financial result")
            # bounded.summarize reports deltas against unbounded S02.4. Use matched S02 here.
            for field, key in (("extra_ticks", "end_tick"), ("extra_hop_bytes", "hops_bytes")):
                row[field] = row[key]-ref[key]
            result(info, row)
    (folder/"summary.json").write_text(json.dumps(rows, indent=2, sort_keys=True)+"\n")
    return rows


def summarize_short(folder):
    rows = []
    for label, (graph, interval, extra, phase) in CASES.items():
        source = partial(workload, interval=interval, extra=extra)
        for mode in bounded.MODES:
            raw = [read(folder/("standard" if label == "rotation" and v != "r2_v2" else label),
                        v, mode) for v in VARIANTS]
            verify_group(raw)
            for v, info in zip(VARIANTS, raw, strict=True):
                if label == "rotation" and v != "r2_v2":
                    continue
                require(info["budget"]["graph"] == graph and
                        info["budget"].get("budget_phase", 0) == phase, "swapped treatment")
                with patch.object(sustained, "workload", source):
                    row = sustained.analyze(folder/label, f"{v}-{mode}", SHORT)
                row.pop("timeline")
                row.update(bounded.check_transport(info), case=label)
                rows.append(result(info, row))
    require(len(rows) == len(short_jobs(folder)), "short coverage")
    for row in rows:
        other = next(r for r in rows if r["variant"] == row["variant"] and r["mode"] == row["mode"]
                     and r["case"] == "standard")
        require(row["terminal_ids"] == other["terminal_ids"], "changed payment outcomes")
        if row["case"] != "opening":
            require(all(row[k] == other[k] for k in ("state", "order", "balances", "results")),
                    "schedule changed money")
        else:
            before = list(other["balances"])
            before[2] += CASES["opening"][2]
            require(row["balances"] == before, "unexpected opening effect")
    (folder/"summary.json").write_text(json.dumps(rows, indent=2, sort_keys=True)+"\n")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--suite", choices=["full", "short", "both"], default="both")
    args = parser.parse_args()
    args.folder.mkdir()
    if args.suite != "short":
        pool_run(series(args.folder/"full", 240), args.workers)
        summarize_full(args.folder/"full")
    if args.suite != "full":
        run_short(args.folder/"short", args.workers)
        summarize_short(args.folder/"short")
