"""Research adapter for a versioned parent proposal; not native consensus.
The caller must supply an authenticated canonical accepted snapshot.
"""
import hashlib
import json
from fractions import Fraction
from v3_cost_policy import select_cost

DOMAIN = "ucsn-v3-parent-research-1"

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def build(coord, now_ms, accepted, delays, *, weight=Fraction(1,2), window_ms=30000):
    if len(coord)!=3 or any(type(x) is not int for x in coord):
        raise ValueError("invalid coordinate")
    if type(now_ms) is not int or type(window_ms) is not int or window_ms<=0:
        raise ValueError("invalid time")
    accepted=tuple(accepted)
    weight=Fraction(weight)
    chosen=select_cost(coord,now_ms,accepted,delays,time_weight=weight,window_ms=window_ms)
    if chosen is None:
        return None
    snapshot=[[p.hash,list(p.coord),p.time_ms,sorted(p.ancestors),delays[p.hash]]
              for p in sorted(accepted,key=lambda p:p.hash)]
    body=dict(domain=DOMAIN,coord=list(coord),time_ms=now_ms,window_ms=window_ms,
              weight=[weight.numerator,weight.denominator],snapshot=digest(snapshot),
              mode=chosen[0],parents=list(chosen[1:]))
    return dict(body=body,hash=digest(body))

def verify(envelope, coord, now_ms, accepted, delays, *, weight=Fraction(1,2), window_ms=30000):
    """Parameters are supplied by the caller, never trusted from the envelope."""
    try:
        expected=build(coord,now_ms,accepted,delays,weight=weight,window_ms=window_ms)
        return expected is not None and canonical(expected)==canonical(envelope)
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False
