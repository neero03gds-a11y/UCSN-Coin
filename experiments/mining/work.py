"""Bounded S04 experiment. No production verifier, block changes or reward path."""
from dataclasses import dataclass
from hashlib import sha256

DOMAIN = b"UCSN-S04-LAB-SHA256D-v1\x00"
LIMIT = 1 << 64


def uint(value, limit):
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError("out of range")
    return value


def sha256d(raw):
    return sha256(sha256(raw).digest()).digest()


@dataclass(frozen=True)
class Job:
    # Construct only from the verifier's own manifest, validated block and target.
    manifest_hash: bytes
    block_hash: bytes
    target: int

    def __post_init__(self):
        if any(type(x) is not bytes or len(x) != 32 for x in (self.manifest_hash, self.block_hash)):
            raise ValueError("expected two SHA-256 commitments")
        if not uint(self.target, 1 << 256):
            raise ValueError("zero target")

    def header(self):
        return DOMAIN + self.manifest_hash + self.block_hash + self.target.to_bytes(32, "big")


def lanes(start, stop, count):
    """Split a half-open interval into non-overlapping arithmetic progressions."""
    uint(start, LIMIT)
    uint(stop, LIMIT + 1)
    if stop < start or not uint(count, 65536):
        raise ValueError("invalid work split")
    return tuple(range(start + i, stop, count) for i in range(count))


def search(job, lane):
    header = job.header()
    threshold = job.target.to_bytes(32, "big")
    for n in lane:
        nonce = uint(n, LIMIT).to_bytes(8, "big")
        if sha256d(header + nonce) <= threshold:
            return sha256(header).digest() + nonce
    return None


def verify(expected, proof):
    """Classify a lab proof without accepting any target or header from the sender."""
    if type(proof) is not bytes or len(proof) != 40:
        return "malformed"
    header = expected.header()
    if proof[:32] != sha256(header).digest():
        return "different-job"
    if int.from_bytes(sha256d(header + proof[32:]), "big") > expected.target:
        return "above-target"
    return "valid"
