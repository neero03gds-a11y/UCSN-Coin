"""S04 synthetic Bitcoin-parent proofs. Strict lab coinbase, no network I/O."""
from hashlib import sha256
from struct import pack

if __package__:
    from .work import Job, search, sha256d, verify
else:
    from work import Job, search, sha256d, verify

PROFILE = "s04-dual-v1"
TARGET = (1 << 244) - 1
STOP = 1 << 18
CHAIN = 0x5543  # experimental, no public allocation
MAGIC = bytes.fromhex("fabe6d6d")
# Stripped Bitcoin transaction. One null prevout, a height push for 900000,
# a 44-byte merged mining push, one zero-value OP_RETURN output and locktime.
PREFIX = (pack("<I", 2) + b"\x01" + bytes(32) + b"\xff"*4 +
          bytes([49, 3]) + (900000).to_bytes(3, "little") + bytes([44]))
SUFFIX = b"\xff"*4 + b"\x01" + bytes(8) + b"\x01\x6a" + bytes(4)
COINBASE_SIZE = len(PREFIX) + 44 + len(SUFFIX)


def slot(nonce, depth):
    # Namecoin's deterministic auxiliary chain index, modulo 2**depth.
    value = nonce * 1103515245 + 12345 + CHAIN
    return (value * 1103515245 + 12345) % (1 << depth)


def root(leaf, siblings, index):
    for sibling in siblings:
        leaf = sha256d(sibling + leaf if index & 1 else leaf + sibling)
        index >>= 1
    return leaf


def coinbase(job, chain, nonce, prefix=PREFIX):
    digest = root(sha256d(job.header()), chain, slot(nonce, len(chain)))
    return prefix + MAGIC + digest[::-1] + pack("<II", 1 << len(chain), nonce) + SUFFIX


def parent_template(job, chain, branch, nonce=0):
    """Build a local parent header prefix with the coinbase in position zero."""
    tx = coinbase(job, chain, nonce)
    prefix = (pack("<I", 0x20000000) + sha256d(b"S04 synthetic predecessor") +
              root(sha256d(tx), branch, 0) + pack("<II", 1750000000, 0x1d00ffff))
    return tx, prefix


def mine_parent(job, chain, branch, nonce=0):
    tx, prefix = parent_template(job, chain, branch, nonce)
    for n in range(STOP):
        header = prefix + pack("<I", n)
        if int.from_bytes(sha256d(header), "little") <= job.target:
            return dict(kind="aux", header=header.hex(), coinbase=tx.hex(),
                        chain=[x.hex() for x in chain], branch=[x.hex() for x in branch])
    raise ValueError("S04 parent search exhausted")


def binary(value, size):
    if type(value) is not str or len(value) != 2 * size:
        raise ValueError("wrong field size")
    raw = bytes.fromhex(value)
    if raw.hex() != value:
        raise ValueError("noncanonical hex")
    return raw


def siblings(path, maximum):
    if type(path) is not list or len(path) > maximum:
        raise ValueError("wrong branch length")
    return [binary(x, 32) for x in path]


def valid(job, proof):
    """Verify exclusively against a local job. Parent nBits never sets UCSN difficulty."""
    if type(proof) is not dict:
        return False
    try:
        if proof.get("kind") == "direct":
            return set(proof) == {"kind", "work"} and verify(job, binary(proof["work"], 40)) == "valid"
        return valid_parent(job, proof)
    except ValueError:
        return False


def valid_parent(job, proof, prefix=PREFIX):
    """Check the canonical stripped coinbase for this lab height and both Merkle paths."""
    try:
        if set(proof) != {"kind", "header", "coinbase", "chain", "branch"} or proof["kind"] != "aux":
            return False
        header = binary(proof["header"], 80)
        tx = binary(proof["coinbase"], len(prefix) + 44 + len(SUFFIX))
        chain = siblings(proof["chain"], 30)
        branch = siblings(proof["branch"], 20)
        nonce = int.from_bytes(tx[len(prefix)+40:len(prefix)+44], "little")
        script = tx[42:-len(SUFFIX)]
        return (int.from_bytes(header[:4], "little") >> 16 != CHAIN
                and script.count(MAGIC) == 1 and tx == coinbase(job, chain, nonce, prefix)
                and root(sha256d(tx), branch, 0) == header[36:68]
                and int.from_bytes(sha256d(header), "little") <= job.target)
    except ValueError:
        return False


def solve(job, mode):
    if mode == "direct":
        proof = search(job, range(STOP))
        if proof is None:
            raise ValueError("S04 direct search exhausted")
        return dict(kind=mode, work=proof.hex())
    if mode == "aux":
        return mine_parent(job, [sha256d(b"S04 second child")], [sha256d(b"S04 sibling tx")], 7)
    raise ValueError("unknown S04 work mode")


class Rules:
    """Immutable network inputs. No producer state or proof cache on the verifier."""
    def __init__(self, manifest, encode):
        self.manifest_hash = sha256(encode(manifest)).digest()
        self.encode = encode

    def job(self, candidate):
        return Job(self.manifest_hash, sha256(self.encode(candidate)).digest(), TARGET)

    def seal(self, candidate, mode):
        return self.encode(dict(candidate, work=solve(self.job(candidate), mode)))

    def check(self, candidate, proof):
        return valid(self.job(candidate), proof)
