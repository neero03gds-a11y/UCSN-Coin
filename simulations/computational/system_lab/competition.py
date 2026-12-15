"""Focused same-slot L2 competition and durable recovery on each lab mesh."""
from contextlib import ExitStack
from pathlib import Path
import tempfile

from model import require
from network import Protocol, VARIANTS, old, i1, decision_ref, request_proof, decode
from h3_l2_replica import Replica, verify_certificate
from h3_l2_canonical import RefVerifier, Store


def trial(variant, unavailable):
    # Both owner-signed holds are valid alone. Their sum exceeds the balance.
    with tempfile.TemporaryDirectory() as work, ExitStack() as stack:
        path = Path(work)
        protocol = Protocol(stack, path, variant, 1, True, 3)
        requests = [dict(tx=j, source=0, destination=j+1, amount=8000, fee=40, ops=0)
                    for j in (0, 1)]
        protocol.requests.update({r["tx"]: r for r in requests})
        active = {}
        verifiers = []
        refs = []
        initial = {}
        writers = ExitStack()
        stack.callback(writers.close)
        for n in old.MEMBERS:
            store = Store(path / f"proof{n}.db")
            stack.callback(store.close)
            v = RefVerifier(old.ROSTER, old.KEYS, old.OWNERS, i1.fee_policy, store)
            verifiers.append(v)
            refs.append([v.insert_request(decode(request_proof(old.OWNERS[0], r))) for r in requests])
            node = Replica(n, path / f"node{n}.db", 0, 10000, old.MEMBERS, old.KEYS, v)
            writers.callback(node.close)
            initial[n] = node.state()
            if n != unavailable:
                active[n] = node
        messages = []
        for pos, (n, replica) in enumerate(active.items()):
            j = pos % 2
            cmd = i1.command(replica.state(), requests[j], "hold", refs[n][j])
            messages.extend(replica.start(cmd))
        protocol.dispatch(active, messages)
        protocol.mesh.drain()
        certs = [x.certificate(1) for x in active.values() if x.certificate(1)]
        require(certs and all(verify_certificate(c, old.MEMBERS, old.KEYS) for c in certs),
                "no certified decision")
        require(len(set(map(decision_ref, certs))) == 1, "conflicting certified decisions")
        # A late copy of every original request cannot open another slot.
        protocol.dispatch(active, messages)
        protocol.mesh.drain()
        writers.close()
        states = []
        for n in old.MEMBERS:
            replica = Replica(n, path / f"node{n}.db", 0, 10000, old.MEMBERS, old.KEYS, verifiers[n])
            stack.callback(replica.close)
            if n == unavailable:
                require(replica.state() == initial[n], "offline actor progressed")
            if replica.state()["height"] == 0:
                require(replica.catch_up(certs[0]), "late certificate not applied")
            require(not replica.catch_up(certs[0]), "duplicate certificate accepted")
            state = replica.state()
            require(state["height"] == 1 and len(state["holds"]) == 1 and state["balance"] == 10000,
                    "invalid hold projection")
            states.append(state)
        require(states[0] == states[1] == states[2], "recovery disagreement")
        return dict(variant=variant, missing=unavailable, decision=decision_ref(certs[0]),
                    winner=certs[0]["command"]["tx"], metrics=protocol.mesh.audit())


if __name__ == "__main__":
    import json
    for v in VARIANTS:
        for missing in (None, 0, 1, 2):
            print(json.dumps(trial(v, missing), sort_keys=True))
