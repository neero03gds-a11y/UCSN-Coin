"""Submit sibling R2 blocks to independent v2 SQLite peers in opposite orders."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from dual_trial import read_packets
from trial import LAB, execute, i1, identity, encode, decode, require
from auxpow import Rules
from system_address import initial_blocks
from system_index import SystemIndex
from h3_transfer_proofs import payment_network
from h3_i3b3_local_blocks import (LocalBlocks, ParentView, as_parent, block_nonce,
                                  envelope, i1_tick_ms, make_block)


def fixtures(folder):
    data = decode((LAB / "scenario.json").read_bytes())
    data["opening"][0][1] = 2000000000
    data["opening"][2][1] = 2000000000
    data["blocks"] = data["blocks"][:1]
    data["work_profile"] = "s04-dual-v1"
    result = []
    for miner, src, dest, mode in ((0, 0, 1, "direct"), (1, 2, 0, "aux")):
        data["blocks"][0].update(miner=miner, payments=[[miner, src, dest, 1000000000, 50]], work_mode=mode)
        out = folder / f"financial-{miner}"
        execute(data, "r2_v2", out, faults=False)
        packet, = read_packets(out)
        result.append(packet)
    return data, result


def candidate(anchor, source, miner, index, tick, rules, genesis, mode):
    # Rebuild a signed, work-bearing envelope at the same coordinate, using
    # actual payment proofs and the same two locally available spatial parents.
    body = {k:v for k,v in anchor.items() if k not in ("sig", "work")}
    records = tuple(tuple(r[:6] + [miner, r[7]]) for r in source["records"])
    tx = tuple(source["tx"])
    nonce = block_nonce(body["seed"], miner, tick, records, tx)
    parents = body["parents"]
    block = make_block(ParentView(index, {p:genesis[p] for p in parents}),
                       tick*i1_tick_ms()/1000, tuple(body["coord"]), parents, tx, nonce)
    body.update(as_parent(block), root=miner, tick=tick, nonce=nonce, records=records, proofs=source["proofs"])
    return rules.seal(decode(envelope(body)), mode)


def replay(path, packets, order, genesis, seed, runtime, manifest, rules):
    def peer():
        local = LocalBlocks(path, "r2", seed, genesis, runtime=runtime, parallel_blocks=True)
        local.work_rules = rules
        SystemIndex(local, manifest["system_address"], runtime.owners)
        return local
    with closing(peer()) as local:
        standalone = {name:isinstance(local.check(raw), dict) for name,raw in packets.items()}
        status = {name:local.accept(packets[name]) for name in order}
        saved = local.snapshot()
    with closing(peer()) as reopened:
        require(reopened.snapshot() == saved, "state changed after reopen")
        stored = [name for name, raw in packets.items() if reopened.raw(decode(raw)["k"],decode(raw)["h"]) == raw]
        for name in stored:
            require(reopened.accept(packets[name]) == "duplicate", "durable replay mismatch")
        require(reopened.snapshot() == saved, "duplicate changed state")
        by_hash={decode(raw)["h"]: name for name,raw in packets.items()}
        first={j:by_hash[h] for j,h in reopened.db.execute("SELECT j,h FROM first_payment")}
        expected={}
        for name in order:
            for j in decode(packets[name])["tx"]:
                expected.setdefault(j,name)
        require(first==expected and len(saved[1])==len(expected), "payment was lost, reassigned or repeated")
    return dict(order=order, standalone=standalone, status=status, stored=stored, recorded=saved[1], first=first)


def main():
    with TemporaryDirectory() as work:
        folder = Path(work)
        data, (a,b) = fixtures(folder)
        manifest = identity(data,"r2_v2")
        rules = Rules(manifest,encode)
        genesis = initial_blocks("3D")
        rt = i1.Runtime(len(data["opening"]),1)
        for packet in (a,b):
            request = packet["proofs"][0]["request"]["request"]
            rt.requests[request["tx"]] = request
        tick = max(a["tick"],b["tick"]) + 1
        k = len(genesis)
        first = candidate(a,a,0,k,tick,rules,genesis,"direct")
        second = candidate(a,b,1,k+1,tick,rules,genesis,"aux")
        shared = candidate(a,a,1,k+1,tick,rules,genesis,"aux")
        shared_b = candidate(a,b,0,k,tick,rules,genesis,"direct")
        cases = {
            "distinct_payments_distinct_k": (first, second),
            "same_payment_two_producers": (first, shared),
            "same_payment_assigned_to_b": (shared_b, second),
            "distinct_payments_same_k": (first, candidate(a,b,1,k,tick,rules,genesis,"aux")),
            "same_payment_same_k": (first, candidate(a,a,1,k,tick,rules,genesis,"aux")),
            "same_payment_same_producer_distinct_k": (
                first, candidate(a,a,0,k+1,tick+1,rules,genesis,"aux"))
        }
        mixed = {field:a[field]+b[field] for field in ("tx","proofs","records")}
        cases["shared_and_new_payment"] = (first, candidate(a,mixed,1,k+1,tick,rules,genesis,"aux"))
        results = {}
        with payment_network(manifest):
            for name,(left,right) in cases.items():
                packets = {"A":left, "B":right}
                require(decode(left)["h"] != decode(right)["h"] and
                        decode(left)["coord"] == decode(right)["coord"], "not distinct siblings")
                for raw in packets.values():
                    payload = decode(raw)
                    work = payload.pop("work")
                    require(rules.check(payload, work), "invalid fixture work")
                rows = [replay(folder/f"{name}-{i}.db", packets, order, genesis, a["seed"], rt, manifest, rules)
                        for i,order in enumerate(("AB","BA"))]
                require([r["stored"] for r in rows] == [["A","B"],["A","B"]], "both blocks must survive")
                results[name] = rows
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
