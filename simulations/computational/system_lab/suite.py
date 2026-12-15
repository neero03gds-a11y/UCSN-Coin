"""Reproduce the short integrated comparisons in a fresh directory."""
from pathlib import Path
import argparse
import json
import platform
import subprocess
import sys
import networkx

from model import HERE, require
from verify import verify_split

ROOT = HERE.parents[2]


def compare_outputs(fault, clean, accelerated):
    out = {"python": platform.python_version(), "networkx": networkx.__version__,
           "unit": "integer atom", "comparisons": []}
    for path, control in ((fault / "50", clean / "50"), (fault / "33", clean / "33"),
                          (accelerated / "50", None)):
        rows = verify_split(path)
        controls = verify_split(control) if control else []
        r = rows[0]
        events = r["results"]
        months = [x["closed"] for x in events if x["closed"]]
        common = dict(profile="standard" if control else "compressed",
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
            if control:
                c = controls[i]
                require(not c["faults"] and row["scenario_hash"] == c["scenario_hash"]
                        and row["replay"]["order"] == c["replay"]["order"]
                        and row["results"] == c["results"] and row["balances"] == c["balances"],
                        "fault/control divergence")
                arm.update(clean_metrics=c["metrics"], clean_checkpoint=c["replay"]["checkpoint"])
            else:
                require(any(x["activity"][0] for x in events)
                        and any(x["activity"][1] for x in events)
                        and events[-1]["normal"] == sum(events[-1]["activity"]) == 0,
                        "compressed issuance coverage")
            common["runs"].append(arm)
        out["comparisons"].append(common)
    require(out["comparisons"][0]["paid"] < out["comparisons"][1]["paid"], "split coverage")
    return out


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
    call("run", "--out", base / "fault", "--both-splits")
    call("run", "--out", base / "clean", "--both-splits", "--clean")
    call("run", "--out", base / "compressed", "--scenario", HERE / "accelerated.json")
    result = compare_outputs(base / "fault", base / "clean", base / "compressed")
    (base / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("System lab PASS", base / "summary.json")


if __name__ == "__main__":
    main()
