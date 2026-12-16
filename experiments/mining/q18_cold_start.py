"""Stop a separate voter/journal OS process at two durable checkpoint boundaries.

The other replicas and transport use the ordinary in-process lab. No caller
resubmits a pre-crash vote, financial snapshot, or commit to the new process.
"""
from contextlib import closing, nullcontext, ExitStack
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import q18_late_blocks as fixture
import run
import checkpoint_lists
from checkpoint import Journal, attest, recover
from network import Protocol, Mesh, SEED
from q18_peer_order import initial_blocks, LocalBlocks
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


def restart(channel, folder):
    # This interpreter receives only a directory; no live objects or votes.
    data = json.loads((folder / "input.json").read_text())
    out = folder / "run"
    try:
        run.execute(data, "r2_v2", out, faults=False)
    except FileExistsError as exc:
        if Path(exc.filename) != out:
            raise
        startup = "existing_run_directory"
    else:
        startup = "completed"
    states = [journal_state(out / f"replica{i}.db") for i in range(3)]
    logs, balances, pending = states[2]
    with closing(sqlite3.connect(folder / "work/blocks2.sqlite")) as db:
        hashes = [h for h, in db.execute("SELECT h FROM blocks WHERE k=?",
                                         (len(initial_blocks("3D")),))]
        inclusions, = db.execute("SELECT count(*) FROM first_payment WHERE j=0").fetchone()
    if pending:
        assert set(hashes) == {pending["context"][2], pending["agreed"][0][1]}
    rows = [len(log) for log, _, _ in states]
    # Explicit disaster-recovery control, always to a separate, new database.
    try:
        recover([states[0][0], states[1][0]], data, "r2_v2", folder / "control-rebuild")
    except ValueError as exc:
        if str(exc) != "no matching journal quorum":
            raise
        restored = None
    else:
        restored = journal_state(folder / "control-rebuild/recovered.db")
        assert restored == states[0] == states[1]
        with closing(sqlite3.connect(folder / "control-rebuild/blocks.db")) as db:
            rebuilt = db.execute("SELECT h FROM blocks WHERE k=?", (len(initial_blocks("3D")),))
            assert sorted(h for h, in rebuilt) == sorted(hashes)
            assert db.execute("SELECT count(*) FROM first_payment WHERE j=0").fetchone() == (1,)
    revoted = False
    if not any(rows):
        # Positive control: ask the existing list protocol to resume from disk.
        # This is an explicit call, made after the automatic-start observation.
        with ExitStack() as stack:
            js = [stack.enter_context(closing(Journal(out / f"replica{i}.db"))) for i in range(3)]
            peers = [stack.enter_context(closing(LocalBlocks(folder / f"work/blocks{i}.sqlite",
                     "r2", SEED, initial_blocks("3D"), parallel_blocks=True))) for i in range(3)]
            mesh = Mesh("r2_v2", False)
            keys = checkpoint_lists.common_lists(mesh, peers, [[], [], []], pending["context"], js, pending["batch"])
            revoted = mesh.stats["checkpoint_list_revotes"] == 1
            assert revoted and all(list(map(list, view)) == pending["agreed"] for view in keys)
    assert journal_state(out / "replica2.db") == states[2]
    channel.send((os.getpid(), startup, rows, bool(pending), balances, sorted(hashes), inclusions, revoted, restored))
    channel.close()


def trial(cut, folder):
    folder.mkdir()
    out, work = folder / "run", folder / "work"
    work.mkdir()
    data = fixture.decode((fixture.LAB / "scenario.json").read_bytes())
    data["blocks"] = data["blocks"][:1]
    data["opening"][2][1] = 20 * ATOMS
    data["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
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

    # Preserve the real SQLite block stores across process exit.
    with patch.object(run, "tempfile", SimpleNamespace(TemporaryDirectory=lambda: nullcontext(work))), \
            patch.object(run, "Journal", journal), patch.object(Protocol, "publish", publish_pair), \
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
        assert state[1] == expected
        return state
    parent, child = SPAWN.Pipe()
    fresh = SPAWN.Process(target=restart, args=(child, folder))
    fresh.start()
    child.close()
    try:
        assert parent.poll(60), "restart timed out"
        pid, outcome, heights, pending, balances, stored, count, revoted, restored = parent.recv()
    finally:
        parent.close()
        fresh.join(10)
    assert fresh.exitcode == 0 and pid != target.process.pid
    assert stored == sorted(hashes) and count == 1
    assert heights == ([0, 0, 0] if cut == "before_vote" else [1, 1, 0])
    assert pending and not balances
    print(json.dumps(dict(cut=cut, startup=outcome, heights=heights, local_blocks=len(stored),
                          local_payment_inclusions=count, pending=pending, local_balances=balances,
                          explicit_saved_list_revote=revoted, separate_quorum_recovery=restored is not None)))
    return restored


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with TemporaryDirectory() as work:
        root = Path(work)
        normal = trial(None, root / "normal")
        before = trial("before_vote", root / "before")
        after = trial("after_quorum", root / "after")
        assert before is None and after == normal
