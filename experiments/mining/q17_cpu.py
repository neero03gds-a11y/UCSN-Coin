"""Q17 CPU scheduling on the v2 lab nodes with the native EndpointCPU debit loop."""
from collections import defaultdict, deque
from functools import partial
from q17_v2_load import MeasuredMesh
from network import EndpointCPU, RECEIVE, SYSTEM, fragment
from h3_i3a2a_endpoint_cpu import CAP
from model import require

# Selected v2 policy: one half-slot quantum every eight slots under contention.
Q17_RESERVATION_PERIOD = 8


class JobQueues:
    """Expose one selected head to EndpointCPU. All jobs in this trial cost half a slot."""
    def __init__(self, cpu, node):
        self.cpu, self.node = cpu, node
        self.normal, self.probes = deque(), deque()
        self.last_probe = None

    def append(self, job):
        require(job[1] == CAP // 2, "unexpected CPU quantum")
        target = self.probes if getattr(job[2], "preferred_work", False) else self.normal
        target.append(job)

    def head(self):
        if not self.probes:
            return self.normal
        if not self.normal or self.cpu.period == 0:
            return self.probes
        slot = self.cpu.slot
        reserved = slot % self.cpu.period == self.node % self.cpu.period
        return self.probes if reserved and self.last_probe != slot else self.normal

    def __getitem__(self, index):
        require(index == 0, "native CPU reads the head")
        return self.head()[0]

    def popleft(self):
        queue = self.head()
        if queue is self.probes:
            self.last_probe = self.cpu.slot
        return queue.popleft()

    def __len__(self):
        return len(self.normal) + len(self.probes)


class ScheduledCPU(EndpointCPU):
    def __init__(self, period):
        super().__init__()
        self.period = period
        self.slot = 0

    def add(self, n, kind, cost, fn):
        if n not in self.q:
            self.q[n] = JobQueues(self, n)
        super().add(n, kind, cost, fn)

    def tick(self, t, subticks=1):
        require(subticks == 1, "Q17 service is measured in native slots")
        self.slot = t
        super().tick(t, subticks)


class TrialMesh(MeasuredMesh):
    def __init__(self, period=None, *, own_route=False, system_first=False):
        super().__init__("r2_v2")
        if period is not None:
            self.cpu = ScheduledCPU(period)
        self.own_route = own_route
        self.system_first = system_first
        self.control_frames = set()
        self.direct = defaultdict(deque)
        self.q17_jobs = 0
        self.delays = defaultdict(list)

    def frame_job(self, node, stage, cost, callback, raw):
        if raw in self.probe_frames:
            callback.preferred_work = True
            self.q17_jobs += 1
        elif self.system_first and raw in self.control_frames:
            callback.preferred_work = True
        super().frame_job(node, stage, cost, callback, raw)

    def message(self, kind, source, destination, body, deliver):
        if self.system_first and kind == SYSTEM:
            self.control_frames.update(fragment(body))
        if "q17" not in body:
            label = "L2" if kind == SYSTEM else "USER"
            index = len(self.delays[label])
            self.delays[label].append(None)
            start = self.t
            original = deliver

            def measured(raw):
                self.delays[label][index] = self.t - start
                original(raw)
            deliver = measured
        super().message(kind, source, destination, body, deliver)

    def packet(self, kind, path, raw, deliver):
        if self.own_route and raw in self.probe_frames:
            require(kind == SYSTEM and len(path) >= 2, "invalid shortcut")
            edge = path[0], path[-1]
            self.direct[edge].append((raw, deliver))
            return
        super().packet(kind, path, raw, deliver)

    def step(self):
        super().step()
        # Optimistic counterfactual: private ports, one direct frame per directed
        # segment per slot; ordinary v2 resources/ports unchanged, same endpoint CPU.
        for edge, queue in self.direct.items():
            if queue:
                raw, callback = queue.popleft()
                self.stats["system_hops"] += 1
                self.stats["hop_bytes"] += len(raw)
                self.system_edges[edge] += 1
                self.frame_job(edge[1], "receive", RECEIVE, partial(callback, raw), raw)

    def drain(self, *, until=None):
        if not self.own_route or until is not None:
            return super().drain(until=until)
        while self.cpu.pending() or any(self.queues.values()) or any(self.direct.values()):
            self.step()
