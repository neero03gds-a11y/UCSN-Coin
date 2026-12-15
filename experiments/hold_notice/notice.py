"""Isolated hold receipt experiment. Run in separate processes, public lab keys only."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "simulations/computational/system_lab"))
import run
from model import require
from network import Protocol, VARIANTS, SYSTEM, USER, old, i1, POLL, RECEIVE
from h3_wallet_replica import encode, decode
from h3_l2_replica import signed, valid_wire, verify_certificate
from h3_l2_canonical import request_ref, decision_ref
from h3_transfer_proofs import ProofVerifier

MODES = ("off", "direct", "system", "peer", "recover", "direct_recover", "lost")
REPAIRS = ("recover", "direct_recover")
DOMAIN = "ucsn-hold-notice-lab-v1"
COLLECTOR, GATEWAY, LAGGING = 0, 1, 2


def valid(packet, recipient, root, order):
    """Check the actual two-vote HOLD plus the owner-signed destination and local batch."""
    try:
        if (set(packet) != {"protocol", "src", "dst", "root", "owner", "hold", "sig"} or
                packet["protocol"] != DOMAIN or packet["root"] != root or
                packet["src"] != COLLECTOR or packet["dst"] != GATEWAY or
                not valid_wire(old.KEYS, old.MEMBERS, packet)):
            return False
        cert = packet["hold"]
        if not verify_certificate(cert, old.MEMBERS, old.KEYS):
            return False
        c = cert["command"]
        verifier = ProofVerifier(old.ROSTER, old.KEYS, old.OWNERS, i1.fee_policy)
        r = verifier.request(encode(packet["owner"]))
        return bool(r and r["destination"] == recipient and c["kind"] == "hold"
                    and c["proof"] == request_ref(r) and c["proof"] in order
                    and verifier.source_match(c, r))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        return False


def persist(path, packet):
    cert = packet["hold"]
    ref = decision_ref(cert)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("CREATE TABLE IF NOT EXISTS receipts(ref TEXT PRIMARY KEY, packet BLOB)")
        added = db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?)",
                           (ref, encode(packet))).rowcount
    return bool(added)


def reload(path, ref):
    with closing(sqlite3.connect(path)) as db:
        return decode(db.execute("SELECT packet FROM receipts WHERE ref=?", (ref,)).fetchone()[0])


def experiment(mode, output, traces, transport=None):
    # This factory wraps only this process's test run. No change to production paths.
    class Observed(Protocol):
        def settle(self, epoch, balances, certs):
            if transport is not None and not hasattr(self, "delivery"):
                self.delivery = transport(self, output)
            exp = self
            actors = {}
            self.window = epoch
            self.start = self.mesh.t
            self.order = [request_ref(r["request"]) for r in decode(certs[0]["value"])]
            self.actors = actors

            class Local(i1.Local):
                def __init__(self, *args):
                    super().__init__(*args)
                    actors[self.node] = self

                def process(self, msg):
                    if (transport is not None and self.node == LAGGING
                            and msg["kind"] == "wallet_cert" and msg["cert"]["command"]["kind"] == "hold"):
                        proof = msg["cert"]
                        tx = proof["command"]["tx"]
                        if exp.delivery.drop_peer(tx):
                            exp.blocked.add(tx)
                            return []
                        replica = self.wallets[proof["wallet"]]
                        missing = replica.certificate(proof["slot"]) is None
                        result = super().process(msg)
                        if missing and replica.certificate(proof["slot"]) is not None:
                            exp.peer_time[tx] = exp.mesh.t - exp.start
                        return result
                    if msg["kind"] != "resp" or msg["phase"] != "B":
                        return super().process(msg)
                    w, slot = msg["wallet"], msg["slot"]
                    replica = self.wallets[w]
                    if self.node == LAGGING and mode in REPAIRS + ("peer",):
                        cmd = decode(msg["value"][0][1])
                        if cmd["kind"] == "hold":
                            # Simulate lost B replies after transport. Quorum elsewhere survives.
                            exp.dropped.add(cmd["tx"])
                            return []
                    out = super().process(msg)
                    if self.node == COLLECTOR:
                        cert = replica.certificate(slot)
                        if cert:
                            exp.observe(self, cert)
                    return out

            self.dropped, self.blocked, self.peer_time = set(), set(), {}
            with patch.object(i1, "Local", Local):
                result = super().settle(epoch, balances, certs)
            expected = {tx for tx, ok in result[0].items() if ok}
            repairing = mode in REPAIRS + ("peer",)
            if transport is None or not repairing:
                require(self.dropped == (expected if repairing else set()), "lost replies not exercised")
            else:
                # A lagging actor can miss the whole voting round for the next transfer.
                require(self.dropped <= expected and self.blocked <= expected, "unexpected drop")
            for tx in expected:
                t = traces[tx]
                require(("repair" in t) == repairing, "unproven repair")
                if transport is not None and repairing:
                    t.update(b_reply_lost=tx in self.dropped, peer_filtered=tx in self.blocked)
                if transport is None:
                    require(("notice" in t) == (mode in ("system", "direct") + REPAIRS),
                            "missing or spurious notification")
                require(("lost" in t) == (mode == "lost"), "lost receipt control")
                require(t["hold"] < t["credit"], "out of order")
            return result

        def observe(self, node, cert):
            c = cert["command"]
            tx, phase = c["tx"], c["kind"]
            if phase == "credit":
                traces[tx].setdefault("credit", self.mesh.t - self.start)
            if phase != "hold" or tx in traces:
                return
            t = traces[tx] = dict(window=self.window, hold=self.mesh.t - self.start)
            if mode == "off":
                return
            if mode == "peer":
                self.mesh.message(SYSTEM, COLLECTOR, LAGGING, cert,
                                  lambda proof: self.apply_proof(proof, t))
                return
            require(node.v.valid_decision(cert), "invalid outgoing hold")
            body = node.store.get(c["proof"])[0]
            dest = body["request"]["destination"]
            packet = signed(old.KEYS, COLLECTOR, dict(protocol=DOMAIN, src=COLLECTOR,
                            dst=GATEWAY, root=self.root, owner=body, hold=cert))
            t["payload"] = len(encode(packet))
            endpoint = 32 + dest
            if transport is not None:
                self.delivery.start(packet, dest, endpoint, t)
                return
            def deliver(p):
                if mode == "lost":
                    t["lost"] = self.mesh.t - self.start
                    return
                self.mesh.cpu.add(endpoint, "receive", RECEIVE,
                                  lambda: self.notify(p, dest, endpoint, t))
            if mode in ("direct", "direct_recover"):
                self.mesh.message(USER, COLLECTOR, endpoint, packet, deliver)
            else:
                self.mesh.message(SYSTEM, COLLECTOR, GATEWAY, packet,
                    lambda p: self.mesh.message(USER, GATEWAY, endpoint, p, deliver))

        def notify(self, packet, dest, endpoint, t):
            require(valid(packet, dest, self.root, self.order), "bad notice")
            path = output / f"wallet-{dest}.db"
            require(persist(path, packet), "unexpected duplicate")
            t["notice"] = self.mesh.t - self.start
            if mode in REPAIRS:
                ref = decision_ref(packet["hold"])
                # Only the recipient's reopened DB supplies the return message.
                def resend():
                    saved = reload(path, ref)
                    if mode == "direct_recover":
                        self.mesh.message(USER, endpoint, LAGGING, saved, restore)
                        return
                    self.mesh.message(USER, endpoint, GATEWAY, saved,
                        lambda p: self.mesh.message(SYSTEM, GATEWAY, LAGGING, p, restore))
                def restore(p):
                    require(valid(p, dest, self.root, self.actors[LAGGING].order), "bad replay")
                    self.apply_proof(p["hold"], t)
                self.mesh.cpu.add(endpoint, "poll", POLL, resend)

        def apply_proof(self, cert, t):
            def apply():
                actor = self.actors[LAGGING]
                w, cmd = cert["wallet"], cert["command"]
                wallet = actor.wallets[w]
                if transport is not None:
                    # A peer may have already repaired this slot during the ACK timeout.
                    existing = wallet.certificate(cert["slot"])
                    if existing:
                        require(actor.v.valid_decision(cert) and decision_ref(existing) == decision_ref(cert),
                                "mismatched late proof")
                        before = wallet.state()
                        require(not wallet.catch_up(cert) and wallet.state() == before, "double repair")
                        t.update(repair_source="peer", repair=self.peer_time[cmd["tx"]],
                                 proof_checked=self.mesh.t - self.start)
                        return
                    t["repair_source"] = "recipient"
                require(actor.planned() == (w, cmd) and actor.v.valid_decision(cert),
                        "wrong local dependency or invalid proof")
                require(wallet.catch_up(cert), "repair did not install missing hold")
                t["repair"] = self.mesh.t - self.start
                # Negative control outside simulated accounting, no extra wire traffic.
                state = wallet.state()
                require(not wallet.catch_up(cert) and wallet.state() == state, "double hold")
            self.mesh.cpu.add(LAGGING, "receive", RECEIVE, apply)

        def publish(self, producer, results):
            payload = super().publish(producer, results)
            for tx, ok in results.items():
                if ok:
                    traces[tx]["block"] = self.mesh.t - self.start
            return payload
    return Observed


def workload():
    scenario = run.dag_reference()
    scenario["opening"][0][1] = 10 * run.ATOMS
    scenario["blocks"][0]["payments"][0][3] = 5 * run.ATOMS
    return scenario


def trial(variant, mode, parent):
    dest = parent / variant / mode
    dest.mkdir(parents=True)
    traces = {}
    with patch.object(run, "Protocol", experiment(mode, dest, traces)):
        row = run.execute(workload(), variant, dest / "journals", faults=False)
    m = row["metrics"]
    require(len(traces) == m["accepted"] == 28 and m["rejected"] == 14, "coverage")
    row["events"] = traces
    (dest / "row.json").write_bytes(encode(row))
    print(variant, mode, m["ticks"], m["hop_bytes"], m["cpu_used"], traces[0], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser()
    args.add_argument("variant", choices=VARIANTS)
    args.add_argument("mode", choices=MODES)
    args.add_argument("folder", type=Path)
    a = args.parse_args()
    trial(a.variant, a.mode, a.folder)
