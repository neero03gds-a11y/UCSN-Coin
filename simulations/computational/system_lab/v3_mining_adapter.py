"""Experimental adapter; native work profiles and settlement not yet integrated."""
from v3_block import verify_block
from v3_parent_envelope import digest

def candidate(block, sequence):
    if type(sequence) is not int or sequence<0:
        raise ValueError("invalid sequence")
    if block["hash"]!=digest(block["body"]):
        raise ValueError("invalid block hash")
    p=block["body"]["parent_proof"]["body"]["parent_envelope"]["body"]
    return dict(domain="ucsn-v3-mining-research-1",k=sequence,h=block["hash"],
                coord=list(p["coord"]),block=block)

def seal(block, sequence, mode, rules):
    if mode not in ("aux","kawpow","randomx"):
        raise ValueError("unknown mining mode")
    return rules.seal(candidate(block,sequence),mode)

def verify(payload, sequence, rules, checkpoint, records, coord, now_ms, delays, **policy):
    try:
        block=payload["block"]
        if not verify_block(block,checkpoint,records,coord,now_ms,delays,**policy):
            return False
        expected=candidate(block,sequence)
        if {k:v for k,v in payload.items() if k!="work"}!=expected:
            return False
        if payload["work"]["mode"] not in ("aux","kawpow","randomx"):
            return False
        return bool(rules.check(expected,payload["work"]))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False
