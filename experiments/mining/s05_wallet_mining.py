"""Run the Wallet merchant UI test with one active producer and an external AuxPoW worker."""
import argparse
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

from test_q15_v2 import regtest


ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wallet", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--flutter", default="flutter")
    args = parser.parse_args()
    wallet = args.wallet.resolve()
    keys = wallet / "integration/cake/keys"
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        root = Path(tmp)
        stack.enter_context(regtest(root / "bitcoin"))
        pool_db = root / "pool.db"
        cli = [sys.executable, "-B", str(ROOT / "ucsn.py")]
        pool = stack.enter_context(subprocess.Popen(
            [*cli, "pool", "--db", str(pool_db)], stdout=subprocess.PIPE, text=True))
        stack.callback(pool.terminate)
        port = str(int(pool.stdout.readline()))
        worker_db = root / "miner.db"
        worker = stack.enter_context(subprocess.Popen(
            [*cli, "miner", "--state", str(worker_db), "--port", port, "--miner", "0", "--follow", "aux"]))
        stack.callback(worker.terminate)
        ui_report = root / "merchant.json"
        subprocess.run([args.flutter, "--no-version-check", "test", "--no-pub", "-j", "1",
                        "--dart-define=UCSN_COIN_ROOT=" + str(ROOT), "test/merchant_outage_test.dart"],
                       cwd=keys, check=True, timeout=300,
                       env=dict(os.environ, UCSN_Q19_POOL_DB=str(pool_db), UCSN_WS08_REPORT=str(ui_report),
                                UCSN_ROUTE_TRACE="cut"))
        ui = json.loads(ui_report.read_text())
        with closing(sqlite3.connect(worker_db)) as db:
            [(ack,)] = db.execute("SELECT ack FROM finds WHERE ack IS NOT NULL AND block_valid=1").fetchall()
        receipt = json.loads(ack)
        with closing(sqlite3.connect(pool_db)) as db:
            [(job, terms)] = db.execute("SELECT job,terms FROM selected_blocks JOIN lane_jobs USING(job)").fetchall()
        assert receipt["job"] == job.hex() and receipt["winner"] and "bitcoin" in json.loads(terms)
        assert ui["approved_via_payer_ui"] and ui["final_state"]["height"] == 1
        assert ui["final_state"]["history_rows"] == [1, 1, 1, 1]
        args.report.write_text(json.dumps(dict(worker_receipt=receipt, wallet=ui), indent=2) + "\n")


if __name__ == "__main__":
    main()
