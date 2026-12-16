"""Q19 lab assignments bind the algorithm and proof inputs to a v2 block job."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

# Both the node package and the standalone miner CLI use the same native verifier.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.mining import auxpow, q15_multi_proofs as native, q15_parent as bitcoin
from experiments.mining.q15_v2_work import native_call
from experiments.mining.work import DOMAIN, Job, sha256d

MODES = native.MODES
STRIDE = 3


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def key_for(header, terms):
    if terms is None:
        return sha256(header).digest()
    return sha256(b"UCSN-Q19-multi-v1\0" + header + canonical(terms)).digest()


@lru_cache(maxsize=256)
def unpack(header):
    if not header.startswith(DOMAIN) or len(header) != len(DOMAIN) + 96:
        raise ValueError("invalid v2 work header")
    return Job(header[-96:-64], header[-64:-32], int.from_bytes(header[-32:], "big"))


@lru_cache(maxsize=128)
def parent(job):
    return auxpow.parent_template(job, [], [])


def calculate(header, terms, nonce):
    job = unpack(header)
    mode = terms["mode"]
    if mode == "aux":
        template = terms.get("bitcoin")
        if template is None:
            tx, prefix = parent(job)
        else:
            tx, prefix = bitcoin.parent_prefix(template, job)
        raw = prefix + nonce.to_bytes(4, "little")
        proof = dict(kind="aux", header=raw.hex(), coinbase=tx.hex(), branch=[], chain=[])
        if template is not None:
            proof["parent_height"] = template["height"]
        return proof, sha256d(raw)[::-1]
    if mode not in ("kawpow", "randomx"):
        raise ValueError("unknown work mode")
    proof = native_call(bytes.fromhex(terms["network"]), native.calculate,
                        mode, job, terms["height"], nonce)
    return proof, bytes.fromhex(proof["digest"])
