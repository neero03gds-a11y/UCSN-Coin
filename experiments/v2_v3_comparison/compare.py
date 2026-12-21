"""Linux S05 loopback benchmark. Pass checkouts of the two published revisions."""
import argparse
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from time import monotonic_ns, perf_counter

LAB = Path("simulations/computational/system_lab")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / LAB))
import v2_node as node

HZ = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def resources(processes):
    ticks = rss = 0
    for process in processes:
        stat = Path(f"/proc/{process.pid}/stat").read_text().rsplit(")", 1)[1].split()
        ticks += int(stat[11]) + int(stat[12])
        rss += int(stat[21]) * PAGE
    return ticks / HZ, rss


def loopback_tx_bytes():
    for line in Path("/proc/net/dev").read_text().splitlines():
        if line.strip().startswith("lo:"):
            return int(line.split(":", 1)[1].split()[8])
    raise RuntimeError("loopback counter unavailable")


def disk_bytes(directory):
    return sum(f.stat().st_size for n in range(3) for f in (directory / str(n)).glob("*") if f.is_file())


async def run_trial(repo, version, keys, voters, identities, directory, reads, count, capture=None, profile_cpu=False):
    cli = [sys.executable, "-B", str(repo / "ucsn.py")]
    config = directory / "config.json"
    owners = list(map(node.public, keys))
    setup = json.loads(subprocess.check_output([
        *cli, "testnet", "config", "--config", str(config), "--voters", *voters,
        "--anna", owners[0], "--bela", owners[1], "--shared-levy",
        *(["--free-build"] if version == "v3" else [])], text=True))
    network = setup["network"]
    processes, addresses = [], []
    stop = asyncio.Event()
    workers = []
    rss_samples, read_ms = [], []

    async def rpc(index, op, **args):
        return (await node.call(addresses[index], network, op, expected_member=voters[index], **args))[1]

    async def sample():
        while not stop.is_set():
            rss_samples.append(resources(processes)[1])
            await asyncio.sleep(.05)

    async def reader(index):
        # Four periodic reads/second/client. Missed slots are skipped.
        period = .25
        deadline = perf_counter()
        while not stop.is_set():
            start = perf_counter()
            await rpc(index, "wallet-balance", owner=owners[index % 2])
            read_ms.append(1000 * (perf_counter() - start))
            deadline += period
            while deadline < perf_counter():
                deadline += period
            await asyncio.sleep(max(0, deadline - perf_counter()))

    async def pay(height):
        who = 0 if height % 2 else 1
        amount = 400000 if height == 1 else 20000 + 200 * height
        shared = height % 3 == 0
        quote = await rpc(0, "wallet-quote", sender=owners[who], recipient=owners[1-who],
                          amount=amount, **({"levy_split": node.payment.SHARED_LEVY} if shared else {}))
        intent = {k: quote[k] for k in node.payment.FIELDS - {"nonce"}}
        intent.update(source_key=owners[who], destination_key=owners[1-who], nonce=f"{height:032x}")
        witness = {"intent": intent}
        if shared:
            intent["levy_split"] = node.payment.SHARED_LEVY
            witness["recipient_sig"] = node.signature(keys[1-who], [node.payment.SHARED_LEVY, "recipient", intent])
        witness["sig"] = node.signature(keys[who], [node.payment.DOMAIN, intent])
        start = perf_counter()
        await rpc(0, "submit", payment=witness)
        while perf_counter() - start < 60:
            states = await asyncio.gather(*(rpc(n, "status") for n in range(3)))
            if all(s["height"] == height for s in states):
                if states[1:] != states[:2]:
                    raise RuntimeError("final states differ")
                return witness, (perf_counter() - start) * 1000, states[0]
            await asyncio.sleep(.05)
        raise TimeoutError(f"{version} finalization at {height}")

    try:
        for i, member in enumerate(voters):
            work = directory / str(i)
            work.mkdir()
            shutil.copyfile(identities[member] / "identity.db", work / "identity.db")
            launch = [*cli, "node", "serve", "--dir", str(work)]
            if profile_cpu:
                launch = [sys.executable, "-B", str(Path(__file__).with_name("profile_node.py")), str(repo), str(work)]
            proc = await asyncio.create_subprocess_exec(*launch,
                      "--config", str(config), "--listen", "127.0.0.1:0",
                      *(arg for addr in addresses for arg in ("--peer", f"127.0.0.1:{addr[1]}")),
                      stdout=asyncio.subprocess.PIPE)
            processes.append(proc)
            ready = json.loads(await asyncio.wait_for(proc.stdout.readline(), 15))
            assert (ready["network"], ready["node"]) == (network, member)
            addresses.append(("127.0.0.1", ready["port"]))
        warmup = await pay(1)
        cpu0, rss0 = resources(processes)
        net0, disk0 = loopback_tx_bytes(), disk_bytes(directory)
        sample_begin = monotonic_ns()
        start = perf_counter()
        workers.append(asyncio.create_task(sample()))
        if reads:
            workers.extend(asyncio.create_task(reader(i)) for i in range(3))
        rows, cpu_by_height = [], []
        previous_cpu = cpu0
        for height in range(2, count + 2):
            rows.append(await pay(height))
            cpu_now, _ = resources(processes)
            cpu_by_height.append(cpu_now - previous_cpu)
            previous_cpu = cpu_now
        elapsed = perf_counter() - start
        sample_end = monotonic_ns()
        cpu1, rss1 = resources(processes)
        net1, disk1 = loopback_tx_bytes(), disk_bytes(directory)
        stop.set()
        await asyncio.gather(*workers)
        modes = Counter()
        financial, blocks = [], []
        expected = [5000000, 0]
        for h, (order, _, state) in enumerate([warmup, *rows], 1):
            receipts = await asyncio.gather(*(rpc(i, "payment-receipt", payment=order) for i in range(3)))
            receipt = receipts[0]
            assert receipt["status"] == "finalized" and receipts[1:] == receipts[:2]
            intent = order["intent"]
            who, amount = intent["source"] - 3, intent["amount"]
            fee = amount * 50 // 10000
            recipient_fee = fee - fee // 2 if "levy_split" in intent else 0
            debit, credit = amount + fee - recipient_fee + 5, amount - recipient_fee
            assert (receipt["commission"], receipt["operations"], receipt["debit"]) == (fee, 5, debit)
            expected[who] -= debit
            expected[1-who] += credit
            assert expected == state["balances"][3:] and not any(state["reserved"])
            financial.append([*state["balances"], debit, credit, fee])
            packet = await rpc(0, "get", requester=keys[0], height=h)
            if capture is not None:
                blocks.append(packet["body"])
            if h > 1:
                modes[packet["body"]["payload"].get("parent_mode", "R2-P9")] += 1
        profile = {"prior": Counter(), "current": Counter()}
        if profile_cpu:
            for procdir in range(3):
                for line in (directory / str(procdir) / "cpu_trace.csv").read_text().splitlines():
                    begin, end, prior, total, selector, calls, pairs = map(int, line.split(","))
                    if begin < sample_end and end > sample_begin:
                        assert begin >= sample_begin and end <= sample_end, "partial derive across sampling boundary"
                        assert 0 <= selector <= total and calls == 1
                        profile["prior" if prior else "current"].update(
                            calls=calls, pairs=pairs, selector_ns=selector, other_derive_ns=total-selector)
        if capture is not None:
            capture.mkdir(parents=True, exist_ok=True)
            (capture / f"{version}.json").write_text(json.dumps(dict(config=json.loads(config.read_text()),
                                                                    blocks=blocks)) + "\n")
        return dict(version=version, reads=reads, count=count, seconds=elapsed, cpu_by_height=cpu_by_height,
                    **({"profile": profile} if profile_cpu else {}),
                    loopback_tx_bytes=net1-net0, live_file_growth_bytes=disk1-disk0,
                    cpu_seconds=cpu1-cpu0, peak_rss_bytes=max([rss0, rss1, *rss_samples]),
                    latency_ms=[r[1] for r in rows], reads_ms=read_ms, modes=dict(modes),
                    financial=financial)
    finally:
        stop.set()
        for worker in workers:
            worker.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        for process in processes:
            if process.returncode is None:
                process.kill()
        await asyncio.gather(*(p.wait() for p in processes))


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2", type=Path, required=True)
    parser.add_argument("--v3", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile-cpu", action="store_true", help="time selection and all other derive work on every voter")
    parser.add_argument("--capture", type=Path, help="save public config and certified block bodies for replay profiling")
    parser.add_argument("--start-pair", type=int, default=1)
    parser.add_argument("--idle-only", action="store_true", help="run only the sequential transfer workload")
    parser.add_argument("--count", type=int, default=6)
    parser.add_argument("--pairs", type=int, default=3)
    args = parser.parse_args()
    repos = {v: getattr(args, v).resolve() for v in ("v2", "v3")}
    report = dict(platform=platform.platform(), python=sys.version.split()[0], ticks_per_sec=HZ,
                  revisions={v: subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                                       text=True).strip() for v, repo in repos.items()}, trials=[])
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        identities = {}
        for i in range(3):
            directory = base / f"identity-{i}"
            identities[node.public(node.local_key(directory))] = directory
        keys = [node.Ed25519PrivateKey.generate() for _ in range(2)]
        for pair in range(args.start_pair-1, args.start_pair-1+args.pairs):
            workloads = (False, True) if pair % 2 == 0 else (True, False)
            for reads in ((False,) if args.idle_only else workloads):
                versions = ("v2", "v3") if (pair + int(reads)) % 2 == 0 else ("v3", "v2")
                matched = []
                for version in versions:
                    directory = base / f"{version}-{reads}-{pair}"
                    directory.mkdir()
                    row = await run_trial(repos[version], version, keys, sorted(identities), identities,
                                          directory, reads, args.count, args.capture if pair == args.start_pair-1 else None, args.profile_cpu)
                    row["pair"] = pair + 1
                    matched.append(row["financial"])
                    report["trials"].append(row)
                    args.output.write_text(json.dumps(report, indent=2) + "\n")
                    print(version, "reads", reads, "pair", pair + 1, "seconds", round(row["seconds"], 2), flush=True)
                if matched[0] != matched[1]:
                    raise RuntimeError("v2 and v3 financial outcomes differ")


if __name__ == "__main__":
    asyncio.run(main())
