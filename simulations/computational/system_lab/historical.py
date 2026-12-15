"""Reproduce the canonical B1/C5/C6 gates, preserving their original tariff fixture."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from model import GEOM, require
from network import VARIANTS
import run_h3_l2_integrated_i4b2b3c6_execute as c6
from h3_i4b2b_workload import oracle, manifest, validate_requests
from h3_wallet_replica import encode, digest

BASE = GEOM / "T05_integrated_scheduling"
ARTIFACT = "623216fefbf98d80a0a6c3bd5ac9842264ab2688daa6387944b055040fc0d9f2"
PREFIX = "run_h3_l2_integrated_i4b2b"


def run(script, *args):
    subprocess.run([sys.executable, "-u", str(BASE / (script + ".py")), *args],
                   cwd=BASE, check=True)


def audit(workload, prior, fresh):
    rows = []
    require(validate_requests(workload) == 1440, "negative controls")
    for variant in c6.VARIANTS:
        with tempfile.TemporaryDirectory() as tmp:
            replicas, order = c6.load_fresh(workload, prior, fresh, variant, Path(tmp) / "chain")
        expected = oracle(workload, order)
        # Second check using net postings from the ordered requests.
        balances = workload["initial"].copy()
        delta = [0] * len(balances)
        fees = operations = 0
        for j in order:
            r = workload["requests"][j]
            s, d, a = r["source"], r["destination"], r["amount"]
            debit = a + r["fee"] + r["ops"]
            good = balances[s] + delta[s] >= debit
            require(good == expected["outcomes"][j], "outcome mismatch")
            if good:
                delta[s] -= debit
                delta[d] += a
                fees += r["fee"]
                operations += r["ops"]
        actual = [b + change for b, change in zip(balances, delta)]
        require(actual == expected["balances"] and sum(delta) + fees + operations == 0,
                "net balance or supply mismatch")
        rows.append(dict(variant=variant, order=digest(order), wallets=digest(actual),
                         requests=len(order), successful=sum(expected["outcomes"]),
                         fees=fees, operations=operations, balance=sum(actual),
                         certificates=sum(len(r["certs"]) for r in replicas.values()),
                         root=c6.scaled.ROOT, witness=c6.VARIANTS[variant][1]))
    for key in ("order", "wallets", "fees", "operations", "balance", "successful", "root"):
        require(len({r[key] for r in rows}) == 1, "historical mismatch " + key)
    return rows


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--c5-zip", type=Path, help="Optional pinned GitHub artifact 16818514435")
    p.add_argument("--execute", action="store_true", help="Also run the full original C6 and I4b2a jobs")
    a = p.parse_args()
    require(tuple(c6.VARIANTS) == VARIANTS == ("r2_v1", "r2_v2", "dag2"), "C6 variant set")
    root = a.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    prior = root / "prior"
    fresh = root / "fresh"
    prior.mkdir()
    fresh.mkdir()
    w = c6.scaled.generate()
    mf = prior / "ucsn-i4b2b1-manifest.json"
    if a.c5_zip:
        require(hashlib.sha256(a.c5_zip.read_bytes()).hexdigest() == ARTIFACT, "unexpected artifact")
        mf.write_bytes(encode(manifest(w)) + b"\n")
        with zipfile.ZipFile(a.c5_zip) as z:
            for v in c6.VARIANTS:
                name = v + ".jsonl"
                (fresh / name).write_bytes(z.read("ucsn-i4b2b3c5-witness/" + name))
    else:
        run(PREFIX + "1", "--manifest", mf, "--certificates",
            prior / "ucsn-i4b2b1-certificates.jsonl", "--out", root / "b1.jsonl")
        run(PREFIX + "3c5_full_live", "--prior", prior, "--witness-dir", fresh,
            "--out", root / "c5.jsonl")
    rows = audit(w, prior, fresh)
    (root / "reference.json").write_text(json.dumps(rows, indent=2) + "\n")
    print("C5 certificate and net posting audit PASS", flush=True)
    if a.execute:
        failures = []
        for v in c6.VARIANTS:
            arm = root / ("ucsn-c6-arm-" + v)
            arm.mkdir()
            try:
                run(PREFIX + "3c6_execute", "--prior", prior, "--fresh", fresh,
                    "--out", arm / "result.jsonl", "--witness-dir", arm / "witness", "--variant", v)
            except subprocess.CalledProcessError:
                failures.append(v)
        require(not failures, "failed C6 variants: " + ", ".join(failures))
        c6.compare(root)
        run("run_h3_l2_integrated_i4b2a", "--out", root / "regression.jsonl")
        print("C6 and regression PASS")


if __name__ == "__main__":
    main()
