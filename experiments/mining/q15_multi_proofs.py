"""Small opt-in proof harness. No node state, public pool, reward or hardware benchmark."""
import ctypes as C
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from .auxpow import solve, valid
    from .work import Job
else:
    from auxpow import solve, valid
    from work import Job

KAW_EPOCH_LENGTH = 7500
BUFFER = C.c_void_p
MODES = ("aux", "kawpow", "randomx")
TARGET = (1 << 255) - 1
PROFILE = sha256(b"Q15 multi lab epoch 0").digest()


def bind(lib, name, args, result=None):
    f = getattr(lib, name)
    f.argtypes = args
    f.restype = result
    return f


class Hashes:
    def __init__(self, path):
        kaw = C.CDLL(str(path / "libq15kawpow.so"))
        self.kaw = bind(kaw, "q15_kawpow", [C.c_uint, BUFFER, C.c_uint64, BUFFER, BUFFER], C.c_int)
        rx = C.CDLL(str(path / "librandomx.so"))
        # Portable light verifier; one VM belongs to one worker at a time.
        alloc = bind(rx, "randomx_alloc_cache", [C.c_int], BUFFER)
        create = bind(rx, "randomx_create_vm", [C.c_int, BUFFER, BUFFER], BUFFER)
        self.init = bind(rx, "randomx_init_cache", [BUFFER, BUFFER, C.c_size_t])
        self.reset = bind(rx, "randomx_vm_set_cache", [BUFFER, BUFFER])
        self.hash = bind(rx, "randomx_calculate_hash", [BUFFER, BUFFER, C.c_size_t, BUFFER])
        self.release = bind(rx, "randomx_release_cache", [BUFFER])
        self.destroy = bind(rx, "randomx_destroy_vm", [BUFFER])
        self.cache = alloc(0)
        if not self.cache:
            raise MemoryError("RandomX cache allocation failed")
        self.set_key(b"test key 000")
        self.vm = create(0, self.cache, None)
        if not self.vm:
            self.release(self.cache)
            raise MemoryError("RandomX VM allocation failed")

    def set_key(self, key):
        self.init(self.cache, key, len(key))

    def close(self):
        self.destroy(self.vm)
        self.release(self.cache)

    def randomx(self, data):
        out = C.create_string_buffer(32)
        self.hash(self.vm, data, len(data), out)
        return out.raw

    def kawpow(self, height, header, nonce):
        if type(height) is not int or not 0 <= height < KAW_EPOCH_LENGTH:
            raise ValueError("KAWPOW reference supports signed block indices in epoch zero")
        mix, out = C.create_string_buffer(32), C.create_string_buffer(32)
        if not self.kaw(height, header, nonce, mix, out):
            raise ValueError("KAWPOW epoch-zero context required")
        return mix.raw, out.raw


def job(height, parent):
    return Job(PROFILE, sha256(parent + height.to_bytes(4, "big")).digest(), TARGET)


def calculate(lib, mode, task, height, nonce):
    header = sha256(mode.encode() + task.header()).digest()
    if mode == "kawpow":
        mix, digest = lib.kawpow(height, header, nonce)
        return dict(nonce=nonce, mix=mix.hex(), digest=digest.hex())
    digest = lib.randomx(header + nonce.to_bytes(8, "little"))
    return dict(nonce=nonce, digest=digest.hex())


def mine(lib, mode, task, height, attempts=256):
    if mode == "aux":
        return solve(task, "aux")
    for nonce in range(attempts):
        proof = calculate(lib, mode, task, height, nonce)
        if int(proof["digest"], 16) <= task.target:
            return proof
    raise RuntimeError("bounded lab search exhausted")


def check(lib, mode, task, height, proof):
    if mode == "aux":
        return valid(task, proof)
    if mode not in MODES or type(proof.get("nonce")) != int:
        return False
    if not 0 <= proof["nonce"] < (1 << 64):
        return False
    expected = calculate(lib, mode, task, height, proof["nonce"])
    return proof == expected and int(expected["digest"], 16) <= task.target


def main(path):
    lib = Hashes(path)
    try:
        assert lib.randomx(b"This is a test").hex() == "639183aae1bf4c9a35884cb46b09cad9175f04efd7684e7262a0ac1c2f0b4e3f"
        mix, out = lib.kawpow(0, bytes(32), 0)
        assert mix.hex() == "6e97b47b134fda0c7888802988e1a373affeb28bcd813b6e9a0fc669c935d03a"
        assert out.hex() == "e601a7257a70dc48fccc97a7330d704d776047623b92883d77111fb36870f3d1"
        lib.set_key(PROFILE)
        lib.reset(lib.vm, lib.cache)
        parent = PROFILE
        rows = []
        with ThreadPoolExecutor(max_workers=3) as workers:
            for height, selected in enumerate(MODES, 1):
                task = job(height, parent)
                futures = {m: workers.submit(mine, lib, m, task, height) for m in MODES}
                proofs = {m: future.result() for m, future in futures.items()}
                for mode, proof in proofs.items():
                    assert check(lib, mode, task, height, proof)
                    assert not check(lib, mode, job(height, bytes(32)), height, proof)
                    bad = dict(proof)
                    field = {"aux": "coinbase", "randomx": "digest", "kawpow": "mix"}[mode]
                    bad[field] = (bytes([int(bad[field][:2], 16) ^ 1]).hex() + bad[field][2:])
                    assert not check(lib, mode, task, height, bad)
                # Select a different proof format at each height for coverage, not by race speed.
                raw = json.dumps(proofs[selected], sort_keys=True).encode()
                parent = sha256(task.header() + selected.encode() + raw).digest()
                rows.append(dict(height=height, selected=selected, tip=parent.hex(), proofs=proofs))
        return dict(upstream_vectors=2, positive_proofs=9, wrong_job_rejections=9,
                    modified_proof_rejections=9, rounds=rows)
    finally:
        lib.close()


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()), indent=2))
