#!/usr/bin/env python3
"""I4b2b3c6: execute the three fresh physical consensus certificate chains.

Reuse C5's persisted per-replica certificates, C3's transport and the complete
original wallet/block runner. The consensus and execution phases are separate
measurements joined by the actual authenticated certificate chains.
"""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

import run_h3_l2_integrated_i4b2b3c3_physical as physical

prior = physical.prior
scaled = physical.scaled
VARIANTS = {
    "r2_v1": ("r2", "9b6af0d36e207e25e5e79a9d3bae628fdd96388ed629e4ca1ab60faf773140af"),
    "r2_v2": ("r2", "75a56c8db478260ab5d109899c948ed5b2143c5d627a7824e8e361bf670a1a3f"),
    "dag2": ("dag2", "9b6af0d36e207e25e5e79a9d3bae628fdd96388ed629e4ca1ab60faf773140af"),
}


# Calibrated against the real C5 orders. Restore the shared link during
# ingress, before all competing protocol traffic has already drained.
SHARED_RESTORE_TICK = 165


def check_ingress(s, shared):
    assert s["user_accepted"] == 2160 and s["user_invalid"] == s["user_duplicate"] == 6
    assert s["fifo_request_departures"] == s["native_system_request_hops"] > 0
    assert s["fifo_protocol_departures"] == s["m1_served_frames"] > 0
    assert s["fifo_mixed_choices"] == sum(s["fifo_mixed_" + k + "_first"]
                                         for k in ("protocol", "request", "regional"))
    if shared:
        assert s["physical_fault_end"] == SHARED_RESTORE_TICK
        assert s["physical_fault_eligible_slot_blocks"] > 0 and s["physical_fault_edge_repairs"] > 0
        assert s["fifo_mixed_choices"] > 0, "missing natural SYSTEM contention at ingress"
    else:
        assert s["fifo_mixed_choices"] == 0, "unexpected overlap on separate links"


class ExecutionPhysicalAudit:
    def tick(self, t):
        frames = super().tick(t)
        s = self.stats
        # After the last actual request there can be no new request/protocol
        # competition. Fail here, not after hours of wallet and block replay.
        if "c6_ingress_tick" not in s and s["user_arrivals"] == self.user_expected:
            shared = hasattr(self, "fcc_edges")
            check_ingress(s, shared)
            s["c6_ingress_tick"] = t
            s["c6_ingress_choices"] = s["fifo_mixed_choices"]
            print("C6_INGRESS_PASS", t, "shared" if shared else "separate",
                  s["user_arrivals"], s["c6_ingress_choices"], flush=True)
        return frames


    def check_user(self, cpu):
        """Keep C3's paid physical checks and account for actual block frames."""
        super().check_user(cpu)
        s = self.stats
        assert "c6_ingress_tick" in s and s["c6_ingress_choices"] == s["fifo_mixed_choices"]
        check_ingress(s, hasattr(self, "fcc_edges"))
        assert not self.phys_sample_pending and not self.phys_stalled
        assert set(self.phys_heard) <= self.physical_edges
        assert self.phys_observed_edges <= self.physical_edges
        assert sum(self.phys_used.values()) == s["shared_served_frames"]
        assert not s["helper_served_frames"] and not s["regional_control_hops"]
        # Direct-neighbor observations currently cover protocol and USER
        # arrivals. Serialized BLOCK arrivals retain their paid block-receive
        # path; the existing block flight object has no immediate sender.
        assert sum(self.phys_heard.values()) == s["m1_served_frames"] + s["user_served_hops"]
        assert s["physical_paid_hear"] == cpu["cpu_completed_physical_hear"] == sum(self.phys_heard.values())
        assert s["physical_paid_samples"] == cpu["cpu_completed_physical_observe"]
        assert cpu["cpu_used_physical_hear_msu"] == s["physical_paid_hear"] * physical.OBSERVE
        assert cpu["cpu_used_physical_observe_msu"] == s["physical_paid_samples"] * physical.OBSERVE
        assert s["physical_paid_hear"] > 0 and s["physical_paid_samples"] > 0
        assert s["block_served_hops"] == cpu["cpu_completed_block_receive"] > 0
        s["physical_distinct_heard_edges"] = len(self.phys_heard)
        s["physical_distinct_observed_edges"] = len(self.phys_observed_edges)


class SharedExecutionWire(ExecutionPhysicalAudit, physical.SharedPhysicalWire):
    def install_workload(self, w):
        super().install_workload(w)
        self.fault_end = self.stats["physical_fault_end"] = SHARED_RESTORE_TICK

    def physical_views(self):
        # The FCC snapshot is read-only after construction. Missing edges
        # never have protocol items to pop. Avoid 536 new deques per tick.
        views = super().physical_views()
        views.default_factory = tuple
        return views

    def check_user(self, cpu):
        super().check_user(cpu)
        s = self.stats
        assert not self.history and not self.repair_pending
        assert s["physical_registry_directed_edges"] == 536
        assert s["physical_initial_planned_hops"] + s["physical_suffix_hop_delta"] == s["fcc_expected_hops"] == s["physical_completed_trace_hops"]
        assert s["physical_initial_planned_bytes"] + s["physical_suffix_byte_delta"] == s["fcc_expected_bytes"] == s["physical_completed_trace_bytes"]
        assert s["physical_preserved_prefix_hops"] >= s["physical_suffix_repairs"]
        assert cpu.get("cpu_used_physical_suffix_repair_msu", 0) == cpu.get("cpu_completed_physical_suffix_repair", 0) * physical.MAINTENANCE


class SeparateExecutionWire(ExecutionPhysicalAudit, physical.SeparatePhysicalWire):
    def check_user(self, cpu):
        super().check_user(cpu)
        s = self.stats
        assert s["physical_registry_directed_edges"] == 556
        assert s["physical_extra_directed_edges"] == 20 and s["physical_extra_edge_slots"] == 40
        assert sum(v for e, v in self.phys_used.items() if e in self.edges) == s["m1_served_frames"]
        assert sum(v for e, v in self.phys_used.items() if e in self.block_edges) == s["user_served_hops"] + s["block_served_hops"]


def load_fresh(w, baseline, fresh, variant, path):
    """Use the original manifest/chain verifier with the pinned C5 witness."""
    _, expected_hash = VARIANTS[variant]
    witness = fresh / (variant + ".jsonl")
    assert hashlib.sha256(witness.read_bytes()).hexdigest() == expected_hash
    path.mkdir()
    shutil.copyfile(baseline / "ucsn-i4b2b1-manifest.json", path / "ucsn-i4b2b1-manifest.json")
    shutil.copyfile(witness, path / "ucsn-i4b2b1-certificates.jsonl")
    # Change only the expected witness digest for this verifier invocation.
    # The original signed-manifest digest, root, order and all per-node
    # certificate verification and replay rules remain pinned by evidence().
    with patch.object(scaled, "CERTS", expected_hash):
        states, order = scaled.evidence(w, path)
    assert all(state["epoch"] == 245 and state["root"] == scaled.ROOT for state in states.values())
    assert len(order) == len(set(order)) == 720
    return states, order


def execute(args):
    ledger, evidence_hash = VARIANTS[args.variant]
    wire = SeparateExecutionWire if args.variant == "r2_v2" else SharedExecutionWire
    w = scaled.generate()
    args.witness_dir.mkdir(parents=True, exist_ok=True)
    physical.c1.fifo_controls()
    physical.c2.fifo_controls()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        states, order = load_fresh(w, args.prior, args.fresh, args.variant, path / "fresh")
        print("FRESH_EXECUTION_START", args.variant, evidence_hash, flush=True)
        # As in C3/C5, the separate-plane dispatcher looks up this FIFO
        # in c1 at runtime. Its legacy implementation skips stamp accounting.
        with patch.object(prior, "PauseCPU", physical.c1.NativeCPU), \
                patch.object(prior, "ScaledWire", wire), \
                patch.object(physical.c1, "NativeIntentFIFO", physical.c2.UnifiedSystemFIFO):
            row = prior.run(w, states, order, path, ledger, args.witness_dir / "wallets.jsonl")
    row.update(variant=args.variant, consensus_root=scaled.ROOT,
               consensus_epochs=245, consensus_witness_sha256=evidence_hash)
    line = json.dumps(row, sort_keys=True)
    args.out.write_text(line + "\n")
    print("FRESH_EXECUTION_ROW", line, flush=True)


def compare(directory):
    rows = {}
    for variant, (_, evidence_hash) in VARIANTS.items():
        path = directory / ("ucsn-c6-arm-" + variant) / "result.jsonl"
        row = json.loads(path.read_text())
        assert row["variant"] == variant and row["consensus_witness_sha256"] == evidence_hash
        assert row["consensus_root"] == scaled.ROOT and row["consensus_epochs"] == 245
        assert row["requested"] == row["executed"] == 720
        assert row["success"] == 649 and row["reject"] == 71 and row["slots"] == 2018
        assert row["balance"] + row["fee"] + row["ops"] == 1483760000
        assert row["cpu_max_node_slot_msu"] <= 8000
        assert row["m1_max_port_tx"] <= physical.NODE_CAP and row["m1_max_port_rx"] <= physical.NODE_CAP
        assert row["m1_max_edge"] <= physical.EDGE_CAP
        assert row["c6_ingress_tick"] > 0
        assert row["c6_ingress_choices"] == row.get("fifo_mixed_choices", 0)
        if variant != "r2_v2":
            assert row["physical_fault_end"] == SHARED_RESTORE_TICK
            assert row["c6_ingress_choices"] > 0 and row["physical_fault_edge_repairs"] > 0
        else:
            assert row["c6_ingress_choices"] == 0
        rows[variant] = row
    keys = ("input_hash", "order_hash", "offer_hash", "prefix_order", "actual_state_hash",
            "certificate_refs_hash", "oracle_state_hash", "success", "reject", "slots",
            "balance", "fee", "ops", "volume")
    for key in keys:
        assert all(row[key] == rows["r2_v1"][key] for row in rows.values()), key
    for variant, row in rows.items():
        print("FRESH_EXECUTION_COMPARE", variant, row["actual_state_hash"],
              row["certificate_refs_hash"], row["ticks"], flush=True)
    print("FRESH_EXECUTION_PASS", len(rows), sum(row["executed"] for row in rows.values()),
          sum(row["slots"] for row in rows.values()), flush=True)


def main():
    if not __debug__:
        raise RuntimeError("C6 requires assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=VARIANTS)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--fresh", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--witness-dir", type=Path)
    parser.add_argument("--compare-dir", type=Path)
    args = parser.parse_args()
    if args.compare_dir is not None:
        compare(args.compare_dir)
    else:
        if not all((args.variant, args.prior, args.fresh, args.out, args.witness_dir)):
            parser.error("execution requires --variant, --prior, --fresh, --out and --witness-dir")
        execute(args)


if __name__ == "__main__":
    main()
