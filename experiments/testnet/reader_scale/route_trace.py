"""Reproduce the controlled T05 routing trace. Times are model ticks."""
from pathlib import Path
import json
import sys

geometry = Path(__file__).resolve().parents[3] / "simulations/computational/block_geometry"
sys.path[:0] = [str(geometry / "T05_integrated_scheduling"), str(geometry / "I01_R2_DAG2_integrated/engine")]
from cost_growth import CostGrowthGate
from gate_controller import EPOCH, SETUP
from neural_open_modes import OpenPaths
from three_modes import Modes, USER, physical_xyz
from t01_multipath import COORD, fcc_graph

def trace():
    graph, _ = fcc_graph(401)
    original = sorted(graph.edges)
    source, target = 0, 63
    learned = set()
    gate = CostGrowthGate(learned)
    router = Modes(graph.copy(), COORD)
    events = []

    def choose(t, event, busy=None):
        def cost(path):
            return len(path) + sum(4 for edge in path if edge == busy)
        path = router.pick(source, target, graph, OpenPaths(graph), cost, t, USER, 0, 0)
        events.append(dict(t=t, event=event, route=[source, *[b for _, b in path]],
                           active=sorted(learned), busy=busy))
        return path

    first = choose(0, "initial")
    detour = choose(1, "congestion", first[0])
    assert first[0] != detour[0]
    for t in (EPOCH, 2 * EPOCH):
        for _ in range(8):
            gate.observe_local(detour[0], detour, 3, USER, 0)
        proposal = gate.propose(graph, learned, t, {}, {}, {})
        gate.reset()
        choose(t, "proposal" if proposal else "observe", first[0])
    assert proposal == (source, target)
    gate.activate(graph, learned, proposal, 2 * EPOCH + SETUP)
    direct = choose(2 * EPOCH + SETUP, "activate")
    assert direct == (proposal,)
    gate.observe_local(direct[0], direct, 0, USER, 0)
    gate.reset()
    for t in (120, 140, 160, 180):
        outstanding = {proposal: 1} if t <= 160 else {}
        retired = gate.retirement(graph, learned, t, outstanding)
        gate.reset()
        if t == 160:
            assert retired is None and gate.blocked_retire == 1
            events.append(dict(t=t, event="blocked", route=[], active=sorted(learned), busy=None))
    assert retired == proposal and sorted(graph.edges) == original
    choose(180, "retire")
    return dict(seed=401, coords=[physical_xyz(c) for c in COORD], edges=original,
                shortcut=proposal, events=events)

if __name__ == "__main__":
    print(json.dumps(trace(), separators=(",", ":")))
