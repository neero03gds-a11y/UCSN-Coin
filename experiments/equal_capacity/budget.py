"""Paired edge-slot budget. No new links, accounting-only shortcuts or money rules."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "simulations/computational/system_lab"))
import network
from model import require


class Limited:
    """Expose at most one packet from this directed edge in the current native slot."""
    def __init__(self, queue):
        self.queue = queue
        self.used = False

    def has(self, kind):
        return not self.used and self.queue.has(kind)

    def pop(self, kind):
        require(not self.used, "second packet on restricted edge")
        self.used = True
        return self.queue.pop(kind)


class Budget:
    def __init__(self, edges, phase=0, fault_slots=0):
        self.edges = sorted(set(edges))
        require(len(self.edges) == 556, "unexpected physical registry")
        self.index = {e: i for i, e in enumerate(self.edges)}
        self.phase = phase
        self.fault_slots = fault_slots
        self.calls = self.capped_active = self.capped_sent = 0

    def limit(self, edge, slot):
        # Remove 40 of 1112 frame opportunities every slot (42 during the
        # shared control's outage). Every edge loses 10 in 139 normal slots.
        width = 42 if slot < self.fault_slots else 40
        offset = (self.phase + 40 * slot + 2 * min(slot, self.fault_slots)) % 556
        return 1 if (self.index[edge] - offset) % 556 < width else 2

    def serve(self, queues, order, node_cap, edge_cap, slot, send):
        require((node_cap, edge_cap) == (4, 2), "unexpected port or link budget")
        self.calls += 1
        view = {}
        for edge in order:
            q = queues[edge]
            if self.limit(edge, slot) == 1:
                q = Limited(q)
                self.capped_active += 1
            view[edge] = q
        result = original(view, order, node_cap, edge_cap, slot, send)
        tx, rx, counts, _, _ = result
        require(max(tx + rx, default=0) <= 4, "port overrun")
        require(sum(counts.values()) <= (1070 if slot < self.fault_slots else 1072),
                "aggregate overrun")
        for edge, count in counts.items():
            cap = self.limit(edge, slot)
            require(count <= cap, "edge overrun")
            if cap == 1:
                self.capped_sent += count
        return result

    def report(self):
        require(self.calls and self.capped_sent and self.capped_active >= self.capped_sent,
                "budget not exercised")
        return {"budget_slots": 1072, "budget_fault_slots": self.fault_slots,
                "budget_phase": self.phase, "budget_calls": self.calls,
                "budget_limited_active": self.capped_active,
                "budget_limited_sent": self.capped_sent}


original = network.serve_classes


def self_test():
    from collections import Counter
    mesh = network.Mesh("r2_v2", False)
    edges = set(mesh.base.to_directed().edges) | set(mesh.extra)
    require(len(mesh.base) == 64 and network.PACKET_BYTES == 1000, "topology or frame")
    for phase in (0, 139, 278, 417):
        b = Budget(edges, phase)
        totals = Counter()
        for slot in range(139):
            limits = {e: b.limit(e, slot) for e in edges}
            require(sum(limits.values()) == 1072, "unequal aggregate bandwidth")
            totals.update(limits)
        require(set(totals.values()) == {268}, "rotation bias")
    b = Budget(edges, fault_slots=165 * 12)
    for slot in (0, 1979, 1980, 1981):
        require(sum(b.limit(e, slot) for e in edges) == (1070 if slot < 1980 else 1072),
                "outage accounting")
    for slot in (0, 2000):
        for cap in (1, 2):
            edge = next(e for e in edges if b.limit(e, slot) == cap)
            q = network.ClassQueue(lambda kind: kind)
            for _ in range(6):
                q.append((network.USER, None))
            observed = []
            b.serve({edge: q}, [edge], 4, 2, slot, lambda *args: observed.append(args))
            require(len(observed) == cap and len(q) == 6 - cap, "incorrect throttling")
    print("BUDGET PASS", b.report())


if __name__ == "__main__":
    self_test()
