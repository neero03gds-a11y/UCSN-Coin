"""Use the integrated DAG8, historical, threshold and exhaustion workloads."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from unittest.mock import patch

from budget import Budget, require, network, self_test
import run
import suite

PHASES = (0, 139, 278, 417)
FIXED = "fixed"


class Fixed(Budget):
    """Conservative sensitivity test. Every direct link always gets a single slot."""
    def __init__(self, base, extra):
        super().__init__(base | extra, FIXED)
        # Uniformly spaced ranks in the static registry, independent of traffic.
        ranks = sorted(base)
        self.restricted = extra | {ranks[i * len(base) // 20] for i in range(20)}
        require(len(self.restricted) == 40 and len(extra) == 20, "bad fixed split")
        require(sum(self.limit(e, 0) for e in self.edges) == 1072, "wrong fixed capacity")

    def limit(self, edge, slot):
        return 1 if edge in self.restricted else 2

FIELDS = ("ticks", "cpu_used", "hop_bytes", "directed_edges", "max_edge",
          "max_port", "cpu_peak", "blocks", "accepted", "rejected")


def trial(folder, profile, faults, variant, phase):
    group = "fault" if faults else "clean"
    name, flags = suite.PROFILES[profile]
    scenario = run.dag_reference() if profile == "dag8" else json.loads(
        (flags[-1] if flags else run.HERE / "scenario.json").read_text())
    out = folder / group / name / (str(phase) if phase else "33")
    out.mkdir(parents=True, exist_ok=True)
    mesh = network.Mesh(variant, faults)
    physical = set(mesh.base.to_directed().edges)
    require(len(physical) == 536 and len(mesh.base) == 64, "topology")
    require((network.NODE_CAP, network.EDGE_CAP, network.PACKET_BYTES) == (4, 2, 1000),
            "different resources")
    if mesh.separate:
        extra = set(mesh.extra)
        budget = Fixed(physical, extra) if phase == FIXED else Budget(physical | extra, phase)
        with patch.object(network, "serve_classes", budget.serve):
            row = run.execute(scenario, variant, out / variant, faults)
        row["metrics"].update(budget.report())
    else:
        row = run.execute(scenario, variant, out / variant, faults)
    require(row["metrics"]["cpu_peak"] <= 8000, "CPU ceiling")
    (out / (variant + ".json")).write_bytes(run.encode(row))
    print(profile, group, variant, phase, row["metrics"]["ticks"], flush=True)


def audit(folder):
    # Reuse the full original comparison (including two-replica replay and M06/M08 checks).
    groups = suite.compare_outputs(folder / "fault", folder / "clean")["comparisons"]
    history = json.loads((run.HERE / "evidence/comparison.json").read_text())["comparisons"]
    report = []
    for group, control in zip(groups, history, strict=True):
        profile = group["profile"]
        for key in ("profile", "scenario", "order_root", "economic_root", "balances", "months", "tail"):
            require(group[key] == control[key], f"{profile} historical mismatch {key}")
        for mode, field in (("clean", "clean_metrics"), ("fault", "metrics")):
            root = folder / mode / profile
            reference = [json.loads((root / "33" / (v + ".json")).read_bytes()) for v in run.VARIANTS]
            results = []
            for arm, prev in zip(group["runs"], control["runs"], strict=True):
                m = arm[field]
                v = arm["variant"]
                require(v == prev["variant"], "variant mismatch")
                if v == "r2_v2":
                    require(m["budget_phase"] == 0 and m["budget_slots"] == 1072, "wrong primary")
                else:
                    require(m == prev[field], "fixed control changed")
                results.append(dict(variant=v, **{k: m[k] for k in FIELDS},
                                    **{k: n for k, n in m.items() if k.startswith("budget_")}))
            for phase in (*PHASES[1:], FIXED):
                v2 = json.loads((root / str(phase) / "r2_v2.json").read_bytes())
                run.compare([reference[0], v2, reference[2]])
                m = v2["metrics"]
                require(m["budget_phase"] == phase and m["budget_slots"] == 1072,
                        "wrong sensitivity settings")
                results.append(dict(variant="r2_v2", **{k: m[k] for k in FIELDS},
                                    **{k: n for k, n in m.items() if k.startswith("budget_")}))
            report.append(dict(profile=profile, mode=mode, state=group["economic_root"],
                               order=group["order_root"], input=group["scenario"],
                               v2_unrestricted={k: control["runs"][1][field][k] for k in FIELDS},
                               runs=results))
    require(len(report) == 8, "coverage")
    return report


def main():
    require(__debug__, "run without -O")
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--audit-only", action="store_true")
    args = p.parse_args()
    self_test()
    if not args.audit_only:
        args.folder.mkdir(parents=True)
        for profile in suite.PROFILES:
            _, flags = suite.PROFILES[profile]
            data = run.dag_reference() if profile == "dag8" else json.loads(
                (flags[-1] if flags else run.HERE / "scenario.json").read_text())
            for mode in ("fault", "clean"):
                sub = args.folder / mode / profile / "33"
                sub.mkdir(parents=True)
                (sub / "input.json").write_bytes(run.encode(data))
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = [pool.submit(trial, args.folder, profile, fault, variant, phase)
                    for profile in suite.PROFILES for fault in (False, True)
                    for variant in run.VARIANTS for phase in ((*PHASES, FIXED) if variant == "r2_v2" else (0,))]
            for job in jobs:
                job.result()
    data = audit(args.folder)
    (args.folder / "short.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print("PASS", sum(len(r["runs"]) for r in data), "runs")


if __name__ == "__main__":
    main()
