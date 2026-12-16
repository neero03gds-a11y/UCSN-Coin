"""Cross-check every credited nonce and posted block subsidy in both Q19 runs."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from q19_trial import mine, scenario
from q19_pool import Pool
from trial import decode, encode, identity
from work import Job, sha256d, verify
from system_address import work_profile
from checkpoint import Journal, recover
from ucsn_units import ATOMS

TRIAL = Path(__file__).with_name("q19_trial.py")


def stage(folder, count):
    subprocess.run([sys.executable, "-B", str(TRIAL), str(folder), str(count)],
                   check=True, timeout=90, stdout=subprocess.PIPE)


def ledger(path):
    with closing(Journal(path)) as journal:
        return journal.records(), journal.balances()


class PoolTrial(unittest.TestCase):
    def audit(self, folder, count):
        data = scenario()
        data["blocks"] = data["blocks"][:count]
        node = folder / "node"
        logs = [ledger(node / f"replica{i}.db") for i in range(3)]
        self.assertEqual(logs, [logs[0]] * 3)
        dest = folder / f"independent-rebuild-{count}"
        original = decode((node / "startup.json").read_bytes())
        recover([records for records, _ in logs[:2]], data, "r2_v2", dest, original=original)
        self.assertEqual(ledger(dest / "recovered.db"), logs[0])
        records, balances = logs[0]
        self.assertEqual(len(records), count)
        rules = work_profile(data, "r2_v2").Rules(identity(data, "r2_v2"), encode)
        keys, hashes, expected_shares = set(), set(), set()
        expected_balance = data["opening"][0][1]
        with closing(sqlite3.connect(folder / "pool.db")) as db:
            for h, root, raw in records:
                body = decode(raw)["body"]
                candidate = dict(body["payload"])
                envelope = candidate.pop("work")
                job = rules.job(candidate, rules.tip, rules.target)
                key = sha256(job.header()).digest()
                keys.add(key)
                hashes.add(candidate["h"])
                proof = bytes.fromhex(envelope["proof"]["work"])
                self.assertEqual(verify(job, proof), "valid")
                self.assertEqual(body["q17"]["blocks"], [dict(hash=candidate["h"], target=job.target)])
                self.assertFalse(body.get("siblings"))
                result = body["result"]
                self.assertEqual((candidate["root"], result["normal"]), (0, 50 * ATOMS))
                expected_balance += 50 * ATOMS + result["activity"][0] + result["remint"][0]
                rules.commit(body, root)

                # Reconstruct each assigned lane and its expected durable receipts.
                winner = (h-1) % 2
                for miner in (0, 1):
                    ordinary, solution = mine(job.header(), job.target, miner)
                    expected_shares.add((key, ordinary[0], miner, False))
                    if miner == winner:
                        self.assertEqual(proof, key + solution.to_bytes(8, "big"))
                        expected_shares.add((key, solution, miner, True))
                    if count == 3 and h == 2:
                        delayed = ordinary[1] if miner == winner else solution
                        expected_shares.add((key, delayed, miner, False))
            self.assertEqual(keys, {key for key, in db.execute("SELECT id FROM jobs")})
            actual = set()
            for key, raw, miner, winner, header, target, share_limit in db.execute(
                    "SELECT job,nonce,miner,winner,header,target,share_target FROM shares JOIN jobs ON job=id"):
                nonce = int.from_bytes(raw, "big")
                self.assertEqual(miner, nonce % 2)
                digest = sha256d(header + raw)
                self.assertLessEqual(digest, share_limit)
                if winner:
                    self.assertLessEqual(digest, target)
                actual.add((key, nonce, miner, bool(winner)))
        self.assertEqual(actual, expected_shares)
        self.assertEqual(len(hashes), count)
        self.assertEqual(balances[0], expected_balance)
        return logs[0], actual

    def test_two_workers_and_cold_restart(self):
        with TemporaryDirectory() as work:
            control, restarted = (Path(work) / case for case in ("continuous", "restart"))
            stage(control, 3)
            reference = self.audit(control, 3)
            stage(restarted, 2)
            _, prefix = self.audit(restarted, 2)
            self.assertEqual(len(prefix), 6)
            stage(restarted, 3)
            result = self.audit(restarted, 3)
            self.assertEqual(result, reference)
            self.assertTrue(prefix < result[1])
            self.assertEqual(len(result[1]), 11)
            self.assertEqual([sum(miner == i for _, _, miner, _ in result[1]) for i in (0, 1)], [6, 5])

    def test_simultaneous_receipts(self):
        job = Job(bytes(32), bytes(32), (1 << 256)-1)
        with TemporaryDirectory() as work:
            path = Path(work) / "pool.db"
            with closing(Pool(path)) as pool:
                key = pool.issue(job)
                self.assertEqual(pool.issue(job), key)
                self.assertEqual(pool.submit(key, 1, 0), "invalid")
                self.assertEqual(pool.submit(bytes(32), 0, 0), "invalid")
            barrier = Barrier(4)
            def send(nonce):
                with closing(Pool(path)) as pool:
                    barrier.wait(timeout=10)
                    return pool.submit(key, nonce, nonce)
            with ThreadPoolExecutor(max_workers=4) as threads:
                self.assertCountEqual(threads.map(send, (0, 0, 1, 1)), ["block", "share", "duplicate", "duplicate"])
            with closing(Pool(path)) as pool:
                self.assertEqual(verify(job, pool.block_proof(key)), "valid")
                self.assertEqual(pool.db.execute("SELECT count(*),sum(winner) FROM shares").fetchone(), (2, 1))
