"""Generate S04 reference vectors from the three local lab journals."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from work import Job, lanes, search, sha256d, verify

LAB = Path(__file__).resolve().parents[2] / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
from model import require
from run import execute, compare
from system_address import VARIANTS, identity, sign_message
from network import old, i1
from h3_wallet_replica import encode, decode

TARGET = (1 << 244) - 1
STOP = 1 << 16


def scenario(modes=None):
    data = decode((LAB / "scenario.json").read_bytes())
    data["blocks"] = data["blocks"][:2]
    if modes is not None:
        data["work_profile"] = "s04-dual-v1"
        for block, mode in zip(data["blocks"], modes, strict=True):
            block["work_mode"] = mode
    owners = i1.Runtime(len(data["opening"]), 2).owners
    messages = {v: [sign_message(identity(data, v)["system_address"], owners,
                                 "profile", 0, 0, 1, "S04")] for v in VARIANTS}
    data["blocks"][1].update(payments=[], system_messages=messages)
    return data


def local_jobs(folder, manifest):
    jobs = []
    for replica in old.MEMBERS:
        path = folder / f"replica{replica}.db"
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            rows = db.execute("SELECT body FROM commits ORDER BY height")
            blocks = [decode(raw)["body"]["payload"] for raw, in rows]
        require(len(blocks) == 2 and blocks[0]["tx"] and not blocks[1]["tx"]
                and blocks[1]["system"]["messages"], "unexpected block mix")
        jobs.append([Job(sha256(encode(manifest)).digest(), sha256(encode(b)).digest(), TARGET)
                     for b in blocks])
    require(len(jobs) == 3 and jobs[0] == jobs[1] == jobs[2], "journal disagreement")
    return jobs


def vector(jobs, index):
    job = jobs[0][index]
    proof = search(job, range(STOP))
    require(proof is not None, "bounded trial exhausted")
    for count in (2, 7):
        found = [search(job, lane) for lane in lanes(0, STOP, count)]
        require(min(p for p in found if p is not None) == proof, "partition mismatch")
    for local in jobs:
        require(verify(local[index], proof) == "valid", "replica rejected work")
        require(verify(local[1-index], proof) == "different-job", "reused work")
    return dict(kind=("payments", "profile")[index], header=job.header().hex(),
                proof=proof.hex(), nonce=int.from_bytes(proof[32:], "big"),
                sha256d=sha256d(job.header() + proof[32:]).hex())


def run():
    data = scenario()
    cases = []
    with TemporaryDirectory() as tmp:
        for faults in (False, True):
            rows = []
            for variant in VARIANTS:
                folder = Path(tmp) / f"{variant}-{faults}"
                row = execute(data, variant, folder, faults)
                rows.append(row)
                jobs = local_jobs(folder, identity(data, variant))
                cases.append(dict(variant=variant, faults=faults, state=row["replay"]["state"],
                                  vectors=[vector(jobs, i) for i in (0, 1)]))
            compare(rows)
    require(len({c["state"] for c in cases}) == 1, "economic divergence")
    return cases


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
