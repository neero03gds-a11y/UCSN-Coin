"""Optional independent check of the stored bytes using the OpenSSL CLI."""
import json
from pathlib import Path
from subprocess import check_output


def digest(raw):
    return check_output(["openssl", "dgst", "-sha256", "-binary"], input=raw)


checked = 0
for row in json.loads(Path(__file__).with_name("vectors.json").read_text(encoding="utf-8")):
    for vector in row["vectors"]:
        header = bytes.fromhex(vector["header"])
        nonce = vector["nonce"].to_bytes(8, "big")
        result = digest(digest(header + nonce))
        if (result.hex() != vector["sha256d"] or result > header[-32:] or
                (digest(header) + nonce).hex() != vector["proof"]):
            raise SystemExit(f"mismatch in {row['variant']} {vector['kind']}")
        checked += 1
if checked != 12:
    raise SystemExit(f"expected 12 results, found {checked}")
print(f"OpenSSL verified {checked} work vectors")


def double(raw):
    return digest(digest(raw))


# Independent decoding of the two single-sibling paths in this saved fixture.
# CHAIN 0x5543, nonce 7 gives slot zero at depth 1.
counts = {"direct": 0, "aux": 0}
for row in json.loads(Path(__file__).with_name("dual_results.json").read_text())["runs"]:
    for packet in row["packets"]:
        job, p = bytes.fromhex(packet["job"]), packet["proof"]
        target = int.from_bytes(job[-32:], "big")
        good = len(job) == 120 and target == (1 << 244) - 1
        if p["kind"] == "direct":
            raw = bytes.fromhex(p["work"])
            good &= len(raw) == 40 and raw[:32] == digest(job)
            good &= int.from_bytes(double(job + raw[-8:]), "big") <= target
        else:
            header = bytes.fromhex(p["header"])
            tx = bytes.fromhex(p["coinbase"])
            child, = map(bytes.fromhex, p["chain"])
            sibling, = map(bytes.fromhex, p["branch"])
            marker = bytes.fromhex("fabe6d6d")
            tree = double(double(job) + child)[::-1]
            good &= len(header) == 80 and tx[41] == 49 and tx[46] == 44
            good &= tx[47:91] == marker + tree + bytes.fromhex("0200000007000000")
            good &= double(double(tx) + sibling) == header[36:68]
            good &= int.from_bytes(double(header), "little") <= target
        if not good:
            raise SystemExit(f"dual proof mismatch in {row['variant']}")
        counts[p["kind"]] += 1
if counts != {"direct": 24, "aux": 24}:
    raise SystemExit(f"unexpected counts {counts}")
print(f"OpenSSL verified {counts}")
