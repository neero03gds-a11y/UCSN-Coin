"""Real Bitcoin Core templates and crash recovery at both durable delivery boundaries."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import json
from multiprocessing import get_context
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q19_client import Miner, request
from q19_link import serve
from q19_pool import Pool, multi
from q19_trial import scenario
from test_q15_v2 import ledger, regtest
from test_q19_multi import await_jobs, stop_node
from trial import LAB, encode, decode, identity
from experiments.mining import q15_active48
from checkpoint import recover
from ucsn_units import ATOMS
from work import sha256d

CORE = shutil.which(os.environ.get("BITCOIND", "bitcoind")) and shutil.which(os.environ.get("BITCOIN_CLI", "bitcoin-cli"))


def run_listener(path, events, arm, cut):
    rpc = multi.bitcoin.rpc

    def barrier(label):
        events.send(label)
        time.sleep(60)
        raise RuntimeError("expected pool termination")

    def before_ack(raw):
        if cut == "stored" and arm.is_set():
            barrier(("stored", raw))
        return True

    def observe_rpc(directory, command, *args):
        if cut == "submitted" and command == "getblock":
            barrier("submitted")
        return rpc(directory, command, *args)

    with patch.object(multi.bitcoin, "rpc", observe_rpc):
        serve(path, events.send, before_ack)


def listener(stack, path, cut=None):
    ctx = get_context("spawn")
    reader, writer = ctx.Pipe(False)
    arm = ctx.Event()
    proc = ctx.Process(target=run_listener, args=(path, writer, arm, cut))
    proc.start()
    writer.close()
    def stop():
        if proc.is_alive():
            proc.kill()
        proc.join(10)
        if proc.is_alive():
            raise RuntimeError("pool process did not stop")
    stack.callback(arm.clear)
    stack.callback(reader.close)
    stack.callback(stop)
    return reader, arm, stop


def event(reader):
    if not reader.poll(30):
        raise TimeoutError("pool observation timed out")
    return reader.recv()


def find(assignment, case):
    terms = assignment["terms"]
    share, child, parent = [int(x, 16) for x in (assignment["share_target"], assignment["block_target"],
                                                  terms["bitcoin"]["target"])]
    assert parent < child < share
    for nonce in range(assignment["lane"], 1 << 20, assignment["stride"]):
        proof, digest = multi.calculate(bytes.fromhex(assignment["header"]), terms, nonce)
        h = int.from_bytes(digest, "big")
        if ((case == "share" and child < h <= share) or (case == "child" and parent < h <= child)
                or (case == "dual" and h <= parent)):
            return dict(job=assignment["job"], nonce=nonce, proof=proof)
    raise RuntimeError("case not found")


def spec():
    data = scenario()
    data["work_profile"] = "q15-active48-v2-lab-v1"
    # Nine capped Q17 adjustments increase the actual v2 target above regtest nBits.
    times = [1000 + 8000*i for i in range(10)] + [74000, 75000]
    data["blocks"] = [dict(miner=i % 3, clock=[t-1,t,t+1], work_mode="aux",
                           payments=[[i, 1, 2, 1000, 50]]) for i,t in enumerate(times)]
    return data


@unittest.skipUnless(CORE, "requires bitcoind and bitcoin-cli")
class RegtestPool(unittest.TestCase):
    def run_case(self, root, crash):
        data = spec()
        node_path = root/"node"
        path = root/"pool.db"
        core = root/"core"
        script = root/"scenario.json"
        argv = [sys.executable, "-B", str(LAB/"run.py"), "--v2", "--clean", "--out", str(node_path),
                "--scenario", str(script)]
        env = dict(os.environ)
        env.pop("UCSN_Q19_POOL_DB", None)
        env.pop("UCSN_Q15_REGTEST_DIR", None)
        prefix = dict(data, blocks=data["blocks"][:10])
        script.write_bytes(encode(prefix))
        subprocess.run(argv, env=env, stdout=subprocess.DEVNULL, check=True, timeout=100)
        script.write_bytes(encode(data))

        def voters():
            return [ledger(node_path/f"replica{i}.db") for i in range(3)]

        def parents():
            return pool.db.execute("SELECT hash,block,status FROM bitcoin_blocks").fetchall()

        with ExitStack() as stack:
            stack.enter_context(regtest(core))
            pool = stack.enter_context(closing(Pool(path)))
            rx, arm, stop = listener(stack, path, "stored" if crash else None)
            address = event(rx)
            node = subprocess.Popen(argv, env=dict(env, UCSN_Q15_REGTEST_DIR=str(core), UCSN_Q19_POOL_DB=str(path)),
                                    stdout=subprocess.DEVNULL)
            stack.callback(stop_node, node)
            await_jobs(pool, 1, node)
            rpc = multi.bitcoin.rpc
            a = json.loads(request(address, "job", 2, mode="aux"))
            self.assertEqual(a["terms"]["bitcoin"]["previousblockhash"], rpc(core, "getbestblockhash"))
            only_share = find(a, "share")
            ack = request(address, "submit", 2, **only_share)
            self.assertFalse(json.loads(ack)["winner"])
            self.assertEqual(request(address, "submit", 2, **only_share), ack)
            self.assertEqual([len(log) for log,_ in voters()], [10]*3)
            self.assertEqual((parents(), rpc(core, "getblockcount")), ([], "0"))

            child = find(a, "child")
            self.assertTrue(json.loads(request(address, "submit", 2, **child))["winner"])
            await_jobs(pool, 2, node)
            before = voters()
            self.assertEqual(before, [before[0]]*3)
            self.assertEqual(len(before[0][0]), 11)
            self.assertEqual((parents(), rpc(core, "getblockcount")), ([], "0"))
            b = json.loads(request(address, "job", 2, mode="aux"))
            dual = find(b, "dual")
            proof = dual["proof"]
            raw = bytes.fromhex(proof["header"]) + b"\x01" + bytes.fromhex(proof["coinbase"])
            parent_hash = sha256d(raw[:80])[::-1].hex()
            if crash:
                arm.set()
                with ThreadPoolExecutor(1) as client:
                    future = client.submit(request, address, "submit", 2, **dual)
                    boundary, original_receipt = event(rx)
                    self.assertEqual(boundary, "stored")
                    stop()
                    with self.assertRaises((ConnectionError, OSError)):
                        future.result(timeout=15)
                self.assertEqual(parents(), [(parent_hash, raw, "pending")])
                self.assertEqual(pool.db.execute("SELECT count(*) FROM pending_publication").fetchone(), (1,))
                self.assertEqual(rpc(core, "getblockcount"), "0")
                self.assertEqual(voters(), before)
                # Allow delivery, then lose the process before recording Core's success.
                rx, _, stop = listener(stack, path, "submitted")
                # Startup and the delivery worker progress independently.
                messages = [event(rx), event(rx)]
                self.assertIn("submitted", messages)
                self.assertTrue(any(isinstance(m, tuple) and m[0] == "127.0.0.1" for m in messages))
                stop()
                self.assertEqual(rpc(core, "getbestblockhash"), parent_hash)
                self.assertEqual(parents(), [(parent_hash, raw, "pending")])
                rx, _, _ = listener(stack, path)
                address = event(rx)
                # No miner retry is needed to finish either chain's delivery.
                self.assertEqual(node.wait(timeout=45), 0)
                self.assertEqual([len(log) for log,_ in voters()], [12]*3)
            ack = request(address, "submit", 2, **dual)
            self.assertTrue(json.loads(ack)["winner"])
            if crash:
                self.assertEqual(ack, original_receipt)
            self.assertEqual(request(address, "submit", 2, **dual), ack)
            self.assertEqual(node.wait(timeout=45), 0)
            self.assertEqual(rpc(core, "getblockcount"), "1")
            self.assertEqual(rpc(core, "getblockhash", "1"), parent_hash)
            self.assertEqual(rpc(core, "getblock", parent_hash, "0"), raw.hex())
            deadline = time.monotonic() + 10
            while parents() != [(parent_hash, raw, "accepted")]:
                if time.monotonic() > deadline:
                    self.fail("parent delivery was not recorded")
                time.sleep(.025)
            self.assertEqual(pool.db.execute("SELECT count(*),sum(winner) FROM shares").fetchone(), (3,2))
            logs = voters()
            self.assertEqual(logs, [logs[0]]*3)
            self.assertEqual(logs[0][0][:-1], before[0][0])
            self.assertEqual(len(logs[0][0]), 12)
            bodies = [decode(row[2])["body"] for row in logs[0][0][-2:]]
            self.assertEqual([x["payload"]["work"]["proof"] for x in bodies], [child["proof"], proof])
            self.assertEqual([x["result"]["normal"] for x in bodies], [50*ATOMS]*2)

        # Cold, independent replay using two journals after both services stopped.
        recovered = root/"recovered"
        recover([entry[0] for entry in logs[:2]], data, "r2_v2", recovered, original=prefix)
        self.assertEqual(ledger(recovered/"recovered.db"), logs[0])
        print(json.dumps(dict(crash=crash, bitcoin=parent_hash, checkpoint=logs[0][0][-1][1],
                              bitcoin_target=b["terms"]["bitcoin"]["target"], ucsn_target=b["block_target"],
                              shares=3, additional_dual_subsidy=50)), flush=True)
        return logs[0], parent_hash, ack

    def test_easier_bitcoin_target_and_pinned_assignment(self):
        # At ordinary active48 genesis the opposite threshold order applies.
        with TemporaryDirectory() as work, ExitStack() as stack:
            root = Path(work)
            core, db = root/"core", root/"pool.db"
            stack.enter_context(regtest(core))
            pool = stack.enter_context(closing(Pool(db)))
            rules = q15_active48.Rules(identity(spec(), "r2_v2"), encode)
            candidate = dict(k=1, h="bitcoin-only", coord=[0, 0])
            template = pool.issue_candidate(rules, candidate)
            rx, _, _ = listener(stack, db)
            address = event(rx)
            assignment = pool.assignment(0, "aux")
            terms = assignment["terms"]
            parent = int(terms["bitcoin"]["target"], 16)
            child = int(assignment["block_target"], 16)
            self.assertEqual(int(assignment["share_target"], 16), parent)
            self.assertLess(child, parent)
            with closing(Miner(root/"miner.db", 0, address)) as client:
                ack = json.loads(client.mine(mode="aux"))
            self.assertFalse(ack["winner"])
            proof, digest = multi.calculate(bytes.fromhex(assignment["header"]), terms, int(ack["nonce"], 16))
            self.assertLess(child, int.from_bytes(digest, "big"))
            deadline = time.monotonic() + 10
            while pool.db.execute("SELECT status FROM bitcoin_blocks").fetchone() != ("accepted",):
                if time.monotonic() > deadline:
                    self.fail("parent was not delivered")
                time.sleep(.025)
            self.assertEqual(multi.bitcoin.rpc(core, "getbestblockhash"), digest.hex())
            self.assertIsNone(pool.selected(template))
            self.assertEqual(pool.db.execute("SELECT count(*),sum(winner) FROM shares").fetchone(), (1,0))
            with patch.object(multi.bitcoin, "template_terms", side_effect=AssertionError("refetched issued job")):
                self.assertEqual(pool.issue_candidate(rules, candidate), template)
            fresh = pool.assignment(0, "aux")
            self.assertEqual(fresh["terms"]["bitcoin"]["previousblockhash"], digest.hex())
            self.assertNotEqual(fresh["job"], assignment["job"])
            self.assertEqual(pool.submit_receipt(bytes.fromhex(assignment["job"]), 0, int(ack["nonce"],16), proof),
                             ("duplicate", multi.canonical(ack)))
            self.assertEqual(proof["parent_height"], 1)

    def test_control_and_crash(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            self.assertEqual(self.run_case(Path(a), False), self.run_case(Path(b), True))
