"""Experimental deterministic adaptation of SpaceTime cost/time ranking.
No live telemetry enters consensus: delays must come from an agreed snapshot.
Costs are normalized proxies, not actual energy or currency.
"""
from fractions import Fraction
from itertools import combinations
from v3_parent_policy import MODES, modes

COMPLEXITY = dict(zip(MODES, map(Fraction, ("0.01","0.02","0.025","0.04"))))

def select_cost(coord, now_ms, accepted, delays, *, time_weight=Fraction(1,2), window_ms=30000, required_mode=None):
    if required_mode is not None and required_mode not in MODES:
        raise ValueError("unknown construction mode")
    weight = Fraction(time_weight)
    if not 0 <= weight <= 1:
        raise ValueError("invalid weight")
    candidates = sorted(accepted, key=lambda p:p.hash)
    hashes = {p.hash for p in candidates}
    if len(hashes) != len(candidates) or set(delays) != hashes:
        raise ValueError("invalid snapshot")
    if any(type(v) is not int or not 0 <= v <= 1000000 for v in delays.values()):
        raise ValueError("delay must be integer normalized millionths")
    universe = set(hashes)
    for p in candidates:
        universe.update(p.ancestors)
    best = None
    for a,b in combinations(candidates,2):
        coverage = Fraction(len(a.ancestors | b.ancestors | {a.hash,b.hash}),len(universe))
        delay = Fraction(delays[a.hash]+delays[b.hash],2000000)
        for mode in modes(coord,now_ms,a,b,window_ms):
            if required_mode is not None and mode != required_mode:
                continue
            cost = 1-coverage+COMPLEXITY[mode]
            score = (1-weight)*cost+weight*delay
            rank = (score,MODES.index(mode),a.hash,b.hash)
            if best is None or rank < best[0]:
                best = (rank,(mode,a.hash,b.hash))
    return None if best is None else best[1]

def validate_cost(coord, now_ms, accepted, delays, proposal, **kwargs):
    expected = select_cost(coord,now_ms,accepted,delays,**kwargs)
    return expected is not None and expected == proposal
