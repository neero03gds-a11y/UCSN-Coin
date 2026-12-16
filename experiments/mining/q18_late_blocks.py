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
import run
from network import Protocol
from h3_i3b3_serialized_stage import SerializedLedger
from h3_i3b3_local_blocks import LocalBlocks
from ucsn_units import ATOMS


def trial(early, epochs):
    scenario = decode((LAB / "scenario.json").read_bytes())
    scenario["blocks"] = scenario["blocks"][:epochs]
    scenario["work_profile"] = "s04-dual-v1"
    scenario["opening"][2][1] = 20 * ATOMS
    scenario["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    if epochs == 2:
        # A fresh transaction gives the next checkpoint an ordinary, valid publication.
        scenario["blocks"][1].update(payments=[[3, 0, 1, ATOMS, 50]], miner=0, work_mode="direct")
    publish, commit, close = Protocol.publish, Journal.commit, SerializedLedger.close
    rules = Rules(identity(scenario, "r2_v2"), encode)
    signed = {}
    attest = run.attest
    blocks = {}
    delivered = set()
    first_commits = 0
    reopened = []

    def deliver(numbers):
        for i in numbers:
            if i not in delivered:
                status = ledger.peers[i].accept(blocks[1])
                assert status == "accepted"
                delivered.add(i)

    def publication(protocol, producer, outcomes):
        nonlocal ledger
        primary = publish(protocol, producer, outcomes)
        if not blocks:
            ledger = protocol.blocks
            blocks[0] = encode(primary)
            blocks[1] = candidate(primary, primary, 1, primary["k"], primary["tick"],
                                  rules, ledger.genesis, "aux")
            if early:
                deliver(range(0, 64, 2))
        return primary

    def vote(i, root):
        if i not in signed:
            signed[i] = root
            assert len(delivered) == early
        return attest(i, root)

    def append(journal, record, snapshot, fail=False):
        nonlocal first_commits
        if record["body"]["height"] != 1 or len(delivered) == 64:
            return commit(journal, record, snapshot, fail)
        try:
            root = commit(journal, record, snapshot, fail)
        except ValueError:
            # A split vote can fail before any checkpoint exists. Deliver to
            # the remaining peers immediately after that actual commit attempt.
            deliver(range(64))
            raise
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
        error = None
        with patch.object(Protocol, "publish", publication), patch.object(run, "attest", vote), \
                patch.object(Journal, "commit", append), \
                patch.object(SerializedLedger, "close", shutdown):
            try:
                execute(scenario, "r2_v2", out, faults=False)
            except ValueError as exc:
                error = str(exc)
        assert len(delivered) == len(set(reopened)) == 64
        logs = []
        balances = []
        for i in range(3):
            with closing(Journal(out / f"replica{i}.db")) as journal:
                logs.append(journal.records())
                balances.append(journal.balances())
        assert logs[0] == logs[1] == logs[2] and balances[0] == balances[1] == balances[2]
        replay = Path(work) / "independent-replay"
        recovery_error = None
        try:
            recover(logs[:2], scenario, "r2_v2", replay)
        except ValueError as exc:
            recovery_error = str(exc)
        with closing(Journal(replay / "recovered.db")) as journal:
            assert journal.records() == logs[0] and journal.balances() == balances[0]
        bodies = [decode(raw)["body"] for _, _, raw in logs[0]]
        with closing(sqlite3.connect(replay / "blocks.db")) as db:
            rebuilt = [m for m, raw in blocks.items() if db.execute(
                "SELECT body FROM blocks WHERE h=?", (decode(raw)["h"],)).fetchone() == (raw,)]
            credits, = db.execute("SELECT COUNT(*) FROM first_payment WHERE j=0").fetchone()
        outcomes = [b["result"] for b in bodies]
        return dict(early=early, epochs=epochs, error=error, recovery_error=recovery_error,
                    first_vote_groups=[[i for i in signed if signed[i] == root] for root in sorted(set(signed.values()))],
                    peers_with_both_after_reopen=len(reopened), committed=len(bodies),
                    rebuilt_producers=rebuilt, rebuilt_payment_count=credits,
                    fees_atoms=[r["charged"] for r in outcomes], net=[r["net"] for r in outcomes],
                    normal_atoms=[r["normal"] for r in outcomes], reopened_balances_atoms=balances[0])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("The lab requires assertions enabled")
    for early, epochs in ((0, 1), (0, 2), (32, 2)):
        print(json.dumps(trial(early, epochs), ensure_ascii=False))
