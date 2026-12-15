"""S03 Q63 paired marginal costs on the shared two-batch control."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import argparse
import json

import networkx as nx

from concurrent_load import shared, network, require, VARIANTS, sustained, digest, stored
import run
import hold_notices
from network import USER, encode, fragment
from system_address import TYPES, identity, sign_message

SIDE = ("request", "accept", "decline", "receipt", "lookup")
CASES = ("off", *TYPES, *SIDE, "notice", "all")
FIELDS = ("ticks", "hop_bytes", "cpu_used", "storage", "block_bytes")
MESSAGE = network.Mesh.message
TRANSMIT = hold_notices.transmit


def scenario(case):
    data = json.loads((sustained.LAB/"scenario.json").read_text())
    data["blocks"] = data["blocks"][:2]
    selected = [k for k in TYPES if case in (k, "all")]
    keys = {w: f"l2-test-owner-{w}".encode() for w in range(5)}
    for seq, block in enumerate(data["blocks"], 1):
        if selected:
            block["system_messages"] = {
                v: [sign_message(identity(data, v)["system_address"], keys, k, TYPES.index(k),
                                 0, seq, {"profile": f"profile-{seq}", "data_vote": True,
                                          "trust_vote": False}[k]) for k in selected] for v in VARIANTS}
    return data


def category(body):
    if not isinstance(body, dict):
        return None
    if body.get("kind") in TYPES:
        return body["kind"]
    if body.get("simulated") in SIDE:
        return body["simulated"]
    if body.get("domain") == "hold-stored-v1":
        return "hold_ack"
    if set(body) == {"batch", "hold"}:
        return "hold"
    if set(body) == {"root", "hold"}:
        return "repair_query"
    return None


class Meter:
    """Track only optional envelopes. Total deltas include the effects on blocks."""
    def __init__(self):
        self.items = defaultdict(list)

    def wrap(self, mesh, body, hops, deliver):
        key = category(body)
        if key is None:
            return deliver
        start = mesh.t
        frames = fragment(body)
        item = dict(body=len(encode(body)), hops=hops, wire=sum(map(len, frames))*hops,
                    cpu=len(frames)*(network.POLL + network.RECEIVE*hops))
        self.items[key].append(item)

        def finish(msg):
            require(msg == body and "delay" not in item, "missing or repeated delivery")
            item["delay"] = mesh.t-start
            return deliver(msg)
        return finish

    def summary(self):
        return {key: dict(count=len(items), latency=sustained.percentiles([e["delay"] for e in items]),
                          **{k: sum(i[k] for i in items) for k in ("body", "wire", "cpu")})
                for key, items in self.items.items()}


def trial(job):
    variant, faults, case = job
    data = scenario(case)
    meter = Meter()
    side = [k for k in SIDE if case in (k, "all")]
    notice = case in ("all", "notice")

    def message(mesh, kind, s, d, body, deliver):
        if category(body):
            require(kind == USER, "expected ordinary edge routing")
            hops = nx.shortest_path_length(mesh.base, s, d)
            deliver = meter.wrap(mesh, body, hops, deliver)
        return MESSAGE(mesh, kind, s, d, body, deliver)

    def transmit(mesh, kind, path, body, deliver):
        return TRANSMIT(mesh, kind, path, body, meter.wrap(mesh, body, len(path)-1, deliver))

    class Probe(hold_notices.NoticeProtocol if notice else network.Protocol):
        def settle(self, epoch, balances, certs):
            for k in side:
                # Independent synthetic envelopes, no wallet authorization semantics.
                body = dict(simulated=k, id=100*epoch+SIDE.index(k))
                if k == "lookup":
                    def answer(msg):
                        p = self.blocks.peers[48].system_index.state.entries.get("profile/0/0")
                        reply = dict(msg, revision=p["sequence"] if p else 0)
                        self.mesh.message(USER, 48, 32, reply, lambda _: None)
                    self.mesh.message(USER, 32, 48, body, answer)
                else:
                    s, d = (32, 35) if k == "request" else (35, 32)
                    self.mesh.message(USER, s, d, body, lambda _: None)
            return super().settle(epoch, balances, certs)

        def audit(self):
            result = super().audit()
            result["block_bytes"] = sum(map(len, self.blocks.payloads.values()))
            result["storage"] = stored(self.blocks.path) + (stored(self.path) if notice else 0)
            return result

    with TemporaryDirectory() as work, shared(variant) as budget, \
            patch.object(network.Mesh, "message", message), patch.object(hold_notices, "transmit", transmit), \
            patch.object(run, "Protocol", Probe):
        base = Path(work)
        kwargs = dict(notice_factory=Probe, notice_state=base/"state") if notice else {}
        row = run.execute(data, variant, base/"journal", faults, **kwargs)
        m = row["metrics"]
        m["storage"] += stored(base/"journal")
    require((m["accepted"], m["rejected"]) == (4, 2), "different payment set")
    if notice:
        require(m["notice_stored"] == 4 and m["notice_unconfirmed"] == 0, "missing hold")
    legs = meter.summary()
    for k in (*TYPES, *SIDE):
        expected = 6 if k in TYPES else 4 if k == "lookup" else 2
        require(legs.get(k, {}).get("count", 0) == (expected if case in (k, "all") else 0),
                "optional delivery count")
    require(("hold" in legs) == ("hold_ack" in legs) == notice, "notice delivery")
    require(sum(s["wire"] for s in legs.values()) <= m["hop_bytes"], "byte accounting")
    print("PASS", variant, faults, case, flush=True)
    ops = 2*sum(case in (k, "all") for k in (*TYPES, *SIDE)) + 4*notice
    return dict(variant=variant, faults=faults, case=case, input=row["scenario_hash"],
                payments=m["accepted"], operations=ops, legs=legs, budget=budget,
                order=row["replay"]["order"], state=row["replay"]["state"], results=digest(row["results"]),
                balances=row["balances"], totals={k: m[k] for k in FIELDS},
                recovery={k: m.get(k, 0) for k in ("notice_backup", "notice_duplicate", "recipient_repairs",
                          "recipient_replays", "healed_actors", "replayed_certificates")})


def analyze(rows):
    index = {(r["variant"], r["faults"], r["case"]): r for r in rows}
    require(len(index) == len(rows) == len(VARIANTS)*2*len(CASES), "incomplete cost matrix")
    for v in VARIANTS:
        for faults in (False, True):
            control = index[v, faults, "off"]
            for case in CASES:
                row = index[v, faults, case]
                require(all(row[k] == rows[0][k] for k in ("state", "order", "results", "balances")),
                        "optional traffic changed money")
                require(row["input"] == index[VARIANTS[0], False, case]["input"], "different workload")
                delta = {k: row["totals"][k]-control["totals"][k] for k in FIELDS}
                row["delta"] = delta
                for unit in ("payments", "operations"):
                    row["per_"+unit[:-1]] = ({k: round(n/row[unit], 3) for k, n in delta.items()}
                                              if row[unit] else None)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    args.folder.mkdir()
    jobs = [(v, f, case) for f in (False, True) for case in CASES for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(trial, jobs))
    (args.folder/"costs.json").write_text(json.dumps(analyze(rows), indent=2, sort_keys=True)+"\n")
