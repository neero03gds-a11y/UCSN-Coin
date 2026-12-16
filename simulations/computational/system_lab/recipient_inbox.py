"""Read a local lab wallet's verified incoming payments without opening a network listener."""
import argparse
from contextlib import closing, ExitStack
import json
from pathlib import Path
import sqlite3
import time

from model import HERE, require
from hold_notices import recipient_payments
from network import batch, old, i1, decode, encode
from h3_wallet_replica import digest
from h3_transfer_proofs import payment_network, ProofVerifier
from system_address import identity, VARIANTS


def wallet_snapshot(folder, scenario, variant, recipient, replica=0):
    def open_db(name):
        uri = (folder/name).resolve().as_uri() + "?mode=ro"
        return stack.enter_context(closing(sqlite3.connect(uri, uri=True)))

    with ExitStack() as stack:
        ident = open_db("run.db").execute("SELECT value FROM identity WHERE id=1").fetchone()
        require(ident == (encode(["S01-payments-v2", digest(scenario), variant]),), "wrong notice state")
        runtime = i1.Runtime(len(scenario["opening"]), len(scenario["blocks"]))
        require(recipient in runtime.owners and replica in old.MEMBERS, "unknown recipient or replica")
        stack.enter_context(payment_network(identity(scenario, variant)))
        verifier = ProofVerifier(runtime.roster, old.KEYS, runtime.owners, lambda _: True)

        def verify(body):
            return verifier.request(encode(body))

        orders = open_db(f"agreement{replica}.db")
        state = decode(orders.execute("SELECT v FROM data WHERE k='state'").fetchone()[0])
        checkpoints = open_db(f"acks{replica}.db")
        receipts_name = f"recipient{recipient}.db"
        receipts = open_db(receipts_name) if (folder/receipts_name).exists() else None
        parent = batch.GENESIS
        entries = []
        for epoch in range(1, state["epoch"] + 1):
            cert = state["certs"][str(epoch)]
            require(cert["prev"] == parent and cert["epoch"] == epoch and
                    batch.verify_cert(cert, old.MEMBERS, old.KEYS, verify, epochs=runtime.epochs),
                    "unverified order")
            root = batch.batch_root(parent, epoch, cert["value"], verify)
            senders = {body["request"]["tx"]: body["request"]["source"] for body in decode(cert["value"])}
            for entry in recipient_payments(receipts, checkpoints, recipient, epoch, parent, root, runtime):
                payment = {k: entry[k] for k in ("status", "tx", "amount", "recipient", "root", "hold")}
                payment["source"] = senders[entry["tx"]]
                entries.append(payment)
            parent = root
        require(parent == state["root"], "inconsistent order history")
        return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path, help="variant-specific S01 state directory")
    parser.add_argument("--recipient", required=True, type=int)
    parser.add_argument("--replica", type=int, default=0, choices=old.MEMBERS)
    parser.add_argument("--scenario", type=Path, default=HERE/"scenario.json")
    parser.add_argument("--variant", choices=VARIANTS, default="r2_v2")
    parser.add_argument("--follow", action="store_true", help="emit changes as JSON lines; poll every 250 ms")
    args = parser.parse_args()
    scenario = json.loads(args.scenario.read_text())
    seen = {}
    while True:
        entries = wallet_snapshot(args.state, scenario, args.variant, args.recipient, args.replica)
        if not args.follow:
            print(json.dumps(entries, indent=2))
            return
        for entry in entries:
            key = (entry["root"], entry["hold"])
            if seen.get(key) in ("credited", entry["status"]):
                continue
            seen[key] = entry["status"]
            print(json.dumps(entry), flush=True)
        time.sleep(0.25)


if __name__ == "__main__":
    main()
