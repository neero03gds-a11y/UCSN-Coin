"""Exercise the actual Q19 miner CLI with separate processes and independent SQLite files."""
from contextlib import ExitStack, closing
from fractions import Fraction
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from queue import Queue
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from q19_client import Miner
from q19_link import serve
from q19_pool import Pool
from q19_trial import scenario
from system_address import work_profile
from trial import execute
from checkpoint import Journal
from work import Job


CLIENT = Path(__file__).with_name("q19_client.py")


class Worker:
    def __init__(self, stack, folder, miner, address, follow=None):
        self.path = folder / f"worker-{miner}.db"
        self.proc = subprocess.Popen([sys.executable, "-B", str(CLIENT.parents[2] / "ucsn.py"), "miner", "--state", str(self.path),
                                      "--miner", str(miner), "--port", str(address[1]),
                                      *(["--follow", follow] if follow else [])],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.output = Queue()
        def read():
            for line in self.proc.stdout:
                self.output.put(line.rstrip(b"\n"))
            self.output.put(None)
        thread = Thread(target=read, daemon=True)
        thread.start()
        stack.callback(self.proc.stdout.close)
        stack.callback(thread.join, 5)
        stack.callback(self.proc.stdin.close)
        stack.callback(self.stop)

    def stop(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(timeout=5)

    def command(self, name):
        self.proc.stdin.write(name.encode() + b"\n")
        self.proc.stdin.flush()

    def reply(self, timeout=10):
        line = self.output.get(timeout=timeout)
        if line is None:
            raise RuntimeError(f"miner exited ({self.proc.poll()})")
        return line

    def rows(self):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute("SELECT job,nonce,ack FROM finds ORDER BY job,nonce").fetchall()


class ColdMiner(unittest.TestCase):
    def run_case(self, folder, kind, crash):
        data = scenario()
        rules_type = work_profile(data, "r2_v2").Rules
        with ExitStack() as stack:
            pool_path = folder / "pool.db"
            pool = stack.enter_context(closing(Pool(pool_path)))
            ctx = get_context("spawn")
            # Pool process lifetime is independent of both miners.
            ready_rx, ready_tx = ctx.Pipe(False)
            ack_rx, ack_tx = ctx.Pipe(False)
            unblock = ctx.Event()
            server = ctx.Process(target=pool_server, args=(pool_path, ready_tx, ack_tx, unblock, crash))
            server.start()
            ready_tx.close()
            ack_tx.close()
            def stop_server():
                unblock.set()
                server.terminate()
                server.join(5)
                ready_rx.close()
                ack_rx.close()
            stack.callback(stop_server)
            self.assertTrue(ready_rx.poll(10))
            address = ready_rx.recv()
            first = Worker(stack, folder, 0, address)
            second = Worker(stack, folder, 1, address)
            self.assertNotEqual(first.proc.pid, second.proc.pid)
            for worker in (first, second):
                self.assertEqual(json.loads(worker.reply()), {"replayed": 0})

            def work(worker, command):
                worker.command(command)
                return worker.reply()

            original_ack = None
            def seal(rules, candidate, mode):
                nonlocal first, original_ack
                job = rules.job(candidate, rules.tip, rules.target)
                key = pool.issue(job)
                tx, = candidate["tx"]
                if tx == 3:
                    first.command(kind)
                    self.assertTrue(ack_rx.poll(10))
                    captured = ack_rx.recv()
                    original_ack = captured
                    fields = json.loads(captured)
                    self.assertEqual((fields["job"], fields["winner"]), (key.hex(), kind == "block"))
                    self.assertEqual(first.rows(), [(key, bytes.fromhex(fields["nonce"]), None)])
                    if crash:
                        first.stop()  # No response has left the server.
                        self.assertNotEqual(first.proc.returncode, 0)
                    unblock.set()
                    if not crash:
                        self.assertEqual(first.reply(), captured)
                # Same worker process finds and submits work before, during and after the interruption.
                second_ack = json.loads(work(second, "block"))
                self.assertEqual((second_ack["miner"], second_ack["job"]), (1, key.hex()))
                if tx == 6:
                    fields = json.loads(original_ack)
                    self.assertGreater(job.target, int(fields["block_target"], 16))
                    self.assertNotEqual(fields["share_target"], second_ack["share_target"])
                    before = self.pool_rows(pool)
                    if crash:
                        self.assertIsNotNone(first.proc.poll())
                        old_pid = first.proc.pid
                        first = Worker(stack, folder, 0, address)
                        self.assertNotEqual(first.proc.pid, old_pid)
                        self.assertEqual(json.loads(first.reply()), {"replayed": 1})
                    self.assertEqual(first.rows()[0][2], original_ack)
                    self.assertEqual(json.loads(work(first, "retry")), {"replayed": 0})
                    self.assertEqual(before, self.pool_rows(pool))
                    self.assertEqual(json.loads(work(first, "share"))["job"], key.hex())
                proof = pool.block_proof(key)
                return rules.encode(dict(candidate, work=dict(anchor=rules.tip,
                                         proof=dict(kind=mode, work=proof.hex()))))

            with patch.object(rules_type, "seal", seal):
                result = execute(data, "r2_v2", folder / "node", faults=False)
            pool_rows = self.pool_rows(pool)
            self.assertEqual(len(pool_rows), 5)
            all_receipts = []
            for miner, worker in enumerate((first, second)):
                receipts = worker.rows()
                self.assertEqual(len(receipts), (2, 3)[miner])
                total = Fraction()
                for key, nonce, raw in receipts:
                    receipt = json.loads(raw)
                    self.assertEqual((key.hex(), nonce.hex(), miner), (receipt["job"], receipt["nonce"], receipt["miner"]))
                    self.assertEqual(receipt["winner"], bool(pool_rows[key, nonce, miner]))
                    weight = Fraction(1 << 256, int(receipt["share_target"], 16) + 1)
                    self.assertEqual(receipt["work"], list(map(str, weight.as_integer_ratio())))
                    total += weight
                self.assertEqual(total, pool.credited_work(miner))
                all_receipts.append(receipts)
            paths = [folder / "node" / f"replica{i}.db" for i in range(3)] + [folder / "node/rebuild/recovered.db"]
            logs = []
            for path in paths:
                with closing(Journal(path)) as journal:
                    logs.append((journal.records(), journal.balances()))
            self.assertEqual(logs, [logs[0]] * 4)
            self.assertEqual(len(logs[0][0]), 3)
            return all_receipts, pool_rows, logs[0], result["balances"]

    @staticmethod
    def pool_rows(pool):
        return {(job, nonce, miner): winner for job, nonce, miner, winner in
                pool.db.execute("SELECT job,nonce,miner,winner FROM shares")}

    def test_pending_before_send_and_receipt_validation(self):
        with TemporaryDirectory() as work, ExitStack() as stack:
            path = Path(work) / "worker.db"
            pool = stack.enter_context(closing(Pool(Path(work) / "pool.db")))
            job = Job(bytes(32), sha256(b"pending").digest(), (1 << 256)-1)
            key = pool.issue(job)
            target = job.target.to_bytes(32, "big").hex()
            assignment = dict(job=key.hex(), header=job.header().hex(), block_target=target,
                              share_target=target, lane=0, stride=2)

            def offline(address, op, miner, **fields):
                if op == "job":
                    return json.dumps(assignment).encode()
                with closing(sqlite3.connect(path)) as observer:
                    self.assertEqual(observer.execute("SELECT job,nonce,ack FROM finds").fetchone(),
                                     (key, bytes(8), None))
                raise ConnectionError("disconnected before pool received submission")

            with closing(Miner(path, 0, None)) as client, patch("q19_client.request", offline):
                with self.assertRaises(ConnectionError):
                    client.mine()

            with closing(Miner(path, 0, None)) as reopened:
                _, valid = pool.submit_receipt(key, 0, 0)
                wrong = json.loads(valid)
                wrong["work"] = ["2", "1"]
                with patch("q19_client.request", return_value=json.dumps(wrong).encode()):
                    with self.assertRaises(ValueError):
                        reopened.retry_pending()
                self.assertEqual(reopened.db.execute("SELECT ack FROM finds").fetchone(), (None,))
                with patch("q19_client.request", return_value=valid) as send:
                    self.assertEqual(reopened.retry_pending(), 1)
                    self.assertEqual(reopened.retry_pending(), 0)
                    send.assert_called_once_with(None, "submit", 0, job=key.hex(), nonce=0)
                self.assertEqual(reopened.db.execute("SELECT ack FROM finds").fetchone(), (valid,))

    def test_control_and_crash(self):
        for kind in ("share", "block"):
            with self.subTest(kind=kind), TemporaryDirectory() as control, TemporaryDirectory() as crash:
                self.assertEqual(self.run_case(Path(control), kind, False), self.run_case(Path(crash), kind, True))


def pool_server(path, ready, observed, unblock, crash):
    def before_ack(raw):
        if json.loads(raw)["miner"] == 0 and not unblock.is_set():
            observed.send(raw)
            if not unblock.wait(10):
                raise RuntimeError("test controller failed to release reply")
            return not crash
        return True
    serve(path, ready.send, before_ack)
