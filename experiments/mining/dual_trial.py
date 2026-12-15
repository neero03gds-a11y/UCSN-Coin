"""Measure both S04 proof paths on the same payment and profile scenarios."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
from tempfile import TemporaryDirectory

from trial import VARIANTS, compare, execute, identity, scenario, encode, decode, require
from auxpow import Rules, valid

MODES = (("direct", "direct"), ("aux", "aux"), ("direct", "aux"), ("aux", "direct"))


def read_packets(folder):
    with closing(sqlite3.connect((folder / "replica0.db").as_uri()+"?mode=ro", uri=True)) as db:
        return [decode(raw)["body"]["payload"] for raw, in
                db.execute("SELECT body FROM commits ORDER BY height")]


def inspect_run(folder, data, row, modes):
    m = row["metrics"]
    require(m["serialized_local_accept"] == 128 and m["missing_work_rejected"] == 2 and
            m["serialized_duplicate_reject"] == 2 and m["serialized_durable_reopen"] == 64,
            "missing local controls")
    rules = Rules(identity(data, row["variant"]), encode)
    proofs = []
    for packet, expected in zip(read_packets(folder), modes, strict=True):
        size = len(encode(packet))
        proof = packet.pop("work")
        job = rules.job(packet)
        require(proof["kind"] == expected and valid(job, proof), "wrong proof in journal")
        proofs.append(dict(job=job.header().hex(), proof=proof, added_bytes=size-len(encode(packet))))
    return dict(variant=row["variant"], faults=row["faults"], ticks=m["ticks"],
                block_hops=m["block_hops"], hop_bytes=m["hop_bytes"], packets=proofs)


def run_trials():
    cases = []
    reference = None
    with TemporaryDirectory() as tmp:
        for modes in MODES:
            data = scenario(modes)
            for faults in (False, True):
                rows = []
                for variant in VARIANTS:
                    folder = Path(tmp) / str(len(cases))
                    row = execute(data, variant, folder, faults)
                    rows.append(row)
                    cases.append(inspect_run(folder, data, row, modes))
                    financial = dict(events=row["results"], balances=row["balances"],
                                     state=row["replay"]["state"])
                    if reference is None:
                        reference = financial
                    require(financial == reference, "different rewards or balances")
                compare(rows)
    return dict(financial=reference, runs=cases)


if __name__ == "__main__":
    print(json.dumps(run_trials(), indent=2, sort_keys=True))
