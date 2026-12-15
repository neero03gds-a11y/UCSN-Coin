"""UCSN-Coin research entry point. Python 3.11+ with networkx 3.4.2."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT = Path(__file__).resolve().parent / "simulations" / "computational"
LAB = ROOT / "system_lab"
TECH = ROOT / "block_geometry" / "T05_integrated_scheduling"


def main():
    if not __debug__:
        raise RuntimeError("Upstream checks require normal Python mode.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["run", "verify", "suite", "historical", "test", "regression", "system_address", "q17_load"])
    cli.add_argument("options", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    if args.action == "test":
        if args.options:
            cli.error("test takes no arguments")
        for path in (TECH, TECH.parent / "T05_1_atomic_settlement", ROOT / "daily_simulator", LAB,
                     ROOT.parents[1] / "experiments" / "mining"):
            print("Testing", path.name, flush=True)
            subprocess.run([sys.executable, "-B", "-m", "unittest", "discover"], cwd=path, check=True)
    elif args.action == "q17_load":
        if args.options:
            cli.error("q17_load takes no arguments")
        script = ROOT.parents[1] / "experiments" / "mining" / "q17_v2_load.py"
        subprocess.run([sys.executable, "-B", str(script)], check=True)
    else:
        script = (TECH / "run_h3_l2_integrated_i4b2a.py" if args.action == "regression"
                  else LAB / (args.action + ".py"))
        subprocess.run([sys.executable, "-B", "-u", str(script), *args.options], check=True)


if __name__ == "__main__":
    main()
