"""Instrument the published S05 node in memory. All original checks and mining still run."""
from contextlib import contextmanager
import functools
from pathlib import Path
import sys
import threading
from time import monotonic_ns, thread_time_ns

repo, directory, *arguments = sys.argv[1:]
sys.path.insert(0, str(Path(repo) / "simulations/computational/system_lab"))
import v2_node as node

state = threading.local()


@contextmanager
def context(attr, value):
    old = getattr(state, attr, None)
    setattr(state, attr, value)
    try:
        yield
    finally:
        setattr(state, attr, old)


def mark(original, label):
    @functools.wraps(original)
    def run(*args, **kwargs):
        with context("source", label):
            return original(*args, **kwargs)
    return run


def time_selector(original, pairs):
    @functools.wraps(original)
    def run(*args, **kwargs):
        timing = getattr(state, "timing", None)
        if timing is None:
            return original(*args, **kwargs)
        timing[2] += pairs(*args)
        start = thread_time_ns()
        try:
            return original(*args, **kwargs)
        finally:
            timing[0] += thread_time_ns() - start
            timing[1] += 1
    return run


derive = node.proposal.Replay.derive


def measured_derive(replay, witness, **kwargs):
    source = getattr(state, "source", None)
    previous = source == "restore" or (source == "build" and kwargs.get("payload") is not None)
    with context("timing", [0, 0, 0]):
        begin = monotonic_ns()
        start = thread_time_ns()
        result = derive(replay, witness, **kwargs)
        elapsed = thread_time_ns() - start
        selector, calls, pairs = state.timing
        record.write(f"{begin},{monotonic_ns()},{int(previous)},{elapsed},{selector},{calls},{pairs}\n")
        return result


node.proposal.Replay.derive = measured_derive
node.proposal.build = mark(node.proposal.build, "build")
node.Node.restore = mark(node.Node.restore, "restore")
node.proposal.select_light = time_selector(node.proposal.select_light, lambda *args: 0)
if (Path(repo) / "simulations/computational/system_lab/v3_native_geometry.py").exists():
    import v3_native_geometry as geometry

    def candidate_pairs(builder, *args):
        n = len(builder.parents)
        return n * (n - 1) // 2

    geometry.FreeBuilder.select = time_selector(geometry.FreeBuilder.select, candidate_pairs)

with (Path(directory) / "cpu_trace.csv").open("w", buffering=1) as record:
    node.main(["serve", "--dir", directory, *arguments])
