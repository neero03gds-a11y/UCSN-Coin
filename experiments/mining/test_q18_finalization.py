"""Opposite receiver orders through the v2 quorum, financial journal and recovery."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from q18_peer_order import LAB, LocalBlocks, Rules, candidate, decode, encode, execute, identity, initial_blocks
from checkpoint import Journal
from ucsn_units import ATOMS


class FinalizedSiblings(unittest.TestCase):
    def test_payment_after_cold_start(self):
        from q18_next_payment import main
        self.assertTrue(main())

    def test_cold_start(self):
        from q18_cold_start import trial
        with TemporaryDirectory() as work:
            folder = Path(work)
            expected = trial(None, folder / "reference")
            for cut in ("before_vote", "after_quorum"):
                with self.subTest(cut=cut):
                    self.assertEqual(trial(cut, folder / cut), expected)

    def test_reconnect_resumes_both_rounds(self):
        from q18_voter_reconnect import trial
        control = trial(0)["recovered_root"]
        for cut in (1, 2):
            with self.subTest(exchange=cut):
                result = trial(cut, lost_exchanges=3)
                self.assertEqual(result["recovered_root"], control)
                self.assertEqual(result["automatic_retries"], 3)

    def test_pending_list_survives_reopen(self):
        context = ["parent", 1, "primary"]
        local = [(80, "b")]
        union = [(80, "a"), (80, "b")]
        with TemporaryDirectory() as work:
            path = Path(work) / "replica.db"
            with closing(Journal(path)) as j:
                self.assertEqual(j.prepare_list(context, "batch", local), local)
            with closing(Journal(path)) as j:
                self.assertEqual(j.prepare_list(context, "batch", union), local)
                j.prepare_revote(context, union)
            with closing(Journal(path)) as j:
                self.assertEqual(j.pending()["agreed"], [list(k) for k in union])
                with self.assertRaises(ValueError):
                    j.prepare_list(context, "different batch", [])
                with self.assertRaises(ValueError):
                    j.prepare_revote(context, local)
                self.assertEqual(j.pending()["agreed"], [list(k) for k in union])

    def test_late_rewards_and_split_vote(self):
        from q18_late_blocks import trial
        for early, fresh in ((0, True), (32, True), (0, False), (32, False)):
            with self.subTest(early=early, fresh_payment=fresh):
                trial(early, 2, fresh_payment=fresh)

    def test_three_arrival_orders(self):
        scenario = decode((LAB / "scenario.json").read_bytes())
        scenario["blocks"] = scenario["blocks"][:1]
        scenario["opening"][2][1] = 20 * ATOMS
        scenario["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
        scenario["work_profile"] = "s04-dual-v1"
        genesis = initial_blocks("3D")
        rules = Rules(identity(scenario, "r2_v2"), encode)
        accept = LocalBlocks.accept
        roots = set()
        for case in ("AB", "mixed", "BA"):
            counts = Counter()
            envelopes = {}

            def deliver(peer, raw):
                path = Path(peer.path)
                block = decode(raw)
                if (path.suffix != ".sqlite" or block.get("root") != 0 or block.get("tx") != [0]
                        or peer.raw(block["k"]) is not None or not isinstance(peer.check(raw), dict)):
                    return accept(peer, raw)
                if not envelopes:
                    envelopes[0] = raw
                    envelopes[1] = candidate(block, block, 1, block["k"], block["tick"], rules, genesis, "aux")
                receiver = int(path.stem.removeprefix("blocks"))
                reverse = case == "BA" or (case == "mixed" and receiver % 2)
                order = (1, 0) if reverse else (0, 1)
                for miner in order:
                    self.assertEqual(accept(peer, envelopes[miner]), "accepted")
                self.assertEqual(accept(peer, envelopes[1]), "duplicate")
                counts[order] += 1
                return "accepted"

            with self.subTest(case=case), TemporaryDirectory() as work, patch.object(LocalBlocks, "accept", deliver):
                out = Path(work) / "run"
                result = execute(scenario, "r2_v2", out, faults=False)
                self.assertEqual(counts[(0, 1)], {"AB": 64, "mixed": 32, "BA": 0}[case])
                self.assertEqual(sum(counts.values()), 64)
                roots.add(result["replay"]["checkpoint"])
                fee = ATOMS // 20
                by_hash = {decode(raw)["h"]: miner for miner, raw in envelopes.items()}
                for path in [*(out / f"replica{i}.db" for i in range(3)), out / "rebuild/recovered.db"]:
                    with closing(Journal(path)) as journal:
                        (_, _, raw), = journal.records()
                        body = decode(raw)["body"]
                        blocks = [body["payload"], *body["siblings"]]
                        self.assertEqual({b["h"]: b["root"] for b in blocks}, by_hash)
                        event = body["result"]
                        self.assertEqual((event["height"], event["charged"], event["net"]),
                                         (2, fee, {"0": 10 * ATOMS, "2": -(10 * ATOMS + fee)}))
                        amounts = [entry[1] for entry in scenario["opening"]]
                        amounts[0] += 10 * ATOMS
                        amounts[2] -= 10 * ATOMS + fee
                        self.assertEqual(len(event["block_rewards"]), 2)
                        self.assertEqual({r["hash"]: r["miner"] for r in event["block_rewards"]}, by_hash)
                        for reward in event["block_rewards"]:
                            self.assertEqual(reward["normal"], 50 * ATOMS)
                            amounts[reward["miner"]] += reward["normal"] + reward["activity"] + reward["remint"]
                        self.assertEqual(journal.balances(), amounts)
                with closing(sqlite3.connect(out / "rebuild/blocks.db")) as db:
                    self.assertEqual(dict(db.execute("SELECT h,body FROM blocks WHERE k=?", (len(genesis),))),
                                     {decode(raw)["h"]: raw for raw in envelopes.values()})
                    self.assertEqual(db.execute("SELECT j FROM first_payment").fetchall(), [(0,)])
        self.assertEqual(len(roots), 1)


if __name__ == "__main__":
    unittest.main()
