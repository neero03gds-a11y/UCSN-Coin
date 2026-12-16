"""One suspicion-triggered query to an alternate neighbor, using the existing H3 monitor."""
import hashlib
import json
import random
import statistics
import struct
import sys
from collections import Counter, defaultdict, deque
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

H3 = Path(__file__).resolve().parents[2] / "simulations/computational/block_geometry/T05_integrated_scheduling"
sys.path.insert(0, str(H3))
from h3_neighbor_passive import MONITOR, PassiveMonitorServices
from three_modes import ClassQueue
from auxpow import mine_parent, valid
from work import Job

T, START, END = 240, 240, 720
WINDOW, LIMIT, DEADLINE, HOP = 120, 5, 120, 4
SEEDS, REPEATS = (402, 403, 404), 100
OBSERVER, PRIMARY, ALTERNATE, POOL = range(4)  # the querying node and its two neighbors
CASES = ("healthy", "pool_exit", "primary_share_delay", "primary_link_down",
         "common_share_delay", "partial_pool", "frozen_job", "no_ambient_feed", "on_demand_only")
KEY = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"Q17 lab pool").digest())
PUB = KEY.public_key()
POOL_ID = PUB.public_bytes_raw()
MANIFEST = hashlib.sha256(b"UCSN-Q17 lab manifest").digest()
TARGET = (1 << 252) - 1
REQUEST = struct.Struct(">B32sQI")  # version, expected pool key, request ID, minimum job
REPLY = struct.Struct(">QI")  # echo request ID, length of signed work sample


def job(epoch, trial_id):
    candidate = hashlib.sha256(b"Q17 synthetic candidate" + trial_id.to_bytes(8, "big") + epoch.to_bytes(4, "big")).digest()
    return Job(MANIFEST, candidate, TARGET)


def make_sample(epoch, serial, trial_id, *, signing_key=KEY):
    proof = mine_parent(job(epoch, trial_id), [], [], serial)
    body = json.dumps([epoch, proof], sort_keys=True, separators=(",", ":")).encode()
    return signing_key.sign(body) + body


@lru_cache(maxsize=8192)
def verify_sample(raw, trial_id, pool_id=POOL_ID):
    try:
        public_key = Ed25519PublicKey.from_public_bytes(pool_id)
        public_key.verify(raw[:64], raw[64:])
        epoch, proof = json.loads(raw[64:])
        if type(epoch) is int and 0 <= epoch < 2**32 and valid(job(epoch, trial_id), proof):
            return epoch
    except (InvalidSignature, ValueError, TypeError):
        pass
    return -1


def check_reply(request, response, local_epoch, trial_id, expected_pool=POOL_ID):
    version, pool, request_id, minimum = REQUEST.unpack(request)
    if version != 1 or pool != expected_pool or len(response) < REPLY.size:
        return False
    echoed, size = REPLY.unpack_from(response)
    raw = response[REPLY.size:]
    return echoed == request_id and size == len(raw) and minimum <= verify_sample(raw, trial_id, expected_pool) <= local_epoch


def wrap(request, raw):
    return REPLY.pack(REQUEST.unpack(request)[2], len(raw)) + raw


def trace(seed, trial, *, signing_key=KEY):
    rng = random.Random((seed << 32) + trial)
    phase = rng.randrange(WINDOW)
    shares = defaultdict(list)
    when = rng.expovariate(36 / T)
    serial = 0
    while when + HOP < END:
        tick = int(when)
        shares[tick].append((serial, rng.random(), make_sample(tick // 40, serial, (seed << 32) + trial, signing_key=signing_key)))
        serial += 1
        when += rng.expovariate(36 / T)
    return phase, shares


def episode(case, phase, shares, trial_id, *, send_query=None):
    """An optional transport takes over at the first actual suspicion."""
    jobs = deque()
    monitor = PassiveMonitorServices([9, 0], [0, 0], {0: [0, 1, 2]}, [0, 0, 0],
                                     [(0, 0, 1, 1, 0, 0, 0)], None,
                                     lambda *args: jobs.append(args), None, None, None, None, None)
    monitor.init_monitor({OBSERVER: [PRIMARY, ALTERNATE], PRIMARY: [OBSERVER, POOL],
                          ALTERNATE: [OBSERVER, POOL], POOL: [PRIMARY, ALTERNATE]})
    queue = ClassQueue(lambda _: 1)
    queues = {(OBSERVER, PRIMARY): queue}
    events = defaultdict(list)
    recent = deque()
    latest = None
    request = None
    want_reply = False
    pool_waiting = False
    response_at = None
    sent = None
    wire_bytes = 0
    reply_count = 0
    link_suspicion = None
    first_cause = None
    observed_ambient = False

    def hop(source, dest, tick):
        monitor.observe_wire((0, 0, [(source, dest)], 1), tick)

    for t in range(END + 1):
        affected = t >= START
        # The candidate sequence is a trusted fixture, independent of mining.
        # In the frozen-job control it stops advancing before any request.
        epoch = min(t, START) // 40 if case == "frozen_job" else t // 40
        for serial, retain, raw in shares.get(t, ()):
            if (case == "no_ambient_feed" or
                    (affected and (case == "pool_exit" or (case == "partial_pool" and retain >= 0.1)))):
                continue
            if case == "frozen_job" and affected:
                raw = make_sample(epoch, serial, trial_id)
            # Held samples are released after the observation horizon.
            if case == "on_demand_only":
                if pool_waiting and verify_sample(raw, trial_id) >= REQUEST.unpack(request)[3] and t + 2 * HOP <= sent + DEADLINE:
                    forwarded = wrap(request, raw)
                    wire_bytes += len(forwarded)
                    events[t + HOP].append(("relay_reply", forwarded))
                    pool_waiting = False
            elif not (affected and case == "common_share_delay"):
                events[t + HOP].append(("backup_sample", raw))
            if not (affected and case in ("primary_link_down", "common_share_delay", "primary_share_delay", "frozen_job", "on_demand_only")):
                events[t + HOP].append(("primary_relay", raw))
        if t % 24 == 0:
            # Existing application traffic, including an outbound queue. No monitor pings.
            queue.append((None, t))
            if not (affected and case == "primary_link_down"):
                hop(PRIMARY, OBSERVER, t)
            hop(ALTERNATE, OBSERVER, t)
        if queue and not (affected and case == "primary_link_down"):
            queue.pop(1)
        for kind, raw in events.pop(t, ()):
            if kind == "primary_relay":
                hop(POOL, PRIMARY, t)
                if not (affected and case == "primary_link_down"):
                    events[t + HOP].append(("primary_sample", raw))
            elif kind == "primary_sample":
                hop(PRIMARY, OBSERVER, t)
                if verify_sample(raw, trial_id) >= 0:
                    recent.append(t)
                    observed_ambient = True
            elif kind == "backup_sample":
                hop(POOL, ALTERNATE, t)
                if verify_sample(raw, trial_id) >= 0:
                    latest = raw
            elif kind == "query":
                hop(OBSERVER, ALTERNATE, t)
                assert raw == request
                if case == "on_demand_only":
                    wire_bytes += len(raw)
                    events[t + HOP].append(("pool_query", raw))
                else:
                    want_reply = True
            elif kind == "pool_query":
                hop(ALTERNATE, POOL, t)
                pool_waiting = True
            elif kind == "relay_reply":
                hop(POOL, ALTERNATE, t)
                events[t + HOP].append(("reply", raw))
                wire_bytes += len(raw)
                reply_count += 1
            elif kind == "reply":
                hop(ALTERNATE, OBSERVER, t)
                if t <= sent + DEADLINE and check_reply(request, raw, epoch, trial_id):
                    response_at = t
            else:
                raise AssertionError(kind)
        if want_reply and t + HOP <= sent + DEADLINE and latest is not None:
            if verify_sample(latest, trial_id) >= REQUEST.unpack(request)[3]:
                response = wrap(request, latest)
                wire_bytes += len(response)
                reply_count += 1
                events[t + HOP].append(("reply", response))
                want_reply = False
        monitor.monitor_tick(t, queues, queues)
        while jobs:
            n, serial, kind, charge = jobs.popleft()
            assert kind == MONITOR
            monitor.mon_cpu += charge
            monitor.monitor_work(serial, n, t, queues)
        suspicion = (OBSERVER, PRIMARY) in monitor.mon_suspect
        if suspicion and link_suspicion is None:
            link_suspicion = t
        while recent and recent[0] <= t - WINDOW:
            recent.popleft()
        scarce = observed_ambient and (t - phase) % WINDOW == 0 and len(recent) <= LIMIT
        if START <= t <= END - DEADLINE and sent is None and (suspicion or scarce):
            first_cause = "neighbor" if suspicion else "scarce_work"
            sent = t
            request = REQUEST.pack(1, POOL_ID, trial_id, epoch + 1)
            if send_query is not None:
                monitor.tmp.cleanup()
                return send_query(t, request)
            events[t + HOP].append(("query", request))
            wire_bytes += len(request)
    assert not jobs and monitor.mon_stats["cpu_completed"] == monitor.mon_stats["cpu_jobs"]
    monitor.tmp.cleanup()
    return dict(sent=sent, answered=response_at, replies=reply_count, bytes=wire_bytes,
                link=link_suspicion, cause=first_cause)


def summarize(rows):
    sent = [r for r in rows if r["sent"] is not None]
    answered = [r for r in sent if r["answered"] is not None]
    def median(values):
        return statistics.median(values) if values else None
    return dict(episodes=len(rows), queries=len(sent), fresh=len(answered),
                unresolved=len(sent) - len(answered), replies=sum(r["replies"] for r in rows),
                passive_link_suspicions=sum(r["link"] is not None for r in rows),
                first_trigger=dict(Counter(r["cause"] for r in sent)),
                median_query_after_change_ticks=median([r["sent"] - START for r in sent]),
                median_fresh_after_query_ticks=median([r["answered"] - r["sent"] for r in answered]),
                payload_bytes=sum(r["bytes"] for r in rows))


def main():
    # A reply cannot reuse an old job, wrong request ID, altered bytes or a future job.
    query = REQUEST.pack(1, POOL_ID, 9, 3)
    sample = make_sample(3, 10, 11)
    good = wrap(query, sample)
    assert check_reply(query, good, 3, 11)
    assert not check_reply(query, wrap(query, make_sample(2, 10, 11)), 3, 11)
    assert not check_reply(query, wrap(query, make_sample(4, 10, 11)), 3, 11)
    assert not check_reply(REQUEST.pack(1, POOL_ID, 8, 3), good, 3, 11)
    assert not check_reply(query, good[:-1] + bytes([good[-1] ^ 1]), 3, 11)
    assert not check_reply(query, good, 3, 12)
    rows = {case: [] for case in CASES}
    per_seed = {}
    for seed in SEEDS:
        for i in range(REPEATS):
            phase, shares = trace(seed, i)
            for case in CASES:
                rows[case].append(episode(case, phase, shares, (seed << 32) + i))
        per_seed[seed] = {case: summarize(items[-REPEATS:]) for case, items in rows.items()}
    totals = {case: summarize(items) for case, items in rows.items()}
    for case in ("pool_exit", "common_share_delay", "frozen_job"):
        assert totals[case]["queries"] == REPEATS * len(SEEDS) and totals[case]["fresh"] == 0
    assert totals["pool_exit"]["passive_link_suspicions"] == 0
    assert totals["primary_link_down"]["passive_link_suspicions"] == len(rows["primary_link_down"])
    assert totals["no_ambient_feed"]["queries"] == 0
    assert totals["primary_share_delay"]["fresh"] > .95 * len(rows["primary_share_delay"])
    print(json.dumps(dict(model="Q17-neighbor-probe-v1", target_ticks=T, window=WINDOW,
                          threshold=LIMIT, deadline=DEADLINE, hop=HOP, seeds=SEEDS,
                          request_bytes=REQUEST.size, totals=totals, per_seed=per_seed), indent=2))


if __name__ == "__main__":
    main()
