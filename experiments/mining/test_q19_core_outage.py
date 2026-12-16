"""Stop the real Core daemon while the same v2 node, pool and miners stay alive."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from multiprocessing import get_context
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import patch

from trial import LAB, encode, decode, identity
from checkpoint import recover
from q19_client import request
from q19_link import serve
from q19_pool import BitcoinUnavailable, Pool, multi
from test_q15_v2 import ledger, regtest
from test_q19_client import Worker
from test_q19_multi import await_jobs, stop_node, stop_server
from test_q19_regtest import CORE, spec
from experiments.mining import q15_active48
from ucsn_units import ATOMS


def solve_dual(job):
    terms = job["terms"]
    target = min(int(job["block_target"], 16), int(terms["bitcoin"]["target"], 16))
    for nonce in range(job["lane"], 1 << 20, job["stride"]):
        proof, digest = multi.calculate(bytes.fromhex(job["header"]), terms, nonce)
        if int.from_bytes(digest, "big") <= target:
            return dict(job=job["job"], nonce=nonce, proof=proof), digest.hex()
    raise RuntimeError("no dual hit")


class Outage(unittest.TestCase):
    def test_slow_rpc_cannot_publish_on_an_old_candidate(self):
        rules = q15_active48.Rules(identity(spec(), "r2_v2"), encode)
        entered, release = Event(), Event()
        with TemporaryDirectory() as work, patch.dict(os.environ, UCSN_Q15_REGTEST_DIR=work):
            path = Path(work)/"pool.db"
            with closing(Pool(path)) as pool, ThreadPoolExecutor(1) as threads:
                candidate = dict(k=1, h="old", coord=[0, 0])
                first = pool.issue_candidate(rules, candidate)

                def slow(_):
                    entered.set()
                    if not release.wait(10):
                        raise RuntimeError("local issuance blocked by RPC")
                    return dict(target="7f"+"ff"*31)
                def assignment():
                    with closing(Pool(path)) as peer:
                        return peer.assignment(2, "aux")
                with patch.object(multi.bitcoin, "template_terms", slow):
                    stale = threads.submit(assignment)
                    self.assertTrue(entered.wait(5))
                    try:
                        second = pool.issue_candidate(rules, dict(candidate, h="new", k=2))
                        self.assertNotEqual(first, second)
                        self.assertEqual(pool.assignment(0, "randomx")["terms"]["height"], 2)
                        self.assertEqual(pool.assignment(1, "kawpow")["terms"]["height"], 2)
                    finally:
                        release.set()
                    with self.assertRaises(BitcoinUnavailable):
                        stale.result(timeout=5)
                self.assertEqual(pool.db.execute("SELECT count(*) FROM lane_jobs WHERE mode='aux'").fetchone(), (0,))

    def test_existing_job_and_winner_survive_schema_upgrade(self):
        rules = q15_active48.Rules(identity(spec(), "r2_v2"), encode)
        with TemporaryDirectory() as work, patch.dict(os.environ, UCSN_Q15_REGTEST_DIR=work):
            path = Path(work)/"old.db"
            with closing(Pool(path)) as old:
                old.db.execute("DROP TABLE lane_jobs")
                old.db.execute("""CREATE TABLE lane_jobs(job BLOB PRIMARY KEY REFERENCES jobs(id),
                               template BLOB NOT NULL,mode TEXT NOT NULL,terms BLOB NOT NULL, UNIQUE(template,mode))""")
                candidate = dict(h="migration", k=1, coord=[0,0])
                template = sha256(rules.encode([rules.network.hex(), rules.tip, candidate])).digest()
                parent = dict(previousblockhash="00"*32, curtime=1700000000, bits="207fffff",
                              target="7fffff"+"00"*29, version=1, height=1)
                with old.db:
                    for mode in multi.MODES:
                        job = rules.job(candidate, rules.tip, mode, rules.state.lanes[mode].target)
                        terms = dict(height=1, network=rules.network.hex(), mode=mode)
                        if mode == "aux":
                            terms["bitcoin"] = parent
                        old._issue_lane(template, job, terms)
                with patch.object(multi.bitcoin, "template_terms", return_value=parent):
                    orig = old.assignment(2, "aux")
                submission, _ = solve_dual(orig)
                key = bytes.fromhex(orig["job"])
                status, ack = old.submit_receipt(key, 2, submission["nonce"], submission["proof"])
                self.assertEqual(status, "block")
                credit = old.credited_work(2, "aux")
            with closing(Pool(path)) as migrated:
                self.assertEqual(migrated.db.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(migrated.issue_candidate(rules, candidate), template)
                with patch.object(multi.bitcoin, "template_terms", return_value=dict(parent, previousblockhash="11"*32)):
                    self.assertNotEqual(migrated.assignment(2, "aux")["job"], orig["job"])
                migrated.publish_pending()
                self.assertEqual(migrated.selected(template), ("aux",submission["proof"]))
                self.assertEqual(migrated.submit_receipt(key, 2, submission["nonce"], submission["proof"]), ("duplicate", ack))
                self.assertEqual(migrated.credited_work(2, "aux"), credit)
                self.assertEqual(migrated.db.execute("SELECT count(*) FROM selected_blocks").fetchone(), (1,))

    @unittest.skipUnless(CORE and os.environ.get("UCSN_Q15_NATIVE"), "requires Core and Q15 native proof libraries")
    def test_live_outage_and_return(self):
        with TemporaryDirectory() as work, ExitStack() as stack:
            root = Path(work)
            core, db, out = root/"core", root/"pool.db", root/"node"
            data = spec()
            prefix = dict(data, blocks=data["blocks"][:9])
            blocks = list(prefix["blocks"])
            modes = ("aux", "kawpow", "randomx", "aux")
            for i, mode in enumerate(modes, 9):
                t = 65000 + 1000*(i-8)
                blocks.append(dict(miner=i%3, clock=[t-1,t,t+1], work_mode=mode,
                                   payments=[[i, 1, 2, 1000, 50]]))
            data["blocks"] = blocks
            script = root/"scenario.json"
            argv = [sys.executable, "-B", str(LAB/"run.py"), "--v2", "--clean",
                    "--scenario", str(script), "--out", str(out)]
            env = dict(os.environ)
            env.pop("UCSN_Q15_REGTEST_DIR", None)
            env.pop("UCSN_Q19_POOL_DB", None)
            script.write_bytes(encode(prefix))
            subprocess.run(argv, env=env, check=True, stdout=subprocess.DEVNULL, timeout=100)
            script.write_bytes(encode(data))

            original = stack.enter_context(regtest(core))
            pool = stack.enter_context(closing(Pool(db)))
            ctx = get_context("spawn")
            rx, tx = ctx.Pipe(False)
            server = ctx.Process(target=serve, args=(db, tx.send))
            server.start()
            tx.close()
            stack.callback(rx.close)
            stack.callback(stop_server, server)
            self.assertTrue(rx.poll(10))
            addr = rx.recv()
            node = subprocess.Popen(argv, env=dict(env, UCSN_Q15_REGTEST_DIR=str(core), UCSN_Q19_POOL_DB=str(db)),
                                    stdout=subprocess.DEVNULL)
            stack.callback(stop_node, node)
            workers = [Worker(stack, root, i, addr) for i in range(3)]
            for worker in workers:
                self.assertEqual(json.loads(worker.reply()), {"replayed": 0})
            cpu, gpu, btc = workers
            await_jobs(pool, 1, node)
            a = json.loads(request(addr, "job", 2, mode="aux"))
            old, first_hash = solve_dual(a)
            receipt = request(addr, "submit", 2, **old)
            self.assertTrue(json.loads(receipt)["winner"])
            await_jobs(pool, 2, node)
            rpc = multi.bitcoin.rpc
            deadline = time.monotonic()+15
            while rpc(core, "getbestblockhash") != first_hash:
                if time.monotonic() >= deadline:
                    self.fail("first BTC parent not accepted")
                time.sleep(.05)
            pinned = json.loads(request(addr, "job", 2, mode="aux"))
            self.assertEqual(pinned["terms"]["bitcoin"]["previousblockhash"], first_hash)
            # Advance the real Bitcoin tip independently of the Q19 pool.
            tip, = json.loads(rpc(core, "generatetodescriptor", "1", "raw(51)"))
            rpc(core, "stop")
            self.assertEqual(original.wait(timeout=20), 0)
            with self.assertRaises(subprocess.CalledProcessError):
                rpc(core, "getblockcount")
            self.assertEqual(json.loads(request(addr, "job", 2, mode="aux")), {"status":"unavailable", "mode":"aux"})
            self.assertEqual(request(addr, "submit", 2, **old), receipt)
            btc.command("block aux")  # Same worker waits for Core while local work advances.
            jobs = [a]
            for n, (miner, worker, mode) in enumerate(((1, gpu, "kawpow"), (0, cpu, "randomx")), 2):
                job = json.loads(request(addr, "job", miner, mode=mode))
                worker.command("block "+mode)
                ack = json.loads(worker.reply(timeout=450))
                self.assertEqual((ack["winner"], ack["job"]), (True, job["job"]))
                jobs.append(job)
                await_jobs(pool, n+1, node)
                self.assertTrue(server.is_alive())
                self.assertIsNone(node.poll())
                self.assertEqual(json.loads(request(addr, "job", 2, mode="aux"))["status"], "unavailable")
            # Verify both committed blocks already exist while Core is still stopped.
            downtime = ledger(out/"replica0.db")[0][-2:]
            self.assertEqual([decode(r[2])["body"]["payload"]["work"]["mode"] for r in downtime], list(modes[1:3]))
            self.assertIsNone(btc.proc.poll())
            restarted = stack.enter_context(regtest(core))
            self.assertNotEqual(restarted.pid, original.pid)
            returned = json.loads(btc.reply(timeout=60))
            self.assertTrue(returned["winner"])
            row = pool.db.execute("SELECT terms FROM lane_jobs WHERE job=?", (bytes.fromhex(returned["job"]),)).fetchone()
            parent = json.loads(row[0])["bitcoin"]
            self.assertEqual((parent["previousblockhash"], parent["height"]), (tip, 3))
            self.assertNotEqual(returned["job"], old["job"])
            self.assertTrue(server.is_alive())
            self.assertEqual(node.wait(timeout=100), 0)
            self.assertEqual(request(addr, "submit", 2, **old), receipt)
            self.assertEqual(pool.db.execute("SELECT count(*) FROM shares WHERE job=? AND nonce=?",
                                            (bytes.fromhex(old["job"]), old["nonce"].to_bytes(8,"big"))).fetchone(), (1,))
            self.assertEqual(pool.db.execute("SELECT sum(winner) FROM shares").fetchone(), (4,))
            voters = [ledger(out/f"replica{i}.db") for i in range(3)]
            self.assertEqual(voters, [voters[0]]*3)
            bodies = [decode(r[2])["body"] for r in voters[0][0][9:]]
            self.assertEqual([b["payload"]["work"]["mode"] for b in bodies], list(modes))
            self.assertEqual([b["result"]["normal"] for b in bodies], [50*ATOMS]*4)
            self.assertEqual([b["q17"]["blocks"][0]["target"] for b in bodies],
                             [int(j["block_target"],16) for j in [*jobs, returned]])
            proof = bodies[-1]["payload"]["work"]["proof"]
            raw = bytes.fromhex(proof["header"])
            self.assertEqual(raw[4:36][::-1].hex(), tip)
            last_hash = multi.sha256d(raw)[::-1].hex()
            deadline = time.monotonic()+15
            while rpc(core, "getblockcount") != "3":
                if time.monotonic() >= deadline:
                    self.fail("returned parent missing")
                time.sleep(.05)
            self.assertEqual(rpc(core, "getblockhash", "3"), last_hash)
            recover([v[0] for v in voters[:2]], data, "r2_v2", root/"fresh", original=prefix)
            self.assertEqual(ledger(root/"fresh/recovered.db"), voters[0])
            print(json.dumps(dict(outage_blocks=list(modes[1:3]), parent_tip=tip, returned_parent=last_hash,
                                  checkpoint=voters[0][0][-1][1], rewards=4, replayed_receipt=True)), flush=True)
