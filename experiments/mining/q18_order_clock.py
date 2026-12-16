"""Compare observed, committed and proposal-time order on valid v2 sibling blocks."""
import json
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from q18_peer_order import LAB, LocalBlocks, Rules, candidate, decode, encode, execute
from q18_peer_order import identity, initial_blocks, i1_tick_ms
from checkpoint import Journal
from ucsn_units import ATOMS


def trial(offset, anna_first, *, operations=0):
    scenario = decode((LAB / "scenario.json").read_bytes())
    scenario["blocks"] = scenario["blocks"][:1]
    scenario["blocks"][0].update(payments=[[0, 2, 0, 10 * ATOMS, 50]], miner=0, work_mode="direct")
    if operations:
        scenario["blocks"][0]["payments"][0].append(operations)
    scenario["opening"][2][1] = 20 * ATOMS
    scenario["work_profile"] = "s04-dual-v1"
    rules = Rules(identity(scenario, "r2_v2"), encode)
    genesis = initial_blocks("3D")
    original_accept = LocalBlocks.accept
    packets = []
    observed = {}

    def deliver(peer, raw):
        block = decode(raw)
        path = Path(peer.path)
        if (path.suffix != ".sqlite" or block.get("root") != 0 or block.get("tx") != [0]
                or peer.raw(block["k"]) is not None or not isinstance(peer.check(raw), dict)):
            return original_accept(peer, raw)
        if not packets:
            packets.extend([raw, candidate(block, block, 1, block["k"], block["tick"] + offset,
                                            rules, genesis, "aux")])
        receiver = int(path.stem.removeprefix("blocks"))
        order = (0, 1) if receiver < anna_first else (1, 0)
        for miner in order:
            assert original_accept(peer, packets[miner]) == "accepted"
        assert original_accept(peer, packets[order[1]]) == "duplicate"
        first_hash, = peer.db.execute("SELECT h FROM first_payment WHERE j=0").fetchone()
        assert first_hash == decode(packets[order[0]])["h"] and receiver not in observed
        observed[receiver] = order[0]
        return "accepted"

    with TemporaryDirectory() as work:
        out = Path(work) / "run"
        with patch.object(LocalBlocks, "accept", deliver):
            result = execute(scenario, "r2_v2", out, faults=False)
        records = []
        for path in [*(out / f"replica{i}.db" for i in range(3)), out / "rebuild/recovered.db"]:
            with closing(Journal(path)) as journal:
                records.append(journal.records())
        assert all(rows == records[0] for rows in records)
        (_, root, raw), = records[0]
        assert result["replay"]["checkpoint"] == root
        body = decode(raw)["body"]
        blocks = [body["payload"], *body["siblings"]]
        assert len(blocks) == 2 and blocks[0]["k"] == blocks[1]["k"]
        assert blocks[0]["coord"] == blocks[1]["coord"] and blocks[0]["tx"] == blocks[1]["tx"] == [0]
        rewards = body["result"]["block_rewards"]
        assert [r["hash"] for r in rewards] == [b["h"] for b in sorted(blocks, key=lambda b: (b["k"], b["h"]))]
        assert len(observed) == 64 and Counter(observed.values())[0] == anna_first
        assert body["result"]["charged"] == ATOMS // 20
        if operations:
            event = body["result"]
            half = operations // 2
            expected = [(rewards[0]["hash"], rewards[0]["miner"], operations - half, "first")]
            if half:
                expected.append((rewards[1]["hash"], rewards[1]["miner"], half, "sibling"))
            assert [(p["block"], p["miner"], p["amount"], p["reason"])
                    for p in event["operations_payouts"]] == expected
            assert event["operations_charged"] == operations and event["operations_reserved"] == 0
            balances = [amount for _, amount in scenario["opening"]]
            balances[2] -= 10 * ATOMS + ATOMS // 20 + operations
            balances[0] += 10 * ATOMS
            for reward in rewards:
                balances[reward["miner"]] += reward["normal"] + reward["activity"] + reward["remint"]
            for _, miner, amount, _ in expected:
                balances[miner] += amount
            assert result["balances"] == balances
        clock_first = min(blocks, key=lambda b: (b["tick"], b["k"], b["h"]))["root"]
        return dict(offset=offset, local_A=anna_first, local_B=64-anna_first,
                    ticks={b["root"]: b["tick"] for b in blocks},
                    committed_first=rewards[0]["miner"], proposed_clock_first=clock_first, root=root)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print(f"Tick duration: {i1_tick_ms()} ms. A=0, B=1.")
    for offset in (-1, 0, 1, 2, 3):
        rows = [trial(offset, n) for n in (64, 32, 0)]
        assert len({r["root"] for r in rows}) == 1
        for row in rows:
            print(json.dumps(row))


if __name__ == "__main__":
    main()
