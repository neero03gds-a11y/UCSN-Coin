"""Cut checkpoint-list traffic, restore the link and observe the finalizer's own retry.

The driver controls delivery only. It never re-enters negotiation or settlement.
"""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import q18_late_blocks as fixture
import checkpoint_lists
from checkpoint import Journal, recover
from network import Protocol
from ucsn_units import ATOMS


def trial(cut_exchange, *, lost_exchanges=1):
    data = fixture.decode((fixture.LAB / "scenario.json").read_bytes())
    data["work_profile"] = "s04-dual-v1"
    data["blocks"] = data["blocks"][:1]
    data["opening"][2][1] = 20 * ATOMS
    data["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    rules = fixture.Rules(fixture.identity(data, "r2_v2"), fixture.encode)
    publish, exchange = Protocol.publish, checkpoint_lists.exchange_votes
    commit = Journal.commit
    exchange_count = dropped = commits = 0
    pending_samples = []

    def publish_pair(protocol, producer, outcomes):
        nonlocal bela, peers
        primary = publish(protocol, producer, outcomes)
        peers = protocol.blocks.peers
        bela = fixture.candidate(primary, primary, 1, primary["k"], primary["tick"],
                                 rules, protocol.blocks.genesis, "aux")
        for peer in peers[::2]:
            assert peer.accept(bela) == "accepted"
        return primary

    def exchange_with_outage(mesh, votes):
        nonlocal exchange_count, dropped
        exchange_count += 1
        if not cut_exchange or not cut_exchange <= exchange_count < cut_exchange + lost_exchanges:
            return exchange(mesh, votes)
        # Fresh SQLite connections see the durable pending round before any posting.
        states = []
        for i in range(3):
            with closing(Journal(out / f"replica{i}.db")) as restarted:
                assert not restarted.records() and not restarted.balances()
                state = restarted.pending()
                assert state and state["context"][1] == 1
                assert (state["agreed"] is not None) == (cut_exchange == 2)
                states.append(state)
        assert not pending_samples or states == pending_samples[-1]
        pending_samples.append(states)
        send = mesh.message

        def deliver(kind, src, dst, body, callback):
            nonlocal dropped
            if src != dst and 1 in (src, dst):
                dropped += 1
                return
            send(kind, src, dst, body, callback)

        with patch.object(mesh, "message", deliver):
            return exchange(mesh, votes)

    def append(journal, record, snapshot, fail=False):
        nonlocal commits
        if journal.pending() is None:
            return commit(journal, record, snapshot, fail)  # Independent journal recovery.
        if commits == 0:
            saved = journal.pending()
            try:
                commit(journal, record, snapshot, fail=True)
            except InterruptedError:
                assert journal.pending() == saved and not journal.records() and not journal.balances()
            else:
                raise AssertionError("commit interruption did not roll back")
        root = commit(journal, record, snapshot, fail)
        assert journal.pending() is None
        commits += 1
        if commits == 3:
            for peer in peers[1::2]:
                assert peer.accept(bela) in ("duplicate", "accepted")
        return root

    def journals():
        result = []
        for i in range(3):
            with closing(Journal(out / f"replica{i}.db")) as journal:
                assert journal.pending() is None
                result.append((journal.records(), journal.balances()))
        return result

    peers = bela = None
    with TemporaryDirectory() as work:
        out = Path(work) / "run"
        with patch.object(Protocol, "publish", publish_pair), patch.object(Journal, "commit", append), \
                patch.object(checkpoint_lists, "exchange_votes", exchange_with_outage):
            result = fixture.execute(data, "r2_v2", out, faults=False)
        readings = journals()
        assert readings[0] == readings[1] == readings[2]
        log, balances = readings[0]
        retries = result["metrics"].get("checkpoint_automatic_retries", 0)
        assert retries == len(pending_samples) == (lost_exchanges if cut_exchange else 0)
        assert dropped == 4 * retries and commits == 3 and len(log) == 1
        logs = [records for records, _ in readings]
        dest = Path(work) / "replay"
        rebuilt = recover(logs[:2], data, "r2_v2", dest)
        with closing(Journal(dest / "recovered.db")) as journal:
            assert journal.records() == log and journal.balances() == balances
        body = fixture.decode(log[0][2])["body"]
        assert fixture.encode(body["siblings"][0]) == bela
        event = body["result"]
        rewards = {r["miner"]: r["normal"] for r in event["block_rewards"]}
        assert len(event["block_rewards"]) == 2 and rewards == {0: 50*ATOMS, 1: 50*ATOMS}
        assert event["net"] == {"0": 10*ATOMS, "2": -(10*ATOMS + ATOMS//20)}
        assert event["charged"] == ATOMS//20
        assert len(body["siblings"]) == 1 and body["payload"]["root"] == 0
        assert body["payload"]["tx"] == body["siblings"][0]["tx"] == [0]
        expected = [amount for _, amount in data["opening"]]
        expected[0] += 10*ATOMS
        expected[2] -= 10*ATOMS + ATOMS//20
        for reward in event["block_rewards"]:
            expected[reward["miner"]] += reward["normal"] + reward["activity"] + reward["remint"]
        assert balances == expected
        return dict(exchange=cut_exchange, automatic_retries=retries, committed=len(log),
                    dropped=dropped, recovered_root=rebuilt["checkpoint"], rewards_atoms=rewards,
                    fee_atoms=event["charged"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    results = [trial(0)] + [trial(cut, lost_exchanges=n) for cut in (1, 2) for n in (1, 3)]
    assert len({r["recovered_root"] for r in results if r["committed"]}) == 1
    print(json.dumps(results, indent=2))
