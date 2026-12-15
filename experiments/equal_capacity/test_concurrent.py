"""S03 checks against the published compact evidence and transaction logs."""
from copy import deepcopy
import csv
import json
import unittest

from concurrent_load import (HERE, VARIANTS, CASES, GRAPH_SEEDS, CAP, bounded, sustained,
                             shared, workload, network, digest, SHORT, short_jobs)
from message_costs import analyze, CASES as MESSAGE_CASES
from system_address import identity, SystemState

DATA = HERE/"s03"


def read(name):
    return json.loads((DATA/name).read_text())


class InputTest(unittest.TestCase):
    def test_arrival_rates_leave_payments_unchanged(self):
        ref, normal = sustained.workload(SHORT)
        for label, (graph, interval, extra, phase) in CASES.items():
            data, arrivals = workload(SHORT, interval, extra)
            self.assertEqual(list(arrivals)[24:], list(normal)[24:])
            self.assertEqual(list(arrivals.values())[24:], list(normal.values())[24:])
            self.assertEqual(list(arrivals.values())[:24], [1+i*interval for i in range(24)])
            self.assertEqual([b["payments"] for b in ref["blocks"]], [b["payments"] for b in data["blocks"]])
            if not extra:
                self.assertEqual(data, ref)

    def test_changed_opening_rebinds_signed_messages(self):
        ref = sustained.workload(SHORT)[0]
        data = workload(SHORT, 60, 12345)[0]
        keys = {w: f"l2-test-owner-{w}".encode() for w in range(5)}
        for v in VARIANTS:
            addr = identity(data, v)["system_address"]
            self.assertNotEqual(addr, identity(ref, v)["system_address"])
            state = SystemState(addr, keys)
            with self.assertRaises(ValueError):
                state.apply(ref["blocks"][0]["system_messages"][v])
            state.apply(data["blocks"][0]["system_messages"][v])
            self.assertEqual(len(state.entries), 3)

    def test_patch_restored_even_on_failure(self):
        original = network.topology, network.serve_classes
        with self.assertRaisesRegex(RuntimeError, "cut"):
            with shared("r2_v2", "free"):
                self.assertNotEqual(original, (network.topology, network.serve_classes))
                raise RuntimeError("cut")
        self.assertEqual(original, (network.topology, network.serve_classes))


class EvidenceTest(unittest.TestCase):
    def test_full_controls(self):
        summaries = read("full.json")
        self.assertCountEqual([(r["variant"], r["mode"]) for r in summaries],
                              [(v, m) for v in VARIANTS for m in bounded.MODES])
        control = HERE.parent/"system_address"/"bounded"
        for r in summaries:
            v, mode = r["variant"], r["mode"]
            name = v+"-"+mode
            with (DATA/(name+".csv")).open() as f, (control/(name+".csv")).open() as original:
                rows = list(csv.DictReader(f))
                ref = list(csv.DictReader(original))
            self.assertEqual(len(rows), 720)
            self.assertEqual(len(set(x["tx"] for x in rows)), 720)
            for x, y in zip(rows, ref, strict=True):
                for key in ("tx", "epoch", "offer"):
                    self.assertEqual(x[key], y[key])
                for key in ("hold", "debit", "credit", "reject"):
                    self.assertEqual(bool(x[key]), bool(y[key]))
            if v != "r2_v2":
                self.assertEqual(rows, ref)
            with (DATA/(name+"-epochs.csv")).open() as f:
                epochs = list(csv.DictReader(f))
            self.assertEqual(len(epochs), 241)
            self.assertEqual(sum(bool(x["cut"]) for x in epochs), 3 if mode=="outage" else 0)
            self.assertEqual(sum(int(x["posted"]) <= 73102 for x in rows), r["posted_by_last_offer"])
            self.assertEqual(int(epochs[-1]["posted"]), r["end_tick"])
            self.assertEqual(r["extra_ticks"], int(rows[-1]["posted"])-int(ref[-1]["posted"]))
            self.assertEqual(r["posting_latency"], sustained.percentiles(
                [int(x["posted"])-int(x["offer"]) for x in rows]))
            self.assertEqual(r["input"], digest(sustained.workload()[0]))
            self.assertEqual(r["resources"]["p9_checks"], 0 if v=="dag2" else 240)
            self.assertEqual(r["resources"]["missing_parent_checks"], 240)
            self.assertEqual(r["resources"]["cpu_peak"], CAP)
            self.assertEqual(r["budget"]["budget_slots"], 1072)
            self.assertEqual(r["receiver_peaks"], [12]*3)
            self.assertEqual(r["offers"]["busy"], r["offers"]["busy_retries"])

    def test_sensitivity(self):
        rows = read("short.json")
        self.assertCountEqual([(r["case"],r["variant"],r["mode"]) for r in rows],
                              [j[1:] for j in short_jobs(DATA)])
        self.assertEqual(len({r["budget"]["base_digest"] for r in rows}), 2)
        self.assertEqual(len({r["terminal_ids"] for r in rows}), 1)
        for label, (graph, interval, extra, phase) in CASES.items():
            data, arrivals = workload(SHORT, interval, extra)
            for row in (r for r in rows if r["case"] == label):
                self.assertEqual(row["input"], digest(data))
                self.assertEqual(row["arrival_hash"], digest(sorted(arrivals.items())))
                self.assertEqual(row["budget"]["graph"], graph)
                self.assertEqual(row["budget"].get("budget_phase", 0), phase)

    def test_costs_match_pairwise_differences(self):
        rows = read("costs.json")
        self.assertEqual(len(rows), len(MESSAGE_CASES)*6)
        self.assertEqual(rows, analyze(deepcopy(rows)))
        for row in rows:
            self.assertLessEqual(sum(t["wire"] for t in row["legs"].values()), row["totals"]["hop_bytes"])
            self.assertEqual(row["operations"] == 0, row["case"] == "off")
        with self.assertRaises(ValueError):
            analyze(rows[:-1])
        rows[-1]["order"] = "changed"
        with self.assertRaises(ValueError):
            analyze(rows)

    def test_saturation_and_drain(self):
        rows = read("ports.json")
        self.assertCountEqual([(r["flood"]["variant"],r["flood"]["graph"]) for r in rows],
                              [(v,g) for v in VARIANTS for g in GRAPH_SEEDS])
        for item in rows:
            f = item["flood"]
            self.assertEqual(f["balanced"], 256)
            self.assertLessEqual(f["peak"], f["balanced"])
            self.assertEqual(sum(f["served"].values()), f["offered"])
            self.assertGreater(item["overload"]["drain"], item["steady"]["drain"])
            for p in item.values():
                self.assertEqual(p["offered"], p["active"]+p["left_at_stop"])
                self.assertEqual(p["budget"]["budget_slots"], 1072)


if __name__ == "__main__":
    unittest.main()
