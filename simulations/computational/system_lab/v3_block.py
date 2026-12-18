"""Experimental block format, not wired to native PoW or settlement."""
from v3_checkpoint_adapter import proposal, validate
from v3_parent_envelope import digest

def build_block(checkpoint, records, coord, now_ms, delays, transactions, nonce, **policy):
    proof=proposal(checkpoint,records,coord,now_ms,delays,**policy)
    if proof is None:
        return None
    tx=list(transactions)
    if any(not isinstance(x,str) or not x for x in tx) or len(set(tx))!=len(tx):
        raise ValueError("invalid transaction references")
    if type(nonce) is not int or nonce<0:
        raise ValueError("invalid nonce")
    body=dict(domain="ucsn-v3-block-research-1",parent_proof=proof,transactions=tx,nonce=nonce)
    return dict(body=body,hash=digest(body))

def verify_block(block, checkpoint, records, coord, now_ms, delays, **policy):
    try:
        body=block["body"]
        expected=build_block(checkpoint,records,coord,now_ms,delays,body["transactions"],body["nonce"],**policy)
        return expected is not None and expected==block
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return False

def record(block):
    """Call only after verification and external finalization."""
    p=block["body"]["parent_proof"]["body"]["parent_envelope"]["body"]
    return dict(hash=block["hash"],coord=p["coord"],time_ms=p["time_ms"],parents=p["parents"])
