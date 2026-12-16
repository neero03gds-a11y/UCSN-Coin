"""Submit the next scenario/payment to a recovered v2 directory.

Run both OS-process cuts. Distinguish submitting a new workload from asking
the normal run entry point to continue an identical, two-epoch workload.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from q18_cold_start import ATOMS, fixture, journal_state, trial


def next_payment():
    block = fixture.decode((fixture.LAB / "scenario.json").read_bytes())["blocks"][1]
    # Same payer and recipient as tx 0, distinct signed request (tx 3).
    block.update(miner=0, payments=[[3, 2, 0, ATOMS, 50]], work_mode="direct")
    return block


def inspect_run(folder):
    states = [journal_state(folder / f"replica{i}.db") for i in range(3)]
    assert states[0] == states[1] == states[2]
    log, actual, pending = states[0]
    assert pending is None
    ids, seen_hashes, charged = [], set(), []
    expected = [amount for _, amount in fixture.decode((folder / "startup.json").read_bytes())["opening"]]
    for index, (_, _, raw) in enumerate(log):
        body = fixture.decode(raw)["body"]
        blocks = [body["payload"], *body.get("siblings", [])]
        tx, amount = [(0, 10 * ATOMS), (3, ATOMS)][index]
        fee = amount // 200
        assert [b["root"] for b in blocks] == ([0, 1] if index == 0 else [0])
        proofs = [b["proofs"][0]["request"]["request"] for b in blocks]
        assert all(b["tx"] == [tx] for b in blocks)
        assert all((p["tx"], p["source"], p["destination"], p["amount"], p["fee"])
                   == (tx, 2, 0, amount, fee) for p in proofs)
        result = body["result"]
        assert result["net"] == {"0": amount, "2": -(amount + fee)}
        assert result["charged"] == fee and result["normal"] == len(blocks) * 50 * ATOMS
        expected[0] += amount
        expected[2] -= amount + fee
        entries = result.get("block_rewards")
        if entries is None:
            assert len(blocks) == 1
            entries = [dict(hash=blocks[0]["h"], miner=blocks[0]["root"], normal=result["normal"],
                            activity=result["activity"][0], remint=result["remint"][0])]
        assert sorted((e["hash"], e["miner"]) for e in entries) == sorted((b["h"], b["root"]) for b in blocks)
        for e in entries:
            assert e["hash"] not in seen_hashes and e["normal"] == 50 * ATOMS
            seen_hashes.add(e["hash"])
            expected[e["miner"]] += e["normal"] + e["activity"] + e["remint"]
        ids.append(tx)
        charged.append(fee)
    assert actual == expected
    for i in range(3):
        with closing(sqlite3.connect(folder / f"voters/blocks{i}.sqlite")) as db:
            assert [j for j, in db.execute("SELECT j FROM first_payment ORDER BY j")] == ids
            assert all(db.execute("SELECT count(*) FROM blocks WHERE h=?", (h,)).fetchone() == (1,)
                       for h in seen_hashes)
    return states, dict(height=len(log), ids=ids, fees_atoms=charged, distinct_rewarded_blocks=len(seen_hashes),
                        payer_balance_atoms=actual[2], checkpoint=log[-1][1])


def main():
    cli = Path(__file__).resolve().parents[2] / "ucsn.py"
    with TemporaryDirectory() as work:
        root = Path(work)
        normal = root / "reference"
        trial(None, normal, next_block=next_payment())
        reference, result = inspect_run(normal / "run")
        assert result["height"] == 2
        print(json.dumps(dict(case="uninterrupted", **result)))
        for cut in ("before_vote", "after_quorum"):
            for planned in (False, True):
                folder = root / f"{cut}-{planned}"
                trial(cut, folder, next_block=next_payment() if planned else None)
                out = folder / "run"
                initial, _ = inspect_run(out)
                assert len(initial[0][0]) == 1
                assert initial[0][0] == reference[0][0][:1]
                # Submit only after the healthy restart and the idempotence check.
                data = fixture.decode((out / "startup.json").read_bytes())
                data["blocks"] = [data["blocks"][0], next_payment()]
                request = folder / "after-restart.json"
                request.write_bytes(fixture.encode(data))
                proc = subprocess.run([sys.executable, "-B", cli, "run", "--out", out,
                                       "--scenario", request], capture_output=True, text=True, timeout=90)
                assert proc.returncode == 0, proc.stderr
                actions = json.loads(proc.stdout)["actions"]
                assert actions == ["verified", "appended"]
                final, result = inspect_run(out)
                assert final[0][0][:1] == initial[0][0]
                assert final == reference
                # A further ordinary launch must not add another payment, fee or subsidy.
                repeated = json.loads(subprocess.check_output([sys.executable, "-B", cli, "run", "--out", out]))
                assert repeated["actions"] == ["verified", "verified"]
                assert inspect_run(out)[0] == reference
                print(json.dumps(dict(case=cut, predeclared=planned, actions=actions,
                                      matches_reference=final == reference, **result)))
        return True


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    sys.exit(0 if main() else 1)
