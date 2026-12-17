"""Q24/Q54: roll two published S05 kits; never run two copies of a voter identity."""
import argparse
import asyncio
import json
from pathlib import Path
from contextlib import closing
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("old_kit", "new_kit", "old_python", "new_python", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    kits = [args.old_kit.resolve(), args.new_kit.resolve()]
    interpreters = [args.old_python.absolute(), args.new_python.absolute()]
    # The test client independently verifies the signed replies, using the new package.
    sys.path.insert(0, str(kits[1] / "simulations/computational/system_lab"))
    import v2_node as node

    def cli(version, *params):
        return [str(interpreters[version]), "-B", str(kits[version] / "ucsn.py"), *map(str, params)]

    def command(version, *params):
        return subprocess.check_output(cli(version, *params), text=True, timeout=40).strip()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        dirs = [root / f"voter-{i}" for i in range(3)]
        voters = [command(0, "node", "key", "--dir", d) for d in dirs]
        keys = [node.Ed25519PrivateKey.generate() for _ in range(2)]
        owners = list(map(node.public, keys))
        config = root / "network.json"
        network = json.loads(command(0, "testnet", "config", "--config", config, "--voters", *voters,
                                     "--anna", owners[0], "--bela", owners[1]))["network"]
        sockets = [socket.socket() for _ in range(3)]
        try:
            for s in sockets:
                s.bind(("127.0.0.1", 0))
            ports = [s.getsockname()[1] for s in sockets]
        finally:
            for s in sockets:
                s.close()
        addresses = [f"127.0.0.1:{p}" for p in ports]
        processes = {}
        versions = [0, 0, 0]
        orders = []
        stages = []

        def rpc(i, op="status", **data):
            return asyncio.run(node.call(("127.0.0.1", ports[i]), network, op,
                                         expected_member=voters[i], **data))[1]

        def wait(check, description):
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                try:
                    value = check()
                    if value:
                        return value
                except (OSError, TimeoutError):
                    pass
                for i, (p, log, path) in processes.items():
                    if p.poll() is not None:
                        log.flush()
                        raise RuntimeError(f"Voter {i} exited: {path.read_text(errors='replace')}")
                time.sleep(.15)
            raise RuntimeError(f"Timed out: {description}")

        def start(i, version):
            assert i not in processes
            path = root / f"start-{i}-{len(stages)}-{time.monotonic_ns()}.log"
            log = path.open("w", encoding="utf-8")
            peers = [part for j, a in enumerate(addresses) if j != i for part in ("--peer", a)]
            try:
                p = subprocess.Popen(cli(version, "node", "serve", "--config", config, "--dir", dirs[i],
                                         "--listen", addresses[i], "--discover", *peers),
                                     stdout=log, stderr=subprocess.STDOUT)
            except BaseException:
                log.close()
                raise
            processes[i] = p, log, path
            versions[i] = version
            wait(lambda: rpc(i), f"voter {i} signed status")
            assert command(version, "node", "key", "--dir", dirs[i]) == voters[i]

        def stop(i):
            p, log, path = processes.pop(i)
            try:
                p.terminate()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=10)
            finally:
                log.close()
            assert p.poll() is not None

        def check_files(directory):
            result = {}
            for name in ("identity.db", "node.db"):
                db = directory / name
                assert db.is_file()
                with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
                    result[name] = conn.execute("PRAGMA integrity_check").fetchall()
                assert result[name] == [("ok",)]
            return result

        def compare(label, expected_height, *, record=True):
            wait(lambda: all(rpc(i)["height"] == expected_height for i in range(3)), label)
            extra = [part for path in orders for part in ("--order", path)]
            result = json.loads(command(1, "testnet", "compare", "--config", config, "--connect",
                                        *addresses, *extra))
            assert result["network"] == network and set(result["voters"]) == set(voters)
            assert result["state"]["height"] == expected_height
            assert not any(result["state"]["reserved"])
            if record:
                stages.append(dict(label=label, versions=versions[:], result=result))
            return result

        def pay(i, src, dst, amount):
            quote = root / "quote.json"
            quote.write_text(json.dumps(rpc(i, "payment-info")))
            seed = root / "owner.seed"
            seed.write_bytes(keys[src - 3].private_bytes_raw())
            try:
                order = json.loads(command(versions[i], "node", "sign-payment", "--quote", quote,
                                           "--key", seed, "--source", src, "--destination", dst,
                                           "--amount", amount))
            finally:
                seed.unlink()
            path = root / f"order-{len(orders)}.json"
            path.write_text(json.dumps(order))
            orders.append(path)
            rpc(i, "submit", payment=order)
            return order

        try:
            for i in range(3):
                start(i, 0)
            for i in range(3):
                wait(lambda: {r["member"] for r in rpc(i, "peer-exchange", contacts=[])} == set(voters),
                     f"discovery {i}")
            pay(0, 3, 4, 1000000)
            initial = compare("old-only", 1)
            stop(0)
            backup = root / "offline-checkpoint"
            integrity = check_files(dirs[0])
            shutil.copytree(dirs[0], backup)
            backup_integrity = check_files(backup)
            start(0, 1)
            assert compare("first voter upgraded; previous receipt intact", 1) == initial
            back = pay(0, 4, 3, 250000)
            mixed = compare("new producer with two old voters", 2)
            assert mixed["receipts"][0] == initial["receipts"][0]
            assert mixed["state"]["balances"][3:] == [4244995, 748745]
            stop(1)
            start(1, 1)
            assert compare("second voter upgraded", 2) == mixed
            third = pay(2, 3, 4, 100000)
            mixed2 = compare("old producer with two new voters", 3)
            assert mixed2["receipts"][:2] == mixed["receipts"]
            assert mixed2["state"]["balances"][3:] == [4144490, 848745]
            stop(2)
            start(2, 1)
            assert compare("all upgraded", 3) == mixed2
            # Re-submit old signed orders, even to a different producer.
            assert rpc(2, "submit", payment=back) == mixed2["receipts"][1]
            assert rpc(0, "submit", payment=third) == mixed2["receipts"][2]
            assert compare("idempotent replay", 3) == mixed2
            # Keep the current database intact; restore the offline copy to a distinct directory.
            # The original identity is stopped before starting its restored copy.
            stop(0)
            restored = root / "restored-copy"
            shutil.copytree(backup, restored)
            dirs[0] = restored
            start(0, 1)
            restored_state = compare("restored height-one backup caught up to height three", 3)
            assert restored_state == mixed2
            assert rpc(0, "submit", payment=back) == mixed2["receipts"][1]
            assert compare("replay on restored voter", 3) == mixed2
            stop(0)
            restored_integrity = check_files(restored)
            args.report.write_text(json.dumps(dict(network=network, voters=voters, stages=stages,
                                                   original_integrity=integrity, backup_integrity=backup_integrity,
                                                   restored_integrity=restored_integrity), indent=2) + "\n")
            print("Q24/Q54: three rolling upgrades, mixed-version payments, identical receipts, offline backup restoration and replay verified.")
        finally:
            for i in list(processes):
                stop(i)

if __name__ == "__main__":
    main()
