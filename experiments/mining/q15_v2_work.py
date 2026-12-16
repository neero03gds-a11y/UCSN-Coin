"""Genesis-bound three-proof v2 lab profile. Verifiers only use the serialized block and local rules."""
import atexit
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock

from . import auxpow, q15_multi_proofs as native
from .q15_parent import height_prefix
from .work import Job

PROFILE = "q15-multi-v2-lab-v1"
MODES = native.MODES
TARGET = native.TARGET
CHAIN = auxpow.CHAIN
PARAMETERS = dict(modes=list(MODES), kawpow_epoch=0, randomx_key="manifest-sha256",
                  height="signed-block-index", target_policy="fixed-lab")

# One native workspace per process. Each node still computes its own hash.
_lock = Lock()
_engine = None
_key = None


def native_call(key, operation, *args):
    global _engine, _key
    with _lock:
        if _engine is None:
            location = os.environ.get("UCSN_Q15_NATIVE")
            if not location:
                raise RuntimeError("set UCSN_Q15_NATIVE to the built Q15 native library directory")
            _engine = native.Hashes(Path(location))
            atexit.register(_engine.close)
        if _key != key:
            _engine.set_key(key)
            _engine.reset(_engine.vm, _engine.cache)
            _key = key
        return operation(_engine, *args)


class Rules:
    def __init__(self, manifest, encode):
        self.encode = encode
        self.network = sha256(encode(manifest)).digest()

    def job(self, candidate):
        return Job(self.network, sha256(self.encode(candidate)).digest(), TARGET)

    def seal(self, candidate, mode):
        proof = self.make_proof(candidate, mode, self.job(candidate))
        return self.encode(dict(candidate, work=dict(mode=mode, proof=proof)))

    def make_proof(self, candidate, mode, job, attempts=256):
        if mode == "aux":
            directory = os.environ.get("UCSN_Q15_REGTEST_DIR")
            if directory:
                producer = Path(__file__).with_name("q15_parent.py")
                raw = subprocess.check_output([sys.executable, "-B", str(producer), directory,
                                               job.manifest_hash.hex(), job.block_hash.hex(), str(job.target)],
                                              timeout=60)
                proof = json.loads(raw)
            else:
                proof = auxpow.solve(job, mode)
        elif mode in ("kawpow", "randomx"):
            proof = native_call(self.network, native.mine, mode, job, candidate["k"], attempts)
        else:
            raise ValueError("unsupported Q15 mode")
        return proof

    def check(self, candidate, work):
        if type(work) is not dict or set(work) != {"mode", "proof"} or type(work["proof"]) is not dict:
            return False
        mode, proof = work["mode"], work["proof"]
        return self.verify_proof(candidate, mode, proof, self.job(candidate))

    def verify_proof(self, candidate, mode, proof, job):
        if mode == "aux":
            if proof.get("kind") != "aux":
                return False
            if "parent_height" not in proof:
                return auxpow.valid(job, proof)
            fields = dict(proof)
            try:
                prefix = height_prefix(fields.pop("parent_height"))
            except ValueError:
                return False
            return auxpow.valid_parent(job, fields, prefix)
        if mode not in ("kawpow", "randomx"):
            return False
        if mode == "kawpow" and not 0 <= candidate["k"] < native.KAW_EPOCH_LENGTH:
            return False
        return native_call(self.network, native.check, mode, job, candidate["k"], proof)
