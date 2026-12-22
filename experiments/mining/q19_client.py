"""Q19 lab miner with persistent finds and optional active48 algorithm selection."""
import argparse
from contextlib import closing
import json
import socket
import sqlite3
import sys
import time

from q19_pool import multi, receipt
from work import sha256d


class PoolConnectionError(ConnectionError):
    """The pool can be retried after a transport failure."""


def request(address, op, miner, **fields):
    try:
        with socket.create_connection(address, timeout=120) as conn, conn.makefile("rb") as stream:
            conn.sendall(json.dumps(dict(op=op, miner=miner, **fields)).encode() + b"\n")
            reply = stream.readline(4096)
    except OSError as error:
        raise PoolConnectionError(str(error)) from error
    if not reply.endswith(b"\n"):
        raise PoolConnectionError("incomplete pool reply")
    return reply[:-1]


class Miner:
    def __init__(self, path, miner, address):
        self.miner = miner
        self.address = address
        self.db = sqlite3.connect(path)
        try:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS owner(id INTEGER PRIMARY KEY CHECK(id=1), miner INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS finds(job BLOB NOT NULL, nonce BLOB NOT NULL,
                    block_target BLOB NOT NULL, share_target BLOB NOT NULL, block_valid INTEGER NOT NULL,
                    ack BLOB, PRIMARY KEY(job,nonce));
                CREATE TABLE IF NOT EXISTS find_proofs(job BLOB NOT NULL, nonce BLOB NOT NULL,
                    mode TEXT NOT NULL, proof BLOB NOT NULL, PRIMARY KEY(job,nonce));
            """)
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO owner VALUES(1,?)", (miner,))
                if self.db.execute("SELECT miner FROM owner").fetchone() != (miner,):
                    raise ValueError("state belongs to another miner")
        except Exception:
            self.close()
            raise

    def close(self):
        self.db.close()

    def deliver(self, job, nonce, block, share, block_valid):
        saved = self.db.execute("SELECT mode,proof FROM find_proofs WHERE job=? AND nonce=?", (job, nonce)).fetchone()
        mode = saved[0] if saved else None
        fields = dict(job=job.hex(), nonce=int.from_bytes(nonce, "big"))
        if saved:
            fields["proof"] = json.loads(saved[1])
        raw = request(self.address, "submit", self.miner, **fields)
        winner = json.loads(raw).get("winner")
        if (type(winner) is not bool or (winner and not block_valid)
                or raw != receipt(job, self.miner, nonce, block, share, winner, mode)):
            raise ValueError("receipt does not match pending work")
        with self.db:
            self.db.execute("UPDATE finds SET ack=? WHERE job=? AND nonce=? AND ack IS NULL", (raw, job, nonce))
            stored, = self.db.execute("SELECT ack FROM finds WHERE job=? AND nonce=?", (job, nonce)).fetchone()
            if stored != raw:
                raise ValueError("conflicting receipt")
        return raw

    def retry_pending(self):
        pending = self.db.execute("""SELECT job,nonce,block_target,share_target,block_valid
                                     FROM finds WHERE ack IS NULL ORDER BY rowid""").fetchall()
        for row in pending:
            self.deliver(*row)
        return len(pending)

    def mine(self, *, block_only=False, partial_only=False, mode="direct"):
        self.retry_pending()
        fields = {} if mode == "direct" else dict(mode=mode)
        while True:
            assignment = json.loads(request(self.address, "job", self.miner, **fields))
            if mode != "aux" or assignment != {"status": "unavailable", "mode": "aux"}:
                break
            time.sleep(.5)
        return self.work(assignment, mode, block_only, partial_only)

    def follow(self, mode):
        while True:
            try:
                replayed = self.retry_pending()
                if replayed:
                    print(json.dumps({"replayed": replayed}), flush=True)
                offer = json.loads(request(self.address, "next-job", self.miner, mode=mode))
                if offer.get("status") not in ("idle", "unavailable"):
                    raw = self.work(offer, mode, block_only=True)
                    print(raw.decode("ascii"), flush=True)
            except PoolConnectionError:
                # A find is durable before delivery. Replay it on reconnect.
                pass
            time.sleep(.5)

    def work(self, assignment, mode, block_only=False, partial_only=False):
        job, header, block, share = (bytes.fromhex(assignment[k]) for k in
                                     ("job", "header", "block_target", "share_target"))
        terms = assignment.get("terms")
        stride = 2 if mode == "direct" else multi.STRIDE
        if ((mode == "direct" and terms is not None)
                or (mode != "direct" and (not isinstance(terms, dict) or terms.get("mode") != mode))
                or multi.key_for(header, terms) != job or len(block) != 32 or len(share) != 32
                or header[-32:] != block or not bytes(32) < block <= share
                or (assignment["lane"], assignment["stride"]) != (self.miner, stride)):
            raise ValueError("invalid Q19 work assignment")
        if partial_only and block == share:
            raise ValueError("this assignment has no share-only range")
        last, = self.db.execute("SELECT MAX(nonce) FROM finds WHERE job=?", (job,)).fetchone()
        start = self.miner if last is None else int.from_bytes(last, "big") + stride
        bitcoin_target = int(terms["bitcoin"]["target"], 16) if terms and "bitcoin" in terms else None
        for n in range(start, 1 << 20, stride):
            nonce = n.to_bytes(8, "big")
            if terms is None:
                proof, digest = None, sha256d(header + nonce)
            else:
                proof, digest = multi.calculate(header, terms, n)
            wanted = digest <= (block if block_only else share) and not (partial_only and digest <= block)
            parent_hit = bitcoin_target is not None and int.from_bytes(digest, "big") <= bitcoin_target
            if wanted or parent_hit:
                row = (job, nonce, block, share, digest <= block)
                with self.db:
                    self.db.execute("INSERT INTO finds VALUES(?,?,?,?,?,NULL)", row)
                    if proof is not None:
                        self.db.execute("INSERT INTO find_proofs VALUES(?,?,?,?)", (job, nonce, mode, multi.canonical(proof)))
                ack = self.deliver(*row)
                if wanted:
                    return ack
        raise ValueError("lab search range exhausted")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="SQLite file for this miner and pool")
    parser.add_argument("--miner", required=True, type=int, choices=range(multi.STRIDE))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--follow", choices=multi.MODES, help="mine new block candidates until interrupted")
    args = parser.parse_args(argv)
    with closing(Miner(args.state, args.miner, (args.host, args.port))) as miner:
        if args.follow:
            miner.follow(args.follow)
            return
        print(json.dumps({"replayed": miner.retry_pending()}), flush=True)
        for line in sys.stdin:
            parts = line.split()
            if parts == ["retry"]:
                print(json.dumps({"replayed": miner.retry_pending()}), flush=True)
                continue
            if len(parts) not in (1, 2) or parts[0] not in ("share", "partial", "block"):
                raise ValueError("expected share, partial, block or retry")
            mode = parts[1] if len(parts) == 2 else "direct"
            if mode not in ("direct", *multi.MODES):
                raise ValueError("unknown mining mode")
            raw = miner.mine(block_only=parts[0] == "block", partial_only=parts[0] == "partial", mode=mode)
            print(raw.decode("ascii"), flush=True)


if __name__ == "__main__":
    main()
