"""Measure delivery around the first checkpoint and reopen the resulting stores.

Run with Python from the repository root: python experiments/mining/q18_late_blocks.py
The hooks schedule Bela's already mined envelope and keep the peer files that
the lab normally deletes. Votes, checkpoint validation and accounting are unchanged.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from q18_peer_order import LAB, Rules, candidate, decode, encode, execute, identity
from checkpoint import Journal, recover
import checkpoint_lists
from network import Protocol
from h3_i3b3_serialized_stage import SerializedLedger
from h3_i3b3_local_blocks import LocalBlocks
from ucsn_units import ATOMS


def trial(early, epochs, *, fresh_payment=True, work_profile="s04-dual-v1"):
    scenario = decode((LAB / "scenario.json").read_bytes())
    scenario["blocks"] = scenario["blocks"][:epochs]
    scenario["work_profile"] = work_profile
    scenario["opening"][2][1] = 20 * ATOMS
    scenario["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    if epochs == 2:
        # A fresh transaction gives the next checkpoint an ordinary, valid publication.
        scenario["blocks"][1].update(payments=[[3, 0, 1, ATOMS, 50]] if fresh_payment else [], miner=0, work_mode="direct")
    publish, commit, close = Protocol.publish, Journal.commit, SerializedLedger.close
    rounds = {}
    list_vote = checkpoint_lists.list_vote
    blocks = {}
    delivered = set()
    first_commits = 0
    reopened = []

    def deliver(numbers):
        for i in numbers:
            if i not in delivered:
                status = ledger.peers[i].accept(blocks[1])
                assert status in ("accepted", "duplicate")
                delivered.add(i)

    def publication(protocol, producer, outcomes):
        nonlocal ledger
        primary = publish(protocol, producer, outcomes)
        if not blocks:
            ledger = protocol.blocks
            blocks[0] = encode(primary)
            blocks[1] = candidate(primary, primary, 1, primary["k"], primary["tick"],
                                  ledger.peers[0].work_rules, ledger.genesis, "aux")
            if early:
                deliver(range(0, 64, 2))
        return primary

    def vote(i, context, number, keys):
        if context[1] == 1:
            assert len(delivered) == early
            rounds.setdefault(number, {})[i] = tuple(keys)
        return list_vote(i, context, number, keys)

    def append(journal, record, snapshot, fail=False):
        nonlocal first_commits
        if record["body"]["height"] != 1 or len(delivered) == 64:
            return commit(journal, record, snapshot, fail)
        root = commit(journal, record, snapshot, fail)
        first_commits += 1
        if first_commits == 3:
            deliver(range(64))
        return root

    def shutdown(instance):
        close(instance)
        for peer in instance.peers:
            with closing(LocalBlocks(peer.path, peer.mode, peer.seed, instance.genesis,
                                     runtime=peer.runtime, parallel_blocks=True)) as fresh:
                for raw in blocks.values():
                    b = decode(raw)
                    assert fresh.raw(b["k"], b["h"]) == raw
                assert fresh.db.execute("SELECT COUNT(*) FROM first_payment WHERE j=0").fetchone() == (1,)
                reopened.append(fresh.path)

    ledger = None
    with TemporaryDirectory() as work:
        out = Path(work) / "run"
        with patch.object(Protocol, "publish", publication), patch.object(checkpoint_lists, "list_vote", vote), \
                patch.object(Journal, "commit", append), \
                patch.object(SerializedLedger, "close", shutdown):
            summary = execute(scenario, "r2_v2", out, faults=False)
        assert len(delivered) == len(set(reopened)) == 64
        logs = []
        balances = []
        for i in range(3):
            with closing(Journal(out / f"replica{i}.db")) as journal:
                logs.append(journal.records())
                balances.append(journal.balances())
        assert logs[0] == logs[1] == logs[2] and balances[0] == balances[1] == balances[2]
        replay = Path(work) / "independent-replay"
        recover(logs[:2], scenario, "r2_v2", replay)
        with closing(Journal(replay / "recovered.db")) as journal:
            assert journal.records() == logs[0] and journal.balances() == balances[0]
        bodies = [decode(raw)["body"] for _, _, raw in logs[0]]
        with closing(sqlite3.connect(replay / "blocks.db")) as db:
            rebuilt = [m for m, raw in blocks.items() if db.execute(
                "SELECT body FROM blocks WHERE h=?", (decode(raw)["h"],)).fetchone() == (raw,)]
            credits, = db.execute("SELECT COUNT(*) FROM first_payment WHERE j=0").fetchone()
        outcomes = [b["result"] for b in bodies]
        assert len(bodies) == epochs
        assert credits == 1 and len(balances[0]) == len(scenario["opening"])
        rewards = {}
        rewarded_at = {}
        expected_balances = [entry[1] for entry in scenario["opening"]]
        for body in bodies:
            result = body["result"]
            members = ([body["payload"]] if body["payload"] else []) + body.get("siblings", [])
            entries = result.get("block_rewards")
            if not members:
                assert result["published"] is False and result["normal"] == 0
                assert result["activity"] == result["remint"] == [0, 0]
                assert entries is None
                continue
            if entries is None:
                assert len(members) == 1
                member, = members
                entries = [dict(hash=member["h"], miner=member["root"], normal=result["normal"],
                                activity=result["activity"][0], remint=result["remint"][0])]
            for entry in entries:
                assert entry["hash"] not in rewards
                rewarded_at[entry["hash"]] = body["height"]
                rewards[entry["hash"]] = (entry["miner"], entry["normal"])
                expected_balances[entry["miner"]] += entry["normal"] + entry["activity"] + entry["remint"]
        fee = ATOMS // 20
        assert outcomes[0]["net"] == {"0": 10*ATOMS, "2": -(10*ATOMS+fee)}
        expected_balances[0] += 10*ATOMS
        expected_balances[2] -= 10*ATOMS + fee
        assert outcomes[0]["charged"] == fee
        if epochs == 2:
            later_fee = ATOMS // 200 if fresh_payment else 0
            assert outcomes[1]["charged"] == later_fee
            assert outcomes[1]["net"] == ({"0": -(ATOMS+later_fee), "1": ATOMS} if fresh_payment else {})
            if fresh_payment:
                expected_balances[0] -= ATOMS + later_fee
                expected_balances[1] += ATOMS
        assert expected_balances == balances[0]
        expected_miners = [0, 1] if (early or epochs == 2) else [0]
        assert rebuilt == expected_miners
        for miner in expected_miners:
            assert rewards[decode(blocks[miner])["h"]] == (miner, 50*ATOMS)
        assert rewarded_at[decode(blocks[0])["h"]] == 1
        if 1 in rebuilt:
            assert rewarded_at[decode(blocks[1])["h"]] == (1 if early else 2)
        assert len(rewards) == len(expected_miners) + int(epochs == 2 and fresh_payment)
        groups = [[len(set(votes.values())), len(votes)] for _, votes in sorted(rounds.items())]
        assert groups == ([[2, 3], [1, 3]] if early else [[1, 3]])
        assert summary["metrics"].get("checkpoint_list_revotes", 0) == int(bool(early))
        work_changes = {"q17": [b["q17"] for b in bodies]} if "q17" in bodies[0] else {}
        return dict(**work_changes, early=early, epochs=epochs, fresh_payment=fresh_payment,
                    distinct_lists_and_votes=groups,
                    sibling_reward_checkpoint={m: rewarded_at[decode(blocks[m])["h"]] for m in rebuilt},
                    peers_with_both_after_reopen=len(reopened), committed=len(bodies),
                    rebuilt_producers=rebuilt, rebuilt_payment_count=credits,
                    fees_atoms=[r["charged"] for r in outcomes], net=[r["net"] for r in outcomes],
                    normal_atoms=[r["normal"] for r in outcomes], reopened_balances_atoms=balances[0])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("The lab requires assertions enabled")
    for early, epochs in ((0, 1), (0, 2), (32, 2)):
        print(json.dumps(trial(early, epochs), ensure_ascii=False))
