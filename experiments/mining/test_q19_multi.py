"""Paired active48 node runs with independent miners, durable receipts and a BTC worker joining/leaving."""
from collections import defaultdict
from contextlib import closing, ExitStack
from fractions import Fraction
import json
from multiprocessing import get_context
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest

from test_q19_client import Worker
from test_q15_v2 import ledger
from q19_link import serve
from q19_pool import Pool, multi, work_weight
from q19_trial import scenario
from trial import LAB, decode, encode, identity
from ucsn_units import ATOMS
from experiments.mining import q15_active48 as policy


def listener(path, events, arm, release, crash):
    def before_ack(raw):
        if arm.is_set() and json.loads(raw)["miner"] == 0:
            arm.clear()
            events.send(raw)
            if not release.wait(60):
                raise TimeoutError("receipt observation timeout")
            return not crash
        return True
    serve(path, events.send, before_ack)


def workload():
    data = scenario()
    data["work_profile"] = policy.PROFILE
    modes = ("randomx", "randomx", "aux", "kawpow", "randomx")
    times = (1000, 9000, 9300, 12000, 16000)
    data["blocks"] = [dict(miner=i % 3, clock=[t-1, t, t+1], work_mode=m,
                           payments=[[i, 1, 2, 1000, 50]]) for i, (m, t) in enumerate(zip(modes, times))]
    return data


def stop_server(server):
    server.terminate()
    server.join(10)


def stop_node(node):
    if node.poll() is None:
        node.kill()
    node.wait()


def await_jobs(pool, n, node):
    deadline = time.monotonic() + 180
    while pool.db.execute("SELECT count(*) FROM lane_jobs WHERE mode='kawpow'").fetchone()[0] != n:
        if node.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError(f"node exited or failed to publish template {n}: {node.poll()}")
        time.sleep(.025)


class MultiPool(unittest.TestCase):
    def test_aux_template_competition_and_historical_job(self):
        data = workload()
        rules = policy.Rules(identity(data, "r2_v2"), encode)
        candidate = dict(k=3, h="lab", coord=[0, 0])
        with TemporaryDirectory() as work, closing(Pool(Path(work)/"pool.db")) as pool:
            template = pool.issue_candidate(rules, candidate)
            job = pool.assignment(2, "aux")
            terms, header, key = job["terms"], bytes.fromhex(job["header"]), bytes.fromhex(job["job"])
            self.assertEqual(template, pool.issue_candidate(rules, candidate))
            target = int(job["block_target"], 16)
            winners = []
            for n in range(2, 1 << 20, 3):
                proof, value = multi.calculate(header, terms, n)
                if int.from_bytes(value, "big") <= target:
                    winners.append((n, proof))
                    if len(winners) == 2:
                        break
            self.assertEqual(len(winners), 2)
            nonce, proof = winners[0]
            self.assertEqual(pool.submit_receipt(key, 0, nonce, proof), ("invalid", None))
            self.assertEqual(pool.submit_receipt(key, 2, nonce, dict(proof, coinbase="00")), ("invalid", None))
            self.assertEqual(pool.submit_receipt(key, 2, nonce), ("invalid", None))
            status, received = pool.submit_receipt(key, 2, nonce, proof)
            self.assertEqual(status, "block")
            rules.state.accept("aux", 0)
            rules.state.accept("aux", 9000)
            pool.issue_candidate(rules, dict(candidate, h="changed", k=4))
            self.assertNotEqual(pool.assignment(2, "aux")["block_target"], job["block_target"])
            self.assertEqual(pool.submit_receipt(key, 2, nonce, proof), ("duplicate", received))
            self.assertEqual(pool.submit_receipt(key, 2, *winners[1])[0], "share")
            self.assertEqual(pool.selected(template), ("aux", proof))
            self.assertTrue(rules.verify_proof(candidate, "aux", proof, multi.unpack(header)))
            self.assertEqual(pool.credited_work(2, "aux"), 2*work_weight(int(job["share_target"],16)))
            self.assertEqual(pool.credited_work(2), 0)

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE"), "requires native Q15 proof libraries")
    def test_share_threshold_and_proof_binding(self):
        rules = policy.Rules(identity(workload(), "r2_v2"), encode)
        with TemporaryDirectory() as folder, closing(Pool(Path(folder)/"pool.db")) as pool:
            template = pool.issue_candidate(rules, dict(k=1, h="threshold", coord=[0, 0]))
            for mode in multi.MODES:
                assignment = pool.assignment(0, mode)
                key = bytes.fromhex(assignment["job"])
                header = bytes.fromhex(assignment["header"])
                share = int(assignment["share_target"], 16)
                block = int(assignment["block_target"], 16)
                above = partial = False
                for n in range(0, 3000, multi.STRIDE):
                    proof, value = multi.calculate(header, assignment["terms"], n)
                    digest = int.from_bytes(value, "big")
                    if digest > share and not above:
                        self.assertEqual(pool.submit(key, 0, n, proof), "invalid")
                        above = True
                    elif block < digest <= share and not partial:
                        self.assertEqual(pool.submit(key, 0, n, dict(proof, digest="00"*32)), "invalid")
                        self.assertEqual(pool.submit(key, 0, n, proof), "share")
                        self.assertEqual(pool.submit(key, 0, n, proof), "duplicate")
                        partial = True
                    if above and partial:
                        break
                self.assertTrue(above and partial)
                self.assertEqual(pool.credited_work(0, mode), work_weight(share))
            self.assertIsNone(pool.selected(template))

    @unittest.skipUnless(os.environ.get("UCSN_Q15_NATIVE"), "requires native Q15 proof libraries")
    def test_three_process_miners_lost_ack_and_control(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            self.assertEqual(self.run_case(Path(a), False), self.run_case(Path(b), True))

    def run_case(self, folder, crash):
        data = workload()
        db = folder/"pool.db"
        ctx = get_context("spawn")
        with ExitStack() as stack:
            pool = stack.enter_context(closing(Pool(db)))
            rx, tx = ctx.Pipe(False)
            arm, release = ctx.Event(), ctx.Event()
            server = ctx.Process(target=listener, args=(db, tx, arm, release, crash))
            server.start()
            tx.close()
            stack.callback(rx.close)
            stack.callback(stop_server, server)
            self.assertTrue(rx.poll(15))
            address = rx.recv()
            def worker(i):
                return Worker(stack, folder, i, address)
            cpu, gpu = worker(0), worker(1)
            for w in (cpu, gpu):
                self.assertEqual(json.loads(w.reply()), dict(replayed=0))

            spec = folder/"scenario.json"
            spec.write_bytes(encode(data))
            out = folder/"node"
            node = subprocess.Popen([sys.executable, "-B", str(LAB/"run.py"),
                                     "--v2", "--clean", "--scenario", str(spec), "--out", str(out)],
                                    env=dict(os.environ, UCSN_Q19_POOL_DB=str(db)), stdout=subprocess.DEVNULL)
            stack.callback(stop_node, node)
            def send(w, action):
                w.command(action)
                return json.loads(w.reply(timeout=450))

            await_jobs(pool, 1, node)
            # Equal difficulty, two different workers, verified on the same lane.
            equal = [send(w, "partial randomx") for w in (cpu, gpu)]
            self.assertEqual(equal[0]["work"], equal[1]["work"])
            self.assertNotEqual(equal[0]["nonce"], equal[1]["nonce"])
            send(gpu, "partial kawpow")
            send(cpu, "block randomx")
            await_jobs(pool, 2, node)
            arm.set()
            cpu.command("partial randomx")
            self.assertTrue(rx.poll(180))
            original = rx.recv()
            old = json.loads(original)
            old_key = bytes.fromhex(old["job"])
            self.assertFalse(old["winner"])
            self.assertIn((old_key, bytes.fromhex(old["nonce"]), None), cpu.rows())
            if crash:
                cpu.stop()
            release.set()
            if not crash:
                self.assertEqual(cpu.reply(), original)
            send(gpu, "partial kawpow")
            send(gpu, "block randomx")
            await_jobs(pool, 3, node)
            new = pool.assignment(0, "randomx")
            self.assertGreater(int(new["block_target"],16), int(old["block_target"],16))
            self.assertGreater(int(new["share_target"],16), int(old["share_target"],16))
            before = pool.credited_work(0, "randomx")
            if crash:
                cpu = worker(0)
                self.assertEqual(json.loads(cpu.reply(timeout=90)), dict(replayed=1))
            self.assertEqual(pool.credited_work(0, "randomx"), before)
            self.assertIn((old_key, bytes.fromhex(old["nonce"]), original), cpu.rows())
            self.assertEqual(send(cpu, "retry"), dict(replayed=0))

            btc = worker(2)
            self.assertEqual(json.loads(btc.reply()), dict(replayed=0))
            workers = [(cpu, "randomx"), (gpu, "kawpow"), (btc, "aux")]
            for client, mode in workers:
                client.command("partial " + mode)
            for client, mode in workers:
                found = json.loads(client.reply(timeout=180))
                self.assertEqual((found["mode"], found["winner"]), (mode, False))
            send(btc, "block aux")
            btc.stop()
            await_jobs(pool, 4, node)
            send(cpu, "partial randomx")
            send(gpu, "block kawpow")
            await_jobs(pool, 5, node)
            send(gpu, "partial kawpow")
            send(cpu, "block randomx")
            self.assertEqual(node.wait(timeout=180), 0)

            # A second lane can find full work for the same signed candidate.
            # It still earns its share; only the original proof is delivered.
            late = send(gpu, "block aux")
            self.assertFalse(late["winner"])
            logs = [ledger(out/f"replica{i}.db") for i in range(3)] + [ledger(out/"rebuild/recovered.db")]
            self.assertEqual(logs, [logs[0]]*4)
            bodies = [decode(raw)["body"] for _, _, raw in logs[0][0]]
            self.assertEqual([x["payload"]["work"]["mode"] for x in bodies], [b["work_mode"] for b in data["blocks"]])
            self.assertEqual([x["result"]["normal"] for x in bodies], [50*ATOMS]*5)
            all_rows = [w.rows() for w in (cpu, gpu, btc)]
            credited = defaultdict(Fraction)
            for rows in all_rows:
                for key, nonce, raw in rows:
                    r = json.loads(raw)
                    self.assertEqual((r["job"], r["nonce"]), (key.hex(), nonce.hex()))
                    weight = work_weight(int(r["share_target"], 16))
                    self.assertEqual(r["work"], list(map(str, weight.as_integer_ratio())))
                    credited[r["miner"], r["mode"]] += weight
            for (miner, mode), amount in credited.items():
                self.assertEqual(pool.credited_work(miner, mode), amount)
            shares = pool.db.execute("SELECT job,nonce,miner,winner FROM shares ORDER BY job,nonce").fetchall()
            self.assertEqual(len(shares), sum(map(len, all_rows)))
            self.assertEqual(sum(r[3] for r in shares), 5)
            selected = pool.db.execute("SELECT template,job,proof FROM selected_blocks ORDER BY template").fetchall()
            self.assertEqual(len(selected), 5)
            print(json.dumps(dict(crash=crash, shares=len(shares), blocks=len(selected),
                                  retarget=[old["share_target"],new["share_target"]],
                                  checkpoint=logs[0][0][-1][1])), flush=True)
            return all_rows, shares, selected, logs[0]
