"""Shared deterministic lab configuration. No workload, driver or financial state."""
from pathlib import Path
import sys

ENGINE = str(Path(__file__).resolve().parent.parent / "I01_R2_DAG2_integrated" / "engine")
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)

MEMBERS = (0, 1, 2)
KEYS = {n: f"l2-test-replica-{n}".encode() for n in MEMBERS}
SUBTICKS = 12


def address_edges():
    """The I2c2b physical lab links, independent of routing and fault simulation."""
    branches = (20, 21)
    edges = {(n, 10+n) for n in MEMBERS}
    edges.update((10+n, b) for n in MEMBERS for b in branches)
    edges.update((b, n) for b in branches for n in (*MEMBERS, 30))
    edges.update((0, n) for n in (*branches, 30))
    return edges
