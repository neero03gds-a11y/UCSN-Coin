"""Check the current Coin checkout against a fixed Wallet using its S05 test contract."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

COIN = Path(__file__).resolve().parents[3]
WALLET_SHA = "7bfeb9629da019fea2b5197cbf3a5118fd3ff95f"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wallet", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    wallet = args.wallet.resolve()
    keys = wallet / "integration/cake/keys"
    if subprocess.check_output(["git", "-C", wallet, "rev-parse", "HEAD"], text=True).strip() != WALLET_SHA:
        parser.error(f"Wallet revision must be {WALLET_SHA}")
    spec = importlib.util.spec_from_file_location("wallet_s05", keys / "tool/check_s05.py")
    contract = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(contract)
    contract.revision(wallet)
    coin_sha = contract.revision(COIN)
    if os.getenv("GITHUB_ACTIONS") == "true" and os.environ["GITHUB_SHA"] != coin_sha:
        parser.error("Coin checkout differs from the event revision")
    if os.getenv("PYTHONOPTIMIZE") or not __debug__:
        parser.error("Enable Python assertions for the Coin fixture")

    with tempfile.TemporaryDirectory() as work:
        events = Path(work) / "events.jsonl"
        result = subprocess.run(
            ["flutter", "test", "--no-pub", "-j", "1", "-r", "expanded",
             f"--file-reporter=json:{events}", f"--dart-define=UCSN_COIN_ROOT={COIN}"],
            cwd=keys,
        )
        with events.open(encoding="utf-8") as lines:
            passed, problems = contract.evaluate(json.loads(line) for line in lines if line.strip())
    if result.returncode:
        problems.append(f"Flutter exited with {result.returncode}")
    if (contract.revision(COIN), contract.revision(wallet)) != (coin_sha, WALLET_SHA):
        problems.append("Source changed during the tests")
    report = dict(coin_sha=coin_sha, wallet_sha=WALLET_SHA, passed=len(passed),
                  integrations=len(contract.REQUIRED.intersection(passed)), problems=problems,
                  success=not problems, cases=[dict(file=f, name=n) for f, n in sorted(passed)])
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(passed)} passed, {report['integrations']}/{len(contract.REQUIRED)} required S05 cases")
    if problems:
        raise SystemExit("\n".join(problems))


if __name__ == "__main__":
    main()
