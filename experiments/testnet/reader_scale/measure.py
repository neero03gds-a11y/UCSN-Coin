"""Loopback-only v2 trial with persistent voters/replicas and a growing set of distinct readers."""
import argparse
import asyncio
from collections import Counter
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import monotonic, process_time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "simulations/computational/system_lab"))
import v2_node as v2

WORKERS = 4
LANES = 4
SIZES = (1000, 3000, 10000, 30000, 100000)


def percentile(values, p):
    return sorted(values)[math.ceil(len(values) * p) - 1]


def snapshot(procs):
    ticks = rss = 0
    for proc in procs:
        stat = Path(f"/proc/{proc.pid}/stat").read_text().rsplit(")", 1)[1].split()
        ticks += int(stat[11]) + int(stat[12])
        rss += int(stat[21])
    return ticks / os.sysconf("SC_CLK_TCK"), rss * os.sysconf("SC_PAGE_SIZE")


async def rpc(endpoint, network, op, **args):
    port, member = endpoint
    return (await v2.call(("127.0.0.1", port), network, op, expected_member=member, **args))[1]


async def download(keys, leaves, network, binding, voters, info, done):
    height, root, owner = info
    sequence = iter(range(len(keys)))
    latencies = []
    errors = Counter()
    checked = 0
    coverage_at = None
    post = 0
    before = process_time()

    async def read(index):
        endpoint = leaves[index % len(leaves)]
        packet = await rpc(endpoint, network, "get", requester=keys[index], height=height)
        if not packet or v2.digest(packet["body"]) != root:
            raise ValueError("unexpected checkpoint")
        votes = packet["votes"]
        if len({vote["member"] for vote in votes}) < 2:
            raise ValueError("missing quorum")
        for vote in votes:
            v2.rounds.check(vote, voters, network, root, packet["body"])
        v2.check_incoming_notice(dict(status="finalized", packet=packet, height=height, binding=binding),
                                 network, owner, height - 1)

    async def lane(slot):
        nonlocal checked, coverage_at, post
        for index in sequence:
            start = monotonic()
            try:
                await read(index)
            except Exception as exc:
                errors[type(exc).__name__ + ": " + str(exc)[:80]] += 1
            else:
                latencies.append((monotonic() - start) * 1000)
            checked += 1
            if checked == len(keys):
                coverage_at = monotonic()
        # Keep load present while the six transfers complete even on a small cohort.
        index = slot
        while not done.is_set():
            try:
                await read(index % len(keys))
            except Exception as exc:
                errors[type(exc).__name__ + ": " + str(exc)[:80]] += 1
            post += 1
            index += LANES

    await asyncio.gather(*(lane(i) for i in range(LANES)))
    return dict(coverage_at=coverage_at, latencies=latencies, errors=dict(errors), extra=post,
                cpu=process_time()-before)


def client(pipe, done, leaves, network, binding, voters):
    keys = []
    try:
        while True:
            command = pipe.recv()
            if command is None:
                return
            size, info = command
            keys.extend(v2.Ed25519PrivateKey.generate() for _ in range(size-len(keys)))
            pipe.send("ready")
            assert pipe.recv() == "go"
            result = asyncio.run(download(keys, leaves, network, binding, voters, info, done))
            pipe.send(result)
    except Exception as exc:
        pipe.send(dict(fatal=repr(exc)))


async def export_graph(path, endpoints, network, requester, height, bootstrap):
    blocks = [dict(id=b.id, coord=list(b.coord), parents=list(b.parents), hash=b.h.hex())
              for b in bootstrap]
    for h in range(1, height + 1):
        packets = await asyncio.gather(*(rpc(ep, network, "get", requester=requester, height=h)
                                         for ep in endpoints))
        body = packets[0]["body"]
        assert body["height"] == h and all(p["body"] == body for p in packets)
        payload = body["payload"]
        assert payload["k"] == len(blocks)
        assert [blocks[i]["hash"] for i in payload["parents"]] == payload["parent_hashes"]
        blocks.append(dict(id=payload["k"], coord=payload["coord"], parents=payload["parents"],
                           geom=payload["geom"], temp=payload["temp"], hash=payload["h"]))
    path.write_text(json.dumps(dict(checked_nodes=len(endpoints), bootstrap=len(bootstrap),
                                    height=height, blocks=blocks), separators=(",", ":")) + "\n")


async def watch_recipient(endpoint, network, owner, height, witness):
    held_at = None
    async with asyncio.timeout(60):
        while True:
            notice = await rpc(endpoint, network, "incoming-notice", owner=owner, after=height-1, wait_ms=5000)
            v2.check_incoming_notice(notice, network, owner, height-1)
            if notice["status"] != "idle":
                assert notice["packet"]["body"]["input"]["external_payment"] == witness
                timestamp = monotonic()
                if notice["status"] == "finalized":
                    return held_at, timestamp
                if held_at is None:
                    held_at = timestamp
                await asyncio.sleep(.01)


def diameter_topology():
    import networkx as nx
    peers = [[], [0], [0, 1], [1], [3], [4], [5], [1], [1]]
    graph = nx.Graph((a, b) for a, origins in enumerate(peers) for b in origins)
    path = nx.shortest_path(graph, 0, 6)
    assert len(path) - 1 == nx.diameter(graph) == 5
    return peers, path


async def main(output, sizes, graph_output=None, diameter=False):
    procs, endpoints = [], []
    clients, pipes = [], []
    ctx = mp.get_context("spawn")
    done = ctx.Event()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        local = [v2.public(v2.local_key(base / str(i))) for i in range(3)]
        owners = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        names = list(map(v2.public, owners))
        config = base / "network.json"
        cli = [sys.executable, "-B", str(ROOT / "ucsn.py")]
        subprocess.run([*cli, "testnet", "config", "--shared-levy", "--voters", *local,
                        "--anna", names[0], "--bela", names[1], "--config", str(config)],
                       check=True, stdout=subprocess.DEVNULL)
        scenario, voters, policy = v2.load_config(config)
        binding = v2.network_binding(scenario, voters, policy)
        network = v2.digest(binding)
        expected = [5000000, 0]
        polls = .05
        trace = base / "arrival.jsonl"
        parent_lists = [list(range(i)) if i < 3 else [i-3] for i in range(9)]
        if diameter:
            parent_lists, path = diameter_topology()
        samples = []
        tx_count = 24 if diameter else 6

        async def transfer(height):
            who = (height + 1) % 2
            amount = 400000 if height == 1 else 10000 + height*200
            shared = height % 3 == 0
            src, dst = names[who], names[1-who]
            quote = await rpc(endpoints[0], network, "wallet-quote", sender=src, recipient=dst, amount=amount,
                              **({"levy_split": v2.payment.SHARED_LEVY} if shared else {}))
            intent = {k: quote[k] for k in v2.payment.FIELDS - {"nonce"}}
            intent.update(source_key=src, destination_key=dst, nonce=f"{height:032x}")
            witness = {"intent": intent}
            if shared:
                intent["levy_split"] = v2.payment.SHARED_LEVY
                witness["recipient_sig"] = v2.signature(owners[1-who], [v2.payment.SHARED_LEVY,"recipient",intent])
            witness["sig"] = v2.signature(owners[who], [v2.payment.DOMAIN, intent])
            if diameter:
                watcher = asyncio.create_task(watch_recipient(endpoints[6], network, dst, height, witness))
                # Begin the receiver's long poll before releasing the signed transaction.
                await asyncio.sleep(.02)
            started = monotonic()
            await rpc(endpoints[0], network, "submit", payment=witness)
            voter_at = None
            while monotonic()-started < 60:
                states = await asyncio.gather(*(rpc(ep, network, "status") for ep in endpoints))
                if all(state["height"] == height for state in states[:3]) and voter_at is None:
                    voter_at = monotonic()
                if all(state["height"] == height for state in states):
                    end = monotonic()
                    break
                await asyncio.sleep(polls)
            else:
                raise TimeoutError(f"height {height}")
            assert states.count(states[0]) == len(states) and not any(states[0]["reserved"])
            fee = amount*50//10000
            share = fee - fee//2 if shared else 0
            expected[who] -= amount + fee - share + 5
            expected[1-who] += amount - share
            assert expected == states[0]["balances"][3:]
            receipts = await asyncio.gather(*(rpc(ep, network, "payment-receipt", payment=witness) for ep in endpoints))
            assert receipts.count(receipts[0]) == len(receipts) and receipts[0]["status"] == "finalized"
            assert receipts[0]["debit"] == amount + fee - share + 5 and receipts[0]["checkpoint"] == states[0]["checkpoint"]
            receipts_at = monotonic()
            if diameter:
                held, final = await watcher
                events = [json.loads(line) for line in trace.read_text().splitlines()]
                ms = {kind: (stamp-started)*1000 for h, kind, stamp in events if h == height}
                proof = min(ms[k] for k in ("separate", "bundled") if k in ms)
                assert 0 < proof <= ms["credited"] <= (final-started)*1000
                samples.append(dict(height=height, hold_proof_at_node_ms=proof,
                                    first_hold_bundled="separate" not in ms, credited_at_node_ms=ms["credited"],
                                    held_notice_verified_ms=None if held is None else (held-started)*1000,
                                    final_notice_verified_ms=(final-started)*1000))
            return (height, states[0]["checkpoint"], dst), (voter_at-started)*1000, (end-started)*1000, (receipts_at-started)*1000

        try:
            # Start configured peers before the nodes that follow them.
            for i in range(9):
                peers = parent_lists[i]
                server = [*cli, "node", "serve"]
                if diameter and i == 6:
                    server = [sys.executable, "-B", str(Path(__file__).with_name("arrival_probe.py")), str(trace)]
                process = await asyncio.create_subprocess_exec(*server, "--dir", str(base/str(i)),
                                    "--config", str(config), "--listen", "127.0.0.1:0",
                                    *(arg for j in peers for arg in ("--peer", f"127.0.0.1:{endpoints[j][0]}")),
                                    stdout=asyncio.subprocess.PIPE)
                procs.append(process)
                ready = json.loads(await asyncio.wait_for(process.stdout.readline(), 30))
                assert ready["network"] == network
                endpoints.append((ready["port"], ready["node"]))
            for _ in range(WORKERS):
                parent, child = ctx.Pipe()
                p = ctx.Process(target=client, args=(child, done, endpoints[6:], network, binding, voters))
                p.start()
                child.close()
                clients.append(p)
                pipes.append(parent)
            info, _, _, _ = await transfer(1)
            from adaptive_sim import initial_blocks
            report = dict(bootstrap_graph_blocks=len(initial_blocks("3D")), revision=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip(),
                          platform=platform.platform(), python=sys.version.split()[0], full_nodes=len(procs),
                          voters=3, workers=WORKERS, lanes_per_worker=LANES, stages=[])
            if diameter:
                report.update(peer_lists=parent_lists, diameter_hops=len(path)-1, measured_path=path)
            for size in sizes:
                samples.clear()
                done.clear()
                for i, pipe in enumerate(pipes):
                    pipe.send(((size + WORKERS - 1 - i)//WORKERS, info))
                for pipe in pipes:
                    assert await asyncio.to_thread(pipe.recv) == "ready"
                packet = await rpc(endpoints[6], network, "get", requester=owners[0], height=info[0])
                cert_bytes = len(v2.encode(packet))
                cpu0, rss0 = snapshot(procs)
                started = monotonic()
                for pipe in pipes:
                    pipe.send("go")
                tx_voter, tx_replica, tx_receipts = [], [], []
                start_height = info[0]
                for height in range(start_height+1, start_height+tx_count+1):
                    info, v, r, receipt_ms = await transfer(height)
                    tx_voter.append(v)
                    tx_replica.append(r)
                    tx_receipts.append(receipt_ms)
                tx_time = monotonic()-started
                done.set()
                results = await asyncio.gather(*(asyncio.to_thread(pipe.recv) for pipe in pipes))
                assert all("fatal" not in r for r in results), results
                coverage = max(r["coverage_at"] for r in results)-started
                latency = [ms for r in results for ms in r["latencies"]]
                errors = sum((Counter(r["errors"]) for r in results), Counter())
                cpu1, rss1 = snapshot(procs)
                row = dict(readers=size, height_served=start_height, start_finalized_height=start_height,
                           end_finalized_height=info[0], verified=len(latency), errors=dict(errors),
                           extra_requests=sum(r["extra"] for r in results), sweep_seconds=coverage,
                           checked_messages_per_s=len(latency)/coverage, certificate_bytes=cert_bytes,
                           message_p50_ms=statistics.median(latency), message_p95_ms=percentile(latency,.95),
                           tx_count=tx_count, tx_seconds=tx_time, tx_per_s=tx_count/tx_time,
                           voter_ms=tx_voter, all_replicas_ms=tx_replica, all_receipts_ms=tx_receipts, final_balances=list(expected),
                           full_nodes_cpu_s=cpu1-cpu0, client_cpu_s=sum(r["cpu"] for r in results),
                           nodes_rss_bytes_at_start=rss0,nodes_rss_bytes_at_end=rss1)
                if diameter:
                    row["arrivals"] = list(samples)
                report["stages"].append(row)
                output.write_text(json.dumps(report,indent=2)+"\n")
                print(json.dumps({k:row[k] for k in ("readers","verified","errors","sweep_seconds","tx_per_s","message_p95_ms")}),flush=True)
                if errors or len(latency) != size:
                    raise RuntimeError("incomplete or invalid delivery")
            if graph_output:
                await export_graph(graph_output, endpoints, network, owners[0], info[0], initial_blocks("3D"))
        finally:
            done.set()
            for p in clients:
                if p.is_alive():
                    p.terminate()
                p.join()
            for pipe in pipes:
                pipe.close()
            for p in procs:
                if p.returncode is None:
                    p.kill()
            await asyncio.gather(*(p.wait() for p in procs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--graph-output", type=Path, help="Export matching finalized geometry after timing")
    parser.add_argument("--diameter", action="store_true", help="Measure the farthest sender and recipient under load")
    args = parser.parse_args()
    sizes = (100,) if args.smoke else ((30000, 100000) if args.diameter else SIZES)
    asyncio.run(main(args.output, sizes, args.graph_output, args.diameter))
