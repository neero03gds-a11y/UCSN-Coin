"""S02 Q10: isolate one ordering replica after restart and heal before settlement."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from unittest.mock import patch

from admission_recovery import (EXIT, VARIANTS, NoticeProtocol, audit_credits, batch, execute,
                                inspect, no_sign, old, require, scenario, stop, stores)
from network import decode

HERE = Path(__file__).resolve()
CUTS = ("split", "pairs", "covered")


def isolate(protocol, epoch, requests, offline, before, info):
    nodes = protocol.replicas
    mesh = protocol.mesh
    live = [n for n in nodes if n != offline]
    expected = set(requests)
    available = {p["request"]["tx"] for n in live for p in before[n]["pending"].values()}
    original_root = protocol.root
    start = mesh.t
    skipped = mesh.stats["unavailable_replies"]
    send = mesh.message

    def checked(kind, src, dst, body, deliver):
        require(src in live and dst in live, "message crossed partition")
        return send(kind, src, dst, body, deliver)

    def forbidden(*args, **kwargs):
        raise AssertionError("isolated replica used")

    with patch.object(nodes[offline], "load", forbidden), patch.object(nodes[offline], "save", forbidden), \
         patch.object(nodes[offline], "receive", forbidden), patch.object(mesh, "message", checked):
        require(not protocol.advance_partition(epoch, requests, [offline]), "singleton ordered")
        decided = protocol.advance_partition(epoch, requests, live)
        require(decided == (available == expected), "unexpected majority result")
        for n in live:
            state = nodes[n].load()
            if decided:
                cert = state["certs"][str(epoch)]
                require(state["epoch"] == epoch and sorted(m["src"] for m in cert["responses"]) == live
                        and state["root"] == info["order"], "wrong connected decision")
            else:
                require(state == before[n], "incomplete group changed state")
    blocked = mesh.stats["unavailable_replies"] - skipped
    require(not decided or blocked > 0, "missing partition traffic")
    require(nodes[offline].load() == before[offline] and protocol.root == original_root
            and not (protocol.path / f"window{epoch}").exists(), "premature financial progress")
    info.update(missing=sorted(expected - available), decided_before_rejoin=decided,
                blocked_messages=blocked, partition_ticks=mesh.t-start)


def run(job, interrupt=False):
    source, out, variant, cut, offline = job
    before, pending = inspect(source, cut)
    data = scenario(variant)
    baseline = json.loads(HERE.with_name("publication_overlap.json").read_text())
    ref = next(r for r in baseline if r["variant"] == variant and r["load"] == "burst"
               and r["schedule"] == "overlap")
    info = dict(variant=variant, cut=cut, offline=offline, pending=pending, order=ref["order"])
    state = copytree(source / "original/state", out / ("cut-state" if interrupt else "state"))
    agree = NoticeProtocol.agree

    def partition(protocol, epoch, requests):
        if epoch != 4:
            return agree(protocol, epoch, requests)
        require([node.load() for node in protocol.replicas.values()] == before,
                "admission changed during prior settlement")
        isolate(protocol, epoch, requests, offline, before, info)
        if interrupt:
            require(info["decided_before_rejoin"], "cut without certificate")
            os._exit(EXIT)
        t = protocol.mesh.t
        if info["decided_before_rejoin"]:
            with patch.object(batch.Node, "start", side_effect=AssertionError("second vote")):
                certs = agree(protocol, epoch, requests)
        else:
            certs = agree(protocol, epoch, requests)
        info["rejoin_ticks"] = protocol.mesh.t - t
        require(not (state / "window4").exists(), "settlement before rejoin")
        # Deliver an old signed request and the decision again through the normal mesh.
        nodes = protocol.replicas
        snapshot = [node.load() for node in nodes.values()]
        src = next(n for n in nodes if n != offline)
        body = decode(certs[src]["value"])[0]
        protocol.dispatch(nodes, [nodes[src].packet(offline, "request", body=body),
                                  nodes[src].packet(offline, "cert", cert=certs[src])])
        protocol.mesh.drain()
        require(snapshot == [node.load() for node in nodes.values()], "duplicate changed order")
        info["duplicates_ignored"] = True
        return certs

    def verify(path, attempt):
        row = execute(data, variant, out / attempt, False, notice_state=path)
        m = row["metrics"]
        require(row["balances"] == ref["balances"] and
                all(row["replay"][k] == ref[k] for k in ("order", "state")) and
                all(m[k] == ref[k] for k in ("accepted", "rejected")), "financial divergence")
        ids = audit_credits(path, out / attempt, data)
        after = stores(path)
        for previous, s in zip(before, after, strict=True):
            require(all(s["certs"][k] == v for k, v in previous["certs"].items())
                    and s["epoch"] == 4 and s["root"] == ref["order"] and not s["pending"]
                    and len(s["done"]) == len(set(s["done"])) == 12, "invalid order history")
        if attempt == "resume":
            early = info["decided_before_rejoin"]
            restored = m.get("returning_requests", 0)
            require(restored == (3-len(pending[offline]) if early else 0)
                    and m.get("order_copies_restored", 0) == int(early), "unexpected repair count")
            info.update(restored_requests=restored, credited=ids, accepted=m["accepted"],
                        rejected=m["rejected"], balances=row["balances"], state=ref["state"])
        else:
            require(ids == info["credited"], "credits changed")
            if attempt == "repeat":
                require(not any(m.get(k, 0) for k in ("notice_primary", "order_copies_restored",
                        "returning_requests", "order_late_starts")), "repeat generated new work")
        return after

    with no_sign():
        with patch.object(NoticeProtocol, "agree", partition):
            if interrupt:
                execute(data, variant, out / "interrupted", False, notice_state=state)
                raise AssertionError("cut missed")
            completed = verify(state, "resume")
        require(verify(state, "repeat") == completed, "replay changed order")
        info["repeat_unchanged"] = True
        if cut == "pairs":
            cmd = [sys.executable, "-B", str(HERE), str(out), "--interrupt",
                   str(source), variant, cut, str(offline)]
            require(subprocess.run(cmd).returncode == EXIT, "missing process stop")
            saved = out / "cut-state"
            partial = stores(saved)
            require(partial[offline] == before[offline] and not (saved / "window4").exists()
                    and sum("4" in s["certs"] for s in partial) == 2, "wrong persisted cut")
            with patch.object(batch.Node, "start", side_effect=AssertionError("revote after stop")):
                require(verify(saved, "second") == completed, "restart changed order")
            info["restart_before_rejoin"] = True
    print("PASS", variant, cut, offline, info["decided_before_rejoin"], info["rejoin_ticks"], flush=True)
    (out / "result.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source", type=Path, help="Reuse saved admission_recovery.py cuts")
    mode.add_argument("--interrupt", nargs=4)
    args = parser.parse_args()
    if args.interrupt:
        source, variant, cut, offline = args.interrupt
        return run((Path(source), args.folder, variant, cut, int(offline)), interrupt=True)
    args.folder.mkdir()
    folder = args.source or args.folder
    sources = [(folder / f"{v}-{c}", v, c) for c in CUTS for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        if not args.source:
            list(pool.map(stop, sources))
        jobs = [(s, args.folder / f"{v}-{c}-{n}", v, c, n) for s, v, c in sources for n in old.MEMBERS]
        rows = list(pool.map(run, jobs))
    with (args.folder / "partition_recovery.json").open("x") as f:
        json.dump(rows, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
