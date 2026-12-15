"""Hold-notice routes, framing and storage acknowledgements shared by the lab trials."""
from functools import partial
import hashlib
import hmac
import networkx as nx

from model import require
from h3_transfer_proofs import PAYMENT_DOMAIN
from network import POLL, fragment, reassemble, encode


def edges(path):
    return {frozenset(pair) for pair in zip(path, path[1:])}


def paths(mesh, endpoint, legacy=False, source=0, gateway=1):
    # The normal relay uses exactly the stages of Mesh.message(SYSTEM,0,1).
    base = mesh.base
    primary = nx.shortest_path(base, source, endpoint)
    graph = base.copy()
    if not legacy:
        graph.remove_edges_from(zip(primary, primary[1:]))
    legs = [source, 10 + source, 20 + (source + gateway) % 2, gateway]
    system = legs if mesh.separate else [source] + [
        n for a, b in zip(legs, legs[1:]) for n in nx.shortest_path(graph, a, b)[1:]]
    last = nx.shortest_path(graph, gateway, endpoint)
    ack = nx.shortest_path(graph, endpoint, source)
    if not legacy:
        require(not edges(primary) & (edges(system) | edges(last) | edges(ack)), "shared edge")
    return primary, system, last, ack


def transmit(mesh, kind, path, body, callback):
    """Same framing, queues, endpoint CPU and limits as Mesh.message, explicit path."""
    pieces = fragment(body)
    received = []

    def accept(frame):
        received.append(frame)
        if len(received) == len(pieces):
            decoded = reassemble(received)
            require(decoded == body, "receipt reassembly")
            callback(decoded)
    for frame in pieces:
        mesh.cpu.add(path[0], "poll", POLL, partial(mesh.packet, kind, path, frame, accept))


def receipt_ack(key, dest, root, ref):
    fields = dict(domain="hold-stored-v1", recipient=dest, batch=root, decision=ref)
    domain = PAYMENT_DOMAIN.get()
    body = fields if domain is None else ["UCSN-receipt-v2", domain, fields]
    return dict(fields, sig=hmac.digest(key, encode(body), hashlib.sha256).hex())


def authentic(message, key, dest, root, ref):
    expected = receipt_ack(key, dest, root, ref)
    return isinstance(message, dict) and hmac.compare_digest(encode(expected), encode(message))
