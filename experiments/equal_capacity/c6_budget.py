"""Repeat only the changed C6 arm, then compare against the original pinned controls."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
from budget import Budget, original, require
import run_h3_l2_integrated_i4b2b3c6_execute as c6

physical = c6.physical


class Matched(c6.SeparateExecutionWire):
    def install_workload(self, w):
        super().install_workload(w)
        self.equal = Budget(self.physical_edges,
                            fault_slots=c6.SHARED_RESTORE_TICK * physical.SUBTICKS)

    def tick(self, t):
        # C3 adds the observation wrapper around this service inside tick().
        require(physical.c1.serve_classes is original, "unexpected native service")
        with patch.object(physical.c1, "serve_classes", self.equal.serve):
            return super().tick(t)

    def check_user(self, cpu):
        super().check_user(cpu)
        self.stats.update(self.equal.report())


def compare(folder):
    c6.compare(folder)
    data = {}
    for variant in c6.VARIANTS:
        row = json.loads((folder / ("ucsn-c6-arm-" + variant) / "result.jsonl").read_bytes())
        if variant == "r2_v2":
            require(row["budget_slots"] == 1072 and row["budget_limited_sent"] > 0
                    and row["budget_fault_slots"] == 165 * 12, "unmatched v2")
        else:
            require(row["physical_registry_edge_slots"] == 1072, "unmatched control")
        data[variant] = {k: row[k] for k in (
            "variant", "requested", "executed", "success", "reject", "blocks", "ticks",
            "cpu_used_msu", "shared_served_bytes", "m1_served_bytes", "block_hop_bytes",
            "user_hop_bytes", "physical_registry_directed_edges", "physical_registry_edge_slots",
            "m1_max_port_tx", "m1_max_port_rx", "m1_max_edge", "cpu_max_node_slot_msu",
            "order_hash", "actual_state_hash", "certificate_refs_hash", "input_hash")}
        data[variant].update({k: v for k, v in row.items() if k.startswith("budget_")})
    (folder / "equal.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print("C6_EQUAL_PASS", json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    require(__debug__, "use Python without -O")
    if len(sys.argv) == 3 and sys.argv[1] == "--compare-dir":
        compare(Path(sys.argv[2]))
    else:
        require("--variant" in sys.argv and sys.argv[sys.argv.index("--variant")+1] == "r2_v2",
                "reuse the unchanged control arms")
        with patch.object(c6, "SeparateExecutionWire", Matched):
            c6.main()
