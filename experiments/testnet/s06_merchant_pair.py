"""Reproduce the two-repository Linux software assembly with Flutter 3.41.9."""
import argparse
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import parse_qs, urlparse

WALLET = "3f7d7bc9fc1ae6e9be98e78b18d4e8543c2b6794"
CONTROL = "4a6d0fc60bd0f14849664dce1c7941e77695ee7f"
CANDIDATE = "bc6d1644f21281fb658ba921024512361f06c9fd"


def verify(row, probe, cut):
    qr = parse_qs(urlparse(row["qr"]).query)
    assert qr["atoms"] == ["1000000"] and qr["payment"] == [row["qr_request"]]
    state, receipt = row["final_state"], row["replayed_receipt"]
    assert row["approved_via_payer_ui"] and row["approved_payment"] == receipt["payment"]
    assert receipt["status"] == "finalized" and receipt["amount"] == 1000000
    assert all(state["receipt"][k] == v for k, v in receipt.items())
    assert state["nodes"] == 4 and state["history_rows"] == [1]*4
    assert state["balances"] == [3994995, 1000000]
    assert row["trace"] == ("cut" if cut else "healthy") and row["probe_enabled"] == probe
    assert 0 < row["approval_to_held_ui_us"] <= row["approval_to_credited_ui_us"]
    samples = row["metrics"]["wallet"]["probes"]
    assert len(samples) == int(probe)
    for sample in samples:
        reply = sample["reply"]["data"]
        assert reply["member"] == qr["node"][0] and reply["network"] == qr["network"][0]
    if cut:
        assert row["offline_confirmed_atoms"] == 0 and row["held_visible_offline"]
        assert row["outage"]["balances"][1]["pending_incoming"] == 1000000
        assert min(row["outage"][k] for k in ("peer_refused", "wallet_refused")) > 0
    else:
        assert row["outage"] is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", help="new directory for raw JSON")
    parser.add_argument("--verify-only", type=Path, help="verify a saved comparison without paying again")
    args = parser.parse_args()
    if args.verify_only:
        report = json.loads(args.verify_only.read_text())
        assert (report["wallet"], report["control_coin"], report["probe_coin"]) == (WALLET, CONTROL, CANDIDATE)
        for mode in ("control", "probe"):
            for trace in ("healthy", "cut"):
                verify(report["cases"][f"{mode}-{trace}"], mode == "probe", trace == "cut")
        print("4/4 verified")
        return
    if not args.output:
        parser.error("output directory or --verify-only required")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    version = json.loads(subprocess.check_output(["flutter", "--version", "--machine"]))
    if version["frameworkVersion"] != "3.41.9":
        raise RuntimeError("Flutter 3.41.9 required")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, repo, sha in [("wallet", "UCSN-Wallet", WALLET),
                                ("control", "UCSN-Coin", CONTROL),
                                ("probe", "UCSN-Coin", CANDIDATE)]:
            path = work / name
            subprocess.run(["git", "init", "-q", str(path)], check=True)
            url = f"https://github.com/neero03gds-a11y/{repo}.git"
            subprocess.run(["git", "-C", str(path), "fetch", "-q", "--depth=1", url, sha], check=True)
            subprocess.run(["git", "-C", str(path), "checkout", "-q", "--detach", sha], check=True)
        project = work / "wallet/integration/cake/keys"
        subprocess.run(["flutter", "pub", "get", "--enforce-lockfile"], cwd=project, check=True)
        routing_test = Path(__file__).with_name("s06_route_choice_test.dart")
        shutil.copyfile(routing_test, project / "test" / routing_test.name)
        subprocess.run(["flutter", "test", "--no-pub", f"--dart-define=UCSN_COIN_ROOT={work/'probe'}",
                        f"test/{routing_test.name}"], cwd=project, check=True)
        for mode in ("control", "probe"):
            for trace in ("healthy", "cut"):
                path = output / f"{mode}-{trace}.json"
                env = dict(os.environ, UCSN_ROUTE_TRACE=trace, UCSN_WS08_REPORT=str(path))
                subprocess.run(["flutter", "test", "--no-pub", "-j", "1",
                                f"--dart-define=UCSN_COIN_ROOT={work/mode}",
                                f"--dart-define=UCSN_PING01={str(mode == 'probe').lower()}",
                                "test/merchant_outage_test.dart"], cwd=project, env=env, check=True)
                verify(json.loads(path.read_text()), mode == "probe", trace == "cut")


if __name__ == "__main__":
    main()
