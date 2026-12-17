"""GitHub Linux acceptance trial against an extracted S05 kit and its signed TCP interface."""
import asyncio
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

KIT, REPORT = map(Path, sys.argv[1:])
CLI = [sys.executable, "-B", str(KIT / "ucsn.py")]
sys.path.insert(0, str(KIT / "simulations/computational/system_lab"))
import v2_node as node

PORT = 7401
BRIDGE = "s06-br"
IPS = ["10.204.6." + str(i) for i in (11, 12, 13)]


def run(*args):
    return subprocess.check_output(args, text=True, timeout=40).strip()


def ip(*args):
    return run("sudo", "-n", "ip", *args)


def namespace(name):
    return ["sudo", "-n", "ip", "netns", "exec", name, "setpriv",
            "--reuid", str(os.getuid()), "--regid", str(os.getgid()), "--clear-groups"]


def wait(check, description):
    until = time.monotonic() + 40
    while time.monotonic() < until:
        result = check()
        if result:
            return result
        time.sleep(.15)
    raise RuntimeError(f"Timed out waiting for {description}")


def process_identity(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return [pid, fields[19]]  # kernel process start time, in clock ticks


def main():
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
        root = Path(tmp)
        ip("link", "add", BRIDGE, "type", "bridge")
        cleanup.callback(ip, "link", "del", BRIDGE)
        ip("addr", "add", "10.204.6.1/24", "dev", BRIDGE)
        ip("link", "set", BRIDGE, "up")
        labels = ["s06-a", "s06-b", "s06-c"]
        voters = [run(*CLI, "node", "key", "--dir", root / name) for name in labels]
        keys = [node.Ed25519PrivateKey.generate() for _ in range(2)]
        owners = list(map(node.public, keys))
        config = root / "network.json"
        network = json.loads(run(*CLI, "testnet", "config", "--config", config, "--voters", *voters,
                                 "--anna", owners[0], "--bela", owners[1]))["network"]
        pids = []
        for i, (name, addr) in enumerate(zip(labels, IPS)):
            host = name + "-host"
            ip("netns", "add", name)
            cleanup.callback(ip, "netns", "del", name)
            ip("link", "add", host, "type", "veth", "peer", "name", "eth0", "netns", name)
            ip("link", "set", host, "master", BRIDGE, "up")
            ip("-n", name, "addr", "add", addr + "/24", "dev", "eth0")
            for dev in ("eth0", "lo"):
                ip("-n", name, "link", "set", dev, "up")
            peer = ["--peer", f"{IPS[0]}:{PORT}"] if i else []
            proc = subprocess.Popen([*namespace(name), *CLI, "node", "serve", "--config", config,
                                     "--dir", root / name, "--listen", f"{addr}:{PORT}", "--discover", *peer],
                                    stdout=subprocess.PIPE, text=True)
            cleanup.callback(proc.stdout.close)
            ready = json.loads(proc.stdout.readline())
            [pid] = map(int, ip("netns", "pids", name).split())
            cleanup.callback(proc.wait, 8)
            cleanup.callback(os.kill, pid, 15)
            assert (ready["node"], ready["network"]) == (voters[i], network)
            pids.append(pid)
        identity = process_identity(pids[0])

        def rpc(i, op="status", **data):
            return asyncio.run(node.call((IPS[i], PORT), network, op, expected_member=voters[i], **data))[1]

        def sign(i, source, destination, amount):
            quote = root / "quote.json"
            quote.write_text(json.dumps(rpc(i, "payment-info")))
            key = root / "owner.seed"
            key.write_bytes(keys[source - 3].private_bytes_raw())
            return json.loads(run(*CLI, "node", "sign-payment", "--quote", quote, "--key", key,
                                  "--source", str(source), "--destination", str(destination), "--amount", str(amount)))

        def compare(orders):
            args = []
            for n, order in enumerate(orders):
                path = root / f"order-{n}.json"
                path.write_text(json.dumps(order))
                args.extend(["--order", path])
            return json.loads(run(*CLI, "testnet", "compare", "--config", config, "--connect",
                                  *(f"{addr}:{PORT}" for addr in IPS), *args))

        for i in range(3):
            wait(lambda: {r["member"] for r in rpc(i, "peer-exchange", contacts=[])} == set(voters), "discovery")
        first = sign(0, 3, 4, 1000000)
        rpc(0, "submit", payment=first)
        wait(lambda: all(rpc(i)["height"] == 1 for i in range(3)), "Anna's transfer on all three voters")
        before = compare([first])

        host_port = Path("/sys/class/net/s06-a-host/master")
        ip("link", "set", "s06-a-host", "nomaster")
        assert not host_port.exists()
        back = sign(1, 4, 3, 250000)
        rpc(1, "submit", payment=back)
        wait(lambda: all(rpc(i)["height"] == 2 for i in (1, 2)), "Bela's transfer on B and C")
        majority = rpc(1)
        original = rpc(1, "payment-receipt", payment=back)
        assert majority == rpc(2) and original["status"] == "finalized"
        assert original == rpc(2, "payment-receipt", payment=back)
        isolated = json.loads(run(*namespace(labels[0]), *CLI, "node", "status", "--network", network,
                                  "--connect", f"{IPS[0]}:{PORT}"))
        assert isolated.pop("node") == voters[0] and isolated == before["state"]
        assert process_identity(pids[0]) == identity and not host_port.exists()

        ip("link", "set", "s06-a-host", "master", BRIDGE)
        wait(lambda: rpc(0) == majority, "A catching up on the restored link")
        healed = compare([first, back])
        assert healed["receipts"] == [before["receipts"][0], original]
        replay = rpc(0, "submit", payment=back)
        assert replay == original and compare([first, back]) == healed
        assert [r["debit"] for r in healed["receipts"]] == [1005005, 251255]
        balances = [4244995, 748745]
        assert majority["balances"][3:] == balances and not any(majority["reserved"])
        for owner, amount in zip(owners, balances):
            replies = [rpc(i, "wallet-balance", owner=owner) for i in range(3)]
            assert replies[0] == replies[1] == replies[2]
            w = replies[0]
            assert (w["height"], w["checkpoint"], w["confirmed"], w["available"], w["reserved"],
                    w["pending_incoming"]) == (2, majority["checkpoint"], amount, amount, 0, 0)
        assert process_identity(pids[0]) == identity
        evidence = dict(network=network, voters=voters, initial=before, isolated_A=isolated, majority_BC=majority,
                        original_return_receipt=original, replay_on_A=replay, healed=healed,
                        A_process_before=identity, A_process_after=process_identity(pids[0]), wallet_balances=balances)
        REPORT.write_text(json.dumps(evidence, indent=2) + "\n")
        print(f"Before split 1/1/1; during split 1/2/2; after rejoin 2/2/2. "
              f"A process {identity}. Final block {majority['block']}. Wallets {balances}. Replay matched.")


if __name__ == "__main__":
    main()
