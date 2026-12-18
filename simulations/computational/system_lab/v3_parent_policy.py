"""Experimental v3 parent policy; not wired into consensus.
Coordinates are integer logical block positions; timestamps are integer ms.
No neural state, floating point or dependence on arrival order.
"""
from dataclasses import dataclass
from itertools import combinations

@dataclass(frozen=True)
class Parent:
    hash: str
    coord: tuple
    time_ms: int
    ancestors: frozenset

MODES = ("2d", "3d", "4d", "free")

def distance(a, b):
    return sum(abs(x-y) for x,y in zip(a,b))

def modes(coord, now_ms, a, b, window_ms=30000):
    """Candidate rules, not approved consensus parameters."""
    if a.hash == b.hash or max(a.time_ms,b.time_ms) >= now_ms:
        return ()
    da, db = distance(coord,a.coord), distance(coord,b.coord)
    near_a, near_b = 0 < da <= 3, 0 < db <= 3
    remote_a = da > 3 and now_ms-a.time_ms <= window_ms
    remote_b = db > 3 and now_ms-b.time_ms <= window_ms
    out = []
    if near_a and near_b and a.coord[2] == b.coord[2] == coord[2]:
        out.append("2d")
    if near_a and near_b:
        out.append("3d")
    if (near_a and remote_b) or (near_b and remote_a):
        out.append("4d")
    return tuple(out + ["free"])

def select(coord, now_ms, accepted, window_ms=30000):
    """Maximize unique ancestor coverage, then prefer simpler modes.
    Input must be a canonical accepted snapshot, not an arbitrary peer view.
    """
    candidates = sorted(accepted, key=lambda p:p.hash)
    if len({p.hash for p in candidates}) != len(candidates):
        raise ValueError("duplicate hash")
    best = None
    for a,b in combinations(candidates,2):
        coverage = len(a.ancestors | b.ancestors | {a.hash,b.hash})
        for mode in modes(coord,now_ms,a,b,window_ms):
            rank = (-coverage, MODES.index(mode), a.hash,b.hash)
            if best is None or rank < best[0]:
                best = (rank,(mode,a.hash,b.hash))
    return None if best is None else best[1]

def validate(coord, now_ms, accepted, proposal, window_ms=30000):
    """Strict deterministic replay against the same accepted snapshot."""
    expected = select(coord,now_ms,accepted,window_ms)
    return expected is not None and proposal == expected
