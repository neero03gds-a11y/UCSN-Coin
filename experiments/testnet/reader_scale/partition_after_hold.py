"""Recipient isolation after a verified held notice on the S05 five-hop loopback network."""
import argparse
import asyncio
from contextlib import AsyncExitStack
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

from measure import ROOT, diameter_topology, rpc, v2

HERE = Path(__file__).resolve().parent
AMOUNT = 10000
DEBIT = AMOUNT + 50 + 5


class TestLink:
    """Forward one native newline-framed RPC per connection between the two test peers."""
    def __init__(self, upstream, delay_ms=0):
        self.delay = delay_ms/1000
        self.upstream = upstream
        self.online = True
        self.connections = set()
        self.rejected = 0

    async def forward(self, reader, writer):
        connections = [writer]
        task = asyncio.current_task()
        self.connections.add(task)
        try:
            if not self.online:
                self.rejected += 1
                return
            upstream, outgoing = await asyncio.open_connection("127.0.0.1", self.upstream, limit=v2.LIMIT)
            connections.append(outgoing)
            request = await reader.readline()
            if self.delay:
                await asyncio.sleep(self.delay)
            outgoing.write(request)
            await outgoing.drain()
            reply = await upstream.readline()
            if self.delay:
                await asyncio.sleep(self.delay)
            writer.write(reply)
            await writer.drain()
        except (ConnectionError, OSError):
            pass
        finally:
            self.connections.discard(task)
            for connection in connections:
                connection.transport.abort()

    def cut(self):
        self.online = False
        for task in tuple(self.connections):
            task.cancel()
        return monotonic()


def trace(directory, node, height):
    events = [json.loads(line) for line in (directory / f"times-{node}.jsonl").read_text().splitlines()]
    return {phase: t for h, phase, t in events if h == height}


async def run(output, periods, voter_delay_ms):
    peers, path = diameter_topology()
    evidence = dict(platform=platform.platform(), full_nodes=9, voters=3, reader_load=0, path=path,
                    cut_edge=path[-2:], peer_lists=peers, amount_atoms=AMOUNT, debit_atoms=DEBIT,
                    requested_outages_s=periods, voter_link_one_way_delay_ms=voter_delay_ms, trials=[], skipped=[])
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        voters = [v2.public(v2.local_key(base / str(i))) for i in range(3)]
        owners = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        src, dst = map(v2.public, owners)
        config = base / "network.json"
        cli = [sys.executable, "-B", str(ROOT / "ucsn.py")]
        subprocess.run([*cli, "testnet", "config", "--voters", *voters, "--anna", src, "--bela", dst,
                        "--config", str(config)], stdout=subprocess.DEVNULL, check=True)
        scenario, members, policy = v2.load_config(config)
        network = v2.digest(v2.network_binding(scenario, members, policy))
        evidence["network"] = network
        endpoints = []

        async def shutdown(process):
            if process.returncode is None:
                process.terminate()
            await process.wait()

        async def notice(height, witness, wait_ms=5000):
            reply = await rpc(endpoints[6], network, "incoming-notice", owner=dst, after=height-1, wait_ms=wait_ms)
            v2.check_incoming_notice(reply, network, dst, height-1)
            assert reply["status"] in ("held", "finalized") and reply["packet"]["body"]["input"]["external_payment"] == witness
            return reply["status"]

        async def balances():
            return await asyncio.gather(rpc(endpoints[0], network, "wallet-balance", owner=src),
                                        rpc(endpoints[6], network, "wallet-balance", owner=dst))

        async def convergence(height, witness, before):
            async with asyncio.timeout(40):
                while True:
                    states = await asyncio.gather(*(rpc(ep, network, "status") for ep in endpoints))
                    if all(s["height"] == height for s in states):
                        break
                    await asyncio.sleep(.025)
            assert all(s == states[0] for s in states)
            assert states[0]["balances"][3:] == [before[0]["confirmed"] - DEBIT, before[1]["confirmed"] + AMOUNT]
            assert not any(states[0]["reserved"])
            receipts = await asyncio.gather(*(rpc(ep, network, "payment-receipt", payment=witness) for ep in endpoints))
            assert all(r == receipts[0] for r in receipts)
            r = receipts[0]
            assert r["status"] == "finalized" and r["height"] == height and r["checkpoint"] == states[0]["checkpoint"]
            assert r["debit"] == DEBIT
            # Deliberate replay only after autonomous convergence; verify no second posting.
            assert await rpc(endpoints[0], network, "submit", payment=witness) == r
            assert await rpc(endpoints[0], network, "status") == states[0]
            return r

        async with AsyncExitStack() as stack:
            for i, origins in enumerate(peers):
                command = [*cli, "node", "serve"]
                if i in (0, 1, 2, 6):
                    command = [sys.executable, "-B", str(HERE / "arrival_probe.py"), str(base / f"times-{i}.jsonl")]
                ports = [endpoints[j][0] for j in origins]
                if i == 6 or (i < 3 and voter_delay_ms):
                    if i == 6:
                        assert origins == [5]
                    for j, port in enumerate(ports):
                        bridge = TestLink(port, 0 if i == 6 else voter_delay_ms)
                        server = await asyncio.start_server(bridge.forward, "127.0.0.1", 0, limit=v2.LIMIT)
                        await stack.enter_async_context(server)
                        ports[j] = server.sockets[0].getsockname()[1]
                        if i == 6:
                            link = bridge
                proc = await asyncio.create_subprocess_exec(*command, "--dir", str(base/str(i)), "--config",
                    str(config), "--listen", "127.0.0.1:0",
                    *(arg for port in ports for arg in ("--peer", f"127.0.0.1:{port}")),
                    stdout=asyncio.subprocess.PIPE)
                stack.push_async_callback(shutdown, proc)
                ready = json.loads(await asyncio.wait_for(proc.stdout.readline(), 30))
                assert ready["network"] == network
                endpoints.append((ready["port"], ready["node"]))

            for height in range(1, 121):
                duration = periods[len(evidence["trials"])]
                before = await balances()
                assert all(w["height"] == height-1 for w in before)
                quote = await rpc(endpoints[0], network, "wallet-quote", sender=src, recipient=dst, amount=AMOUNT)
                intent = {k: quote[k] for k in v2.payment.FIELDS - {"nonce"}}
                intent.update(source_key=src, destination_key=dst, nonce=f"{height:032x}")
                witness = dict(intent=intent, sig=v2.signature(owners[0], [v2.payment.DOMAIN, intent]))
                listener = asyncio.create_task(notice(height, witness))
                await asyncio.sleep(.02)
                started = monotonic()
                submit = asyncio.create_task(rpc(endpoints[0], network, "submit", payment=witness))
                status = await listener
                notified = monotonic()
                if status == "finalized":
                    await submit
                    await convergence(height, witness, before)
                    evidence["skipped"].append(dict(height=height, reason="final notice first"))
                    continue
                cut = link.cut()
                blocked_before = link.rejected
                try:
                    first = await balances()
                    await asyncio.sleep(max(0, duration - (monotonic()-cut)))
                    last = await balances()
                    blocked = link.rejected - blocked_before
                finally:
                    link.online = True
                    restored = monotonic()
                async with asyncio.timeout(35):
                    while await notice(height, witness) != "finalized":
                        await asyncio.sleep(.005)
                confirmed = monotonic()
                await submit
                receipt = await convergence(height, witness, before)
                receiver = trace(base, 6, height)
                if receiver["credited"] < restored:
                    evidence["skipped"].append(dict(height=height, reason="final packet already in flight at cut"))
                    continue
                for _, w in (first, last):
                    assert w["height"] == height-1 and w["confirmed"] == before[1]["confirmed"] and w["pending_incoming"] == AMOUNT
                assert blocked > 0 and receiver["separate"] <= notified <= cut < restored <= receiver["credited"] <= confirmed
                sender = trace(base, 0, height)
                hold_begin = min(sender[k] for k in ("separate", "bundled") if k in sender)
                first_voter_final = min(trace(base, i, height)["credited"] for i in (0,1,2))
                def ms(t):
                    return round(1000*(t-started),3)
                row = dict(height=height, requested_s=duration, hold_notice_ms=ms(notified), cut_ms=ms(cut),
                           restore_ms=ms(restored), source_hold_ms=ms(hold_begin), source_debited_ms=ms(sender["credited"]),
                           source_separate_hold="separate" in sender, first_voter_final_ms=ms(first_voter_final),
                           target_held_ms=ms(receiver["separate"]), target_credited_ms=ms(receiver["credited"]),
                           final_notice_ms=ms(confirmed), blocked_connections=blocked, before=before,
                           after_cut=first, before_restore=last, receipt=receipt, identical_nodes=9,
                           replay_idempotent=True)
                if voter_delay_ms and first_voter_final <= cut:
                    row["reason"] = "voter finalized before cut"
                    evidence["skipped"].append(row)
                    continue
                evidence["trials"].append(row)
                output.write_text(json.dumps(evidence, indent=2)+"\n")
                print(height, duration, "sender hold ms", round((sender["credited"]-hold_begin)*1000),
                      "target after restore ms", round((receiver["credited"]-restored)*1000),flush=True)
                if len(evidence["trials"]) == len(periods):
                    return
            raise RuntimeError("Insufficient independent hold notifications")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--voter-delay-ms", type=int, default=0,
                        help="One-way delay on the three voter links; require cut before first voter finalization")
    args = parser.parse_args()
    asyncio.run(run(args.output, [1,5,15]*3, args.voter_delay_ms))
