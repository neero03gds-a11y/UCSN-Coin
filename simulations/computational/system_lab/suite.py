"""Reproduce the short integrated comparisons in a fresh directory."""
from pathlib import Path
import argparse
import json
import platform
import subprocess
import sys
import networkx
from concurrent.futures import ThreadPoolExecutor

from model import HERE, require
from verify import verify_split
from run import dag_reference
from h3_wallet_replica import digest
from ucsn_units import ATOMS

ROOT = HERE.parents[2]


# Every profile is exercised on every system, with and without faults.
PROFILES = {
    "dag8": ("dag8", ["--dag8"]),
    "standard": ("standard", []),
    "threshold": ("threshold", ["--scenario", HERE / "threshold.json"]),
    "compressed": ("compressed", ["--scenario", HERE / "accelerated.json"]),
}


def compare_outputs(fault, clean):
    out = {"python": platform.python_version(), "networkx": networkx.__version__,
           "unit": "integer atom", "atoms_per_ucsn": ATOMS, "comparisons": []}
    for profile, (folder, options) in PROFILES.items():
        path, control = fault / folder / "33", clean / folder / "33"
        rows, controls = verify_split(path), verify_split(control)
        r = rows[0]
        expected = dag_reference() if profile == "dag8" else json.loads(
            (options[-1] if options else HERE / "scenario.json").read_text())
        require(r["scenario_hash"] == digest(expected), "wrong input for " + profile)
        events = r["results"]
        months = [x["closed"] for x in events if x["closed"]]
        if profile == "threshold":
            require(months[:3] == [[[1000, 0, 1000]], [[1100, 0, 1100]], [[1209, 0, 1209]]],
                    "M06 must not depend on M08 growth")
            def activity(first):
                return [sum(x["activity"][i] for x in events[first:first+3]) for i in (0, 1)]
            require(activity(0) == activity(6) == [99_000_000_000_000, 201_000_000_000_000]
                    and activity(3) == activity(9) == [0, 0], "M08 threshold or deferral")
        if profile != "compressed":
            require(all(not e["season_over"] and e["remint"][0] == 0 for e in events),
                    "pre-exhaustion miner levy")
        else:
            require([e["season_over"] for e in events] == [False]*7 + [True]*7
                    and months[:4] == [[[2375, 0, 2375]], [[9049, 0, 9049]],
                                       [[4400, 693, 3707]], [[2100, 693, 1407]]],
                    "pre, mixed or post-season accounting")
        common = dict(profile=profile,
                      fees_paid=sum(sum(x["paid_fees"].values()) for x in events),
                      miner_percent=int(path.name), scenario=r["scenario_hash"],
                      economic_root=r["replay"]["state"], order_root=r["replay"]["order"],
                      balances=r["balances"], supply_cap=r["supply_cap"],
                      months=months, paid=sum(sum(x["paid"].values()) for x in events),
                      tail=events[-1], runs=[])
        for i, row in enumerate(rows):
            m = row["metrics"]
            require(row["faults"] and m["healed_actors"] == 3 and
                    m["replayed_certificates"] == 21 and m["paused_edge_slots"] > 0 and
                    m["serialized_durable_reopen"] == 64 and
                    (m["accepted"], m["rejected"], m["blocks"]) == (28, 14, 14), "coverage")
            arm = dict(variant=row["variant"], metrics=m, checkpoint=row["replay"]["checkpoint"])
            c = controls[i]
            require(c["variant"] == row["variant"] and not c["faults"]
                    and row["scenario_hash"] == c["scenario_hash"]
                    and row["replay"]["order"] == c["replay"]["order"]
                    and row["results"] == c["results"] and row["balances"] == c["balances"],
                    "fault/control divergence")
            arm.update(clean_metrics=c["metrics"], clean_checkpoint=c["replay"]["checkpoint"])
            if profile == "compressed":
                require(any(x["activity"][0] for x in events)
                        and any(x["activity"][1] for x in events)
                        and events[-1]["normal"] == sum(events[-1]["activity"]) == 0,
                        "compressed issuance coverage")
            common["runs"].append(arm)
        out["comparisons"].append(common)
    return out


def report(data):
    labels = {"r2_v1": "R2-P9 v1", "r2_v2": "R2-P9 v2", "dag2": "DAG-2"}
    lines = ["# UCSN · Három rendszer összehasonlítása", "",
             "A három változat tranzakciós sorrendje és pénzügyi eredménye profilonként megegyezik.",
             "Az időrés szimulációs egység. Az R2-P9 v2 20 további irányított élt használ.",
             "A táblázatból azonos hálózati kapacitásra érvényes sebességi sorrend nem következik.", ""]
    for group in data["comparisons"]:
        lines.extend(["## " + group["profile"], "",
                      "Készlet alapegységben · " + str(group["supply_cap"]), "",
                      "Bemenet · `" + group["scenario"] + "`", "",
                      "Pénzügyi állapot · `" + group["economic_root"] + "`", "",
                      "| Rendszer | Üzem | Él | Blokk | Sikeres | Elutasított | Időrés | CPU (msu) | Bájt az éleken |",
                      "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
        for arm in group["runs"]:
            for key, mode in (("clean_metrics", "normál"), ("metrics", "kiesés")):
                m = arm[key]
                values = [labels[arm["variant"]], mode] + [m[k] for k in (
                    "directed_edges", "blocks", "accepted", "rejected", "ticks", "cpu_used", "hop_bytes")]
                lines.append("| " + " | ".join(map(str, values)) + " |")
        lines.append("")
    return "\n".join(lines)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    base = args.out.resolve()
    base.mkdir(parents=True, exist_ok=False)
    def call(*args):
        subprocess.run([sys.executable, "-B", ROOT / "ucsn.py", *args], check=True)
    call("test")
    def run_profile(item):
        folder, flags, options = item
        call("run", "--out", folder, *options, *flags)
    jobs = [(base / kind / folder, flags, options)
            for folder, options in PROFILES.values()
            for kind, flags in (("fault", []), ("clean", ["--clean"]))]
    # Each child uses its own interpreter, databases and output directory.
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_profile, jobs))
    result = compare_outputs(base / "fault", base / "clean")
    (base / "comparison.md").write_text(report(result), encoding="utf-8")
    (base / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("System lab PASS", base / "summary.json")


if __name__ == "__main__":
    main()
