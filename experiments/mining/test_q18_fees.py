"""v2 fee postings through quorum, duplicate intake, checkpoint expiry and cold restart."""
from contextlib import ExitStack, closing
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q18_order_clock import trial
from q18_peer_order import LAB, LocalBlocks, Rules, candidate, decode, encode, execute, identity, initial_blocks
from checkpoint import Journal, recover
from network import SEED
from resume import verify_tip


CLI = LAB.parents[2] / "ucsn.py"


def launch(*args):
    return decode(subprocess.check_output([sys.executable, "-B", str(CLI), *map(str, args)], timeout=90))


def read_ledger(out):
    states = []
    for i in range(3):
        with closing(Journal(out / f"replica{i}.db")) as journal:
            states.append((journal.records(), journal.balances()))
            assert journal.pending() is None
    assert states[0] == states[1] == states[2]
    return states[0]


def scenario():
    data = decode((LAB / "scenario.json").read_bytes())
    data["work_profile"] = "s04-dual-v1"
    data["blocks"] = data["blocks"][:3]
    for block in data["blocks"]:
        block.update(miner=0, payments=[], work_mode="direct")
    # Sender pays 1000 to the recipient, 5 to the community and 5 in operating fees.
    data["blocks"][0]["payments"] = [[0, 2, 0, 1000, 50, 5]]
    return data


def vote_store(out, data, primary, *, duplicate):
    """Submit to one actual voter. The other voters must fetch the sibling themselves."""
    with ExitStack() as stack:
        _, replays = verify_tip(out, data, stack)
        rules = Rules(identity(data, "r2_v2"), encode)
        genesis = initial_blocks("3D")
        sibling = candidate(primary, primary, 1, primary["k"], primary["tick"], rules, genesis, "aux")
        peer = stack.enter_context(closing(LocalBlocks(out / "voters/blocks0.sqlite", "r2", SEED,
                genesis, runtime=replays[0].runtime, parallel_blocks=True)))
        peer.work_rules = rules
        assert peer.accept(sibling) == ("duplicate" if duplicate else "accepted")
        assert peer.accept(sibling) == "duplicate"
        return decode(sibling)["h"]


class MinerFeeSplit(unittest.TestCase):
    def test_same_checkpoint(self):
        for operations in (1, 4, 5):
            with self.subTest(operations=operations):
                roots = {trial(0, count, operations=operations)["root"] for count in (0, 32, 64)}
                self.assertEqual(len(roots), 1)

    def test_rejected_operating_fee(self):
        data = scenario()
        data["blocks"] = data["blocks"][:1]
        data["opening"][2][1] = 1005  # Sufficient for T + J only.
        with TemporaryDirectory() as work:
            result = execute(data, "r2_v2", Path(work) / "run", faults=False)
            event, = result["results"]
            self.assertFalse(event["published"])
            self.assertEqual((event["charged"], event["net"]), (0, {}))
            self.assertNotIn("operations_payouts", event)
            self.assertEqual(result["balances"], [v for _, v in data["opening"]])

    def test_interrupted_sibling_payment(self):
        data = scenario()
        data["blocks"] = data["blocks"][:2]
        prefix = dict(data, blocks=data["blocks"][:1])
        with TemporaryDirectory() as work:
            for case in ("control", "interrupted"):
                out = Path(work) / case
                execute(prefix, "r2_v2", out, faults=False)
                first, _ = read_ledger(out)
                primary = decode(first[0][2])["body"]["payload"]
                vote_store(out, prefix, primary, duplicate=False)
                if case == "control":
                    execute(data, "r2_v2", out, faults=False)
                    reference = read_ledger(out)
                    continue
                commit = Journal.commit
                calls = 0

                def interrupt_third(journal, record, snapshot, fail=False, **kwargs):
                    nonlocal calls
                    if record["body"]["height"] == 2:
                        calls += 1
                    return commit(journal, record, snapshot, fail=fail or calls == 3, **kwargs)

                with patch.object(Journal, "commit", interrupt_third), self.assertRaises(InterruptedError):
                    execute(data, "r2_v2", out, faults=False)
                with closing(Journal(out / "replica2.db")) as journal:
                    self.assertEqual(journal.records(), first)
                self.assertEqual(launch("resume", out)["actions"][-1], "adopted")
                self.assertEqual(read_ledger(out), reference)
                self.assertEqual(launch("resume", out)["actions"], ["verified", "verified"])
                self.assertEqual(read_ledger(out), reference)

    def test_next_checkpoint_and_expiry(self):
        for delay in (1, 2):
            with self.subTest(delay=delay), TemporaryDirectory() as work:
                root = Path(work)
                out = root / "run"
                inputs = root / "input.json"
                full = scenario()
                prefix = dict(full, blocks=full["blocks"][:1])
                inputs.write_bytes(encode(prefix))
                launch("run", "--v2", "--clean", "--out", out, "--scenario", inputs)
                initial_log, balances = read_ledger(out)
                primary = decode(initial_log[0][2])["body"]["payload"]
                event = decode(initial_log[0][2])["body"]["result"]
                self.assertEqual(event["operations_charged"], 5)
                self.assertEqual(event["charged"], 5)
                self.assertEqual(event["operations_reserved"], 2)
                self.assertEqual(event["operations_payouts"], [
                    dict(tx=0, block=primary["h"], miner=0, amount=3, reason="first")])
                self.assertEqual(event["net"], {"0": 1000, "2": -1010})
                expected = [amount for _, amount in full["opening"]]
                expected[2] -= 1010
                expected[0] += 1000 + event["normal"] + event["activity"][0] + event["remint"][0] + 3
                self.assertEqual(balances, expected)

                for height in (2, 3):
                    if height == delay + 1:
                        sibling_hash = vote_store(out, prefix, primary, duplicate=False)
                    prefix = dict(full, blocks=full["blocks"][:height])
                    inputs.write_bytes(encode(prefix))
                    self.assertEqual(launch("run", "--out", out, "--scenario", inputs)["actions"][-1], "appended")
                    log, balances = read_ledger(out)
                    self.assertEqual(log[:1], initial_log)
                    event = decode(log[-1][2])["body"]["result"]
                    self.assertEqual(event["net"], {})
                    self.assertEqual(event["charged"], 0)
                    if height == 2:
                        miner = 1 if delay == 1 else 0
                        self.assertEqual(event["operations_payouts"], [dict(tx=0,
                            block=sibling_hash if delay == 1 else primary["h"], miner=miner, amount=2,
                            reason="sibling" if delay == 1 else "release")])
                        self.assertEqual((event["operations_reserved"], event["operations_charged"]), (0, 0))
                        expected[miner] += 2
                    else:
                        self.assertNotIn("operations_payouts", event)
                    if height == delay + 1:
                        expected[1] += event["normal"] + event["activity"][0] + event["remint"][0]
                        self.assertGreater(event["normal"], 0)
                        vote_store(out, prefix, primary, duplicate=True)
                    else:
                        self.assertFalse(event["published"])
                    self.assertEqual(balances, expected)
                launch("resume", out)
                self.assertEqual(read_ledger(out), (log, expected))
                logs = []
                for i in (0, 1):
                    with closing(Journal(out / f"replica{i}.db")) as journal:
                        logs.append(journal.records())
                recovered = root / "replay"
                recover(logs, full, "r2_v2", recovered, original=dict(full, blocks=full["blocks"][:1]))
                with closing(Journal(recovered / "recovered.db")) as journal:
                    self.assertEqual((journal.records(), journal.balances()), (log, expected))


if __name__ == "__main__":
    unittest.main()
