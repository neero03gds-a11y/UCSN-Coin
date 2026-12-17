"""Per-algorithm integer targets using the previous 48 finalized mining blocks."""
from contextlib import closing
from hashlib import sha256
import os
import time
from typing import NamedTuple

from . import q15_v2_work as multi
from .q17_work import EXPONENT_STEPS, GAP_CAP_MS, HALF_LIFE_MS, INTERVAL_MS, scaled_target
from .work import Job

PROFILE = "q15-active48-v2-lab-v1"
MODES = multi.MODES
CHAIN = multi.CHAIN
TARGET = (1 << 248) - 1
WINDOW = 48
# Six ticks per ms allow division by 1, 2 or 3 equal-weight active lanes exactly.
TICKS = 6
PARAMETERS = dict(multi.PARAMETERS, target_policy="lane-active48", window=WINDOW, weights=[1] * len(MODES),
                  interval_ms=INTERVAL_MS, half_life_ms=HALF_LIFE_MS, gap_cap_ms=GAP_CAP_MS,
                  exponent_steps=EXPONENT_STEPS, clock="checkpoint-median")


class Lane(NamedTuple):
    height: int = 0  # one-based ordinal of the last finalized mining block on this lane
    time_ms: int | None = None
    error_ticks: int = 0
    target: int = TARGET


class Retarget:
    def __init__(self):
        self.height = 0
        self.lanes = {m: Lane() for m in MODES}

    def active_count(self):
        return sum(lane.height > 0 and self.height - lane.height < WINDOW for lane in self.lanes.values())

    def accept(self, mode, now_ms):
        lane = self.lanes[mode]
        error = lane.error_ticks
        if lane.time_ms is not None:
            elapsed = now_ms - lane.time_ms
            if elapsed < 0:
                raise ValueError("lane clock reversal")
            count = self.active_count()
            error += min(elapsed * (TICKS // count), GAP_CAP_MS * TICKS) - INTERVAL_MS * TICKS
        exponent = error * EXPONENT_STEPS // (HALF_LIFE_MS * TICKS)
        self.height += 1
        self.lanes[mode] = Lane(self.height, now_ms, error, scaled_target(TARGET, exponent))

    def copy(self):
        new = Retarget()
        new.height, new.lanes = self.height, self.lanes.copy()
        return new


class Rules(multi.Rules):
    def __init__(self, manifest, encode):
        super().__init__(manifest, encode)
        self.tip = manifest["genesis"]
        self.state = Retarget()
        self.past_jobs = {}

    def job(self, candidate, anchor, mode, target):
        context = sha256(self.encode([self.network.hex(), anchor, mode])).digest()
        return Job(context, sha256(self.encode(candidate)).digest(), target)

    def seal_from_pool(self, candidate, pool_path, *, timeout=None):
        from .q19_pool import Pool
        deadline = None if timeout is None else time.monotonic() + timeout
        with closing(Pool(pool_path)) as pool:
            template = pool.issue_candidate(self, candidate)
            while True:
                selected = pool.selected(template)
                if selected is not None:
                    winner_mode, proof = selected
                    work = dict(anchor=self.tip, mode=winner_mode, proof=proof)
                    if not self.check(candidate, work):
                        raise ValueError("invalid pool block")
                    return self.encode(dict(candidate, work=work))
                if deadline is not None and time.monotonic() >= deadline:
                    raise ValueError("awaiting pool work; resubmit the same signed order")
                time.sleep(.05)

    def seal(self, candidate, mode):
        pool_path = os.environ.get("UCSN_Q19_POOL_DB")
        if pool_path:
            return self.seal_from_pool(candidate, pool_path)
        job = self.job(candidate, self.tip, mode, self.state.lanes[mode].target)
        proof = self.make_proof(candidate, mode, job, attempts=1 << 18)
        return self.encode(dict(candidate, work=dict(anchor=self.tip, mode=mode, proof=proof)))

    def expected(self, candidate, work):
        if (type(work) is not dict or set(work) != {"anchor", "mode", "proof"}
                or type(work["anchor"]) is not str or work["mode"] not in MODES or type(work["proof"]) is not dict):
            return None
        mode, anchor = work["mode"], work["anchor"]
        lanes = self.state.lanes if anchor == self.tip else self.past_jobs.get((anchor, tuple(candidate["coord"])))
        return lanes[mode].target if lanes is not None else None

    def check(self, candidate, work):
        target = self.expected(candidate, work)
        if target is None:
            return False
        mode = work["mode"]
        job = self.job(candidate, work["anchor"], mode, target)
        return self.verify_proof(candidate, mode, work["proof"], job)

    def transition(self, members, primary, now_ms):
        state = self.state.copy()
        entries = []
        for member in members:
            candidate = dict(member)
            work = candidate.pop("work", None)
            if not self.check(candidate, work):
                raise ValueError("invalid lane work")
            if primary is not None and candidate["h"] == primary["h"] and work["anchor"] != self.tip:
                raise ValueError("stale primary work")
            mode = work["mode"]
            entries.append(dict(hash=candidate["h"], mode=mode, target=self.expected(candidate, work)))
            state.accept(mode, now_ms)
        return dict(blocks=entries, height=state.height,
                    lanes={mode: lane._asdict() for mode, lane in state.lanes.items()})

    def commit(self, body, checkpoint_hash):
        change = body["q17"]
        if not change["blocks"]:
            return
        members = list(body.get("siblings", []))
        if body["payload"] is not None:
            members.append(body["payload"])
        for member in members:
            if member["work"]["anchor"] == self.tip:
                self.past_jobs[self.tip, tuple(member["coord"])] = self.state.lanes
        self.tip = checkpoint_hash
        self.state.height = change["height"]
        self.state.lanes = {m: Lane(**fields) for m, fields in change["lanes"].items()}
