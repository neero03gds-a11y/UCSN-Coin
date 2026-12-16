"""Drop a committed share acknowledgement over TCP and reconnect after a real v2 retarget."""
from contextlib import ExitStack, closing
from fractions import Fraction
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q19_link import serve
from q19_pool import Pool
from q19_trial import scenario
from system_address import work_profile
from trial import execute
from work import Job, sha256d


def child_server(path, pipe, drop):
    def deliver(raw):
        nonlocal drop
        if drop is not None and json.loads(raw)["winner"] == drop:
            drop = None
            pipe.send(raw)   # Observer sees the original bytes. Miner sees EOF.
            return False
        return True
    serve(path, pipe.send, deliver)


def start_server(stack, path, *, drop):
    ctx = get_context("spawn")
    reader, writer = ctx.Pipe(duplex=False)
    stack.callback(reader.close)
    proc = ctx.Process(target=child_server, args=(path, writer, drop))
    proc.start()
    writer.close()
    def stop():
        if proc.is_alive():
            proc.terminate()
        proc.join(5)
        if proc.is_alive():
            proc.kill()
            proc.join(5)
    stack.callback(stop)
    if not reader.poll(10):
        raise RuntimeError("pool listener did not start")
    return reader.recv(), reader, stop


def request(address, op, miner, **fields):
    with socket.create_connection(address, timeout=5) as conn, conn.makefile("rb") as stream:
        conn.sendall(json.dumps(dict(op=op, miner=miner, **fields)).encode() + b"\n")
        return stream.readline()


def solutions(assignment):
    header = bytes.fromhex(assignment["header"])
    block = int(assignment["block_target"], 16)
    share = int(assignment["share_target"], 16)
    ordinary = winning = None
    for nonce in range(assignment["lane"], 1 << 20, assignment["stride"]):
        value = int.from_bytes(sha256d(header + nonce.to_bytes(8, "big")), "big")
        if value <= block:
            winning = nonce
        elif value <= share:
            ordinary = nonce
        if ordinary is not None and winning is not None:
            return ordinary, winning
    raise RuntimeError("lab search exhausted")


class ReceiptLink(unittest.TestCase):
    def run_pair(self, folder, first_miner, cold, lost_winner):
        data = scenario()
        if not lost_winner:
            for block, tick in zip(data["blocks"][1:], (1500, 2500), strict=True):
                block["clock"] = [tick-1, tick, tick+1]
        rules_type = work_profile(data, "r2_v2").Rules
        original_seal = rules_type.seal
        path = folder / "pool.db"
        with ExitStack() as stack:
            pool = stack.enter_context(closing(Pool(path)))
            address, monitor, stop = start_server(stack, path, drop=lost_winner)
            saved = {}

            def seal(rules, candidate, mode):
                nonlocal address
                tx, = candidate["tx"]
                if tx == 0:
                    return original_seal(rules, candidate, mode)  # Establish the Q17 clock.
                first = tx == 3
                hard = first == lost_winner
                job = rules.job(candidate, rules.tip, rules.target)
                limit = (1 << (247 if hard else 248)) - 1
                key = pool.issue(job, share_limit=limit)
                if cold and not first:
                    address, _, _ = start_server(stack, path, drop=None)
                assignments = [json.loads(request(address, "job", i)) for i in (0, 1)]
                for i, assignment in enumerate(assignments):
                    self.assertEqual((assignment["job"], assignment["header"], assignment["lane"], assignment["stride"]),
                                     (key.hex(), job.header().hex(), i, 2))
                    self.assertEqual((int(assignment["block_target"], 16), int(assignment["share_target"], 16)),
                                     (job.target, limit))

                if not first:
                    if lost_winner:
                        self.assertGreater(job.target, saved["target"])
                    else:
                        self.assertLess(job.target, saved["target"])
                    self.assertNotEqual(key.hex(), saved["submission"]["job"])
                    for _ in range(2):
                        retry = request(address, "submit", first_miner, **saved["submission"])
                        self.assertEqual(retry, saved["original"])
                        fields = json.loads(retry)
                        self.assertEqual((fields["job"], fields["miner"], int(fields["nonce"], 16)),
                                         (saved["submission"]["job"], first_miner, saved["submission"]["nonce"]))
                        self.assertEqual((int(fields["block_target"], 16), int(fields["share_target"], 16),
                                          fields["work"], fields["winner"]),
                                         (saved["target"], saved["limit"], saved["weight"], lost_winner))
                    self.assertEqual(pool.db.execute("SELECT COUNT(*) FROM shares").fetchone(),
                                     (1 if lost_winner else 2,))
                    self.assertEqual(pool.credited_work(first_miner), 512)

                miner = first_miner if first else 1 - first_miner
                ordinary, winner = solutions(assignments[miner])
                weight = ["512" if hard else "256", "1"]
                for nonce in ([winner] if hard else [winner, ordinary]):
                    submission = dict(job=key.hex(), nonce=nonce)
                    ack = request(address, "submit", miner, **submission)
                    if first and (nonce == winner) == lost_winner:
                        self.assertEqual(ack, b"")
                        self.assertTrue(monitor.poll(5))
                        saved.update(submission=submission, original=monitor.recv() + b"\n",
                                     target=job.target, limit=limit, weight=weight)
                    else:
                        self.assertEqual(ack, request(address, "submit", miner, **submission))
                        fields = json.loads(ack)
                        self.assertEqual((fields["miner"], fields["work"], fields["winner"]),
                                         (miner, weight, nonce == winner))
                if first:
                    self.assertEqual(pool.credited_work(miner), 512)
                    if cold:
                        stop()
                proof = pool.block_proof(key)
                self.assertEqual(proof, sha256(job.header()).digest() + winner.to_bytes(8, "big"))
                return rules.encode(dict(candidate, work=dict(anchor=rules.tip,
                                         proof=dict(kind="direct", work=proof.hex()))))

            with patch.object(rules_type, "seal", seal):
                result = execute(data, "r2_v2", folder / "node", faults=False)
            self.assertEqual([pool.credited_work(i) for i in (0, 1)], [512, 512])
            counts = dict(pool.db.execute("SELECT miner,COUNT(*) FROM shares GROUP BY miner"))
            hard_miner = first_miner if lost_winner else 1-first_miner
            self.assertEqual(counts, {hard_miner: 1, 1-hard_miner: 2})
            return result["replay"]["checkpoint"], saved["original"]

    def test_disconnect_and_retarget(self):
        for miner in (0, 1):
            for winner in (False, True):
                with self.subTest(miner=miner, lost_winner=winner), TemporaryDirectory() as work:
                    live = self.run_pair(Path(work), miner, cold=False, lost_winner=winner)
                    with TemporaryDirectory() as restarted:
                        self.assertEqual(self.run_pair(Path(restarted), miner, cold=True, lost_winner=winner), live)

    def test_existing_share_and_fractional_credit(self):
        # The old schema already retained all immutable fields required by a v1 receipt.
        with TemporaryDirectory() as work:
            path = Path(work) / "pool.db"
            job = Job(bytes(32), bytes(32), 1 << 248)
            with closing(Pool(path)) as pool:
                key = pool.issue(job)
                nonce = solutions(dict(header=job.header().hex(), block_target=hex(job.target),
                                       share_target=hex(job.target * 16), lane=0, stride=2))[0]
                with pool.db:
                    pool.db.execute("INSERT INTO shares VALUES(?,?,0,0)", (key, nonce.to_bytes(8, "big")))
            with closing(Pool(path)) as reopened:
                with self.assertRaises(ValueError):
                    reopened.issue(job, share_limit=job.target)
                status, raw = reopened.submit_receipt(key, 0, nonce)
                self.assertEqual(status, "duplicate")
                weight = Fraction(1 << 256, job.target * 16 + 1)
                self.assertEqual(json.loads(raw)["work"], [str(weight.numerator), str(weight.denominator)])
                self.assertEqual(reopened.credited_work(0), weight)
