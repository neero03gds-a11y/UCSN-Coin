"""Q62. A read replica catches up while signed payments settle and profile queries arrive."""
import argparse
from contextlib import closing
import json
from math import ceil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[2] / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
from model import require
from run import execute
import hold_notices
from hold_notices import NoticeActor, NoticeProtocol
from network import old, USER, encode, decode, SEED, VARIANTS
from system_address import identity, verify_graph_data, sign_message
from h3_i3b3_local_blocks import LocalBlocks

READER = 48
CLIENT = 32
SOURCE = 0
QUERIES = 720
LOADS = {"quiet": (0, 1), "steady": (1, 3), "burst": (3, 1)}


def workload(variant):
    data = json.loads((LAB / "scenario.json").read_text())
    data["blocks"] = data["blocks"][:3]
    address = identity(data, variant)["system_address"]
    keys = {i: f"l2-test-owner-{i}".encode() for i in range(len(data["opening"]))}
    for revision, block in enumerate(data["blocks"], 1):
        block["system_messages"] = {variant: [
            sign_message(address, keys, "profile", 0, 0, revision, f"profile-{revision}"),
            sign_message(address, keys, "data_vote", 1, 0, revision, True),
            sign_message(address, keys, "trust_vote", 2, 0, revision, False)]}
    return data


def trial(path, variant, offline, load, *, probe=None):
    data = workload(variant)
    per_tick, interval = LOADS[load]
    count = QUERIES if per_tick else 0
    sent, received, installs, credits = {}, {}, [], {}
    timing = {}
    finished = set()
    queue_peak = 0

    base = NoticeProtocol if probe is None else probe.instrument(data)

    class Observed(base):
        def __init__(self, stack, work, *args, **kwargs):
            super().__init__(stack, work, *args, **kwargs)
            mode = self.blocks.mode
            self.reader = stack.enter_context(closing(LocalBlocks(
                path / "reader.db", mode, SEED, self.blocks.genesis)))
            self.reader.check_system = lambda k, pkt: verify_graph_data(
                self.reader, k, pkt, identity_value, old.OWNERS)
            self.revision = 0
            self.profile = None
            self.pulling = False
            self.height = self.reader.initial - 1
            base_tick = self.mesh.cpu.tick

            def tick(now, subticks):
                nonlocal queue_peak
                if "start" in timing and len(sent) < count and (now-timing["start"]-1) % interval == 0:
                    for _ in range(min(per_tick, count-len(sent))):
                        seq = len(sent)
                        sent[seq] = now
                        self.mesh.message(USER, CLIENT, READER, {"query": seq, "subject": 0}, self.answer)
                base_tick(now, subticks)
                queue_peak = max(queue_peak, sum(map(len, self.mesh.queues.values())))
            self.mesh.cpu.tick = tick

        def answer(self, request):
            seq = request["query"]
            profile = self.profile
            self.mesh.message(USER, READER, CLIENT, dict(query=seq, profile=profile), self.complete)

        def complete(self, reply):
            seq = reply["query"]
            require(seq in sent and seq not in received, "unexpected profile response")
            received[seq] = (self.mesh.t, reply["profile"])

        def pull(self):
            if self.pulling or self.revision >= self.available:
                return
            self.pulling = True
            k = self.height + 1
            def serve(request):
                raw = self.blocks.peers[SOURCE].raw(request["block"])
                require(raw is not None, "serving peer lacks block")
                self.mesh.message(USER, SOURCE, READER, decode(raw), install)

            def install(packet):
                require(packet["k"] == k and self.reader.accept(encode(packet)) == "accepted",
                        "reader failed to validate block")
                # A payment-only block does not overwrite the last accepted profile.
                stored = decode(self.reader.raw(k))
                for message in stored.get("system", {}).get("messages", []):
                    if message["kind"] == "profile" and message["subject"] == 0:
                        self.profile = message["value"]
                self.height = k
                self.revision += 1
                installs.append(self.mesh.t)
                if self.revision == 2 and "start" in timing:
                    timing["caught_up"] = self.mesh.t
                self.pulling = False
                self.pull()

            self.mesh.message(USER, READER, SOURCE, {"block": k}, serve)

        def queue_notice(self, actor, hold):
            if self.epoch == 3 and "start" not in timing:
                timing["start"] = self.mesh.t
                require(self.revision == (0 if offline else 2), "unexpected reconnect position")
                if offline:
                    self.pull()
                else:
                    timing["caught_up"] = self.mesh.t
            return super().queue_notice(actor, hold)

        def publish(self, producer, results):
            payload = super().publish(producer, results)
            self.available = payload["k"] - self.reader.initial + 1
            finished.update(tx for tx, ok in results.items() if ok)
            if not offline or self.available >= 3:
                self.pull()
                self.mesh.drain()
            return payload

        def audit(self):
            # The normal runner stops its clock at quiescence. Finish the fixed
            # external arrival schedule even if the last payment already posted.
            while len(sent) < count:
                self.mesh.t += 1
                self.mesh.cpu.tick(self.mesh.t, subticks=1)
                self.mesh.drain()
            require(len(sent) == len(received) == count and self.revision == len(data["blocks"]), "incomplete run")
            for k in range(self.reader.initial, self.height+1):
                require(self.reader.raw(k) == self.blocks.peers[SOURCE].raw(k), "reader bytes mismatch")
            return super().audit()

    original = NoticeActor.process
    def observe_credit(actor, message):
        out = original(actor, message)
        if actor.protocol.epoch == 3:
            if message["kind"] == "wallet_cert":
                cert = message["cert"]
            elif message["kind"] == "resp" and message["phase"] == "B":
                cert = actor.wallets[message["wallet"]].certificate(message["slot"])
            else:
                cert = None
            if cert and cert["command"]["kind"] == "credit":
                credits.setdefault(cert["command"]["tx"], actor.protocol.mesh.t)
        return out

    identity_value = identity(data, variant)["system_address"]
    path.mkdir()
    with patch.object(hold_notices, "NoticeProtocol", Observed), patch.object(NoticeActor, "process", observe_credit):
        row = execute(data, variant, path / "audit", False, notice_state=path / "state")
    if probe is not None:
        probe.check(row, timing["start"], credits)
    start = timing["start"]
    require(len(credits) == 2 and set(credits) <= finished, "missing concurrent payment evidence")
    last_offer = max(sent.values(), default=start)
    latency = sorted(received[i][0] - sent[i] for i in sent)
    def percentile(p):
        return latency[ceil(len(latency)*p/100)-1] if latency else None
    profiles = {key: sum(value == key for _, value in received.values())
                for key in (None, "profile-1", "profile-2", "profile-3")}
    return dict(variant=variant, offline=offline, load=load, queries=count,
                accepted=row["metrics"]["accepted"], rejected=row["metrics"]["rejected"],
                order=row["replay"]["order"], state=row["replay"]["state"], balances=row["balances"],
                catchup_slots=timing["caught_up"]-start, profile_counts=list(profiles.values()),
                arrival_span=last_offer-start, reply_drain=max((t for t,_ in received.values()),default=start)-last_offer,
                offered_by_last_credit=sum(t <= max(credits.values()) for t in sent.values()),
                latency_p50=percentile(50), latency_p95=percentile(95), latency_p99=percentile(99),
                credits_after_start={k:t-start for k,t in credits.items()},
                credits_during_arrivals=sum(start <= t <= last_offer for t in credits.values()),
                queue_peak_frames=queue_peak, reader_block_slots=[t-start for t in installs])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    with TemporaryDirectory() as work:
        for v in VARIANTS:
            for load in LOADS:
                for offline in (False, True):
                    row = trial(Path(work)/f"{v}-{load}-{offline}", v, offline, load)
                    if rows:
                        require(all(row[k] == rows[0][k] for k in ("accepted","rejected","order","state","balances")),
                                "financial result differs from control")
                    print(v, load, offline, row["catchup_slots"], row["latency_p95"], flush=True)
                    rows.append(row)
    with args.output.open("x") as f:
        json.dump(rows, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
