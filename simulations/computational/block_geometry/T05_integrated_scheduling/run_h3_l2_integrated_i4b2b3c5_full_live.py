#!/usr/bin/env python3
"""Certify the entire historical cohort chain on each live physical transport."""
import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import h3_l2_batch_agreement as batch
from h3_i4b2b_workload import groups
import run_h3_l2_integrated_i4b2b3c4_live as live

physical = live.physical


def audit(w, path, result, witness):
    """Reopen the persisted replica states and export actual certificates."""
    members = physical.old.MEMBERS
    states = {}
    for member in members:
        with closing(sqlite3.connect(path / f"live{member}.sqlite")) as db:
            raw = db.execute("SELECT v FROM data WHERE k='state'").fetchone()[0]
        states[member] = json.loads(raw)
    verifier = physical.scaled.verifier(w)

    def verify(body):
        return verifier.request(physical.encode(body).decode())

    cohorts = groups(w)
    refs_to_request = {ref: j for j, ref in w["refs"].items()}
    previous = batch.GENESIS
    done = []
    order = []
    with patch.object(batch, "EPOCHS", len(cohorts)), witness.open("w") as out:
        for epoch, cohort in enumerate(cohorts, 1):
            ids = sorted(w["refs"][j] for j in cohort)
            assert not set(ids).intersection(done)
            certs = {}
            roots = set()
            for member, state in states.items():
                cert = state["certs"][str(epoch)]
                assert batch.verify_cert(cert, members, physical.old.KEYS, verify)
                assert cert["epoch"] == epoch and cert["prev"] == previous
                assert batch.batch_ids(cert["value"], verify) == ids
                roots.add(batch.batch_root(previous, epoch, cert["value"], verify))
                certs[member] = cert
            assert len(roots) == 1
            previous = roots.pop()
            done.extend(ids)
            order.extend(refs_to_request[ref] for ref in ids)
            out.write(json.dumps(dict(epoch=epoch, ids=order[-len(ids):],
                                      root=previous, certs=certs), sort_keys=True) + "\n")
        for state in states.values():
            assert state["root"] == previous and state["done"] == done
            assert state["epoch"] == len(cohorts) and len(state["certs"]) == len(cohorts)
            assert not state["pending"] and not state["deferred"]
    assert sorted(order) == list(range(720))
    assert physical.digest(order) == physical.scaled.ORDER
    assert previous == physical.scaled.ROOT == result["root"]
    assert result["epochs"] == len(cohorts) and result["certified_requests"] == 720
    return dict(order_hash=physical.digest(order), witness_rows=len(cohorts),
                replica_certificates=len(cohorts) * len(members))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--witness-dir", type=Path, required=True)
    args = parser.parse_args()
    args.witness_dir.mkdir(parents=True, exist_ok=True)
    w = physical.scaled.generate()
    historical, _ = physical.scaled.evidence(w, args.prior)
    epochs = len(groups(w))
    assert epochs == 245
    with args.out.open("w") as out:
        for variant, ledger in (("r2_v1", "r2"), ("r2_v2", "r2"), ("dag2", "dag2")):
            print("FULL_LIVE_START", variant, flush=True)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)
                result = live.run(w, historical, path, variant, ledger, epochs)
                result.update(audit(w, path, result, args.witness_dir / (variant + ".jsonl")))
            line = json.dumps(result, sort_keys=True)
            print("FULL_LIVE_ROW", line, flush=True)
            out.write(line + "\n")
            out.flush()
    print("FULL_LIVE_PASS", 3, epochs, 720, flush=True)


if __name__ == "__main__":
    main()
