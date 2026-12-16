"""Replay signed USER ingress and block multicast while an H3-triggered Q17 travels on SYSTEM."""
from collections import Counter, defaultdict, deque
from contextlib import closing
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from math import ceil
from pathlib import Path
from statistics import median
import tempfile
from itertools import product
from unittest.mock import patch

import networkx as nx
import q17_neighbor_probe as previous
from q17_system_transport import LAB, SystemProbe
from checkpoint import Journal
from h3_i3b3_local_blocks import frames
from h3_wallet_replica import decode, encode
from model import require
from network import BLOCK, ClassQueue, Mesh, SYSTEM, USER, fragment, old
from run import execute

WARM = 48
# One signed transfer (three destinations) and one complete 64-node multicast at these intervals.
LOADS = {"idle": (0, 0), "busy": (3, 32), "heavy": (2, 12), "heavy_l2": (2, 12), "overload": (1, 8)}
VARIANTS = ("r2_v1", "r2_v2", "dag2")


def fixture():
    scenario = json.loads((LAB / "scenario.json").read_text())
    scenario["blocks"] = scenario["blocks"][:1]
    control = defaultdict(list)
    original = Mesh.message

    def capture(mesh, kind, source, destination, body, deliver):
        if kind == SYSTEM:
            control[mesh.t].append((source, destination, body))
        return original(mesh, kind, source, destination, body, deliver)

    with tempfile.TemporaryDirectory() as work, patch.object(Mesh, "message", capture):
        result = Path(work) / "fixture"
        summary = execute(scenario, "r2_v2", result, faults=False)
        require(summary["metrics"]["serialized_local_accept"] == 64, "unverified load block")
        with closing(Journal(result / "replica0.db")) as journal:
            block = decode(journal.records()[0][2])["body"]["payload"]
    require(control, "missing reference payment protocol trace")
    return block, dict(control)


class TimedQueue(ClassQueue):
    """Observe Q17 waiting time without changing the existing FIFO policy."""
    def __init__(self, mesh):
        super().__init__(lambda kind: kind)
        self.mesh = mesh
        self.entered = deque()

    def append(self, item):
        if item[0] == SYSTEM:
            self.entered.append(self.mesh.t if item[2] in self.mesh.probe_frames else None)
        super().append(item)

    def pop(self, kind):
        if kind == SYSTEM:
            entered = self.entered.popleft()
            if entered is not None:
                self.mesh.max_system_wait = max(self.mesh.max_system_wait, self.mesh.t - entered)
        return super().pop(kind)


class MeasuredMesh(Mesh):
    def __init__(self, variant):
        super().__init__(variant, False)
        self.system_edges = Counter()
        self.probe_frames = set()
        self.control_hops = 0
        self.max_system_wait = 0
        self.queues = defaultdict(lambda: TimedQueue(self))

    def message(self, kind, source, destination, body, deliver):
        if kind == SYSTEM and "q17" in body:
            self.probe_frames.update(fragment(body))
        super().message(kind, source, destination, body, deliver)

    def packet(self, kind, path, raw, deliver):
        if len(path) > 1:
            edge = tuple(path[:2])
            if kind == SYSTEM:
                require((edge in self.extra) == self.separate, "wrong Q17 link")
                if raw in self.probe_frames:
                    self.system_edges[edge] += 1
                else:
                    self.control_hops += 1
            else:
                require(edge not in self.extra, "background on a dedicated link")
        super().packet(kind, path, raw, deliver)

    def step(self):
        end = self.t + 1
        self.drain(until=lambda: self.t == end)
        # No packet or CPU work means the native drain returns without advancing time.
        self.t = end


class Background:
    def __init__(self, mesh, fixture_data):
        block, self.control = fixture_data
        self.control_period = max(self.control) + 1
        self.mesh = mesh
        self.control_sent = self.control_done = 0
        self.root = block["root"]
        tree = nx.bfs_tree(mesh.base, self.root, sort_neighbors=sorted)
        self.children = {n: tuple(sorted(tree.successors(n))) for n in tree}
        self.frames = frames(encode(block), block["k"], self.root)
        self.requests = [proof["request"] for proof in block["proofs"]]
        self.transfers = self.broadcasts = self.delivered = self.received = 0

    def admit(self, source, raw):
        for dest in self.children[source]:
            self.mesh.packet(BLOCK, [source, dest], raw, partial(self.forward, dest))

    def forward(self, dest, raw):
        self.received += 1
        self.admit(dest, raw)

    def accept(self, expected, actual):
        require(actual == expected, "altered background payment")
        self.delivered += 1

    def accept_control(self, expected, actual):
        require(actual == expected, "altered payment protocol traffic")
        self.control_done += 1

    def inject(self, slot, load, *, blocks=None):
        tx_period, block_period = LOADS[load]
        if load == "heavy_l2":
            for src, dst, body in self.control.get(slot % self.control_period, ()):
                self.mesh.message(SYSTEM, src, dst, body, partial(self.accept_control, body))
                self.control_sent += 1
        if tx_period and slot % tx_period == 0:
            body = self.requests[self.transfers % len(self.requests)]
            source = (32 + body["request"]["source"]) % len(self.mesh.base)
            for dst in old.MEMBERS:
                self.mesh.message(USER, source, dst, body, partial(self.accept, body))
            self.transfers += 1
        if blocks is None:
            blocks = int(bool(block_period) and slot % block_period == 0)
        for _ in range(blocks):
            for frame in self.frames:
                self.admit(self.root, frame)
            self.broadcasts += 1

    def check(self):
        require(self.control_sent == self.control_done, "missing payment protocol message")
        require(self.delivered == self.transfers * len(old.MEMBERS), "missing transfer ingress")
        require(self.received == self.broadcasts * len(self.frames) * (len(self.mesh.base) - 1),
                "incomplete block propagation")


def run_trial(block, trace, start, request, trial_id, variant, load):
    mesh = MeasuredMesh(variant)
    return drive(mesh, Background(mesh, block), trace, start, request, trial_id, load)


def drive(mesh, background, trace, start, request, trial_id, load):
    mesh.t = start - WARM
    until = start + previous.DEADLINE
    probe = None
    while mesh.t <= until:
        background.inject(mesh.t - start + WARM, load)
        if mesh.t == start:
            probe = SystemProbe(mesh, request, lambda t: t // 40, trial_id)
            probe.launch()
        if probe:
            for _, _, sample in trace.get(mesh.t, ()):
                probe.offer(sample)
        mesh.step()
    mesh.drain()
    background.check()
    require(mesh.stats["system_hops"] == sum(mesh.system_edges.values()) + mesh.control_hops, "Q17 hop accounting")
    mesh.audit()
    reply = probe.events.get("observer_reply")
    return dict(status=probe.verdict or "unresolved", latency=None if reply is None else reply-start,
                stages={k:v-start for k,v in probe.events.items()}, hops=sum(mesh.system_edges.values()),
                payment_control_messages=background.control_sent, payment_control_hops=mesh.control_hops,
                user_hops=mesh.stats["user_hops"], block_hops=mesh.stats["block_hops"],
                transfers=background.transfers, broadcasts=background.broadcasts,
                cpu_peak=mesh.cpu.stats["cpu_peak_queue"],
                dedicated_links=len(set(mesh.system_edges) & mesh.extra),
                max_system_link_wait=mesh.max_system_wait)


def summarize(rows):
    delays = sorted(r["latency"] for r in rows if r["latency"] is not None)
    return dict(count=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                median=median(delays) if delays else None,
                p95=delays[ceil(.95 * len(delays))-1] if delays else None,
                max=max(delays, default=None), max_cpu_queue=max(r["cpu_peak"] for r in rows),
                transfers=rows[0]["transfers"], broadcasts=rows[0]["broadcasts"],
                user_hops=rows[0]["user_hops"], block_hops=rows[0]["block_hops"],
                payment_control_messages=rows[0]["payment_control_messages"])


def paired_trial(block, seed, index):
    trial_id = (seed << 32) + index
    phase, trace = previous.trace(seed, index)

    def on_suspicion(start, request):
        result = {}
        for load in LOADS:
            result[load] = {}
            for variant in VARIANTS:
                row = run_trial(block, trace, start, request, trial_id, variant, load)
                result[load][variant] = dict(seed=seed, trial=index, trigger=start, **row)
            require(result[load]["r2_v1"] == result[load]["dag2"], "shared mesh controls differ")
        return result

    result = previous.episode("on_demand_only", phase, trace, trial_id, send_query=on_suspicion)
    require(set(result) == set(LOADS), "H3 detector did not send a request")
    return result


def measure():
    block = fixture()
    rows = {load: {v: [] for v in VARIANTS} for load in LOADS}
    with ProcessPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(paired_trial, block, seed, i)
                   for seed, i in product(previous.SEEDS, range(4))]
        for future in futures:
            result = future.result()
            for load, variants in result.items():
                for variant, row in variants.items():
                    rows[load][variant].append(row)
    summary = {load: {v: summarize(a) for v, a in variants.items()} for load, variants in rows.items()}
    return dict(seeds=previous.SEEDS, deadline=previous.DEADLINE, warmup=WARM, periods=LOADS,
                summary=summary, runs=rows)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
