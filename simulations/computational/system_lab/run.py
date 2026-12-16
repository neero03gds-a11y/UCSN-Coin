"""One-command research assembly. No real funds, sockets, or private credentials."""
import argparse
import json
import tempfile
import traceback
from pathlib import Path
from contextlib import ExitStack
from model import HERE, require, plain
from ucsn_units import ATOMS
from network import Protocol, VARIANTS, old
from h3_transfer_proofs import payment_network
from h3_wallet_replica import encode, decode, digest
from system_address import identity, join, SystemState, block_messages, work_profile
from system_index import SystemIndex
from checkpoint import Journal, opening, anchor, attest, recover, validate_transfers, checkpoint_blocks, Finalized, lock_voters
from checkpoint import derive_work
from checkpoint_lists import common_lists
from continuation import atomic_json, workload, save_clock, restore_producer


def execute(scenario, variant, directory, faults=True, *, notice_state=None, partitions=None, notice_factory=None):
    restarting = variant == "r2_v2" and directory.is_dir()
    with ExitStack() as stack:
        if restarting:
            stack.enter_context(lock_voters(directory))
            scenario = workload(directory, scenario)
        profile = validate_run(scenario, notice_state, partitions, notice_factory, variant)
        if not restarting:
            directory.mkdir()
            if variant == "r2_v2":
                stack.enter_context(lock_voters(directory))
        return run_locked(scenario, variant, directory, faults, notice_state, partitions, notice_factory,
                          restarting, profile)


def validate_run(scenario, notice_state, partitions, notice_factory, variant=None):
    require(bool(scenario["blocks"]), "empty script")
    require(notice_factory is None or notice_state is not None, "custom notice driver needs durable state")
    require(not partitions or (notice_state is not None and
            all(type(h) is int and 1 <= h <= len(scenario["blocks"]) for h in partitions)),
            "partition trial needs a durable admission run and valid epochs")
    profile = work_profile(scenario, variant)
    modes = getattr(profile, "MODES", ("direct", "aux"))
    for block in scenario["blocks"]:
        require(block.get("work_mode") in modes if profile else "work_mode" not in block,
                "work mode and network profile disagree")
    return profile


def run_locked(scenario, variant, directory, faults, notice_state, partitions, notice_factory, restarting, profile):
    if not restarting and variant == "r2_v2":
        atomic_json(directory / "startup.json", scenario)
        (directory / "voters").mkdir()
    engines = [opening(scenario, indexed=True, variant=variant) for _ in old.MEMBERS]
    prev = anchor(scenario, variant)
    results = []
    with tempfile.TemporaryDirectory() as work, ExitStack() as stack:
        start = 0
        if restarting:
            from resume import verify_tip
            saved = workload(directory)
            startup, replays = verify_tip(directory, saved, stack)
            start, prev = startup["heights"], startup["checkpoint"]
            if start == len(scenario["blocks"]):
                return startup
            engines = [r.engine for r in replays]
        manifest = identity(scenario, variant)
        stack.enter_context(payment_network(manifest))
        journals = [Journal(directory / f"replica{i}.db") for i in old.MEMBERS]
        for journal in journals:
            stack.callback(journal.close)
        args = (stack, Path(work), variant, len(scenario["blocks"]), faults, len(scenario["opening"]))
        if variant == "r2_v2":
            args += (directory / "voters",)
        if notice_state is None:
            protocol = Protocol(*args)
        else:
            from hold_notices import NoticeProtocol, lock_run
            lock_run(stack, notice_state, digest(scenario), variant)
            factory = NoticeProtocol if notice_factory is None else notice_factory
            protocol = factory(*args, settlement_path=notice_state)
        protocol.time_unit = engines[0].unit
        peers = scenario.get("peer_networks")
        advertised = manifest if peers is None else peers[variant]
        for replica in protocol.replicas.values():
            replica.system_address = join(manifest, advertised)
        for peer in protocol.blocks.peers:
            peer.system_address = join(manifest, advertised)
            if profile:
                peer.work_rules = profile.Rules(manifest, encode)
            SystemIndex(peer, peer.system_address, protocol.runtime.owners)
        if not restarting:
            atomic_json(directory / "network.json", manifest)
        address = manifest["system_address"]
        system_states = [SystemState(replica.system_address, protocol.runtime.owners)
                         for replica in protocol.replicas.values()]
        voters = [protocol.blocks.peers[i] for i in old.MEMBERS]
        finalized = [Finalized() for _ in voters]
        if restarting:
            bodies = [decode(raw)["body"] for _, _, raw in journals[0].records()]
            restore_producer(protocol, replays[0], bodies, directory)
            faults = protocol.mesh.fault
            system_states = [r.system for r in replays]
            finalized = [r.finalized for r in replays]
            results = [body["result"] for body in bodies]
        cursors = [0 if restarting else peer.db.execute("SELECT max(rowid) FROM blocks").fetchone()[0]
                   for peer in voters]
        committed_siblings = []
        for h, block in enumerate(scenario["blocks"][start:], start + 1):
            system_roots = None
            protocol.blocks.system_payload = None
            if "system_messages" in block:
                messages = block_messages(block, variant)
                system_roots = protocol.receive_system_messages(messages, system_states)
                protocol.blocks.system_payload = dict(address=address, messages=messages, state=system_roots[0])
            times = protocol.synchronize(h, engines[0].last, block["clock"])
            requests = [e.requests(block, e.seconds(t)) for e, t in zip(engines, times)]
            require(requests[0] == requests[1] == requests[2], "fee mismatch")
            balances = engines[0].balances()
            if partitions and h in partitions:
                protocol.settle_partition(h, requests[0], balances, partitions[h])
            certs = protocol.agree(h, requests[0])
            outcomes, rejected, states = protocol.settle(h, balances, certs)
            publish = any(outcomes.values()) or system_roots is not None
            if profile:
                protocol.blocks.work_mode = block["work_mode"]
            payload = protocol.publish(block["miner"], outcomes) if publish else None
            lists = [[] for _ in voters]
            if variant == "r2_v2":
                primary = payload["h"] if publish else None
                for i, peer in enumerate(voters):
                    for rowid, k, block_hash in peer.db.execute(
                            "SELECT rowid,k,h FROM blocks WHERE rowid>? ORDER BY rowid", (cursors[i],)):
                        if k >= peer.initial and block_hash != primary and block_hash not in finalized[i].hashes:
                            lists[i].append((k, block_hash))
                        cursors[i] = rowid
                    lists[i].sort()
                if restarting and h > len(saved["blocks"]):
                    # Only persist a newly submitted epoch once its normal input checks have passed.
                    atomic_json(directory / "workload.json", {**scenario, "blocks": scenario["blocks"][:h]})
                context = [prev, h, primary]
                def persist_clock(phase):
                    save_clock(directory, context, protocol.mesh, phase)
                persist_clock("start")
                lists = common_lists(protocol.mesh, voters, lists, context, journals, digest(certs[0]),
                                     dict(batch=certs[0], rejected=plain(rejected)),
                                     before_revote=lambda: persist_clock("revote"))
                persist_clock("done")
            votes = []
            for i, e in enumerate(engines):
                peer = voters[i]
                local = decode(peer.raw(payload["k"], payload["h"])) if publish else None
                siblings = [decode(peer.raw(k, block_hash)) for k, block_hash in lists[i]]
                siblings.sort(key=lambda member: member["h"])
                group = checkpoint_blocks(local, siblings, variant, block["miner"], finalized[i])
                verified, accounts = validate_transfers(protocol.runtime, e.balances(), requests[i],
                    decode(certs[i]["value"]), local, plain(rejected))
                require(verified == outcomes and accounts == states, "local proof disagreement")
                result = e.apply_step(block, verified, bool(group), members=group)
                require(all(accounts[k]["balance"] == b + result["net"].get(str(k), 0)
                            for k, b in enumerate(balances)), "L2 vs net posting")
                body = dict(height=h, prev=prev, input=block, payload=local, batch=certs[0],
                            rejected=plain(rejected), transfer_root=digest(plain(accounts)), result=result)
                if siblings:
                    body["siblings"] = siblings
                if system_roots is not None:
                    require(local["system"]["state"] == system_roots[i], "wrong graph commitment")
                    body["system_root"] = system_roots[i]
                derive_work(body, peer, group, e.unit)
                votes.append(attest(i, digest(body)))
            record = dict(body=body, votes=votes)
            if faults and h == 2:
                db = journals[2]
                before = db.records(), db.balances()
                try:
                    db.commit(record, engines[2].snapshot(), fail=True)
                except InterruptedError:
                    require(before == (db.records(), db.balances()), "rollback failed")
                else:
                    raise AssertionError("fault did not fire")
            for e, journal, history in zip(engines, journals, finalized, strict=True):
                prev = journal.commit(record, e.snapshot())
                history.record(body)
                require(journal.balances() == e.balances(), "postings")
            if "q17" in body:
                for peer in protocol.blocks.peers:
                    peer.work_rules.commit(body, prev)
            committed_siblings.extend(siblings)
            if notice_state is not None:
                protocol.remember_final_credit(record)
            results.append(result)
        if committed_siblings:
            protocol.sync_siblings(committed_siblings)
        metrics = protocol.audit()
    logs = []
    for i in old.MEMBERS:
        j = Journal(directory / f"replica{i}.db")
        try:
            require(j.balances() == engines[i].balances(), "durability")
            logs.append(j.records())
        finally:
            j.close()
    require(logs[0] == logs[1] == logs[2], "durable journal divergence")
    with tempfile.TemporaryDirectory() as work:
        dest = Path(work) / "rebuild" if restarting else directory / "rebuild"
        original = decode((directory / "startup.json").read_bytes()) if restarting else None
        restored = recover(logs[:2] if faults else logs, scenario, variant, dest, original=original)
    require(restored["checkpoint"] == prev and restored["state"] == results[-1]["state"]
            and restored["order"] == metrics["order_root"], "recovered state mismatch")
    if restarting:
        return dict(startup, heights=restored["heights"], checkpoint=restored["checkpoint"],
                    actions=startup["actions"] + ["appended"] * (restored["heights"] - start),
                    balances=engines[0].balances())
    return dict(variant=variant, metrics=metrics, replay=restored, results=results,
                balances=engines[0].balances(), supply_cap=engines[0].cfg.total_atoms,
                faults=faults, scenario_hash=digest(scenario))


def compare(summaries):
    # Pin the required systems independently of the loop producing the rows.
    require(tuple(r["variant"] for r in summaries) == ("r2_v1", "r2_v2", "dag2"),
            "expected R2-P9 v1, R2-P9 v2 and DAG-2 exactly once, in order")
    first = summaries[0]
    for r in summaries:
        require(type(r["faults"]) is bool and r["faults"] == first["faults"],
                "different fault settings")
        require(r["scenario_hash"] == first["scenario_hash"] and
                r["supply_cap"] == first["supply_cap"], "different workload or supply")
        require(r["results"] == first["results"] and r["balances"] == first["balances"],
                "economic divergence")
        m = r["metrics"]
        require(m["directed_edges"] == (556 if r["variant"] == "r2_v2" else 536),
                "unexpected network for variant")
        require(m["p9_checks"] == (0 if r["variant"] == "dag2" else m["blocks"]),
                "unexpected block selector")
        published = sum(event.get("published", True) for event in r["results"])
        require(m["peers"] == 64 and r["results"] and published == m["blocks"],
                "incomplete block run")
        require(r["replay"]["order"] == m["order_root"] and
                r["replay"]["state"] == r["results"][-1]["state"], "replay divergence")
        for key in ("financial_slots", "accepted", "rejected", "blocks", "order_root"):
            require(r["metrics"][key] == summaries[0]["metrics"][key], key)
        require(m["financial_slots"] == 3*m["accepted"] + m["rejected"], "slot count")
        require(m["serialized_local_accept"] == m["blocks"] * m["peers"], "peer count")


def dag_reference():
    """Replay the standard workload using the 10 reward-bearing blocks/s reference."""
    scenario = json.loads((HERE / "scenario.json").read_text(encoding="utf-8"))
    scenario["policy"].update(total_atoms=180_000_000_000 * ATOMS, block_cycle=1_260_000_000)
    return scenario


def run_all(scenario, root, faults, notice_state=None):
    # Keep successful siblings and each failure diagnostic for investigation.
    summaries, failed = [], []
    raw = encode(scenario)
    for v in VARIANTS:
        try:
            options = {} if notice_state is None else {"notice_state": notice_state / v}
            row = execute(decode(raw), v, root / v, faults, **options)
            (root / (v + ".json")).write_text(json.dumps(row, indent=2, sort_keys=True) + "\n")
            summaries.append(row)
            print(v, row["metrics"]["accepted"], row["metrics"]["rejected"], row["replay"]["state"], flush=True)
        except Exception:
            failed.append(v)
            (root / (v + ".error.txt")).write_text(traceback.format_exc(), encoding="utf-8")
    require(not failed, "failed variants (see .error.txt): " + ", ".join(failed))
    compare(summaries)


def export_checkpoints(directory, destination):
    """Export the producer's finalized envelopes for delivery to standalone nodes."""
    destination.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        journal = Journal(directory / "replica0.db")
        stack.callback(journal.close)
        for height, root, raw in journal.records():
            record = decode(raw)
            require(digest(record["body"]) == root, "bad export root")
            path = destination / f"{height}.json"
            if path.exists():
                require(path.read_bytes() == raw, "export directory contains another history")
            else:
                atomic_json(path, record)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O. Upstream code requires assertions.")
    p = argparse.ArgumentParser(description=__doc__)
    profile = p.add_mutually_exclusive_group()
    profile.add_argument("--scenario", type=Path)
    profile.add_argument("--dag8", action="store_true", help="180 billion UCSN DAG reference, 8 decimals")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--v2", action="store_true", help="run a single R2-P9 v2 ledger")
    p.add_argument("--clean", action="store_true", help="omit fault injections")
    p.add_argument("--notice-state", type=Path, help="enable S01 notices; retain signed order and wallet state here; repeating the command creates a fresh audit")
    p.add_argument("--export-checkpoints", type=Path, help="export finalized v2 envelopes as numbered JSON files")
    a = p.parse_args()
    if a.export_checkpoints and not a.v2:
        p.error("--export-checkpoints requires --v2")
    if a.notice_state is None and a.out.is_dir():
        # Both the individual variant directory and the comparison runner's
        # original output root are valid startup paths.
        stores = ([a.out] if (a.out / "startup.json").is_file() else
                  [p.parent for p in a.out.glob("[0-9]*/r2_v2/startup.json")])
        if stores:
            requested = dag_reference() if a.dag8 else (json.loads(a.scenario.read_text()) if a.scenario else None)
            if requested is not None and len(stores) > 1:
                stores = [p for p in stores if p.parent.name == str(requested["policy"]["miner_percent"])]
            require(len(stores) == 1, "select a specific v2 run directory")
            result = execute(requested, "r2_v2", stores[0], not a.clean)
            if a.export_checkpoints:
                export_checkpoints(stores[0], a.export_checkpoints)
            print(json.dumps(result))
            return
    scenario = dag_reference() if a.dag8 else json.loads((a.scenario or HERE / "scenario.json").read_text(encoding="utf-8"))
    if a.v2:
        result = execute(scenario, "r2_v2", a.out, not a.clean, notice_state=a.notice_state)
        if a.export_checkpoints:
            export_checkpoints(a.out, a.export_checkpoints)
        print(json.dumps(result))
        return
    split = scenario["policy"]["miner_percent"]
    output = a.out
    if a.notice_state is not None and output.is_dir():
        previous = output / str(split) / "input.json"
        require(previous.is_file() and previous.read_bytes() == encode(scenario),
                "existing output does not match the requested input")
        output = Path(tempfile.mkdtemp(prefix="audit-", dir=output))
    else:
        output.mkdir(parents=True, exist_ok=False)
    root = output / str(split)
    root.mkdir()
    (root / "input.json").write_bytes(encode(scenario))
    run_all(scenario, root, not a.clean, a.notice_state)
    print("PARITY PASS", split, flush=True)
    if a.notice_state is not None:
        print("Audit", root, flush=True)


if __name__ == "__main__":
    main()
