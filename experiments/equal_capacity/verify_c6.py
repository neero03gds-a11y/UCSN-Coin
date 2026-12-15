"""Recheck compact C6 evidence without downloading the full wallet witnesses."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from c6_budget import c6, compare, physical, require


def verify(data):
    order = data["order"]
    require(len(order) == len(set(order)) == 720 and physical.digest(order) == c6.scaled.ORDER,
            "unexpected request order")
    matched = data["matched"]
    baseline = data["original_v2"]
    require(set(matched) == set(c6.VARIANTS) and baseline["variant"] == "r2_v2", "coverage")
    for row in [*matched.values(), baseline]:
        require(row["input_hash"] == c6.scaled.INPUT and row["order_hash"] == c6.scaled.ORDER,
                "unexpected input")
        require(row["blocks"] == row["success"] == 649, "missing blocks")
        require(row["shared_served_bytes"] == sum(row[k] for k in
                ("m1_served_bytes", "user_hop_bytes", "block_hop_bytes")), "hop accounting")
        separate = row["variant"] == "r2_v2"
        edges = 556 if separate else 536
        require(row["physical_registry_directed_edges"] == edges and
                row["physical_registry_edge_slots"] == 2 * edges, "topology")
        if not separate:
            require((row["physical_fault_from"], row["physical_fault_to"],
                     row["physical_fault_start"]) == (1, 2, 0), "unexpected outage")
        for key in ("actual_state_hash", "certificate_refs_hash", "slots", "balance",
                    "ops", "fee", "volume", "success", "reject"):
            require(row[key] == baseline[key], "changed result " + key)
    with TemporaryDirectory() as work:
        root = Path(work)

        def export(row):
            dest = root / ("ucsn-c6-arm-" + row["variant"])
            dest.mkdir(exist_ok=True)
            (dest / "result.jsonl").write_text(json.dumps(dict(row, prefix_order=order)) + "\n")

        for row in matched.values():
            export(row)
        compare(root)
        export(baseline)
        c6.compare(root)


if __name__ == "__main__":
    require(__debug__, "use Python without -O")
    verify(json.loads(Path(__file__).with_name("c6.json").read_text()))
    print("C6 SUMMARY PASS")
