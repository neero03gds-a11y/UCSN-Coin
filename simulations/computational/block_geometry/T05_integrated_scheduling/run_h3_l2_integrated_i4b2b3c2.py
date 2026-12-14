#!/usr/bin/env python3
"""I4b2b3c2: one SYSTEM FIFO arbitration per physical directed edge.

Keep the typed storage queues for existing address/relay helpers, but order
their SYSTEM heads by the actual enqueue sequence on the same edge. A
blocked or not-yet-paid oldest SYSTEM head cannot be bypassed by another
SYSTEM subtype. Independent USER/BLOCK classes retain the original M1
quota and borrowing rules. A repaired suffix enters its new edge at the
actual repair enqueue; unchanged queued packets retain their old position.
No new physical budget, economic rules, or live batch/fault parity claim.
"""
from collections import Counter, defaultdict, deque
from types import SimpleNamespace
from unittest.mock import patch

import run_h3_l2_integrated_i4b2b3c1 as c1
from h3_i2c2b_address_wire import SERVICE
from h3_i3b2_shared_user_wire import UserPacket
from h3_i3c3b_negotiated_wire import RegionalFrame, USER, SYSTEM, BLOCK


class StampedQueue(deque):
    """Sidecar order/paid-ready metadata, not extra wire bytes."""
    def __init__(self, clock):
        super().__init__()
        self.clock = clock
        self.stamps = deque()

    def append(self, item):
        self.restore(item, self.clock())

    def restore(self, item, stamp):
        deque.append(self, item)
        self.stamps.append(stamp)
        assert len(self) == len(self.stamps)

    def popleft(self):
        assert len(self) == len(self.stamps)
        item = deque.popleft(self)
        self.stamps.popleft()
        return item

    def rotate(self, n=1):
        deque.rotate(self, n)
        self.stamps.rotate(n)

    def stamp(self, i=0):
        assert len(self) == len(self.stamps)
        return self.stamps[i]


class UnifiedSystemFIFO(c1.NativeIntentFIFO):
    def system_heads(self):
        heads = []
        if self.system:
            heads.append((self.system.stamp(), "protocol", 0))
        i = self.request_index(SYSTEM)
        if i is not None:
            heads.append((self.user.stamp(i), "request", i))
        regional = self.wire.regional_queue[self.edge]
        if regional:
            heads.append((regional.stamp(), "regional", 0))
        return heads

    def oldest(self):
        heads = self.system_heads()
        return min(heads) if heads else None

    def eligible(self, head):
        if head is None:
            return False
        (_, paid_at), kind, i = head
        if paid_at > self.wire.native_dispatch_tick:
            return False
        if kind == "protocol":
            return not self.blocked()
        if kind == "request":
            return self.request_ready(SYSTEM)
        assert kind == "regional"
        return True

    def has(self, c):
        if c != SYSTEM:
            return super().has(c)
        return self.eligible(self.oldest())

    def pop(self, c):
        if c != SYSTEM:
            return super().pop(c)
        heads = self.system_heads()
        assert heads
        head = min(heads)
        assert self.eligible(head)
        (seq, _), kind, i = head
        wire = self.wire
        # The sequence is assigned at real edge enqueue, not request birth.
        # This also detects accidental overtaking within a subtype.
        assert seq > wire.fifo_last.get(self.edge, -1)
        wire.fifo_last[self.edge] = seq
        wire.stats["fifo_system_departures"] += 1
        wire.stats["fifo_" + kind + "_departures"] += 1
        if len(heads) > 1:
            wire.stats["fifo_mixed_choices"] += 1
            wire.stats["fifo_mixed_" + kind + "_first"] += 1
        if kind == "protocol":
            return self.system.popleft()
        if kind == "regional":
            return wire.regional_queue[self.edge].popleft()
        self.user.rotate(-i)
        item = self.user.popleft()
        self.user.rotate(i)
        assert wire.intent_class[item.serial] == SYSTEM
        return item


class UnifiedWire(c1.NativeIntentWire):
    def enqueue_stamp(self):
        self.fifo_seq += 1
        return self.fifo_seq, self.cpu.native_now

    def install_workload(self, w):
        self.fifo_seq = 0
        self.fifo_last = {}
        # The prior fixture constructs its topology before installing
        # traffic. Never synthesize order for pre-existing live packets.
        for name in ("queues", "user_queue", "regional_queue"):
            previous = getattr(self, name)
            assert not any(previous.values())
            tracked = defaultdict(lambda: StampedQueue(self.enqueue_stamp))
            for e in previous:
                tracked[e]  # preserve existing empty edge keys
            setattr(self, name, tracked)
        super().install_workload(w)

    def redirect_node(self, n):
        # The inherited redirect loop rebuilds the old edge's queue.
        # Preserve its original order for retained items; redirected items
        # already obtain a new stamp on their destination edge via append.
        edge = (n, SERVICE)
        before = self.queues[edge]
        stamps = {id(p): before.stamp(i) for i, p in enumerate(before)}
        assert len(stamps) == len(before)
        super().redirect_node(n)
        kept = self.queues[edge]
        if kept is not before:
            replacement = StampedQueue(self.enqueue_stamp)
            for item in kept:
                replacement.restore(item, stamps[id(item)])
            self.queues[edge] = replacement

    def check_user(self, cpu):
        super().check_user(cpu)
        s = self.stats
        assert s["fifo_request_departures"] == s["native_system_request_hops"]
        assert s["fifo_protocol_departures"] == s["m1_served_frames"] + s["helper_served_frames"]
        assert s["fifo_regional_departures"] == s["regional_control_hops"]
        assert s["fifo_system_departures"] == (
            s["fifo_request_departures"] + s["fifo_protocol_departures"] +
            s["fifo_regional_departures"])
        assert s["fifo_mixed_choices"] == sum(s["fifo_mixed_" + k + "_first"]
                                              for k in ("protocol", "request", "regional"))
        assert s["fifo_mixed_choices"] > 0, "no actual same-edge SYSTEM competition"
        for name in ("queues", "user_queue", "regional_queue"):
            assert all(isinstance(q, StampedQueue) and not q and not q.stamps
                       for q in getattr(self, name).values())


def fifo_controls():
    seq = 0
    now = 0
    def clock():
        nonlocal seq
        seq += 1
        return seq, now
    edge = (0, 1)
    system = StampedQueue(clock)
    user = StampedQueue(clock)
    regional = defaultdict(lambda: StampedQueue(clock))
    wire = SimpleNamespace(intent_class={1: SYSTEM, 2: USER, 3: SYSTEM},
                           native_ready={1: 0, 2: 0, 3: 4},
                           native_dispatch_tick=0, regional_queue=regional,
                           fifo_last={}, stats=Counter())
    q = UnifiedSystemFIFO(system, deque([b"block"]), user, wire, edge)
    q.blocked = lambda: False
    a = UserPacket(1, b"a", edge)
    b = UserPacket(2, b"b", edge)
    d = UserPacket(3, b"d", edge)
    r = RegionalFrame(b"region", edge)
    user.append(a)
    system.append(b"protocol")
    regional[edge].append(r)
    user.append(b)
    # Older request wins over protocol, then protocol over regional.
    assert q.pop(SYSTEM) == a
    assert q.pop(SYSTEM) == b"protocol"
    assert q.pop(SYSTEM) == r
    assert q.pop(USER) == b
    # Oldest blocked protocol cannot be overtaken by either subtype.
    system.append(b"blocked")
    regional[edge].append(r)
    now = 4
    user.append(d)
    q.blocked = lambda: True
    assert not q.has(SYSTEM)
    assert q.has(BLOCK) and q.pop(BLOCK) == b"block"
    q.blocked = lambda: False
    assert q.pop(SYSTEM) == b"blocked"
    assert q.pop(SYSTEM) == r
    # A paid-ready fence on an older SYSTEM request also blocks later work.
    system.append(b"late")
    assert not q.has(SYSTEM)
    wire.native_dispatch_tick = 4
    assert q.pop(SYSTEM) == d
    assert q.pop(SYSTEM) == b"late"
    assert not q.has(SYSTEM)
    assert wire.stats["fifo_mixed_choices"] > 0
    assert wire.stats["fifo_mixed_request_first"] > 0
    assert wire.stats["fifo_mixed_protocol_first"] > 0
    assert wire.stats["fifo_mixed_regional_first"] > 0
    # Same-edge retained stamp survives rebuild and USER extraction.
    saved = StampedQueue(clock)
    saved.append(a)
    stamp = saved.stamp()
    rebuilt = StampedQueue(clock)
    rebuilt.restore(saved.popleft(), stamp)
    assert rebuilt.stamp() == stamp and rebuilt.popleft() == a
    assert not rebuilt.stamps
    print("I4B2B3C2_UNIFIED_SYSTEM_FIFO_CONTROL_PASS", flush=True)


if __name__ == "__main__":
    c1.fifo_controls()
    fifo_controls()
    with patch.object(c1, "NativeIntentFIFO", UnifiedSystemFIFO), \
         patch.object(c1.prior, "PauseCPU", c1.NativeCPU), \
         patch.object(c1.prior, "ScaledWire", UnifiedWire):
        c1.prior.main()
