"""Stop a separate voter/journal OS process at two durable checkpoint boundaries.

The other replicas and transport use the ordinary in-process lab. No caller
resubmits a pre-crash vote, financial snapshot, or commit to the new process.
"""
from contextlib import closing
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import q18_late_blocks as fixture
import run
import checkpoint_lists
from checkpoint import Journal, attest
from network import Protocol
from q18_peer_order import initial_blocks
from ucsn_units import ATOMS

SPAWN = multiprocessing.get_context("spawn")
STOP = 77


def voter(channel, path, cut):
    with closing(Journal(path)) as j:
        while True:
            name, args = channel.recv()
            if name == "close":
                return
            if cut == "after_quorum" and name == "commit":
                os._exit(STOP)
            if name == "list_vote":
                answer = checkpoint_lists.list_vote(*args)
            elif name == "attest":
                answer = attest(*args)
            else:
                answer = getattr(j, name)(*args)
            if cut == "before_vote" and name == "prepare_revote":
                os._exit(STOP)
            channel.send(answer)


class VoterStopped(Exception):
    pass


class RemoteJournal:
    def __init__(self, path, cut):
        self.channel, other = SPAWN.Pipe()
        self.process = SPAWN.Process(target=voter, args=(other, path, cut))
        self.process.start()
        other.close()

    def __getattr__(self, name):
        def call(*args):
            self.channel.send((name, args))
            try:
                return self.channel.recv()
            except EOFError:
                self.process.join(10)
                if self.process.exitcode != STOP:
                    raise RuntimeError(f"unexpected voter exit {self.process.exitcode}")
                raise VoterStopped from None
        return call

    def close(self):
        if self.process.is_alive():
            self.channel.send(("close", ()))
        self.process.join(10)
        self.channel.close()
        if self.process.exitcode not in (0, STOP):
            raise RuntimeError("voter did not stop cleanly")


def journal_state(path):
    with closing(Journal(path)) as j:
        return j.records(), j.balances(), j.pending()


def restart(channel, folder, catch_up_only):
    # This interpreter receives only a directory; no live objects or votes.
    out = folder / "run"
    before = [journal_state(out / f"replica{i}.db") for i in range(3)]
    cli = Path(__file__).resolve().parents[2] / "ucsn.py"
    command = ["resume", out] if catch_up_only else ["run", "--out", out]
    result = json.loads(subprocess.check_output([sys.executable, "-B", cli, *command]))
    states = [journal_state(out / f"replica{i}.db") for i in range(3)]
    assert states[0] == states[1] == states[2]
    assert all(state[2] is None for state in states)
    record = fixture.decode(states[2][0][0][2])["body"]
    with closing(sqlite3.connect(out / "voters/blocks2.sqlite")) as db:
        hashes = sorted(h for h, in db.execute("SELECT h FROM blocks WHERE k=?", (len(initial_blocks("3D")),)))
        inclusions, = db.execute("SELECT count(*) FROM first_payment WHERE j=0").fetchone()
    assert hashes == sorted([record["payload"]["h"], record["siblings"][0]["h"]])
    assert result["checkpoint"] == states[2][0][0][1]
    # A second launch verifies the existing record without voting or paying again.
    again = json.loads(subprocess.check_output([sys.executable, "-B", cli, "resume", out]))
    assert again["actions"] == ["verified"] and again["checkpoint"] == result["checkpoint"]
    assert all(journal_state(out / f"replica{i}.db") == states[i] for i in range(3))
    channel.send((os.getpid(), result, [len(s[0]) for s in before], hashes, inclusions, states[2]))
    channel.close()


def trial(cut, folder, *, next_block=None):
    folder.mkdir()
    out = folder / "run"
    data = fixture.decode((fixture.LAB / "scenario.json").read_bytes())
    data["blocks"] = data["blocks"][:1]
    data["opening"][2][1] = 20 * ATOMS
    data["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    if next_block is not None:
        data["blocks"].append(next_block)
    data["work_profile"] = "s04-dual-v1"
    (folder / "input.json").write_bytes(fixture.encode(data))
    rules = fixture.Rules(fixture.identity(data, "r2_v2"), fixture.encode)
    publish, vote = Protocol.publish, checkpoint_lists.list_vote
    target = None
    hashes = []
    revotes = []

    def journal(path):
        nonlocal target
        if path.name == "replica2.db" and target is None:
            target = RemoteJournal(path, cut)
            return target
        return Journal(path)

    def publish_pair(protocol, producer, outcomes):
        a = publish(protocol, producer, outcomes)
        if hashes:
            return a
        ledger = protocol.blocks
        b = fixture.candidate(a, a, 1, a["k"], a["tick"], rules, ledger.genesis, "aux")
        hashes.extend([a["h"], fixture.decode(b)["h"]])
        for peer in ledger.peers[::2]:
            assert peer.accept(b) == "accepted"
        # Deliver to the remaining ordinary receivers. Voter 1 still needs B
        # through the real proposal-union and block-fetch path.
        for peer in ledger.peers[3::2]:
            assert peer.accept(b) == "accepted"
        return a

    def list_vote(i, context, number, keys):
        signed = target.list_vote(i, context, number, keys) if i == 2 else vote(i, context, number, keys)
        if i == 2 and number == 1:
            revotes.append(number)
        return signed

    with patch.object(run, "Journal", journal), patch.object(Protocol, "publish", publish_pair), \
            patch.object(checkpoint_lists, "list_vote", list_vote), \
            patch.object(run, "attest", lambda i, root: target.attest(i, root) if i == 2 else attest(i, root)):
        try:
            run.execute(data, "r2_v2", out, faults=False)
        except VoterStopped:
            assert cut
        else:
            assert not cut
    assert target.process.exitcode == (STOP if cut else 0)
    assert revotes == ([] if cut == "before_vote" else [1])
    if not cut:
        state = journal_state(out / "replica2.db")
        assert state == journal_state(out / "replica0.db") == journal_state(out / "replica1.db")
        event = fixture.decode(state[0][0][2])["body"]["result"]
        assert [(r["miner"], r["normal"]) for r in sorted(event["block_rewards"], key=lambda r: r["miner"])] == [(0, 50*ATOMS), (1, 50*ATOMS)]
        assert event["net"] == {"0": 10*ATOMS, "2": -(10*ATOMS + ATOMS//20)}
        assert event["charged"] == ATOMS//20
        expected = [amount for _, amount in data["opening"]]
        expected[0] += 10*ATOMS
        expected[2] -= 10*ATOMS + ATOMS//20
        for reward in event["block_rewards"]:
            expected[reward["miner"]] += reward["normal"] + reward["activity"] + reward["remint"]
        if next_block is not None:
            second = fixture.decode(state[0][1][2])["body"]
            for wallet, delta in second["result"]["net"].items():
                expected[int(wallet)] += delta
            totals = second["result"]
            expected[second["payload"]["root"]] += totals["normal"] + totals["activity"][0] + totals["remint"][0]
        assert state[1] == expected
        return state
    parent, child = SPAWN.Pipe()
    fresh = SPAWN.Process(target=restart, args=(child, folder, next_block is not None))
    fresh.start()
    child.close()
    try:
        assert parent.poll(60), "restart timed out"
        pid, outcome, heights, stored, count, restored = parent.recv()
    finally:
        parent.close()
        fresh.join(10)
    assert fresh.exitcode == 0 and pid != target.process.pid
    assert stored == sorted(hashes) and count == 1
    assert heights == ([0, 0, 0] if cut == "before_vote" else [1, 1, 0])
    assert outcome["actions"] == (["revoted"] if cut == "before_vote" else ["adopted"])
    assert outcome["list_revotes"] == (1 if cut == "before_vote" else 0)
    print(json.dumps(dict(cut=cut, startup=outcome, heights=heights, local_blocks=len(stored),
                          local_payment_inclusions=count, cleared=restored[2] is None)))
    return restored


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with TemporaryDirectory() as work:
        root = Path(work)
        normal = trial(None, root / "normal")
        before = trial("before_vote", root / "before")
        after = trial("after_quorum", root / "after")
        assert before == after == normal
