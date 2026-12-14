"""Consecutive live agreement cohorts after native admission on each I4 physical transport."""
import argparse
import json
import tempfile
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import h3_l2_batch_agreement as batch
from h3_i4b2b_workload import groups
import run_h3_l2_integrated_i4b2b3c3_physical as physical


def run(w, historical, path, variant, ledger, epochs=1):
    p = physical
    stats = Counter()
    cpu = p.c1.NativeCPU()
    frames = p.scaled.i2c.Frames(stats)
    verifier = p.scaled.verifier(w)
    cohorts = groups(w)[:epochs]
    assert len(cohorts) == epochs
    expected_done = []
    previous_root = batch.GENESIS
    epoch = 1
    admitted = {}
    transport = p.SeparatePhysicalWire if variant == "r2_v2" else p.SharedPhysicalWire

    def verify(body):
        return verifier.request(p.encode(body).decode())

    with ExitStack() as stack:
        ingress = {}
        replicas = {}
        for n in p.old.MEMBERS:
            ingress[n] = p.prior.ScaledUserNode(n, path, historical[n], stats, w)
            stack.callback(ingress[n].close)
            replicas[n] = batch.Node(n, path / f"live{n}.sqlite", p.old.MEMBERS, p.old.KEYS, verify)
            stack.callback(replicas[n].close)
            assert replicas[n].load()["root"] == batch.GENESIS
        wire = transport("neighbor", "branch_pause", p.prior.SEED, stats, cpu, ledger,
                         ingress, path, dispersion=True, helper=False, adaptive=False,
                         regional=False, negotiated=False, retry=False, loss=False,
                         open_routes=False, physical_fault="none")
        wire.install_workload(w)
        stack.callback(wire.block_stage.close)
        stack.enter_context(patch.object(p.c1, "NativeIntentFIFO", p.c2.UnifiedSystemFIFO))
        stack.enter_context(patch.object(p.i1.batch, "REQUESTS", w["requests"]))
        stack.enter_context(patch.object(p.i1.batch, "verify", verify))
        stack.enter_context(patch.object(batch, "EPOCHS", epochs))
        sent = Counter()
        received = Counter()

        def dispatch(messages):
            for message in messages:
                a, b = message["src"], message["dst"]
                sent[p.encode(message)] += 1
                for piece in p.fragment(message):
                    if a == b:
                        cpu.add(b, "batch_local", p.RECEIVE,
                                lambda a=a, b=b, piece=piece: deliver(a, b, piece))
                    else:
                        cpu.add(a, "batch_send", p.POLL,
                                lambda a=a, b=b, piece=piece: wire.submit(a, b, piece, tick))

        def deliver(a, b, piece):
            message = frames.receive(a, b, piece, tick)
            if message is not None:
                assert (a, b) == (message["src"], message["dst"])
                received[p.encode(message)] += 1
                dispatch(replicas[b].receive(message))

        phase = "admission"
        for tick in range(12000 * epochs):
            frames.expire(tick)
            for a, b, piece, endpoint in wire.tick(tick):
                cpu.add(endpoint, "batch_receive", p.RECEIVE,
                        lambda a=a, b=b, piece=piece: deliver(a, b, piece))
            if tick < 400 or wire.pending() or cpu.pending() or frames.buffers:
                continue
            if phase == "admission":
                for n, node in ingress.items():
                    if n not in admitted:
                        admitted[n] = {j: (ref, body) for j, ref, body in node.user_rows()}
                        assert len(admitted[n]) == 720
                    rows = admitted[n]
                    for j in cohorts[epoch - 1]:
                        ref, raw = rows[j]
                        assert ref == w["refs"][j]
                        dispatch(replicas[n].ingest(json.loads(raw)))
                phase = "agreement"
            elif all(replica.load()["epoch"] == epoch for replica in replicas.values()):
                expected = sorted(w["refs"][j] for j in cohorts[epoch - 1])
                assert not set(expected).intersection(expected_done)
                expected_done.extend(expected)
                roots = set()
                for replica in replicas.values():
                    state = replica.load()
                    cert = state["certs"][str(epoch)]
                    assert batch.verify_cert(cert, p.old.MEMBERS, p.old.KEYS, verify)
                    assert cert["prev"] == previous_root and batch.batch_ids(cert["value"], verify) == expected
                    assert state["done"] == expected_done and not state["pending"] and not state["deferred"]
                    roots.add(state["root"])
                reference = historical[p.old.MEMBERS[0]]["certs"][str(epoch)]
                assert roots == {batch.batch_root(previous_root, epoch, reference["value"], verify)}
                previous_root = roots.pop()
                if epoch == epochs:
                    break
                epoch += 1
                phase = "admission"
            else:
                for replica in replicas.values():
                    if replica.load()["epoch"] < epoch:
                        dispatch(replica.tick(tick))
        else:
            raise AssertionError(("live batch timeout", variant, phase))
        assert sent and sent == received and cpu.report().get("cpu_completed_batch_receive", 0) > 0
        usage = cpu.report()
        assert usage["cpu_max_node_slot_msu"] <= 8000
        assert max(stats["m1_max_port_rx"], stats["m1_max_port_tx"]) <= p.NODE_CAP
        assert stats["m1_max_edge"] <= p.EDGE_CAP
        return dict(variant=variant, root=previous_root, epochs=epochs, ticks=tick, messages=sum(sent.values()),
                    remote_frames=usage["cpu_completed_batch_receive"], certified_requests=len(expected_done))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, choices=range(1, 246), default=2)
    args = parser.parse_args()
    w = physical.scaled.generate()
    historical, _ = physical.scaled.evidence(w, args.prior)
    with args.out.open("w") as out:
        for variant, ledger in (("r2_v1", "r2"), ("r2_v2", "r2"), ("dag2", "dag2")):
            with tempfile.TemporaryDirectory() as tmp:
                row = run(w, historical, Path(tmp), variant, ledger, args.epochs)
            line = json.dumps(row, sort_keys=True)
            print("LIVE_BATCH_ROW", line, flush=True)
            out.write(line + "\n")
            out.flush()


if __name__ == "__main__":
    main()
