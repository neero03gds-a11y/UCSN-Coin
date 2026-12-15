"""S02.3: keep one order and wallet endpoint isolated through L2 execution."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import json
import os
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from unittest.mock import patch

from admission_recovery import (EXIT, VARIANTS, NoticeProtocol, audit_credits, batch, execute,
                                inspect, no_sign, old, require, scenario, stop, stores)
from partition_recovery import CUTS
from network import i1

HERE = Path(__file__).resolve()
STOPS = ("first_debit", "before_rejoin", "during_replay")


def baseline(job):
    folder, variant = job
    row = execute(scenario(variant), variant, folder / variant, False,
                  notice_state=folder / (variant + "-state"))
    (folder / (variant + ".json")).write_text(json.dumps(row))


def isolated(protocol, epoch, requests, balances, live, before, info, interrupt):
    offline = info["offline"]
    nodes, mesh = protocol.replicas, protocol.mesh
    require([node.load() for node in nodes.values()] == before, "wrong admission boundary")
    original_root = protocol.root
    initial = mesh.t
    original = mesh.message
    opener = protocol.open_actor
    dormant = protocol.ack_logs[offline]

    def forbid(*args, **kwargs):
        raise AssertionError("isolated endpoint accessed")

    def checked(kind, src, dst, body, deliver):
        require(offline not in (src, dst), "isolated endpoint traffic")
        return original(kind, src, dst, body, deliver)

    def opened(node, path):
        require(node in live, "opened offline wallets")
        return opener(node, path)

    with ExitStack() as stack:
        for name in ("load", "save", "receive"):
            stack.enter_context(patch.object(nodes[offline], name, forbid))
        stack.enter_context(patch.object(mesh, "message", checked))
        stack.enter_context(patch.object(protocol, "open_actor", opened))
        dormant.set_authorizer(lambda *args: 1)  # SQLite DENY
        stack.callback(dormant.set_authorizer, None)
        outcomes = SETTLE(protocol, epoch, requests, balances, live)
    require(nodes[offline].load() == before[offline] and protocol.root == original_root,
            "changed detached store or order cursor")
    window = protocol.path / f"window{epoch}"
    require(not list(window.glob(f"w*n{offline}.sqlite")) and
            not (window / f"store{offline}.sqlite").exists(), "early returnee database")
    require((outcomes is None) == bool(info["missing"]), "wrong partition result")
    if outcomes is None:
        require(not window.exists() and all(nodes[n].load() == before[n] for n in live),
                "progress without all originals")
    else:
        require(outcomes == {27: True, 30: True, 33: False}, "wrong detached settlement")
        require(all(nodes[n].load()["root"] == info["order"] for n in live),
                "order does not match control")
        if interrupt == "before_rejoin":
            os._exit(EXIT)
    info.update(before_rejoin=outcomes, partition_ticks=mesh.t - initial)
    return outcomes


SETTLE = NoticeProtocol.settle_partition


def run(job, interrupt=None):
    source, out, variant, cut, offline = job
    before, pending = inspect(source, cut)
    data = scenario(variant)
    control = json.loads((source.parent / (variant + ".json")).read_text())
    live = tuple(n for n in old.MEMBERS if n != offline)
    missing = set().union(*pending) - set().union(*(pending[n] for n in live))
    info = dict(variant=variant, cut=cut, offline=offline, missing=sorted(missing),
                order=control["replay"]["order"])
    state = copytree(source / "original/state", out / ("cut-state" if interrupt else "state"))
    save, start, agree = i1.Replica.save, i1.Replica.start, NoticeProtocol.agree
    replayed = 0

    def stop_after_write(wallet, snapshot):
        nonlocal replayed
        save(wallet, snapshot)
        certs = snapshot["certs"]
        if not certs or certs[str(len(certs))]["command"]["tx"] not in (27, 30, 33):
            return
        if interrupt == "first_debit" and certs[str(len(certs))]["command"]["kind"] == "debit":
            os._exit(EXIT)
        if interrupt == "during_replay" and wallet.node == offline:
            replayed += 1
            if replayed == 3:
                os._exit(EXIT)

    def check_vote(wallet, command):
        if not missing and command["tx"] in (27, 30, 33):
            require(wallet.node in live and "before_rejoin" not in info, "wallet revote at rejoin")
        return start(wallet, command)

    def split(protocol, h, requests, balances, reachable):
        return isolated(protocol, h, requests, balances, reachable, before, info, interrupt)

    def rejoin(protocol, h, requests):
        t = protocol.mesh.t
        with ExitStack() as stack:
            if h == 4 and not missing:
                stack.enter_context(patch.object(batch.Node, "start", side_effect=AssertionError("revote")))
            certs = agree(protocol, h, requests)
        if h == 4:
            info["order_rejoin_ticks"] = protocol.mesh.t - t
        return certs

    def verify(path, attempt, **options):
        row = execute(data, variant, out / attempt, False, notice_state=path, **options)
        m = row["metrics"]
        require(all(row[k] == control[k] for k in ("results", "balances", "scenario_hash"))
                and all(row["replay"][k] == control["replay"][k] for k in ("state", "order"))
                and all(m[k] == control["metrics"][k] for k in ("accepted", "rejected", "financial_slots")),
                "financial divergence")
        ids = audit_credits(path, out / attempt, data)
        after = stores(path)
        require(all(s["root"] == info["order"] and not s["pending"] and len(set(s["done"])) == 12
                    for s in after), "invalid order history")
        applied = m.get("partition_applied", 0)
        require(applied == m.get("partition_duplicates", 0), "replay was not idempotent")
        if attempt == "resume":
            require(applied == (0 if missing else 7), "incomplete catch-up")
            info.update(applied=applied, duplicates=m.get("partition_duplicates", 0),
                        wallet_rejoin_ticks=m.get("partition_repair_ticks", 0),
                        settlement_ticks=m.get("partition_settlement_ticks", 0),
                        credited=ids, rejected=m["rejected"], balances=row["balances"],
                        state=row["replay"]["state"])
        elif attempt == "repeat":
            require(not (applied or m.get("notice_primary") or m.get("order_copies_restored")),
                    "repeated financial work")
        else:
            require(applied == (4 if offline == 2 else 7), "restart ignored saved progress")
        return after

    with no_sign():
        with patch.object(NoticeProtocol, "settle_partition", split), \
             patch.object(NoticeProtocol, "agree", rejoin), patch.object(i1.Replica, "start", check_vote):
            if interrupt:
                with patch.object(i1.Replica, "save", stop_after_write):
                    execute(data, variant, out / "interrupted", False, notice_state=state,
                            partitions={4: live})
                raise AssertionError("missed process stop")
            complete = verify(state, "resume", partitions={4: live})
        require(verify(state, "repeat") == complete, "second replay changed order")
        if cut == "pairs":
            cmd = [sys.executable, "-B", str(HERE), str(out), "--interrupt",
                   str(source), variant, cut, str(offline)]
            require(subprocess.run(cmd).returncode == EXIT, "wrong process exit")
            saved = out / "cut-state"
            require(sum("4" in s["certs"] for s in stores(saved)) == (3 if offline == 2 else 2),
                    "wrong recovery boundary")
            with patch.object(batch.Node, "start", side_effect=AssertionError("order revote")):
                require(verify(saved, "restart") == complete, "different order after crash")
            info["hard_stop"] = STOPS[offline]
    (out / "result.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    print("PASS", variant, cut, offline, info["applied"], flush=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--interrupt", nargs=4)
    args = parser.parse_args()
    if args.interrupt:
        source, variant, cut, offline = args.interrupt
        return run((Path(source), args.folder, variant, cut, int(offline)), STOPS[int(offline)])
    args.folder.mkdir()
    folder = args.folder / "inputs"
    folder.mkdir()
    sources = [(folder / f"{v}-{c}", v, c) for c in CUTS for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(baseline, [(folder, v) for v in VARIANTS]))
        list(pool.map(stop, sources))
        jobs = [(s, args.folder / f"{v}-{c}-{n}", v, c, n) for s, v, c in sources for n in old.MEMBERS]
        rows = list(pool.map(run, jobs))
    with (args.folder / "partition_settlement.json").open("x") as f:
        json.dump(rows, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
