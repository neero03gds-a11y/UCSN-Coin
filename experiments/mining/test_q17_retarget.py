"""Validate the v2 work targets on every voter, cold starts, and an independent journal rebuild."""
from contextlib import ExitStack, closing
from dataclasses import replace
from decimal import Decimal, localcontext
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q18_peer_order import LAB, decode, encode, execute
from checkpoint import CheckpointReplay, Journal, recover
from h3_transfer_proofs import payment_network
from system_address import identity
sys.path.insert(0, str(LAB.parents[2]))
from experiments.mining import auxpow, q17_work


CLI = LAB.parents[2] / "ucsn.py"


def workload(pause):
    data = decode((LAB / "scenario.json").read_bytes())
    data.update(time_unit="ms", work_profile=q17_work.PROFILE)
    returning = 2500 + pause * 1000
    times = (1000, 2000, 2500, 30000, returning, returning+1000, returning+1500, returning+3000)
    data["blocks"] = [dict(miner=i % 3, clock=[t-1, t, t+1], work_mode=("direct", "aux")[i % 2],
                           payments=[] if i == 3 else [[i, 0, 1, 1000, 50]]) for i, t in enumerate(times)]
    return data


def cli(*args):
    return decode(subprocess.check_output([sys.executable, "-B", str(CLI), *map(str, args)], timeout=90))


def input_file(folder, data):
    path = folder / "input.json"
    path.write_bytes(encode(data))
    return path


def rows(path):
    with closing(Journal(path)) as journal:
        return journal.records()


def oracle(error):
    # Independent high-precision reference for the lab's discrete exponent.
    with localcontext() as ctx:
        ctx.prec = 200
        exponent = Decimal(error * 256 // 8000) / 256
        return min((1 << 256)-1, max(1, int(Decimal((1 << 244)-1) * Decimal(2)**exponent)))


def cut_during_return(path, cut):
    commit = Journal.commit
    completed = 0

    def stop(journal, record, snapshot, *args, **kwargs):
        nonlocal completed
        if record["body"]["height"] == 5:
            if completed == cut:
                os._exit(73)
            completed += 1
        return commit(journal, record, snapshot, *args, **kwargs)

    with patch.object(Journal, "commit", stop):
        execute(workload(64), "r2_v2", path, faults=False)
    raise RuntimeError("expected the return checkpoint to interrupt this process")


class Retarget(unittest.TestCase):
    def check_run(self, data, folder, *, check_work=False):
        out = folder / "run"
        logs = [rows(out / f"replica{i}.db") for i in range(3)]
        recovered = folder / "from-two"
        summary = recover(logs[:2], data, "r2_v2", recovered)
        logs.append(rows(recovered / "recovered.db"))
        self.assertTrue(all(log == logs[0] for log in logs))
        self.assertEqual(len(logs[0]), len(data["blocks"]))
        self.assertEqual(summary["checkpoint"], logs[0][-1][1])
        for i, log in enumerate(logs):
            last, error, count = None, 0, 0
            with ExitStack() as stack:
                stack.enter_context(payment_network(identity(data, "r2_v2")))
                replay = CheckpointReplay(data, "r2_v2", folder / f"check{i}.db", stack)
                rules = replay.peer.work_rules
                for h, row in enumerate(log, 1):
                    body = decode(row[2])["body"]
                    now = sorted(data["blocks"][h-1]["clock"])[1]
                    members = body["q17"]["blocks"]
                    if body["payload"]:
                        candidate = dict(body["payload"])
                        work = candidate.pop("work")
                        target = oracle(error)
                        self.assertEqual(members, [dict(hash=candidate["h"], target=target)])
                        self.assertEqual(rules.expected(candidate, work), target)
                        self.assertTrue(rules.check(candidate, work))
                        if check_work:
                            # A valid proof for a different job target must not verify here.
                            wrong = replace(rules.job(candidate, rules.tip, target), target=target+1)
                            other = dict(work, proof=auxpow.solve(wrong, data["blocks"][h-1]["work_mode"]))
                            self.assertFalse(rules.check(candidate, other))
                        if last is not None:
                            error += min(now-last, 8000)-1000
                        last = now
                        count += 1
                    else:
                        self.assertEqual(members, [])
                    replay.check_record(h, row)
                    self.assertEqual((rules.last_ms, rules.error_ms, rules.target), (last, error, oracle(error)))
                    self.assertEqual(body["q17"]["next_target"], rules.target)
            self.assertEqual(count, sum(bool(b["payments"]) for b in data["blocks"]))
        return logs[0]

    def test_continuous_mining(self):
        data = workload(64)
        blocks = []
        time_ms = 0
        for index, interval in enumerate((1000, 750, 1500, 500, 1250, 1000) * 4):
            time_ms += interval
            blocks.append(dict(miner=index % 3, clock=[time_ms-1, time_ms, time_ms+1],
                               work_mode=("aux", "direct")[index % 2],
                               payments=[[index, 0, 1, 1000, 50]]))
        data["blocks"] = blocks
        with TemporaryDirectory() as work:
            folder = Path(work)
            cli("run", "--v2", "--clean", "--scenario", input_file(folder, data), "--out", folder / "run")
            self.check_run(data, folder)

    def test_return_and_restart(self):
        for pause in (64, 256):
            with self.subTest(pause=pause), TemporaryDirectory() as work:
                root = Path(work)
                data = workload(pause)
                expected = None
                for prefix in (8, 4, 5):
                    folder = root / str(prefix)
                    folder.mkdir()
                    out = folder / "run"
                    first = dict(data, blocks=data["blocks"][:prefix])
                    cli("run", "--v2", "--clean", "--scenario", input_file(folder, first), "--out", out)
                    if prefix < 8:
                        self.assertEqual(cli("resume", out)["actions"], ["verified"] * prefix)
                        cli("run", "--scenario", input_file(folder, data), "--out", out)
                    log = self.check_run(data, folder, check_work=(prefix == 8))
                    if expected is None:
                        expected = log
                    self.assertEqual(log, expected)

    def test_interrupted_return_vote(self):
        data = workload(64)
        with TemporaryDirectory() as work:
            root = Path(work)
            control = root / "control"
            execute(data, "r2_v2", control, faults=False)
            reference = rows(control / "replica0.db")
            for cut, action in ((0, "revoted"), (2, "adopted")):
                with self.subTest(committed=cut):
                    folder = root / str(cut)
                    folder.mkdir()
                    out = folder / "run"
                    proc = subprocess.run([sys.executable, "-B", __file__, "--cut", str(out), str(cut)],
                                          timeout=90)
                    self.assertEqual(proc.returncode, 73)
                    self.assertEqual([len(rows(out / f"replica{i}.db")) for i in range(3)],
                                     [5 if i < cut else 4 for i in range(3)])
                    self.assertEqual(cli("resume", out)["actions"][-1], action)
                    cli("run", "--out", out)
                    self.assertEqual(self.check_run(data, folder), reference)

    def test_sibling_work(self):
        from q18_late_blocks import trial
        for early in (0, 32):
            with self.subTest(early=early):
                result = trial(early, 2, fresh_payment=False, work_profile=q17_work.PROFILE)
                first, second = result["q17"]
                self.assertEqual([len(s["blocks"]) for s in (first, second)],
                                 [2, 0] if early else [1, 1])
                self.assertEqual([b["target"] for s in (first, second) for b in s["blocks"]],
                                 [oracle(0)] * 2)
                error = -1000 if early else 7000
                self.assertEqual(second["error_ms"], error)
                self.assertEqual(second["next_target"], oracle(error))

    def test_exact_rounding_and_limits(self):
        for error in (-10**15, -8000, -32, -31, -1, 0, 1, 31, 32, 500, 6999, 8000, 96000, 104000, 10**15):
            with self.subTest(error=error):
                expected = 1 if error < -10**12 else (1 << 256)-1 if error > 10**12 else oracle(error)
                self.assertEqual(q17_work.target_at(error), expected)

    def test_profile_separation(self):
        data = workload(64)
        manifest = identity(data, "r2_v2")
        self.assertNotEqual(manifest, identity(dict(data, work_profile=auxpow.PROFILE), "r2_v2"))
        for variant in ("r2_v1", "dag2"):
            with TemporaryDirectory() as work:
                out = Path(work) / "run"
                with self.assertRaises(ValueError):
                    execute(data, variant, out)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cut":
        cut_during_return(Path(sys.argv[2]), int(sys.argv[3]))
    else:
        unittest.main()
