"""S06 Q27/Q28/Q25/Q67: rotate genuine Linux link splits using a published S05 kit."""
import asyncio
import base64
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
LAB = KIT / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
import v2_node as node
from v2_economic_view import DOMAIN

PORT = 7401
BRIDGE = "s06r-br"
IPS = ["10.204.7." + str(i) for i in (11, 12, 13)]
LABELS = ["s06r-a", "s06r-b", "s06r-c"]
HOSTS = [name + "-host" for name in LABELS]
LOCAL_CLIENT = """
import asyncio, json, sys
sys.path.insert(0, sys.argv[1])
import v2_node as node
network, host, port, member, op, data = sys.argv[2:]
print(json.dumps(asyncio.run(node.call((host, int(port)), network, op,
      expected_member=member, **json.loads(data)))[1]))
"""


def run(*args):
    return subprocess.check_output(args, text=True, timeout=120).strip()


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


def proc_fields(pid):
    return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()


def process_identity(pid):
    return [pid, proc_fields(pid)[19]]


def main():
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
        root = Path(tmp)
        ip("link", "add", BRIDGE, "type", "bridge")
        cleanup.callback(ip, "link", "del", BRIDGE)
        ip("addr", "add", "10.204.7.1/24", "dev", BRIDGE)
        ip("link", "set", BRIDGE, "up")
        voters = [run(*CLI, "node", "key", "--dir", root / name) for name in LABELS]
        keys = [node.Ed25519PrivateKey.generate() for _ in range(2)]
        owners = list(map(node.public, keys))
        config = root / "network.json"
        network = json.loads(run(*CLI, "testnet", "config", "--config", config, "--voters", *voters,
                                 "--anna", owners[0], "--bela", owners[1], "--wallet-economy"))["network"]
        pids = []
        for i, (name, addr, host) in enumerate(zip(LABELS, IPS, HOSTS)):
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
        identities = [process_identity(pid) for pid in pids]
        connected = {0, 1, 2}
        orders, receipt_history, events, measures = [], [], [], []
        expected_balances = [5000000, 0]

        def link(i, up):
            ip("link", "set", HOSTS[i], "master", BRIDGE) if up else ip("link", "set", HOSTS[i], "nomaster")
            master = Path("/sys/class/net") / HOSTS[i] / "master"
            assert master.exists() == up
            if up:
                connected.add(i)
            else:
                connected.remove(i)

        def rpc(i, op="status", **data):
            if i not in connected:
                return json.loads(run(*namespace(LABELS[i]), sys.executable, "-B", "-c", LOCAL_CLIENT,
                                      LAB, network, IPS[i], str(PORT), voters[i], op, json.dumps(data)))
            return asyncio.run(node.call((IPS[i], PORT), network, op, expected_member=voters[i], **data))[1]

        def snapshot():
            rows = []
            for i, pid in enumerate(pids):
                ticks = proc_fields(pid)
                stats = Path("/sys/class/net") / HOSTS[i] / "statistics"
                db = root / LABELS[i]
                sizes = {}
                for p in db.glob("*.db*"):
                    try:
                        if p.is_file():
                            sizes[p.name] = p.stat().st_size
                    except FileNotFoundError:
                        pass  # a transient SQLite journal may disappear during sampling
                rows.append(dict(node=i, outbound_bytes=int((stats/"rx_bytes").read_text()),
                                 inbound_bytes=int((stats/"tx_bytes").read_text()),
                                 cpu_ticks=int(ticks[11])+int(ticks[12]),
                                 rss_pages=int(ticks[21]), sqlite_bytes=sum(sizes.values()),
                                 node_db_bytes=sizes.get("node.db", 0), sqlite_files=sizes))
            return rows

        def measure(label, count, task, *, note=""):
            before, start = snapshot(), time.monotonic_ns()
            result = task()
            elapsed = (time.monotonic_ns()-start)/1000000
            after = snapshot()
            fields = ("outbound_bytes", "inbound_bytes", "cpu_ticks", "sqlite_bytes", "node_db_bytes")
            delta = [{key: b[key]-a[key] for key in fields} for a,b in zip(before, after)]
            # Keep ingress and egress separate: a peer-to-peer packet is visible on both interfaces.
            totals = {key: sum(row[key] for row in delta) for key in fields}
            assert all(totals[key] >= 0 for key in ("outbound_bytes", "inbound_bytes", "cpu_ticks"))
            row = dict(label=label, operations=count, elapsed_ms=elapsed, totals=totals, per_node_delta=delta,
                       before=before, after=after, connected=sorted(connected), note=note)
            measures.append(row)
            print("MEASURE", json.dumps({k: row[k] for k in ("label", "operations", "elapsed_ms", "totals")}), flush=True)
            return result

        def sign(i, source, amount, bps):
            destination = 7-source
            quote = rpc(i, "wallet-quote", sender=owners[source-3], recipient=owners[destination-3],
                        amount=amount, bps=bps)
            assert quote["bps"] == bps and quote["commission"] == amount*bps//10000
            intent = {k: quote[k] for k in node.payment.FIELDS-{"nonce"}}
            intent.update(source_key=owners[source-3], destination_key=owners[destination-3],
                          nonce=node.secrets.token_hex(16))
            return dict(intent=intent, sig=node.signature(keys[source-3], [node.payment.DOMAIN, intent]))

        def compare():
            assert connected == {0, 1, 2}
            args = []
            for n, order in enumerate(orders):
                path = root / f"order-{n}.json"
                path.write_text(json.dumps(order))
                args.extend(["--order", path])
            result = json.loads(run(*CLI, "testnet", "compare", "--config", config, "--connect",
                                    *(f"{addr}:{PORT}" for addr in IPS), *args))
            assert result["receipts"] == receipt_history
            assert result["state"]["balances"][3:] == expected_balances
            assert not any(result["state"]["reserved"])
            return result

        def add_final(order, pair):
            height = len(orders)+1
            wait(lambda: all(rpc(i)["height"] == height for i in pair), f"height {height} final on {pair}")
            a,b = pair[:2]
            state = rpc(a)
            assert all(rpc(i) == state for i in pair)
            receipt = rpc(a, "payment-receipt", payment=order)
            assert receipt["status"] == "finalized" and receipt["height"] == height
            assert all(rpc(i, "payment-receipt", payment=order) == receipt for i in pair)
            terms = order["intent"]
            debit = terms["amount"] + terms["amount"]*terms["bps"]//10000 + terms["ops"]
            assert (receipt["amount"], receipt["commission"], receipt["operations"], receipt["debit"]) == (
                terms["amount"], terms["amount"]*terms["bps"]//10000, terms["ops"], debit)
            expected_balances[terms["source"]-3] -= debit
            expected_balances[terms["destination"]-3] += terms["amount"]
            assert state["balances"][3:] == expected_balances and not any(state["reserved"])
            orders.append(order)
            receipt_history.append(receipt)
            return state

        def send(i, source, amount, bps, pair):
            order = sign(i, source, amount, bps)
            rpc(i, "submit", payment=order)
            return order, add_final(order, pair)

        def check_economy(i, owner):
            reply = rpc(i, "wallet-economy", owner=owner)
            assert node.digest(reply["binding"]) == network and reply["view"]["owner"] == owner
            leaf = node.digest([DOMAIN, "leaf", reply["view"]])
            for side, other in reply["proof"]["path"]:
                assert side in ("left", "right")
                leaf = node.digest([DOMAIN, "branch", *([other, leaf] if side == "left" else [leaf, other])])
            assert leaf == reply["proof"]["root"]
            if reply["height"]:
                packet = node.decode(base64.b64decode(reply["certificate"]))
                body, checkpoint = packet["body"], node.digest(packet["body"])
                assert (checkpoint, body["height"], body["economic_root"]) == (reply["checkpoint"], reply["height"], leaf)
                assert len({v["member"] for v in packet["votes"]}) >= 2
                for vote in packet["votes"]:
                    node.rounds.check(vote, sorted(voters), network, checkpoint, body)
                assert node.settlement.checked(packet["settlement"],
                         node.settlement.statements(network, body, checkpoint), voters)
            else:
                assert reply["certificate"] is None
            return dict(height=reply["height"], checkpoint=reply["checkpoint"], view=reply["view"], root=leaf)

        def wallet_view(i, owner):
            return dict(balance=rpc(i, "wallet-balance", owner=owner),
                        incoming=rpc(i, "incoming-transfers", recipient=owner),
                        outgoing=rpc(i, "outgoing-transfers", sender=owner),
                        economy=check_economy(i, owner))

        for i in range(3):
            wait(lambda: {r["member"] for r in rpc(i, "peer-exchange", contacts=[])} == set(voters), "discovery")
        measure("idle_connected_before", 0, lambda: time.sleep(3), note="no client traffic")
        first, state = measure("connected_discount_payment", 1, lambda: send(0, 3, 1000000, 25, [0,1,2]),
                               note="quote, submit, polling and signed receipt checks; includes background traffic")
        initial = compare()

        # Rotate the disconnected voter. Each majority commits using the same two-wallet client.
        for isolated, source, amount, bps in [(0,4,100000,50), (1,3,120000,125), (2,4,80000,25)]:
            pair = [i for i in range(3) if i != isolated]
            previous = compare()
            link(isolated, False)
            assert connected == set(pair)
            old_view = wallet_view(isolated, owners[0])
            order, majority = measure(f"split_{isolated}_payment_bps_{bps}", 1,
                                     lambda: send(pair[0], source, amount, bps, pair),
                                     note="two voters live; isolated voter checked separately")
            missing = rpc(isolated)
            assert missing == previous["state"]
            assert rpc(isolated, "payment-receipt", payment=order)["status"] == "unknown"
            assert wallet_view(isolated, owners[0]) == old_view
            def heal():
                link(isolated, True)
                wait(lambda: rpc(isolated) == majority, f"voter {isolated} catch-up")
            measure(f"split_{isolated}_catchup", 1, heal, note="one voter catches up; includes status polling")
            healed = compare()
            assert rpc(isolated, "submit", payment=order) == healed["receipts"][-1]
            assert compare() == healed
            assert all(wallet_view(i, owners[0]) == wallet_view(pair[0], owners[0]) for i in range(3))
            events.append(dict(isolated=isolated, before_height=previous["state"]["height"],
                               split_heights=[missing["height"] if i==isolated else majority["height"] for i in range(3)],
                               healed=healed))

        # 1+1+1: a saved signed order may be pending but cannot advance any balance or checkpoint.
        before = compare()
        saved_views = [wallet_view(i, owners[0]) for i in range(3)]
        pending_order = sign(0, 3, 110000, 25)
        for i in range(3):
            link(i, False)
        assert not connected
        pending = measure("all_isolated_submit", 1, lambda: rpc(0, "submit", payment=pending_order),
                          note="namespace-local client: loopback bytes are NOT in veth counters")
        assert pending["status"] == "pending"
        started = time.monotonic()
        time.sleep(3)
        for i in range(3):
            assert rpc(i) == before["state"]
            assert wallet_view(i, owners[0]) == saved_views[i]
            status = rpc(i, "payment-receipt", payment=pending_order)["status"]
            assert status == ("pending" if i==0 else "unknown")
        stopped_seconds = time.monotonic()-started

        def pair_rejoin():
            link(0, True)
            link(1, True)
            return add_final(pending_order, [0,1])
        majority = measure("pair_01_resume_saved_order", 1, pair_rejoin,
                           note="same saved order, no new signature or resubmission")
        assert rpc(2) == before["state"]
        assert rpc(2, "payment-receipt", payment=pending_order)["status"] == "unknown"
        link(1, False)
        assert rpc(1) == majority
        def second_pair():
            link(2, True)
            wait(lambda: rpc(2) == majority, "C catches up with A after B disconnects")
        measure("pair_02_after_second_split", 1, second_pair)
        assert rpc(2, "payment-receipt", payment=pending_order) == receipt_history[-1]
        link(1, True)
        final = compare()

        # A wallet can move between two endpoints and reconstruct a single transaction history.
        for i in range(3):
            assert rpc(i, "submit", payment=pending_order) == receipt_history[-1]
        assert compare() == final
        for owner_index, owner in enumerate(owners):
            expected_view = wallet_view(0, owner)
            assert expected_view["balance"]["confirmed"] == expected_balances[owner_index]
            assert expected_view["balance"]["available"] == expected_balances[owner_index]
            assert expected_view["balance"]["reserved"] == expected_view["balance"]["pending_incoming"] == 0
            for i in (1,2):
                assert wallet_view(i, owner) == expected_view
            for direction, account, counterparty in (("incoming","destination","sender"),("outgoing","source","recipient")):
                history = expected_view[direction]["receipts"]
                expected = [dict(receipt, **{counterparty: owners[1-owner_index]}) for order, receipt in zip(orders,receipt_history)
                            if order["intent"][account] == owner_index+3]
                assert history == expected
        # Read and replay batches measured separately. No background subtraction is performed.
        def read_batch(op, data, count=10):
            first_reply = rpc(0, op, **data)
            for i in range(1,count):
                other = rpc(i%3, op, **data)
                assert other == first_reply
        for op, data in [("wallet-balance",dict(owner=owners[0])),
                         ("incoming-transfers",dict(recipient=owners[0])),
                         ("outgoing-transfers",dict(sender=owners[0])),
                         ("payment-receipt",dict(payment=pending_order))]:
            measure(op, 10, lambda op=op,data=data: read_batch(op,data))
        def proof_batch():
            reference = check_economy(0, owners[0])
            for i in range(1,10):
                assert check_economy(i%3, owners[0]) == reference
        measure("wallet-economy-proof", 10, proof_batch)
        def replay_batch():
            for i in range(10):
                assert rpc(i%3, "submit", payment=pending_order) == receipt_history[-1]
        measure("idempotent-submit", 10, replay_batch)
        measure("idle_connected_after", 0, lambda: time.sleep(3), note="no client traffic")
        # Exact application-level traffic, independent from background peer traffic.
        # The same public wire protocol and nonce-bound response signature as node.call.
        async def wire_call(i, op, data):
            req = dict(network=network, nonce=node.secrets.token_hex(16), op=op, **data)
            sent = node.encode(req)+b"\n"
            start = time.monotonic_ns()
            async with asyncio.timeout(8):
                reader, writer = await asyncio.open_connection(IPS[i], PORT, limit=node.LIMIT)
                try:
                    writer.write(sent)
                    await writer.drain()
                    received = await reader.readline()
                    reply = node.decode(received)
                    assert "error" not in reply and reply["member"] == voters[i]
                    node.verify(reply["member"],[node.VERSION,"reply",node.digest(req),node.digest(reply["data"])],reply["signature"])
                finally:
                    await node.close_writer(writer)
            return len(sent), len(received), (time.monotonic_ns()-start)/1000000, reply["data"]

        application = []
        import statistics
        async def wire_batch(op, data, count, concurrency):
            semaphore = asyncio.Semaphore(concurrency)
            async def one(i):
                async with semaphore:
                    return await wire_call(i%3,op,data)
            start = time.monotonic_ns()
            results = await asyncio.gather(*(one(i) for i in range(count)))
            elapsed_ms = (time.monotonic_ns()-start)/1000000
            reference = results[0][3]
            for _,_,_,reply in results:
                if op == "wallet-economy":
                    # Quorum signer subsets may differ; the certified root and projection must not.
                    assert {k:v for k,v in reply.items() if k!="certificate"} == {k:v for k,v in reference.items() if k!="certificate"}
                else:
                    assert reference == reply
            req,resp,latency,_ = zip(*results)
            return dict(count=count, concurrency=concurrency, elapsed_ms=elapsed_ms,
                        request_bytes=dict(total=sum(req),minimum=min(req),median=statistics.median(req),maximum=max(req)),
                        response_bytes=dict(total=sum(resp),minimum=min(resp),median=statistics.median(resp),maximum=max(resp)),
                        signed_roundtrip_ms=dict(minimum=min(latency),median=statistics.median(latency),maximum=max(latency)))

        for op, variant, data in [
            ("wallet-balance","balance",dict(owner=owners[0])),
            ("incoming-transfers","incoming-page1",dict(recipient=owners[0],limit=1)),
            ("incoming-transfers","incoming-page25",dict(recipient=owners[0],limit=25)),
            ("outgoing-transfers","outgoing-page1",dict(sender=owners[0],limit=1)),
            ("outgoing-transfers","outgoing-page25",dict(sender=owners[0],limit=25)),
            ("payment-receipt","receipt",dict(payment=pending_order)),
            ("wallet-economy","economic-proof",dict(owner=owners[0])),
            ("submit","idempotent-submit",dict(payment=pending_order)),
        ]:
            for concurrency in (1,5,15):
                result=asyncio.run(wire_batch(op,data,30,concurrency))
                result.update(operation=op,variant=variant)
                application.append(result)
                print("APP_MEASURE",json.dumps(result),flush=True)
        assert compare() == final
        assert [process_identity(pid) for pid in pids] == identities
        output=dict(network=network, voters=voters, initial=initial, rotating_partitions=events,
                    all_isolated=dict(before=before, pending=pending, seconds_without_quorum=stopped_seconds,
                                      resumed_pair=majority, final=final),
                    process_identities=identities, final_wallet_balances=expected_balances, measurements=measures, application_measurements=application,
                    clock_ticks_per_second=os.sysconf("SC_CLK_TCK"), page_size=os.sysconf("SC_PAGE_SIZE"),
                    scope="Linux namespaces on one GitHub runner; veth RX=node outbound, TX=node inbound; no double-counted sum, no energy measurement")
        REPORT.write_text(json.dumps(output,indent=2)+"\n")
        print("RESULT", json.dumps(dict(rotations=len(events), final_height=final["state"]["height"],
                                       wallets=expected_balances, isolated_seconds=stopped_seconds,
                                       final_checkpoint=final["state"]["checkpoint"], original_processes_unchanged=True)), flush=True)


if __name__ == "__main__":
    main()
