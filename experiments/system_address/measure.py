"""Measure W03.12 message traffic alongside the same two financial batches."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

LAB = Path(__file__).resolve().parents[2] / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
from model import require
from run import execute
from system_address import VARIANTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    financial = json.loads((LAB / "scenario.json").read_text())
    financial["blocks"] = financial["blocks"][:2]
    fixture = json.loads((LAB / "system_address_scenario.json").read_text())
    rows = []
    with TemporaryDirectory() as work:
        for variant in VARIANTS:
            for case in ("off", "profile", "data_vote", "trust_vote", "all"):
                data = json.loads(json.dumps(financial))
                for block, example in zip(data["blocks"], fixture["blocks"], strict=True):
                    messages = [m for m in example["system_messages"][variant]
                                if case == "all" or case == m["kind"]]
                    if messages:
                        block["system_messages"] = {variant: messages}
                path = Path(work) / (variant + "-" + case)
                row = execute(data, variant, path, True)
                m = row["metrics"]
                if case == "off":
                    control = row
                require(row["results"] == control["results"] and row["balances"] == control["balances"]
                        and row["replay"]["order"] == control["replay"]["order"], "financial mismatch")
                state_path = path / "rebuild/system_state.json"
                costs = json.loads(state_path.read_text())["publisher_bytes"] if state_path.exists() else {}
                deltas = {k: m[k] - control["metrics"][k] for k in ("hop_bytes", "cpu_used", "ticks")}
                rows.append(dict(variant=variant, case=case, accepted=m["accepted"], rejected=m["rejected"],
                                 financial_state=row["replay"]["state"], publisher_bytes=costs,
                                 delta=deltas))
                print(variant, case, deltas, flush=True)
    with args.output.open("x") as f:
        json.dump(rows, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
