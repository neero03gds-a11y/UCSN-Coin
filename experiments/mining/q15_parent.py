"""Mine a canonical coinbase-only Bitcoin Core regtest parent for a supplied UCSN job."""
import json
import os
from struct import pack
import subprocess
import sys

if __package__:
    from . import auxpow
    from .work import Job, sha256d
else:
    import auxpow
    from work import Job, sha256d


def height_prefix(height):
    if type(height) is not int or not 1 <= height < 1 << 31:
        raise ValueError("invalid parent height")
    if height <= 16:
        push = bytes([0x50 + height])
    else:
        number = height.to_bytes((height.bit_length() + 8) // 8, "little")
        push = bytes([len(number)]) + number
    script = push + bytes([44])
    return pack("<I", 2) + b"\x01" + bytes(32) + bytes.fromhex("ffffffff") + bytes([len(script)+44]) + script


def rpc(directory, *args):
    cmd = [os.environ.get("BITCOIN_CLI", "bitcoin-cli"), "-regtest", f"-datadir={directory}", *args]
    return subprocess.check_output(cmd, text=True, timeout=15, stderr=subprocess.PIPE).strip()


def template_terms(directory):
    template = json.loads(rpc(directory, "getblocktemplate", '{"rules":["segwit"]}'))
    if template["transactions"]:
        raise ValueError("the coinbase-only lab requires an empty regtest mempool")
    return {k: template[k] for k in ("height", "version", "previousblockhash", "curtime", "bits", "target")}


def parent_prefix(template, job):
    tx = auxpow.coinbase(job, [], 0, height_prefix(template["height"]))
    prefix = (pack("<I", template["version"]) + bytes.fromhex(template["previousblockhash"])[::-1]
              + sha256d(tx) + pack("<II", template["curtime"], int(template["bits"], 16)))
    return tx, prefix


def mine(directory, job):
    template = template_terms(directory)
    height = template["height"]
    tx, prefix = parent_prefix(template, job)
    target = min(job.target, int(template["target"], 16))
    for nonce in range(auxpow.STOP):
        header = prefix + pack("<I", nonce)
        digest = sha256d(header)
        if int.from_bytes(digest, "little") <= target:
            block = header + b"\x01" + tx
            answer = rpc(directory, "submitblock", block.hex())
            if answer or rpc(directory, "getblockhash", str(height)) != digest[::-1].hex():
                raise RuntimeError(f"parent block not accepted: {answer!r}")
            return dict(kind="aux", parent_height=height, header=header.hex(), coinbase=tx.hex(),
                        chain=[], branch=[])
    raise RuntimeError("regtest parent search exhausted")


if __name__ == "__main__":
    directory, network, candidate, target = sys.argv[1:]
    print(json.dumps(mine(directory, Job(bytes.fromhex(network), bytes.fromhex(candidate), int(target)))))
