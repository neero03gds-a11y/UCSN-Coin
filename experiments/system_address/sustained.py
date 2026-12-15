"""S02.4 deterministic continuous arrivals on the current three-system lab."""
import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from functools import partial
import json
from math import ceil
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from catchup import LAB, VARIANTS, NoticeProtocol, NoticeActor, execute, identity, sign_message
from checkpoint import opening
from hold_notices import confirmed_credits
from model import require, clock
from network import USER, ClassQueue, batch, old, encode, decode, request_proof, request_ref
from h3_wallet_replica import digest
from h3_transfer_proofs import ProofVerifier

MODES = ("staged", "overlap", "outage")
EMPTY = 9
PARTITIONS = {15: 0, 41: 1, 81: 2}


def workload(count=240):
    """Three requests per paid epoch. Wallet 3 cannot fund both competing debits."""
    require(15 <= count <= 240, "expected 15 to 240 payment batches")
    data = json.loads((LAB / "scenario.json").read_text())
    data["opening"] = [[0, 90000000]] * 3 + [[0, 100000], [0, 0]]
    blocks = data["blocks"] = []
    arrivals = {}
    for i in range(count):
        if i == EMPTY-1:
            blocks.append(dict(clock=[997, 998, 999], miner=0, payments=[]))
        producer = i % 3
        tx = 9*i + producer
        # Every other batch replenishes wallet 3 for the next contest.
        # After one debit only 19,600 remain, then the next cohort restores 80,400.
        if i % 2 == 0:
            payments = [[tx, 3, 0, 80000, 50], [tx+3, 3, 1, 80000, 50],
                        [tx+6, 2, 4, 10000, 25]]
        else:
            payments = [[tx, 0, 3, 80400, 50], [tx+3, 1, 2, 25000, 50],
                        [tx+6, 4, 2, 10**18, 50]]
        t = 1000 + i if i >= EMPTY-1 else 100+i
        blocks.append(dict(clock=[t-1, t, t+1], miner=producer, payments=payments, cost_atoms=1000000))
        for k, (j, *_) in enumerate(payments):
            seq = i*3+k
            # Absolute simulated ticks, independent of queue and variant.
            arrivals[j] = (1 + seq*60 if seq < 24 else 12000+(seq-24)//24
                           if seq < 120 else 12004+(seq-120)*102)
    keys = {w: f"l2-test-owner-{w}".encode() for w in range(5)}
    for revision, block in enumerate(blocks[::32], 1):
        block["system_messages"] = {}
        for variant in VARIANTS:
            addr = identity(data, variant)["system_address"]
            block["system_messages"][variant] = [
                sign_message(addr, keys, "profile", 0, 0, revision, f"profile-{revision}"),
                sign_message(addr, keys, "data_vote", 1, 0, revision, True),
                sign_message(addr, keys, "trust_vote", 2, 0, revision, False)]
    return data, arrivals


class ArchivedNode(batch.Node):
    """Archive immutable witnesses atomically after posting. Keep full done IDs."""
    def __init__(self, *args):
        super().__init__(*args)
        self.db.execute("CREATE TABLE IF NOT EXISTS archive(epoch INTEGER PRIMARY KEY, cert BLOB, voting BLOB)")
        self.closed = {str(h): decode(c) for h, c in self.db.execute("SELECT epoch,cert FROM archive")}
        state = super().load()
        require(set(self.closed).isdisjoint(state["certs"]) and
                set(self.closed) | set(state["certs"]) == {str(j) for j in range(1, state["epoch"]+1)},
                "incomplete order history")

    def load(self):
        state = super().load()
        state["certs"].update(self.closed)
        return state

    def save(self, state):
        active = {k: v for k, v in state["certs"].items() if k not in self.closed}
        super().save(dict(state, certs=active))

    def archive(self, epoch):
        state = super().load()
        key = str(epoch)
        cert = state["certs"].pop(key)
        vote = state["rounds"].pop(key, None)
        require(epoch == len(self.closed)+1 and epoch <= state["epoch"] and
                (vote is None or vote["decided"]) and
                batch.verify_cert(cert, self.members, self.keys, self.verify), "unsealed round")
        with self.db:
            self.db.execute("INSERT INTO archive VALUES (?,?,?)", (epoch, encode(cert), encode(vote)))
            self.db.execute("UPDATE data SET v=? WHERE k='state'", (encode(state),))
        self.closed[key] = cert


class Inbox:
    """One local queue per participant. Retransmission never replaces an original."""
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS inbox(tx INTEGER PRIMARY KEY, epoch INTEGER, packet BLOB, posted INTEGER)")

    def store(self, epoch, packet):
        j = packet["request"]["tx"]
        raw = encode(packet)
        with self.db:
            added = self.db.execute("INSERT OR IGNORE INTO inbox VALUES(?,?,?,0)", (j, epoch, raw)).rowcount
            require(self.db.execute("SELECT epoch,packet FROM inbox WHERE tx=?", (j,)).fetchone()
                    == (epoch, raw), "conflicting inbox copy")
        return added

    def pending(self, epoch):
        return [decode(raw) for raw, in self.db.execute(
            "SELECT packet FROM inbox WHERE epoch=? AND posted=0 ORDER BY tx", (epoch,))]

    def finish(self, epoch, count):
        with self.db:
            require(self.db.execute("UPDATE inbox SET posted=1 WHERE epoch=? AND posted=0",
                                    (epoch,)).rowcount == count, "incomplete or repeated posting")


class FrameQueue(ClassQueue):
    def __init__(self, probe):
        super().__init__(lambda kind: kind)
        self.probe = probe
        self.stamps = {}

    def append(self, item):
        self.stamps[id(item)] = self.probe.mesh.t
        super().append(item)
        self.probe.frames += 1
        self.probe.peak_frames = max(self.probe.peak_frames, self.probe.frames)

    def pop(self, kind):
        item = super().pop(kind)
        self.probe.frames -= 1
        self.probe.max_wait = max(self.probe.max_wait, self.probe.mesh.t-self.stamps.pop(id(item)))
        return item


class TimedActor(NoticeActor):
    def process(self, message):
        out = super().process(message)
        if message["kind"] == "wallet_cert":
            cert = message["cert"]
        elif message["kind"] == "resp" and message["phase"] == "B":
            cert = self.wallets[message["wallet"]].certificate(message["slot"])
        else:
            return out
        if cert:
            cmd = cert["command"]
            self.protocol.trace[cmd["tx"]].setdefault(cmd["kind"], self.protocol.mesh.t)
        return out


class Continuous(NoticeProtocol):
    order_type = ArchivedNode

    def __init__(self, stack, *args, data, arrivals, mode, report, **kwargs):
        super().__init__(stack, *args, **kwargs)
        self.data, self.mode, self.report = data, mode, report
        self.pair = PARTITIONS if mode == "outage" else {}
        self.inboxes = {}
        for n in self.replicas:
            box = self.inboxes[n] = Inbox(self.path / f"inbox{n}.db")
            stack.callback(box.db.close)
        self.trace, self.epochs, self.plan, self.signed = {}, {}, {}, {}
        self.due = defaultdict(list)
        self.events = Counter()
        self.offline = None
        self.retry = []
        self.ready_batch = None
        self.voting = None
        self.frames = self.peak_frames = self.max_wait = self.backlog = self.peak_backlog = 0
        self.queries, self.side = {}, {}
        self.ingress = ProofVerifier(self.runtime.roster, old.KEYS, self.runtime.owners,
                                     lambda r: self.plan[self.trace[r["tx"]]["epoch"]][r["tx"]] == r)
        self.phase = "clock"
        self.last = -1
        source = opening(data)
        for h, block in enumerate(data["blocks"], 1):
            self.epochs[h] = {}
            self.plan[h] = source.requests(block, block["clock"][1])
            for j, r in self.plan[h].items():
                require(j not in self.trace, "repeated tx in stream")
                self.trace[j] = dict(epoch=h, offered=arrivals[j])
                self.due[arrivals[j]].append(j)
                self.signed[j] = decode(request_proof(self.runtime.owners[r["source"]], r))
        mesh = self.mesh
        mesh.queues = defaultdict(partial(FrameQueue, self))
        tick = mesh.cpu.tick

        def advance(now, subticks):
            for j in self.due.pop(now, ()):
                self.offer(j)
            tick(now, subticks)

        mesh.cpu.tick = advance
        mark = self.blocks.mark

        def accept(n, k, t):
            mark(n, k, t)
            if k in self.blocks.all_time:
                self.epochs[self.epoch]["last_block"] = t
            if self.voting is not None and n in self.replicas:
                h = self.voting
                self.send_clock(h, self.data["blocks"][h-1]["clock"], n, self.views,
                                lambda peer: self.early_vote(h, peer, k))

        self.blocks.mark = accept
        for n, node in self.replicas.items():
            save = node.save

            def stamp(state, n=n, save=save):
                save(state)
                if state["epoch"]:
                    self.epochs[state["epoch"]].setdefault("cert_"+str(n), mesh.t)

            node.save = stamp

    def open_actor(self, node, directory):
        if node == self.returning:
            return super().open_actor(node, directory)
        return TimedActor(node, directory, self)

    def offer(self, j):
        self.events["offers_"+self.phase] += 1
        self.backlog += 1
        self.peak_backlog = max(self.peak_backlog, self.backlog)
        for n in self.replicas:
            self.send_copy(j, n)
        # W04 request envelopes are labeled, non-financial traffic only.
        if j % 9 == 0:
            def request(packet):
                require(packet == dict(simulated="request", tx=j), "wrong side message")
                self.mesh.message(USER, 35, 32, dict(simulated="receipt", tx=j), receipt)
            def receipt(packet):
                require(packet == dict(simulated="receipt", tx=j) and j not in self.side,
                        "unexpected side receipt")
                self.side[j] = self.mesh.t
            self.mesh.message(USER, 32, 35, dict(simulated="request", tx=j), request)

        # One read per payment, answered by a separate local block peer.
        def answer(msg):
            profile = self.blocks.peers[48].system_index.state.entries.get("profile/0/0")
            self.mesh.message(USER, 48, 32, dict(query=msg["query"], revision=profile["sequence"] if profile else 0),
                              lambda r: self.answer(j, r))
        self.mesh.message(USER, 32, 48, dict(query=j), answer)

    def answer(self, j, reply):
        require(j == reply["query"] and j not in self.queries, "duplicate profile response")
        self.queries[j] = (self.mesh.t, reply["revision"])

    def send_copy(self, j, n):
        def receive(packet):
            if self.offline == n:
                self.retry.append((j, n))
                return
            h = self.trace[j]["epoch"]
            require(packet == self.signed[j] and self.ingress.request(encode(packet)) is not None,
                    "invalid ingress packet")
            require(self.inboxes[n].store(h, packet) == 1, "duplicate primary delivery")
            self.trace[j].setdefault("stored", []).append([n, self.mesh.t])
        if n == self.offline:
            self.retry.append((j, n))
        else:
            self.mesh.message(USER, (32 + self.signed[j]["request"]["source"]) % len(self.mesh.base),
                              n, self.signed[j], receive)

    def wait(self, h):
        expected = len(self.plan[h])
        while any(len(box.pending(h)) < expected for box in self.inboxes.values()):
            require(self.due, "lost arrival")
            due = min(self.due)
            require(due > self.mesh.t, "missed client tick")
            self.events["idle_ticks"] += due-1-self.mesh.t
            self.mesh.t = due-1
            self.mesh.cpu.add(32, "poll", 1, lambda: None)
            self.mesh.drain()

    def admit(self, h, group):
        require(self.ready_batch is None, "already admitted")
        self.requests.update(self.plan[h])
        self.mark_submission(h)
        for n in group:
            packets = self.inboxes[n].pending(h)
            require(len(packets) == len(self.plan[h]), "missing staged copy")
            for packet in packets:
                r = self.verify(packet)
                require(r is not None and self.plan[h].get(r["tx"]) == r, "bad staged request")
                self.dispatch(group, group[n].ingest(packet))
        self.ready_batch = h
        self.epochs[h]["admit"] = self.mesh.t

    def early_vote(self, h, n, k):
        require(self.blocks.peers[n].raw(k) and n not in self.times, "invalid local predecessor")
        state = self.replicas[n].load()
        require(state["epoch"] == h-1 and state["root"] == self.root and
                set(state["pending"]) == {request_ref(r) for r in self.plan[h].values()}, "premature vote")
        self.times[n] = clock(self.last, list(self.views[n].values()))
        self.epochs[h].setdefault("vote", self.mesh.t)
        self.enqueue_vote(h, n)

    def synchronize(self, h, previous, votes):
        self.phase = "clock"
        require(previous == self.last, "clock history")
        if self.voting == h:
            require(len(self.times) == 3 and set(self.times.values()) == {clock(previous, votes)}, "clock mismatch")
            self.last = self.times[0]
            self.voting = None
            return list(self.times.values())
        times = super().synchronize(h, previous, votes)
        self.last = times[0]
        return times

    def settle_partition(self, h, requests, balances, reachable):
        self.wait(h)
        self.offline = self.pair[h]
        self.phase = "isolation"
        self.epochs[h]["cut"] = self.mesh.t
        self.admit(h, {n: self.replicas[n] for n in reachable})
        self.mesh.drain()
        self.epochs[h]["vote"] = self.mesh.t
        result = super().settle_partition(h, requests, balances, reachable)
        require(result is not None, "partition made no progress")
        self.epochs[h]["reconnect"] = self.mesh.t
        self.offline = None
        for j, n in self.retry:
            self.send_copy(j, n)
        self.events["retried_copies"] += len(self.retry)
        self.retry.clear()
        self.mesh.drain()
        return result

    def agree(self, h, requests):
        self.phase = "order"
        require(requests == self.plan[h], "recomputed request mismatch")
        if h in self.pair:
            certs = super().agree(h, requests)
        else:
            self.wait(h)
            self.parent = self.root
            if self.ready_batch != h:
                self.admit(h, self.replicas)
                self.mesh.drain()
            if "vote" in self.epochs[h]:
                certs = self.read_order(h, requests)
            else:
                self.epochs[h]["vote"] = self.mesh.t
                certs = self.vote_order(h, requests)
        self.ready_batch = None
        self.epochs[h]["order"] = self.mesh.t
        return certs

    def drive_wallets(self, active):
        h = self.epoch+1
        if (self.mode != "staged" and self.offline is None and self.epoch not in self.pair and
                h in self.plan and self.plan[h] and h not in self.pair and
                all(len(b.pending(h)) == len(self.plan[h]) for b in self.inboxes.values())):
            # Start the next admission only after financial processing has begun.
            self.mesh.cpu.add(32, "poll", 1, lambda: self.admit(h, self.replicas))
        super().drive_wallets(active)

    def settle(self, h, balances, certs):
        self.phase = "settle"
        self.epochs[h]["start"] = self.mesh.t
        result = super().settle(h, balances, certs)
        self.epochs[h]["settled"] = self.mesh.t
        return result

    def publish(self, producer, results):
        self.phase = "publish"
        h = self.epoch+1
        if self.ready_batch == h and "system_messages" not in self.data["blocks"][h-1]:
            self.voting = h
            self.views = {n: {} for n in self.replicas}
            self.times = {}
        return super().publish(producer, results)

    def remember_final_credit(self, record):
        super().remember_final_credit(record)
        h = self.epoch
        self.epochs[h]["posted"] = self.mesh.t
        self.epochs[h]["order"] = max(self.epochs[h]["cert_"+str(n)] for n in self.replicas)
        for n, node in self.replicas.items():
            node.archive(h)
            self.inboxes[n].finish(h, len(self.plan[h]))
        self.backlog -= len(self.plan[h])
        for j in self.plan[h]:
            self.trace[j]["posted"] = self.mesh.t
        if h % 20 == 0:
            print(self.mode, self.blocks.mode, h, self.mesh.t, self.backlog, flush=True)

    def audit(self):
        metrics = super().audit()
        require(not self.due and not self.retry and not self.frames and not self.backlog
                and self.trace.keys() == self.queries.keys(), "unfinished input")
        require(set(self.side) == {j for j in self.trace if j % 9 == 0}, "missing side receipts")
        for db in self.ack_logs.values():
            received = [(c["tx"], w, c["amount"]) for w in self.runtime.owners
                        for c in confirmed_credits(db, w)]
            expected = [(j, r["destination"], r["amount"]) for req in self.plan.values()
                        for j, r in req.items() if "credit" in self.trace[j]]
            require(sorted(received) == sorted(expected), "unconfirmed or duplicate credit")
        for n, box in self.inboxes.items():
            require(box.db.execute("SELECT COUNT(*) FROM inbox WHERE posted=1").fetchone()[0]
                    == len(self.trace), "unfinished inbox")
            with closing(ArchivedNode(n, self.path / f"agreement{n}.db", old.MEMBERS,
                                      old.KEYS, self.verify)) as replica:
                state = replica.load()
                require(state["root"] == self.root and not state["pending"] and not state["rounds"]
                        and len(state["done"]) == len(set(state["done"])) == len(self.trace)
                        and len(replica.closed) == len(self.plan), "incomplete durable order")
                parent = batch.GENESIS
                for h, requests in self.plan.items():
                    cert = replica.closed[str(h)]
                    require(cert["prev"] == parent and cert["epoch"] == h
                            and batch.verify_cert(cert, old.MEMBERS, old.KEYS, self.verify)
                            and batch.batch_ids(cert["value"], self.verify) ==
                            sorted(map(request_ref, requests.values())), "invalid archived order")
                    parent = batch.batch_root(parent, h, cert["value"], self.verify)
                require(parent == self.root, "reopened root mismatch")
        self.report.update(side=self.side, trace=self.trace, epochs=self.epochs, events=dict(self.events),
                           queries=self.queries, peak_frames=self.peak_frames,
                           peak_backlog=self.peak_backlog, max_wait=self.max_wait)
        return metrics


def run(job, protocol=Continuous):
    folder, variant, mode, count = job
    data, arrivals = workload(count)
    report = {}
    trial = f"{variant}-{mode}"
    partitions = {h: tuple(i for i in old.MEMBERS if i != offline)
                  for h, offline in PARTITIONS.items() if h <= len(data["blocks"]) and mode == "outage"}
    factory = partial(protocol, data=data, arrivals=arrivals, mode=mode, report=report)
    with TemporaryDirectory() as work:
        base = Path(work)
        row = execute(data, variant, base/"journal", mode == "outage", notice_state=base/"state",
                      notice_factory=factory, partitions=partitions)
        report.update(row=row, mode=mode)
    (folder / (trial+".json")).write_bytes(encode(report)+b"\n")
    print("PASS", trial, row["metrics"]["ticks"], flush=True)
    return trial


def percentiles(values):
    ordered = sorted(values)
    require(ordered and ordered[0] >= 0, "missing or negative latency")
    return [ordered[ceil(len(ordered)*p/100)-1] for p in (50, 95, 99)]


def analyze(folder, trial, count):
    """Check all terminal IDs against signed ordering and independent spend arithmetic."""
    info = json.loads((folder / (trial+".json")).read_text())
    row, mode = info["row"], info["mode"]
    metrics, events = row["metrics"], info["events"]
    data, arrivals = workload(count)
    trace = {int(j): record for j, record in info["trace"].items()}
    epochs = {int(h): record for h, record in info["epochs"].items()}
    require(set(trace) == set(arrivals) and set(epochs) == set(range(1, count+2))
            and row["scenario_hash"] == digest(data), "different workload")
    require((metrics["accepted"], metrics["rejected"], metrics["blocks"],
             metrics["financial_slots"], metrics["notice_stored"]) ==
            (2*count, count, count, 7*count, 2*count), "wrong financial totals")
    current = opening(data)
    admissions = votes = certified = contests = 0
    outcomes = {}
    terminals = []
    cuts = {}
    last = 0
    for h, block in enumerate(data["blocks"], 1):
        times = epochs[h]
        require(times["start"] >= max(last, times["order"]) and
                times["start"] <= times["settled"] <= times["posted"], "journal barrier")
        if h == EMPTY:
            require(not block["payments"] and "last_block" not in times and
                    not row["results"][h-1]["published"] and not row["results"][h-1]["normal"],
                    "empty epoch published")
        else:
            require(times["settled"] < times["last_block"] <= times["posted"], "publication timeline")
        if h > 1:
            prev = epochs[h-1]
            admissions += prev["start"] < times["admit"] < prev["settled"]
            votes += prev["settled"] < times["vote"] < prev.get("last_block", 0)
            first_cert = min(times[f"cert_{n}"] for n in old.MEMBERS)
            certified += first_cert < prev.get("last_block", 0)
            require(times["vote"] <= first_cert <= times["order"], "invalid vote chronology")
        if "cut" in times:
            detached = PARTITIONS[h]
            require(times["cert_"+str(detached)] >= times["reconnect"] and
                    all(times["cert_"+str(n)] < times["reconnect"] for n in old.MEMBERS if n != detached),
                    "wrong partition order timing")
            cuts[h] = times["reconnect"]-times["cut"]
        last = times["posted"]
        req = current.requests(block, block["clock"][1])
        ids = sorted(req, key=lambda j: request_ref(req[j]))
        contenders = [j for j in ids if req[j]["source"] == 3]
        if contenders:
            require(len(contenders) == 2 and "credit" in trace[contenders[0]]
                    and "reject" in trace[contenders[1]], "conflicting spend resolved out of order")
            contests += 1
        net = Counter()
        for j in ids:
            r = req[j]
            event = trace[j]
            copies = dict(event["stored"])
            require(event["epoch"] == h and event["offered"] == arrivals[j] and
                    len(event["stored"]) == 3 and set(copies) == set(old.MEMBERS)
                    and event["offered"] <= min(copies.values()) <= max(copies.values()) <= times["admit"]
                    and times["admit"] <= times["vote"] and event["posted"] == last, "invalid admission trace")
            good = "credit" in event
            outcomes[j] = good
            require(good != ("reject" in event), "ambiguous terminal event")
            begin = times["start"] if h not in cuts else times["vote"]
            end = times.get("reconnect", times["settled"])
            if good:
                require(begin <= event["hold"] <= event["debit"] <= event["credit"] <= end,
                        "broken hold, debit or credit order")
                net[str(r["source"])] -= r["amount"] + r["fee"]
                net[str(r["destination"])] += r["amount"]
            else:
                require("hold" not in event and "debit" not in event and
                        begin <= event["reject"] <= end, "rejected request moved funds")
            terminals.append(event["credit" if good else "reject"]-event["offered"])
        require(dict(net) == row["results"][h-1]["net"], "incorrect net posting")
    require(contests == (count+1)//2, "missed conflicting pair")
    require((admissions == votes == 0) if mode == "staged" else (admissions > 0 and votes > 0),
            "missing or unexpected overlap")
    expected = {h for h in PARTITIONS if h <= count+1} if mode == "outage" else set()
    require(set(cuts) == expected and metrics.get("partition_applied", 0) ==
            metrics.get("partition_duplicates", 0) == 7*len(cuts), "missing financial replay")
    if mode == "outage":
        require(metrics["notifier_outages_after_launch"] == 1 and metrics["offline_notices"] > 0
                and metrics["healed_actors"] == 4, "missing notifier or wallet recovery")
    if count == 240:
        require(events["offers_settle"] > 0 and events["offers_publish"] > 0 and
                events["idle_ticks"] > 0 and info["peak_backlog"] >= 90, "missing load condition")
        if mode == "outage":
            require(events["retried_copies"] > 0, "no client recovery during isolation")
    trace_path = folder / (trial+".csv")
    with trace_path.open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow("tx epoch offer stored0 stored1 stored2 admit vote order hold debit credit reject posted profile_reply profile_revision simulated_receipt".split())
        for j in sorted(arrivals, key=lambda j: (arrivals[j], j)):
            event = trace[j]
            e = epochs[event["epoch"]]
            copies = dict(event["stored"])
            writer.writerow([j, event["epoch"], arrivals[j], *[copies[n] for n in old.MEMBERS],
                             e["admit"], e["vote"], e["order"],
                             *[event.get(k) for k in ("hold", "debit", "credit", "reject", "posted")],
                             *info["queries"][str(j)], info["side"].get(str(j))])
    first, end = min(arrivals.values()), max(arrivals.values())
    require(last == metrics["ticks"] and max(v[0] for v in info["queries"].values()) <= last
            and max(info["side"].values()) <= last, "unmeasured tail")
    require(sum(v for k, v in events.items() if k.startswith("offers_")) == len(arrivals),
            "missing client offers")
    delays = [t["posted"]-t["offered"] for t in trace.values()]
    query_times = [info["queries"][str(j)][0]-arrivals[j] for j in arrivals]
    return dict(variant=row["variant"], mode=mode, state=row["replay"]["state"],
                order=row["replay"]["order"], balances=row["balances"], results=digest(row["results"]),
                terminal_ids=digest(outcomes), contests=contests, accepted=metrics["accepted"],
                rejected=metrics["rejected"], offers=events, active_span=end-first+1,
                posted_by_last_offer=sum(t["posted"] <= end for t in trace.values()),
                drain_ticks=last-end, end_tick=last, posted_per_1000=round(len(trace)*1000/last, 4),
                completed_per_1000=round(metrics["accepted"]*1000/last, 4),
                posting_latency=percentiles(delays), terminal_latency=percentiles(terminals),
                profile_latency=percentiles(query_times), side_receipts=len(info["side"]),
                profile_queries=len(query_times), peak_frames=info["peak_frames"],
                peak_unposted=info["peak_backlog"], max_edge_wait=info["max_wait"],
                concurrent_admissions=admissions, vote_scheduled_during_publish=votes,
                first_certificate_during_publish=certified,
                isolation_ticks=cuts, repaired=metrics.get("partition_applied", 0),
                repeated=metrics.get("partition_duplicates", 0), stored_notices=metrics["notice_stored"],
                hops_bytes=metrics["hop_bytes"], peak_port=metrics["max_port"], peak_edge=metrics["max_edge"],
                timeline=[[h, *[e.get(k) for k in ("start", "settled", "last_block", "posted",
                                                   "cut", "reconnect", "cert_0", "cert_1", "cert_2")]]
                          for h, e in sorted(epochs.items())])


def summarize(folder, count):
    summary = []
    for mode in MODES:
        for v in VARIANTS:
            trial = f"{v}-{mode}"
            row = analyze(folder, trial, count)
            require(row["variant"] == v and row["mode"] == mode, "swapped run")
            if summary:
                require(all(row[k] == summary[0][k] for k in
                            ("order", "state", "balances", "results", "terminal_ids")), "divergent outcome")
            with (folder / (trial+"-epochs.csv")).open("w", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow("epoch start settled last_block posted cut reconnect cert0 cert1 cert2".split())
                writer.writerows(row.pop("timeline"))
            summary.append(row)
    (folder/"summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--batches", type=int, default=240)
    args = parser.parse_args()
    args.folder.mkdir()
    jobs = [(args.folder, v, m, args.batches) for m in MODES for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, jobs))
    summarize(args.folder, args.batches)


if __name__ == "__main__":
    main()
