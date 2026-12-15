"""S01 recovery experiment. One signed batch, fresh processes, public lab keys only."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from parallel import parallel, TimedDelivery
from notice import i1, old, require, run, VARIANTS, Protocol, workload, COLLECTOR, reload, valid
import network
from network import batch
from h3_l2_canonical import request_ref, decision_ref

CUTS = ("launch", "debit", "delivered", "credit", "publication")
INTERRUPTED = 73


def sample():
    scenario = workload()
    scenario["blocks"] = scenario["blocks"][:1]
    # One 5 UCSN payment and the original insufficient-funds control.
    scenario["blocks"][0]["payments"].pop(1)
    return scenario


def interrupt(folder, cut):
    # Abrupt termination is confined to the disposable test subprocess.
    (folder / "cut").write_text(cut)
    os._exit(INTERRUPTED)


def initial(folder, cut, events):
    parent = parallel("healthy" if cut == "delivered" else "both", folder, events)

    class Live(parent):
        def __init__(self, stack, work, *args):
            super().__init__(stack, folder, *args)

        def settle(self, epoch, balances, certs):
            start = i1.Replica.start
            delivery = TimedDelivery.start

            def enqueue(instance, packet, dest, endpoint, event):
                delivery(instance, packet, dest, endpoint, event)
                require(event["notice_queued"] == event["hold"], "notification not queued")
                if cut == "launch":
                    interrupt(folder, cut)

            def begin(replica, command):
                messages = start(replica, command)
                if replica.node == COLLECTOR and command["kind"] == cut:
                    require("notice_queued" in events[0], "no notice intent")
                    interrupt(folder, cut)
                return messages

            with patch.object(i1.Replica, "start", begin), patch.object(TimedDelivery, "start", enqueue):
                return super().settle(epoch, balances, certs)

        def notify(self, packet, dest, endpoint, event):
            super().notify(packet, dest, endpoint, event)
            if cut == "delivered":
                require("ack" not in event and "credit" not in event, "wrong delivery point")
                interrupt(folder, cut)

        def publish(self, producer, results):
            if cut == "publication":
                require(results == {0: True, 6: False}, "unexpected settlement")
                interrupt(folder, cut)
            return super().publish(producer, results)

    return Live


def recovery(folder, observations):
    class Reopened(i1.Local):
        def __init__(self, node, path, runtime, balances):
            window = folder / "window1"
            for name in [f"store{node}.sqlite", *(f"w{w}n{node}.sqlite" for w in range(len(balances)))]:
                require((window / name).is_file(), "missing replica state")
            super().__init__(node, window, runtime, balances)
            if node == COLLECTOR:
                hold = self.find_cert(0, 0, "hold")
                require(hold and self.v.valid_decision(hold), "no durable authorized hold")
                observations["original_hold"] = decision_ref(hold)
                source = self.wallets[0].state()
                require(source["holds"].get("0") == [500000000, 2500000, 0] or
                        source["terminal"].get("0") == "debit", "missing obligation")
            self.resend = True

        def close(self):
            # Replay already posted witnesses at the wallet layer.
            try:
                for wallet_id, kind in [(0, "hold"), (0, "debit"), (1, "credit")]:
                    proof = self.find_cert(wallet_id, 0, kind)
                    wallet = self.wallets[wallet_id]
                    before = wallet.state()
                    require(proof and self.v.valid_decision(proof), "missing certificate")
                    require(not wallet.catch_up(proof) and wallet.state() == before,
                            "posting changed on replay")
            finally:
                super().close()

        def tick(self):
            messages = []
            if self.resend:
                self.resend = False
                # Preserve the accepted value, rank and round. Re-issue only
                # its current phase with a new response token after packet loss.
                for wallet in self.wallets.values():
                    data = wallet.load()
                    slot = data["state"]["height"] + 1
                    pending = data["rounds"].get(str(slot))
                    if pending and not pending["decided"]:
                        messages.extend(wallet.broadcast(slot, pending))
                        wallet.save(data)
                        observations["resumed_rounds"] += 1
            return messages + super().tick()

    class Resume(Protocol):
        def agree(self, epoch, requests):
            # The input fixture supplies the same local fee policy. No caller
            # signature, owner retransmission or replacement order is created.
            require(epoch == 1, "single-batch trial only")
            self.requests.update(requests)
            certs = []
            for n in old.MEMBERS:
                path = folder / f"agreement{n}.db"
                require(path.is_file(), "missing agreement")
                db = batch.Node(n, path, old.MEMBERS, old.KEYS, self.verify)
                try:
                    state = db.load()
                finally:
                    db.close()
                cert = state["certs"]["1"]
                require(batch.verify_cert(cert, old.MEMBERS, old.KEYS, self.verify)
                        and cert["prev"] == batch.GENESIS and cert["epoch"] == 1
                        and batch.batch_ids(cert["value"], self.verify) ==
                        sorted(map(request_ref, requests.values())), "not the same authorized order")
                require(state["root"] == batch.batch_root(batch.GENESIS, 1, cert["value"], self.verify),
                        "incorrect batch root")
                certs.append(cert)
            require(len({c["value"] for c in certs}) == 1, "conflicting orders")
            self.root = batch.batch_root(batch.GENESIS, 1, certs[0]["value"], self.verify)
            return certs

        def settle(self, epoch, balances, certs):
            with patch.object(i1, "Local", Reopened):
                result = super().settle(epoch, balances, certs)
            require(result[0] == {0: True, 6: False}, "lost or extra transfer")
            # The sender also mines this block. Check payment before issuance.
            accounts = result[2]
            require(accounts[0]["balance"] == 497500000 and accounts[1]["balance"] == 590000000
                    and accounts[0]["fee"] == 2500000 and not accounts[0]["holds"]
                    and accounts[1]["credits"] == {"0": 500000000}, "unexpected transfer")
            proof = self.proofs[0]
            cmd = proof["hold"]["command"]
            payment = proof["request"]["request"]
            require(cmd["proof"] == request_ref(payment)
                    and proof["debit"]["command"]["proof"] == decision_ref(proof["hold"])
                    and proof["credit"]["command"]["proof"] == decision_ref(proof["debit"]),
                    "unbound transfer")
            require(decision_ref(proof["hold"]) == observations["original_hold"],
                    "replacement hold")
            if observations["cut"] == "delivered":
                saved = reload(folder / "wallet-1.db", observations["original_hold"])
                require(valid(saved, 1, self.root, [request_ref(payment)], self.runtime)
                        and decision_ref(saved["hold"]) == observations["original_hold"],
                        "recipient receipt differs")
            observations["hold"] = decision_ref(proof["hold"])
            observations["credit"] = decision_ref(proof["credit"])
            return result

    return Resume


def child(folder, variant, cut):
    with patch.object(run, "Protocol", initial(folder, cut, {})):
        run.execute(sample(), variant, folder / "initial", faults=False)
    raise RuntimeError("interruption not reached")


def main():
    require(__debug__, "use Python without -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--child", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        require(args.child[0] in VARIANTS and args.child[1] in CUTS, "invalid subprocess case")
        child(args.folder, *args.child)
    root = args.folder
    root.mkdir(parents=True)
    results = []
    controls = {}
    for v in VARIANTS:
        dest = root / v
        dest.mkdir()
        with patch.object(run, "Protocol", initial(dest, None, {})):
            controls[v] = run.execute(sample(), v, dest / "control", faults=False)
    run.compare(list(controls.values()))
    for cut in CUTS:
        matched = []
        for v in VARIANTS:
            dest = root / v / cut
            dest.mkdir()
            proc = subprocess.run([sys.executable, "-B", __file__, str(dest), "--child", v, cut],
                                  timeout=90)
            require(proc.returncode == INTERRUPTED and (dest / "cut").read_text() == cut,
                    "unexpected child exit")
            info = dict(variant=v, cut=cut, resumed_rounds=0)
            with patch.object(run, "Protocol", recovery(dest, info)), \
                    patch.object(network, "request_proof", side_effect=AssertionError("re-sign")):
                row = run.execute(sample(), v, dest / "restarted", faults=False)
            matched.append(row)
            require([row["metrics"][k] for k in ("accepted", "rejected", "financial_slots", "blocks")]
                    == [1, 1, 4, 1], "unexpected postings")
            require(all(row[k] == controls[v][k] for k in ("results", "balances", "scenario_hash"))
                    and all(row["replay"][k] == controls[v]["replay"][k] for k in ("state", "order")),
                    "recovery differs from uninterrupted execution")
            info.update(state=row["replay"]["state"], order=row["replay"]["order"],
                        accepted=row["metrics"]["accepted"], rejected=row["metrics"]["rejected"],
                        slots=row["metrics"]["financial_slots"], blocks=row["metrics"]["blocks"])
            results.append(info)
            print("PASS", v, cut, info["resumed_rounds"], flush=True)
        run.compare(matched)
    require(len({(r["hold"], r["credit"]) for r in results}) == 1, "identity changed")
    (root / "commitment.json").write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
