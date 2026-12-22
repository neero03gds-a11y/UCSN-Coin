"""Check signed probe load, rate limiting and stale-neighbour eviction on live nodes."""
import asyncio
from contextlib import ExitStack
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
import v2_node as v2


def main():
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        root = Path(tmp)
        cli = [sys.executable, "-B", str(ROOT / "ucsn.py"), "node"]
        voters = [subprocess.check_output([*cli, "key", "--dir", str(root / str(i))],
                                          text=True).strip() for i in range(3)]
        genesis = json.loads((LAB / "scenario.json").read_text())
        genesis.pop("blocks")
        config = root / "network.json"
        config.write_text(json.dumps(dict(version=v2.VERSION, genesis=genesis, voters=voters)))

        def start(i, peer=None):
            args = [*cli, "serve", "--config", str(config), "--dir", str(root / str(i)),
                    "--listen", "127.0.0.1:0"]
            if peer:
                args.extend(["--peer", f"127.0.0.1:{peer}"])
            proc = stack.enter_context(subprocess.Popen(args, stdout=subprocess.PIPE, text=True))
            stack.callback(proc.kill)
            return proc, json.loads(proc.stdout.readline())

        upstream, first = start(0)
        _, node = start(1, first["port"])
        endpoint = ("127.0.0.1", node["port"])
        def call(op):
            return asyncio.run(v2.call(endpoint, node["network"], op,
                                       expected_member=node["node"]))[1]

        before = call("status")
        for _ in range(20):
            sample = call("route-probe")
            if any(row["member"] == first["node"] for row in sample["neighbours"]):
                break
            time.sleep(.3)
        else:
            raise RuntimeError("No current authenticated neighbour sample")
        try:
            call("route-probe")
        except ValueError as exc:
            assert "rate limit" in str(exc), exc
        else:
            raise AssertionError("Immediate second probe accepted")
        upstream.terminate()
        upstream.wait(timeout=5)
        time.sleep(2.2)
        idle = call("route-probe")
        assert not idle["neighbours"]
        with ExitStack() as sockets:
            for _ in range(3):
                sockets.enter_context(socket.create_connection(endpoint, timeout=2))
            time.sleep(.3)
            loaded = call("route-probe")
        assert loaded["active_other"] == idle["active_other"] + 3
        assert before == call("status")
        print(json.dumps(dict(neighbour=sample, idle=idle, loaded=loaded,
                              repeated_probe_refused=True, ledger_unchanged=True)))


if __name__ == "__main__":
    main()
