"""Measure signed S05 transfers through a chain of independent full nodes.
Only geographic transit is emulated. No shortcut/discovery links are configured.
"""
import argparse
import asyncio
from contextlib import AsyncExitStack
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import monotonic

from measure import ROOT, rpc, v2
from partition_after_hold import TestLink


async def run(hops, rtt, count, voter_rtt):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        local = [v2.public(v2.local_key(base / str(i))) for i in range(3)]
        owners = [v2.Ed25519PrivateKey.generate() for _ in range(2)]
        src, dst = map(v2.public, owners)
        cli = [sys.executable, "-B", str(ROOT / "ucsn.py")]
        cfg = base / "network.json"
        subprocess.run([*cli, "testnet", "config", "--voters", *local, "--anna", src, "--bela", dst,
                        "--config", str(cfg)], check=True, stdout=subprocess.DEVNULL)
        endpoints, rows = [], []
        async def shutdown(proc):
            if proc.returncode is None:
                proc.terminate()
            await proc.wait()
        async with AsyncExitStack() as stack:
            for i in range(3 + hops):
                ports = [] if not i else [endpoints[0 if i <= 3 else i-1][0]]
                remote_voter = i in (1, 2) and voter_rtt > 0
                if i >= 3 or remote_voter:
                    # Each remote voter has one independent transoceanic link to the source.
                    delay = voter_rtt / 2 if remote_voter else rtt / (2 * hops)
                    link = TestLink(ports[0], delay)
                    server = await asyncio.start_server(link.forward, "127.0.0.1", 0, limit=v2.LIMIT)
                    await stack.enter_async_context(server)
                    ports = [server.sockets[0].getsockname()[1]]
                runner = [*cli, "node", "serve"]
                if i == 2 + hops:
                    runner = [sys.executable, "-B", str(Path(__file__).with_name("arrival_probe.py")), str(base/"arrival")]
                proc = await asyncio.create_subprocess_exec(*runner, "--dir", str(base/str(i)), "--config", str(cfg),
                            "--listen", "127.0.0.1:0", *(arg for port in ports for arg in ("--peer", f"127.0.0.1:{port}")),
                            stdout=asyncio.subprocess.PIPE)
                stack.push_async_callback(shutdown, proc)
                ready = json.loads(await asyncio.wait_for(proc.stdout.readline(), 60))
                endpoints.append((ready["port"], ready["node"]))
            network = ready["network"]
            for height in range(1,count+1):
                q = await rpc(endpoints[0],network,"wallet-quote",sender=src,recipient=dst,amount=10000)
                intent = {k:q[k] for k in v2.payment.FIELDS - {"nonce"}}
                intent.update(source_key=src,destination_key=dst,nonce=f"{height:032x}")
                witness = dict(intent=intent, sig=v2.signature(owners[0],[v2.payment.DOMAIN,intent]))
                async def watch():
                    held = None
                    while True:
                        n = await rpc(endpoints[-1],network,"incoming-notice",owner=dst,after=height-1,wait_ms=5000)
                        v2.check_incoming_notice(n,network,dst,height-1)
                        if n["status"] == "idle":
                            continue
                        assert n["packet"]["body"]["input"]["external_payment"] == witness
                        t = monotonic()
                        if n["status"] == "finalized":
                            return held,t
                        if held is None:
                            held = t
                        await asyncio.sleep(.01)
                watcher = asyncio.create_task(watch())
                await asyncio.sleep(.025)
                start=monotonic()
                try:
                    await rpc(endpoints[0],network,"submit",payment=witness)
                    held, final = await asyncio.wait_for(watcher, 150)
                finally:
                    watcher.cancel()
                    await asyncio.gather(watcher,return_exceptions=True)
                ts={k:(t-start)*1000 for h,k,t in map(json.loads,(base/"arrival").read_text().splitlines()) if h==height}
                balance=await rpc(endpoints[-1],network,"wallet-balance",owner=dst)
                receipt=await rpc(endpoints[-1],network,"payment-receipt",payment=witness)
                assert balance["height"]==height and balance["confirmed"]==height*10000 and balance["pending_incoming"]==0
                assert receipt["status"]=="finalized" and receipt["checkpoint"]==balance["checkpoint"]
                first=min(ts[k] for k in ("separate","bundled") if k in ts)
                assert 0<first<=ts["credited"]<=(final-start)*1000
                rows.append(dict(height=height,first_hold_proof_ms=first,held_phase_separate="separate" in ts,
                                 verified_early_notice_ms=None if held is None else (held-start)*1000,
                                 ledger_credit_ms=ts["credited"],verified_final_notice_ms=(final-start)*1000,
                                 payment=receipt["payment"],checkpoint=receipt["checkpoint"]))
            states=await asyncio.gather(*(rpc(ep,network,"status") for ep in endpoints))
            assert all(s==states[0] for s in states) and states[0]["height"]==count
            return dict(hops=hops,full_nodes=len(states),source_voters=1 if voter_rtt else 3,remote_voters=2 if voter_rtt else 0,
                        remote_voter_rtt_ms=voter_rtt,configured_total_rtt_ms=rtt,
                        link_one_way_ms=rtt/(2*hops),finalized_height=count,all_nodes_agreed=True,
                        early_notifications=sum(r["verified_early_notice_ms"] is not None for r in rows),
                        median_proof_ms=statistics.median(r["first_hold_proof_ms"] for r in rows),
                        median_credit_ms=statistics.median(r["ledger_credit_ms"] for r in rows),
                        max_credit_ms=max(r["ledger_credit_ms"] for r in rows),samples=rows)


async def main(args):
    result=dict(platform=platform.platform(),transfers_per_case=args.count,cases=[])
    for hops,rtt in (map(float,case.split(":")) for case in args.cases):
        assert hops.is_integer() and hops>=1 and rtt>=0 and args.count>0 and args.remote_voter_rtt>=0
        row=await run(int(hops),rtt,args.count,args.remote_voter_rtt)
        result["cases"].append(row)
        args.out.write_text(json.dumps(result,indent=2)+"\n")
        print(int(hops),rtt,row["early_notifications"],round(row["median_credit_ms"]),flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases",nargs="+",default=["4:0","4:188","16:188","32:188","64:188"])
    p.add_argument("--count",type=int,default=5)
    p.add_argument("--remote-voter-rtt", type=float, default=0,
                   help="RTT on EACH of two remote voter links; the local voter cannot form quorum alone")
    p.add_argument("--out",type=Path,required=True)
    asyncio.run(main(p.parse_args()))
