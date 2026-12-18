"""Research bridge from an already verified committed block prefix.
Does not authenticate checkpoints itself or change the native v2 protocol.
Only committed records supplied by the existing verifier may enter this adapter.
"""
from v3_parent_policy import Parent
from v3_parent_envelope import build, verify, digest

def snapshot(records):
    """Records: hash, coord, time_ms, parents (hashes).
    Input order is the canonical committed order, not network arrival order.
    """
    known={}
    for r in records:
        h=r["hash"]; coord=tuple(r["coord"]); t=r["time_ms"]; refs=tuple(r["parents"])
        if not isinstance(h,str) or not h or h in known:
            raise ValueError("invalid or duplicate block identity")
        if len(coord)!=3 or any(type(x) is not int for x in coord) or type(t) is not int:
            raise ValueError("invalid geometry/time")
        if len(set(refs))!=len(refs) or any(p not in known for p in refs):
            raise ValueError("missing or repeated parent")
        if any(known[p].time_ms>=t for p in refs):
            raise ValueError("noncausal parent")
        ancestors=set(refs)
        for p in refs:
            ancestors.update(known[p].ancestors)
        known[h]=Parent(h,coord,t,frozenset(ancestors))
    return tuple(known.values())

def proposal(checkpoint, records, coord, now_ms, delays, **kwargs):
    if not isinstance(checkpoint,str) or not checkpoint:
        raise ValueError("missing checkpoint")
    envelope=build(coord,now_ms,snapshot(records),delays,**kwargs)
    if envelope is None:
        return None
    body=dict(domain="ucsn-v3-checkpoint-research-1",checkpoint=checkpoint,parent_envelope=envelope)
    return dict(body=body,hash=digest(body))

def validate(candidate, checkpoint, records, coord, now_ms, delays, **kwargs):
    try:
        expected=proposal(checkpoint,records,coord,now_ms,delays,**kwargs)
        return expected is not None and candidate==expected
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False
