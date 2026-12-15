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
