"""S02 bounded admission experiment. The input manifest fixes batch membership only."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
import sqlite3

import networkx as nx

from sustained import (Continuous, VARIANTS, analyze, run, require, encode, decode,
                       old, percentiles)
from network import USER, POLL, fragment, reassemble, NODE_CAP, EDGE_CAP

LIMIT = 12
MODES = ("overlap", "outage")


class Spool:
    """One lab client workload. Keep a signed copy until the destination ACKs."""
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS spool(
            tx INTEGER, peer INTEGER, pos INTEGER, body BLOB, busy INTEGER DEFAULT 0,
            PRIMARY KEY(tx,peer))""")

    def add(self, packet, peer, pos):
        with self.db:
            self.db.execute("INSERT INTO spool(tx,peer,pos,body) VALUES(?,?,?,?)",
                            (packet["request"]["tx"], peer, pos, encode(packet)))

    def packet(self, j, n):
        row = self.db.execute("SELECT body FROM spool WHERE tx=? AND peer=?", (j, n)).fetchone()
        require(row, "missing client copy")
        return decode(row[0])

    def reply(self, j, n, busy):
        sql = "UPDATE spool SET busy=1" if busy else "DELETE FROM spool"
        with self.db:
            require(self.db.execute(sql+" WHERE tx=? AND peer=?", (j, n)).rowcount == 1,
                    "unexpected transport reply")

    def pending(self, stop=None):
        sql = "SELECT tx,peer FROM spool"
        where = " WHERE busy=1 AND pos<?" if stop is not None else ""
        return self.db.execute(sql+where+" ORDER BY pos,peer", () if stop is None else (stop,)).fetchall()


class Window:
    """Reserve places for stragglers, even if later batches arrive first."""
    def __init__(self, box, positions, limit):
        self.box, self.positions, self.limit = box, positions, limit
        self.peak = 0

    def accept(self, h, packet):
        j = packet["request"]["tx"]
        posted, pending = self.box.db.execute(
            "SELECT count(*) FILTER(WHERE posted=1), count(*) FILTER(WHERE posted=0) FROM inbox").fetchone()
        if self.positions[j] >= posted + self.limit:
            return "busy"
        if not self.box.store(h, packet):
            return "duplicate"
        self.peak = max(self.peak, pending+1)
        require(self.peak <= self.limit, "receiver overflow")
        return "stored"


class Assembly:
    """One bounded attempt. Late pieces cannot complete a discarded attempt."""
    def __init__(self, now, lifetime):
        self.deadline = now+lifetime
        self.parts = {}
        self.closed = False

    def expire(self, now):
        if not self.closed and now >= self.deadline:
            self.closed = True
            self.parts.clear()
            return True
        return False

    def receive(self, raw, now):
        if self.expire(now) or self.closed:
            return None
        piece = decode(raw)
        i = piece["i"]
        require(0 <= i < piece["n"] <= 4 and len(raw) <= 1000, "frame limit")
        require(self.parts.setdefault(i, raw) == raw, "different fragment")
        if len(self.parts) == piece["n"]:
            result = reassemble(list(self.parts.values()))
            require(result is not None, "fragment mismatch")
            self.closed = True
            self.parts.clear()
            return result
        return None


class Bounded(Continuous):
    def __init__(self, stack, *args, limit=LIMIT, **kwargs):
        super().__init__(stack, *args, **kwargs)
        require(limit >= max(map(len, self.plan.values())), "window smaller than batch")
        self.limit = limit
        self.pos = {j: i for i, j in enumerate(self.signed)}
        self.windows = {n: Window(box, self.pos, limit) for n, box in self.inboxes.items()}
        self.outbox = Spool(self.path/"client.db")
        stack.callback(self.outbox.db.close)
        self.peak_spool = self.floor = 0

    def offer(self, j):
        for n in self.replicas:
            self.outbox.add(self.signed[j], n, self.pos[j])
        self.peak_spool = max(self.peak_spool, self.outbox.db.execute(
            "SELECT count(*) FROM spool").fetchone()[0])
        super().offer(j)

    def send_copy(self, j, n):
        if n == self.offline:
            self.retry.append((j, n))
            return
        body = self.outbox.packet(j, n)
        source = 32 + body["request"]["source"]
        event = self.trace[j]
        attempts = event.setdefault("attempts", [0]*3)
        attempts[n] += 1

        def response(msg):
            require(msg["tx"] == j and msg["peer"] == n, "misdirected reply")
            self.outbox.reply(j, n, msg["busy"])
            if msg["busy"]:
                event.setdefault("busy", []).append(n)
                self.events["busy"] += 1
            else:
                event.setdefault("acks", {})[str(n)] = self.mesh.t

        def receive(packet):
            if self.offline == n:
                self.retry.append((j, n))
                return
            require(packet == self.signed[j] and self.ingress.request(encode(packet)) is not None,
                    "invalid retry")
            status = self.windows[n].accept(event["epoch"], packet)
            if status == "stored":
                event.setdefault("stored", []).append([n, self.mesh.t])
            elif status == "duplicate":
                require("posted" in event, "unexpected duplicate")
                self.events["late_duplicate"] += 1
            if (self.pos[j], n, attempts[n]) == (0, 0, 1):
                # Lose the first storage ACK. Replay after the first posting.
                return
            self.mesh.message(USER, n, source, dict(tx=j, peer=n, busy=status == "busy"), response)

        if (self.pos[j], n) != (1, 1):
            self.mesh.message(USER, source, n, body, receive)
            return
        # Exercise fragmented transport with a lab-only envelope around one original.
        frames = fragment(dict(original=body, padding="x"*600))
        require(2 <= len(frames) <= 4, "expected fragmented message")
        path = nx.shortest_path(self.mesh.base, source, n)
        assembly = Assembly(self.mesh.t, 32)
        drop = attempts[n] == 1

        def accept(raw):
            if drop and raw == frames[-1]:
                return
            result = assembly.receive(raw, self.mesh.t)
            if result is not None:
                receive(result["original"])

        def timeout():
            if assembly.expire(self.mesh.t):
                require(assembly.receive(frames[-1], self.mesh.t) is None and not assembly.parts,
                        "late frame revived expired transfer")
                self.events["expired"] += 1
                self.send_copy(j, n)
            elif not assembly.closed:
                self.mesh.cpu.add(source, "poll", POLL*2, timeout)

        for raw in frames:
            self.mesh.cpu.add(source, "poll", POLL, partial(self.mesh.packet, USER, path, raw, accept))
        self.mesh.cpu.add(source, "poll", POLL*2, timeout)

    def remember_final_credit(self, record):
        super().remember_final_credit(record)
        self.floor += len(self.plan[self.epoch])
        # Each posting advances the lab client's window. Retry only newly eligible IDs.
        ready = self.outbox.pending(self.floor+self.limit)
        self.events["busy_retries"] += len(ready)
        # After posting, an unacknowledged copy is safe to replay even if stored.
        ready.extend((j, n) for j, n in self.outbox.pending() if self.pos[j] < self.floor)
        for j, n in ready:
            self.send_copy(j, n)
        if ready:
            self.mesh.drain()

    def audit(self):
        metrics = super().audit()
        require(not self.outbox.pending() and self.floor == len(self.trace), "undelivered client copies")
        self.report.update(limit=self.limit, peak_spool=self.peak_spool,
                           receiver_peaks=[self.windows[n].peak for n in old.MEMBERS])
        return metrics


def check_transport(info):
    events = info["events"]
    trace = sorted(((int(j), t) for j, t in info["trace"].items()), key=lambda pair: pair[0])
    require(events["expired"] == events["late_duplicate"] == 1, "missing fault probe")
    require(info["limit"] == LIMIT and 0 < info["peak_spool"] <= 3*len(trace), "invalid spool")
    busy = retries = delayed = 0
    waits = []
    changes = {n: [] for n in old.MEMBERS}
    for pos, (j, t) in enumerate(trace):
        copies = dict(t["stored"])
        deferred = t.get("busy", [])
        require(len(set(deferred)) == len(deferred) and set(deferred) <= copies.keys(),
                "invalid backpressure")
        busy += len(deferred)
        delayed += bool(deferred)
        require(len(t["attempts"]) == len(t["acks"]) == 3, "missing transport receipt")
        for n in old.MEMBERS:
            attempts = t["attempts"][n]
            ack = t["acks"][str(n)]
            require(attempts == 1 + (n in deferred) + ((pos, n) in ((0, 0), (1, 1)))
                    and copies[n] <= ack <= info["row"]["metrics"]["ticks"], "retry accounting")
            if (pos, n) == (0, 0):
                require(ack > t["posted"], "storage ACK was not lost")
            retries += attempts-1
            waits.append(ack-t["offered"])
            changes[n].extend([(copies[n], 1), (t["posted"], -1)])
    require(busy == events["busy"] == events["busy_retries"] > 0, "busy copy missing")
    for n, moves in changes.items():
        current = peak = 0
        # A store at the last tick of a batch precedes posting.
        for _, change in sorted(moves, key=lambda x: (x[0], -x[1])):
            current += change
            peak = max(peak, current)
            require(0 <= current <= LIMIT, "trace exceeds window")
        require(current == 0 and peak == info["receiver_peaks"][n], "receiver count mismatch")
    metrics = info["row"]["metrics"]
    hops = {k: metrics[k+"_hops"] for k in ("user", "system", "block")}
    require(min(hops.values()) > 0 and metrics["max_port"] <= NODE_CAP and
            metrics["max_edge"] <= EDGE_CAP, "class traffic or capacity")
    return dict(limit=LIMIT, peak_spool_copies=info["peak_spool"], receiver_peaks=info["receiver_peaks"],
                delayed_requests=delayed, extra_sends=retries, ack_latency=percentiles(waits), hops=hops)


def summarize(folder, count):
    results = []
    prior = json.loads((Path(__file__).parent/"sustained"/"summary.json").read_text())
    for mode in MODES:
        for v in VARIANTS:
            trial = f"{v}-{mode}"
            row = analyze(folder, trial, count)
            require(row["variant"] == v and row["mode"] == mode, "swapped run")
            info = json.loads((folder/(trial+".json")).read_text())
            row.update(check_transport(info))
            if count == 240:
                ref = next(x for x in prior if x["variant"] == v and x["mode"] == mode)
                row["extra_ticks"] = row["end_tick"]-ref["end_tick"]
                row["extra_hop_bytes"] = row["hops_bytes"]-ref["hops_bytes"]
            else:
                ref = results[0] if results else row
            require(all(row[k] == ref[k] for k in ("terminal_ids", "order", "state", "balances", "results")),
                    "control mismatch")
            with (folder/(trial+"-epochs.csv")).open("w", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow("epoch start settled last_block posted cut reconnect cert0 cert1 cert2".split())
                writer.writerows(row.pop("timeline"))
            path = folder/(trial+".csv")
            with path.open(newline="") as stream:
                header, *rows = csv.reader(stream)
            with path.open("w", newline="") as out:
                writer = csv.writer(out, lineterminator="\n")
                writer.writerow(header+"busy_mask attempts0 attempts1 attempts2 ack0 ack1 ack2".split())
                for record in rows:
                    t = info["trace"][record[0]]
                    writer.writerow([*record, sum(1 << n for n in t.get("busy", [])),
                                     *t["attempts"], *[t["acks"][str(n)] for n in old.MEMBERS]])
            results.append(row)
    (folder/"summary.json").write_text(json.dumps(results, indent=2, sort_keys=True)+"\n")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--batches", type=int, default=240)
    args = parser.parse_args()
    args.folder.mkdir()
    jobs = [(args.folder, v, m, args.batches) for m in MODES for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(run, protocol=Bounded), jobs))
    summarize(args.folder, args.batches)


if __name__ == "__main__":
    main()
