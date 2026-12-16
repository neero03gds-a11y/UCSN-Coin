"""Reopen the v2 lab's drained scheduler and rebuild producer inputs from certified history."""
import os

from model import require
from h3_wallet_replica import encode, decode, digest
from h3_i3b3_local_blocks import frames, parent_block
from h3_i3b1_certified_blocks import new_mask


def atomic_json(path, value):
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as stream:
        stream.write(encode(value))
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(path)


def workload(directory, requested=None):
    original = decode((directory / "startup.json").read_bytes())
    path = directory / "workload.json"
    saved = decode(path.read_bytes()) if path.exists() else original
    for previous, candidate in ((original, saved), (saved, requested)):
        if candidate is not None:
            prefix = previous["blocks"]
            require({**candidate, "blocks": prefix} == previous and
                    candidate["blocks"][:len(prefix)] == prefix, "startup workload mismatch")
    return saved if requested is None else requested


def save_clock(directory, context, mesh, phase):
    require(not mesh.cpu.pending() and not any(mesh.queues.values()), "scheduler is still active")
    path = directory / "clock"
    path.mkdir(exist_ok=True)
    atomic_json(path / f"{context[1]}.json", dict(context=context, phase=phase, tick=mesh.t,
                fault=mesh.fault, nodes=sorted(mesh.cpu.q), cpu=dict(mesh.cpu.stats), stats=dict(mesh.stats)))


def load_clock(directory, context, mesh):
    path = directory / "clock" / f"{context[1]}.json"
    if not path.exists():
        return None  # Older journals predate the optional simulation clock.
    saved = decode(path.read_bytes())
    require(saved["context"] == context and type(saved["tick"]) is int and saved["tick"] >= 0,
            "scheduler checkpoint mismatch")
    mesh.t, mesh.fault = saved["tick"], saved["fault"]
    for node in saved["nodes"]:
        mesh.cpu.q[node]
    mesh.cpu.stats.clear()
    mesh.cpu.stats.update(saved["cpu"])
    mesh.stats.clear()
    mesh.stats.update(saved["stats"])
    return saved["phase"]


def restore_producer(protocol, replay, bodies, directory):
    """The replay already authenticated each order, parent and transfer. No wallet commands run here."""
    ledger = protocol.blocks
    protocol.requests.update(replay.runtime.requests)
    for body in bodies:
        cert = body["batch"]
        for replica in protocol.replicas.values():
            state = replica.load()
            replica.commit(state, cert)
            require(state["epoch"] == cert["epoch"], "unable to restore certified order")
            replica.save(state)
        p = body["payload"]
        for member in ([p] if p else []) + body.get("siblings", []):
            raw = encode(member)
            for peer in ledger.peers:
                require(peer.accept(raw) in ("accepted", "duplicate"), "missing certified graph history")
        if "q17" in body:
            checkpoint_hash = digest(body)
            for peer in ledger.peers:
                peer.work_rules.commit(body, checkpoint_hash)
        protocol.slots += len(body["rejected"])
        if p is None:
            continue
        k, producer, tick = p["k"], p["root"], p["tick"]
        require(k == len(ledger.blocks), "nonconsecutive scheduled block")
        # Advance the producer's deterministic parent selector and its RNG once per original proposal.
        selection = ledger.select(producer, tick)
        require(selection is not None and [list(v) for v in selection] ==
                [p["coord"], p["parents"], p["geom"], p["temp"]], "restored selector mismatch")
        b = parent_block(p)
        new_mask(ledger.blocks, ledger.masks, b.parents, k)
        ledger.blocks.append(b)
        for i in range(len(ledger.peers)):
            ledger.mark(i, k, tick)
        raw = encode(p)
        ledger.payloads[k] = raw
        count = len(frames(raw, k, producer))
        ledger.block_fragments += count
        ledger.block_messages += count * (len(ledger.peers) - 1)
        for j, record, proof in zip(p["tx"], p["records"], p["proofs"], strict=True):
            protocol.records[j], protocol.proofs[j] = tuple(record), proof
            ledger.success_times[j], ledger.first[j] = record[0], tick
            protocol.success.append(j)
            protocol.slots += 3
    protocol.root = replay.order_root
    tip = bodies[-1]
    ctx = [tip["prev"], tip["height"], tip["payload"]["h"] if tip["payload"] else None]
    phase = load_clock(directory, ctx, protocol.mesh)
    if phase is None:
        # Legacy logs sign proposal ticks but did not retain the post-vote scheduler.
        protocol.mesh.t = max((b["payload"]["tick"] for b in bodies if b["payload"]), default=0)
        protocol.mesh.stats.update(block_hops=ledger.block_messages,
                                   serialized_local_accept=len(ledger.peers) * len(ledger.payloads))
    else:
        require(phase == "done", "incomplete scheduler checkpoint")
