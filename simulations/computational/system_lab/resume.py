"""Cold startup of the three simulated v2 voters, using their independent durable stores."""
import argparse
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from checkpoint import (CheckpointReplay, Journal, attest, clock, decode, digest, encode,
                        identity, old, payment_network, quorum, require)
from continuation import workload, load_clock, save_clock
from checkpoint_lists import common_lists
from h3_i3b3_local_blocks import LocalBlocks
from network import Mesh, SEED
from system_index import SystemIndex
from adaptive_sim import initial_blocks


class RecordedVote:
    """A voter that already committed may only confirm its exact recorded list."""
    def __init__(self, body):
        self.body = body
        self.keys = sorted((b["k"], b["h"]) for b in body.get("siblings", []))

    def pending(self):
        return dict(agreed=self.keys)

    def prepare_list(self, context, batch_hash, keys, evidence=None):
        p = self.body["payload"]
        require(context == [self.body["prev"], self.body["height"], p["h"] if p else None]
                and batch_hash == digest(self.body["batch"]), "recorded vote belongs to another checkpoint")
        return self.keys

    def prepare_revote(self, context, keys):
        require(keys == self.keys, "revote conflicts with a recorded checkpoint")


def catch_up(directory, scenario=None):
    from checkpoint import lock_voters
    with ExitStack() as stack:
        stack.enter_context(lock_voters(directory))
        result, _ = verify_tip(directory, workload(directory, scenario), stack)
        return result


def verify_tip(directory, scenario, stack):
    original = decode((directory / "startup.json").read_bytes())
    manifest = identity(scenario, "r2_v2")
    require(decode((directory / "network.json").read_bytes()) == manifest, "startup network mismatch")
    stack.enter_context(payment_network(manifest))
    work = Path(stack.enter_context(TemporaryDirectory()))
    journals, replays, peers = [], [], []
    voter_dir = directory / "voters"
    voter_dir.mkdir(exist_ok=True)
    journal_files = set()
    for i in old.MEMBERS:
        path = directory / f"replica{i}.db"
        require(path.is_file(), "missing voter journal")
        stat = path.stat()
        require((stat.st_dev, stat.st_ino) not in journal_files, "duplicate voter journal")
        journal_files.add((stat.st_dev, stat.st_ino))
        journals.append(stack.enter_context(closing(Journal(path))))
        replay = CheckpointReplay(scenario, "r2_v2", work / f"verify{i}.db", stack, original=original)
        replays.append(replay)
        peer = stack.enter_context(closing(LocalBlocks(voter_dir / f"blocks{i}.sqlite", "r2", SEED,
                initial_blocks("3D"), runtime=replay.runtime, parallel_blocks=True)))
        peer.work_rules = replay.peer.work_rules
        SystemIndex(peer, manifest["system_address"], replay.runtime.owners)
        peers.append(peer)
    logs = [j.records() for j in journals]
    heights = [len(log) for log in logs]
    heights.extend(p["context"][1] for j in journals if (p := j.pending()))
    end = max(heights)
    require(0 < end <= len(scenario["blocks"]), "no prepared checkpoint in requested workload")
    list_revotes = 0
    actions = []
    for h in range(1, end + 1):
        rows = [log[h-1] if h <= len(log) else None for log in logs]
        existing = [row for row in rows if row is not None]
        require(len(set(existing)) <= 1, "conflicting committed histories")
        if len(existing) >= 2:
            record = None
            for replay in replays:
                record = replay.check_record(h, existing[0])
            actions.append("verified" if len(existing) == 3 else "adopted")
        else:
            record, rounds = resume_vote(h, rows, replays, peers, journals, directory)
            list_revotes += rounds
            actions.append("revoted")
        body = record["body"]
        for i, row in enumerate(rows):
            if row is not None and h == len(logs[i]):
                require(journals[i].balances() == replays[i].engine.balances(), "committed balance mismatch")
        for i, (peer, journal, replay) in enumerate(zip(peers, journals, replays, strict=True)):
            members = list(body.get("siblings", []))
            if body["payload"] is not None:
                members.append(body["payload"])
            for member in sorted(members, key=lambda b: (b["k"], b["h"])):
                require(peer.accept(encode(member)) in ("accepted", "duplicate"), "local block conflict")
            if rows[i] is None:
                journal.commit(record, replay.engine.snapshot(),
                               peer_records=existing if len(existing) == 2 else None)
    require(all(j.pending() is None and j.balances() == r.engine.balances()
                for j, r in zip(journals, replays, strict=True)), "incomplete startup")
    return dict(variant="r2_v2", heights=end, actions=actions, checkpoint=replays[0].prev,
                balances=journals[0].balances(), list_revotes=list_revotes), replays


def resume_vote(h, rows, replays, peers, journals, directory):
    block = replays[0].scenario["blocks"][h-1]
    pending = [j.pending() if row is None else None for j, row in zip(journals, rows, strict=True)]
    source = next((p for p in pending if p and p.get("evidence")), None)
    if source is not None:
        context, evidence = source["context"], source["evidence"]
    else:
        row = next((row for row in rows if row is not None), None)
        require(row is not None, "missing durable batch certificate for pending revote")
        b = decode(row[2])["body"]
        context = [b["prev"], h, b["payload"]["h"] if b["payload"] else None]
        evidence = dict(batch=b["batch"], rejected=b["rejected"])
    for replay in replays:
        replay.check_parent(h, context[0])
    require(context[:2] == [replays[0].prev, h], "wrong pending predecessor")
    stores, candidates = [], []
    for i, replay in enumerate(replays):
        e = replay.engine
        replay.runtime.requests.update(e.requests(block, e.seconds(clock(e.last, block["clock"], e.unit))))
        p = pending[i]
        require(p is None or (p["context"] == context and p["batch"] == digest(evidence["batch"])
                and p.get("evidence", evidence) == evidence), "inconsistent pending evidence")
        stores.append(journals[i] if rows[i] is None else RecordedVote(decode(rows[i][2])["body"]))
        candidates.append(sorted((k, bh) for k, bh in peers[i].db.execute(
            "SELECT k,h FROM blocks WHERE k>=?", (peers[i].initial,))
            if bh != context[2] and bh not in replay.finalized.hashes))
    mesh = Mesh("r2_v2", False)
    phase = load_clock(directory, context, mesh)
    before = mesh.stats["checkpoint_list_revotes"]
    lists = common_lists(mesh, peers, candidates, context, stores, digest(evidence["batch"]), evidence)
    votes, bodies = [], []
    for i, replay in enumerate(replays):
        primary = None
        if context[2] is not None:
            row = peers[i].db.execute("SELECT body FROM blocks WHERE h=?", (context[2],)).fetchone()
            require(row is not None, "missing saved primary block")
            primary = decode(row[0])
        siblings = sorted((decode(peers[i].raw(k, bh)) for k, bh in lists[i]), key=lambda b: b["h"])
        body = replay.derive(h, primary, siblings, evidence["batch"], evidence["rejected"])
        bodies.append(body)
        votes.append(attest(i, digest(body)))
    require(bodies[0] == bodies[1] == bodies[2], "cold vote state disagreement")
    quorum(digest(bodies[0]), votes)
    record = dict(body=bodies[0], votes=votes)
    require(all(row is None or row == (h, digest(bodies[0]), encode(record)) for row in rows),
            "revote conflicts with committed record")
    if phase not in (None, "done"):
        save_clock(directory, context, mesh, "done")
    return record, mesh.stats["checkpoint_list_revotes"] - before


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    print(json.dumps(catch_up(p.parse_args().directory)))
