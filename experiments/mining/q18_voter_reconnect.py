"""One voter loses checkpoint-list traffic for one exchange, then reconnects.

Exercise the unmodified finalizer and, separately, an explicit same-state retry.
Only the control driver calls common_lists again. No L2 batch or block is replayed.
"""
from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import q18_late_blocks as fixture
import run
import checkpoint_lists
from checkpoint import Journal, recover
from network import Protocol
from ucsn_units import ATOMS


def trial(cut_exchange, retry):
    data = fixture.decode((fixture.LAB / "scenario.json").read_bytes())
    data["work_profile"] = "s04-dual-v1"
    data["blocks"] = data["blocks"][:1]
    data["opening"][2][1] = 20 * ATOMS
    data["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    rules = fixture.Rules(fixture.identity(data, "r2_v2"), fixture.encode)
    publish, exchange = Protocol.publish, checkpoint_lists.exchange_votes
    common, commit = run.common_lists, Journal.commit
    exchange_count = dropped = attempts = commits = 0
    before_retry = None
    disconnected_vote_error = None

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
        if exchange_count != cut_exchange:
            return exchange(mesh, votes)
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
        root = commit(journal, record, snapshot, fail)
        commits += 1
        if commits == 3:
            for peer in peers[1::2]:
                assert peer.accept(bela) in ("duplicate", "accepted")
        return root

    def negotiate(*args):
        nonlocal attempts, before_retry, disconnected_vote_error
        attempts += 1
        try:
            return common(*args)
        except ValueError as exc:
            if str(exc) != "incomplete checkpoint list round":
                raise
            disconnected_vote_error = str(exc)
            before_retry = [len(log) for log, _ in journals()]
            assert before_retry == [0, 0, 0]
            if not retry:
                raise
            attempts += 1
            return common(*args)

    def journals():
        result = []
        for i in range(3):
            with closing(Journal(out / f"replica{i}.db")) as journal:
                result.append((journal.records(), journal.balances()))
        return result

    peers = bela = None
    with TemporaryDirectory() as work:
        out = Path(work) / "run"
        error = None
        with patch.object(Protocol, "publish", publish_pair), patch.object(Journal, "commit", append), \
                patch.object(checkpoint_lists, "exchange_votes", exchange_with_outage), \
                patch.object(run, "common_lists", negotiate):
            try:
                fixture.execute(data, "r2_v2", out, faults=False)
            except ValueError as exc:
                if str(exc) != "incomplete checkpoint list round":
                    raise
                error = str(exc)
        readings = journals()
        assert readings[0] == readings[1] == readings[2]
        log, balances = readings[0]
        if cut_exchange:
            assert dropped == 4 and disconnected_vote_error and before_retry == [0, 0, 0]
        if not log:
            assert error and cut_exchange and not retry and commits == 0 and not balances
            return dict(exchange=cut_exchange, explicit_retry=retry, attempts=attempts, committed=0,
                        dropped=dropped, error=error)
        assert not error and len(log) == 1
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
        return dict(exchange=cut_exchange, explicit_retry=retry, attempts=attempts, committed=len(log),
                    dropped=dropped, recovered_root=rebuilt["checkpoint"], rewards_atoms=rewards,
                    fee_atoms=event["charged"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    results = [trial(0, False)] + [trial(cut, retry) for cut in (1, 2) for retry in (False, True)]
    assert len({r["recovered_root"] for r in results if r["committed"]}) == 1
    print(json.dumps(results, indent=2))
