"""Genesis-bound Q17 laboratory retarget for direct and synthetic AuxPoW jobs."""
from functools import lru_cache
from hashlib import sha256
from math import isqrt

from . import auxpow
from .work import Job

PROFILE = "q17-retarget-v1"
TARGET = auxpow.TARGET
CHAIN = auxpow.CHAIN
INTERVAL_MS = 1000
HALF_LIFE_MS = 8 * INTERVAL_MS
GAP_CAP_MS = 8 * INTERVAL_MS
EXPONENT_STEPS = 256
MAX_TARGET = (1 << 256) - 1
PARAMETERS = dict(interval_ms=INTERVAL_MS, half_life_ms=HALF_LIFE_MS, gap_cap_ms=GAP_CAP_MS,
                  exponent_steps=EXPONENT_STEPS, clock="checkpoint-median", max_target=MAX_TARGET)


@lru_cache(maxsize=256)
def target_at(error_ms):
    """Floor the exponent to 1/256 octave, then floor the scaled target exactly."""
    exponent = error_ms * EXPONENT_STEPS // HALF_LIFE_MS
    return scaled_target(TARGET, exponent)


@lru_cache(maxsize=4096)
def scaled_target(base, exponent):
    """Integer floor of base * 2**(exponent/256), clamped to a valid work target."""
    if exponent <= -base.bit_length() * EXPONENT_STEPS:
        return 1
    if exponent >= (257 - base.bit_length()) * EXPONENT_STEPS:
        return MAX_TARGET
    # (base * 2**(exponent/256))**256 is an integer or a dyadic fraction.
    # Dropping its fractional part cannot change the floor of its 256th root.
    power = base ** EXPONENT_STEPS
    power = power << exponent if exponent >= 0 else power >> -exponent
    for _ in range(8):
        power = isqrt(power)
    return min(MAX_TARGET, max(1, power))


class Rules:
    def __init__(self, manifest, encode):
        self.encode = encode
        self.network = sha256(encode(manifest)).hexdigest()
        self.tip = manifest["genesis"]
        self.target = TARGET
        self.last_ms = None
        self.error_ms = 0
        # A late sibling can prove work for its original checkpoint and coordinate.
        self.past_jobs = {}

    def job(self, candidate, anchor, target):
        context = sha256(self.encode([self.network, anchor])).digest()
        return Job(context, sha256(self.encode(candidate)).digest(), target)

    def seal(self, candidate, mode):
        proof = auxpow.solve(self.job(candidate, self.tip, self.target), mode)
        return self.encode(dict(candidate, work=dict(anchor=self.tip, proof=proof)))

    def expected(self, candidate, work):
        if type(work) is not dict or set(work) != {"anchor", "proof"} or type(work["anchor"]) is not str:
            return None
        if work["anchor"] == self.tip:
            return self.target
        return self.past_jobs.get((work["anchor"], tuple(candidate["coord"])))

    def check(self, candidate, work):
        target = self.expected(candidate, work)
        return target is not None and auxpow.valid(self.job(candidate, work["anchor"], target), work["proof"])

    def transition(self, members, primary, now_ms):
        """Derive a vote without changing the prior tip. Members are in certified order."""
        last = self.last_ms
        error = self.error_ms
        entries = []
        for member in members:
            candidate = dict(member)
            work = candidate.pop("work", None)
            if not self.check(candidate, work):
                raise ValueError("work does not meet its checkpoint target")
            if primary is not None and candidate["h"] == primary["h"] and work["anchor"] != self.tip:
                raise ValueError("new primary requires the current work checkpoint")
            if last is not None:
                if now_ms < last:
                    raise ValueError("Q17 clock reversal")
                error += min(now_ms - last, GAP_CAP_MS) - INTERVAL_MS
            entries.append(dict(hash=candidate["h"], target=self.expected(candidate, work)))
            last = now_ms
        return dict(blocks=entries, last_ms=last, error_ms=error, next_target=target_at(error))

    def commit(self, body, checkpoint_hash):
        change = body["q17"]
        if not change["blocks"]:
            return
        members = list(body.get("siblings", []))
        if body["payload"] is not None:
            members.append(body["payload"])
        for member in members:
            if member["work"]["anchor"] == self.tip:
                self.past_jobs[self.tip, tuple(member["coord"])] = self.target
        self.tip = checkpoint_hash
        self.target = change["next_target"]
        self.error_ms = change["error_ms"]
        self.last_ms = change["last_ms"]
