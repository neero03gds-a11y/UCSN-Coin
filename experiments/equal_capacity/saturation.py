"""Simulated Q11/Q12 saturation controls for links, ports and endpoint CPU."""
from collections import Counter
import json
from pathlib import Path
import sys

import networkx as nx

from concurrent_load import shared, network, require, VARIANTS, GRAPH_SEEDS, CAP
from budget import Budget, self_test

SLOTS = 139


def balanced(edges, limits):
    """Select four outgoing and incoming frames per node for one tick."""
    graph = nx.DiGraph()
    for a, b in edges:
        graph.add_edge("start", a, capacity=4)
        graph.add_edge(a, b+64, capacity=limits.limit((a, b), 0) if limits else 2)
        graph.add_edge(b+64, "end", capacity=4)
    value, flow = nx.maximum_flow(graph, "start", "end")
    require(value == 256, "no balanced port assignment")
    queues = {}
    for a, b in edges:
        if flow[a][b+64]:
            q = queues[a, b] = network.ClassQueue(lambda kind: kind)
            for _ in range(flow[a][b+64]):
                q.append((network.USER, 0))
    tx, rx, counts, _, _ = network.serve_classes(queues, sorted(queues), 4, 2, 0, lambda *args: None)
    require(min(tx+rx) == max(tx+rx) == 4 and sum(counts.values()) == 256
            and not any(queues.values()), "balanced port test")
    return value


def flood(variant, graph):
    """Offer two frames on every edge per tick. Observe, then drain the actual queues."""
    with shared(variant, graph) as budget:
        mesh = network.Mesh(variant, False)
        edges = sorted(set(mesh.base.to_directed().edges) | (set(mesh.extra) if mesh.separate else set()))
        limits = Budget(edges) if mesh.separate else None
        attainable = balanced(edges, limits)
        queues = {e: network.ClassQueue(lambda kind: kind) for e in edges}
        served = Counter()
        waits = []
        peak = active = ticks = 0

        def send(edge, item, kind):
            require(item[0] == kind, "class mismatch")
            served[kind] += 1
            waits.append(ticks-item[1])

        while ticks < SLOTS or any(queues.values()):
            require(ticks < 20*SLOTS, "undrained edge queue")
            if ticks < SLOTS:
                for i, e in enumerate(edges):
                    for j in range(2):
                        queues[e].append(((i+ticks+j) % 3, ticks))
            tx, rx, counts, _, _ = network.serve_classes(
                queues, [e for e in edges if queues[e]], 4, 2, ticks, send)
            require(max(tx+rx) <= 4 and sum(counts.values()) <= 256, "port overrun")
            require(all(n <= (limits.limit(e, ticks) if limits else 2) for e, n in counts.items()),
                    "link overrun")
            peak = max(peak, sum(counts.values()))
            if ticks < SLOTS:
                active += sum(counts.values())
            ticks += 1
        total = len(edges)*2*SLOTS
        require(0 < peak <= attainable and active < total and len(waits) == total
                and len(served) == 3, "missing saturation")
    return dict(graph=graph, variant=variant, offered=total, balanced=attainable, peak=peak, active=active,
                left_at_stop=total-active, drain=ticks-SLOTS, max_wait=max(waits),
                served=dict(served), budget=budget)


def endpoint(variant, graph, rate):
    """One bidirectional pair per node. One TX + RX consumes 8,000 units."""
    with shared(variant, graph) as budget:
        mesh = network.Mesh(variant, False)
        pairs = nx.max_weight_matching(mesh.base, maxcardinality=True)
        directions = sorted({p for a, b in pairs for p in ((a, b), (b, a))})
        require(len(directions) == 64, "incomplete endpoint pairing")
        arrived = []

        def accept(body):
            require(body == {"id": 1}, "payload mismatch")
            arrived.append(mesh.t)

        tick = mesh.cpu.tick

        def inject(t, subticks):
            if t <= SLOTS:
                for a, b in directions:
                    for _ in range(rate):
                        mesh.message(network.USER, a, b, {"id": 1}, accept)
            tick(t, subticks)

        mesh.cpu.tick = inject
        mesh.cpu.add(0, "poll", 1, lambda: None)
        mesh.drain()
        m = mesh.audit()
        total = 64*SLOTS*rate
        require(len(arrived) == total and m["cpu_peak"] == CAP and m["cpu_used"] == 1+total*CAP,
                "CPU accounting")
        received = sum(t <= SLOTS for t in arrived)
    return dict(graph=graph, variant=variant, rate=rate, offered=total, active=received,
                left_at_stop=total-received, drain=m["ticks"]-SLOTS, cpu=m["cpu_used"],
                peak_cpu=m["cpu_peak"], budget=budget)


def matrix():
    self_test()
    data = []
    for graph in GRAPH_SEEDS:
        for v in VARIANTS:
            link = flood(v, graph)
            low, high = [endpoint(v, graph, rate) for rate in (1, 2)]
            require(low["left_at_stop"] <= 128 and high["left_at_stop"] >= 64*SLOTS,
                    "expected overload boundary")
            data.append(dict(flood=link, steady=low, overload=high))
            print(graph, v, link["peak"], low["drain"], high["drain"], flush=True)
    return data


if __name__ == "__main__":
    rows = matrix()
    with Path(sys.argv[1]).open("x") as dest:
        json.dump(rows, dest, sort_keys=True, indent=2)
        dest.write("\n")
