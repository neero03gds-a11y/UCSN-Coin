"""Count only historical block reads for system message validation, excluding parent selection."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from model import require
from network import Protocol, VARIANTS
from run import dag_reference
from system_address import identity, sign_message, SystemState, verify_graph_data
from system_index import SystemIndex


def publication_fixture(stack, variant):
    directory = Path(stack.enter_context(TemporaryDirectory()))
    protocol = Protocol(stack, directory, variant, 1, False, 3)
    ledger = protocol.blocks
    # This is one producer's validation cost, isolated from transport.
    ledger.send = lambda *_: None
    address = identity(dag_reference(), variant)["system_address"]
    state = SystemState(address, protocol.runtime.owners)
    peer = ledger.peers[0]
    index = SystemIndex(peer, address, state.owners)
    return ledger, peer, state, index


def packet(state, sequence):
    msg = sign_message(state.address, state.owners, "profile", 0, 0, sequence, f"revision-{sequence}")
    return dict(address=state.address, messages=[msg], state=state.apply([msg]))


def measure(variant, blocks=100):
    with ExitStack() as stack:
        ledger, peer, state, index = publication_fixture(stack, variant)
        reads = {"reference": 0, "incremental": 0}
        original = peer.raw
        mode = None

        def counted(k):
            if mode:
                reads[mode] += 1
            return original(k)

        peer.raw = counted
        for seq in range(1, blocks+1):
            proposal = packet(state, seq)
            k = len(ledger.blocks)
            mode = "reference"
            require(verify_graph_data(peer, k, proposal, state.address, state.owners), "reference mismatch")
            mode = "incremental"
            require(index.check(k, proposal) is True, "index mismatch")
            mode = None
            ledger.system_payload = proposal
            require(ledger.propose_node(0, 1000*seq), "producer failed")
            require(index.tip == k and index.state.entries == state.entries and
                    index.state.publisher_bytes == state.publisher_bytes, "committed stream mismatch")
        require(reads == dict(reference=blocks*(blocks-1)//2, incremental=0), "history scan")
        return dict(variant=variant, blocks=blocks, historical_reads=reads,
                    root=proposal["state"], bytes=state.publisher_bytes)


if __name__ == "__main__":
    print(json.dumps([measure(v) for v in VARIANTS], indent=2))
