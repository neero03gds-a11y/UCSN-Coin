"""Reproduce the shared-runner S01 fault and restart checks on all three variants."""
import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest.mock import patch

from notice import workload, run, VARIANTS, require, i1, old, encode, decode
from hold_notices import NoticeProtocol, NoticeActor, verify_notice, final_credit, confirmed_credits
from network import batch, configure
from system_address import identity
from h3_transfer_proofs import payment_network
from h3_l2_canonical import decision_ref

CUTS = ("hold", "launch", "ack", "credit", "publish")
LOSSES = ("primary", "ack_loss", "both")
EXIT = 73


def sample():
    scenario = workload()
    scenario["blocks"] = scenario["blocks"][:1]
    scenario["blocks"][0]["payments"].pop(1)
    return scenario


def crash(out, variant, cut):
    def stop():
        (out / "cut").write_text(cut)
        os._exit(EXIT)

    launch = NoticeActor.launch
    receipt = NoticeProtocol.receive_notice
    start = i1.Replica.start

    def before_launch(actor, cert):
        if cut == "hold":
            stop()
        return launch(actor, cert)

    def before_ack(*args):
        ack = receipt(*args)
        if cut == "ack":
            stop()
        return ack

    def begin(replica, command):
        result = start(replica, command)
        if cut == "credit" and command["kind"] == "credit":
            stop()
        return result

    with ExitStack() as stack:
        stack.enter_context(patch.object(NoticeActor, "launch", before_launch))
        stack.enter_context(patch.object(NoticeProtocol, "receive_notice", before_ack))
        stack.enter_context(patch.object(i1.Replica, "start", begin))
        if cut == "launch":
            stack.enter_context(patch.object(NoticeProtocol, "after_launch", lambda *_: stop()))
        if cut == "publish":
            stack.enter_context(patch.object(NoticeProtocol, "publish", lambda *_: stop()))
        run.execute(sample(), variant, out / "interrupted", False, notice_state=out / "state")
    raise AssertionError("cut was not reached")


def receipts(folder, row):
    files = list(folder.glob("recipient*.db"))
    if not files:
        return 0
    require(len(files) == 1 and files[0].name == "recipient1.db", "wrong recipient")
    with closing(sqlite3.connect(files[0])) as db:
        records = db.execute("SELECT root,hold,packet FROM receipts").fetchall()
    require(len(records) == 1, "duplicate receipt")
    root, ref, raw = records[0]
    packet = decode(raw)
    with ExitStack() as stack:
        stack.enter_context(payment_network(identity(sample(), row["variant"])))
        configure(stack, len(sample()["opening"]))
        stack.enter_context(patch.object(batch, "EPOCHS", 1))
        def check(p, dest=1, parent=batch.GENESIS, current=root):
            return verify_notice(p, dest, 1, parent, current)
        require(root == row["replay"]["order"] and check(packet) == ref, "invalid saved evidence")
        require(not check(packet, dest=2) and not check(packet, parent="wrong")
                and not check(packet, current="wrong"), "unbound notice")
        for other in VARIANTS:
            if other != row["variant"]:
                with payment_network(identity(sample(), other)):
                    require(not check(packet), "foreign network notice")
        for field in ("hold", "batch"):
            bad = deepcopy(packet)
            bad[field]["responses"] = [bad[field]["responses"][0]] * 2
            require(not check(bad), "repeated voter accepted")
        bad = deepcopy(packet)
        bad["hold"]["command"]["amount"] += 1
        require(not check(bad), "mutated payment")
        require(ref == decision_ref(packet["hold"]), "hold changed")
    return 1


def trial(root, variant, case):
    work = root / variant / case
    work.mkdir(parents=True)
    state = work / "state"
    if case in CUTS:
        proc = subprocess.run([sys.executable, "-B", __file__, str(work), "--child", variant, case],
                              timeout=120)
        require(proc.returncode == EXIT and (work / "cut").read_text() == case, "unexpected crash")
    receive = NoticeProtocol.receive_notice

    def deliver(protocol, packet, dest, epoch, parent, root_hash, backup):
        if case == "both" or (case == "primary" and not backup):
            return None
        ack = receive(protocol, packet, dest, epoch, parent, root_hash, backup)
        return None if case == "ack_loss" and not backup else ack

    with ExitStack() as stack:
        if case in CUTS:
            stack.enter_context(patch("network.request_proof", side_effect=AssertionError("re-sign")))
        stack.enter_context(patch.object(NoticeProtocol, "receive_notice", deliver))
        row = run.execute(sample(), variant, work / "audit", False,
                          notice_state=None if case == "off" else state)
    m = row["metrics"]
    stored = receipts(state, row)
    require(stored == int(case not in ("off", "both")), "unexpected stored receipt")
    if case in LOSSES:
        require(m["notice_backup"] > 0 and
                bool(m["notice_unconfirmed"]) == (case == "both"), "missing fallback coverage")
    if case in ("direct", "both"):
        # Reopen the completed financial window. Existing ACKs suppress new
        # transport; final credit also retires a hold whose receipt was lost.
        with patch("network.request_proof", side_effect=AssertionError("re-sign")):
            replay = run.execute(sample(), variant, work / "replay", False, notice_state=state)
        require(replay["results"] == row["results"] and replay["balances"] == row["balances"]
                and receipts(state, replay) == stored, "late delivery changed settlement")
        require(replay["metrics"].get("notice_primary", 0) == 0 and
                replay["metrics"]["notice_final_restored"] == 3, "final hold retransmitted")
        row["offline_reopen"] = dict(resent=replay["metrics"].get("notice_primary", 0),
                                     retired=replay["metrics"]["notice_final_restored"],
                                     recipient_entries=1, hold_receipts=stored)
        for n in old.MEMBERS:
            with closing(sqlite3.connect(state / f"acks{n}.db")) as db:
                entries = list(confirmed_credits(db, 1))
                require(len(entries) == 1 and entries[0]["status"] == "credited"
                        and entries[0]["amount"] == 500000000, "missing final wallet entry")
                root_hash, ref, dest = db.execute("SELECT root,hold,recipient FROM final_credits").fetchone()
                require(dest == 1 and final_credit(db, root_hash, ref, dest)
                        and final_credit(db, root_hash, ref, 2) is None, "offline final credit lookup")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--child", nargs=2)
    args = parser.parse_args()
    if args.child:
        crash(args.folder, *args.child)
    results, controls = [], {}
    for case in ("off", "direct", *LOSSES, *CUTS):
        rows = []
        for v in VARIANTS:
            row = trial(args.folder, v, case)
            if case == "off":
                controls[v] = row
            require(row["balances"] == controls[v]["balances"] and row["results"] == controls[v]["results"]
                    and row["replay"]["order"] == controls[v]["replay"]["order"], "control mismatch")
            m = row["metrics"]
            require((m["accepted"], m["rejected"], m["financial_slots"]) == (1, 1, 4), "postings")
            rows.append(row)
            result = dict(variant=v, case=case, state=row["replay"]["state"], order=row["replay"]["order"],
                          **{k: m.get(k, 0) for k in ("accepted", "rejected", "financial_slots",
                            "notice_primary", "notice_backup", "notice_acks", "notice_unconfirmed")})
            if "offline_reopen" in row:
                result["offline_reopen"] = row["offline_reopen"]
            results.append(result)
            print("PASS", case, v, flush=True)
        run.compare(rows)
    scenario = workload()
    scenario["blocks"] = scenario["blocks"][:3]
    rows = []
    for v in VARIANTS:
        dest = args.folder / v / "notifier"
        dest.mkdir()
        control = run.execute(scenario, v, dest / "off", True)
        row = run.execute(scenario, v, dest / "on", True, notice_state=dest / "state")
        m = row["metrics"]
        require(row["results"] == control["results"] and row["balances"] == control["balances"]
                and row["replay"]["order"] == control["replay"]["order"], "outage changed settlement")
        require(m["notifier_outages_after_launch"] == 1 and m["offline_notices"] > 0
                and m["healed_actors"] == 3 and m["notice_stored"] == m["accepted"]
                and m.get("recipient_repairs", 0) + m.get("recipient_replays", 0) > 0,
                "missing outage or competing repair")
        rows.append(row)
        results.append(dict(variant=v, case="notifier", order=row["replay"]["order"],
                            state=row["replay"]["state"], **{k: m.get(k, 0) for k in
                            ("accepted", "rejected", "financial_slots", "healed_actors",
                             "notifier_outages_after_launch", "offline_notices", "notice_stored",
                             "recipient_repairs", "recipient_replays")}))
        print("PASS notifier", v, flush=True)
    run.compare(rows)
    (args.folder / "integrated.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
