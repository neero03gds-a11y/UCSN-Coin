"""Standalone two-lane Q19 lab miner. Commands on stdin: share, block, retry."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import socket
import sqlite3
import sys

from q19_pool import receipt
from work import sha256d


def request(address, op, miner, **fields):
    with socket.create_connection(address, timeout=10) as conn, conn.makefile("rb") as stream:
        conn.sendall(json.dumps(dict(op=op, miner=miner, **fields)).encode() + b"\n")
        reply = stream.readline(4096)
    if not reply.endswith(b"\n"):
        raise ConnectionError("incomplete pool reply")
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
        raw = request(self.address, "submit", self.miner, job=job.hex(), nonce=int.from_bytes(nonce, "big"))
        winner = json.loads(raw).get("winner")
        if (type(winner) is not bool or (winner and not block_valid)
                or raw != receipt(job, self.miner, nonce, block, share, winner)):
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

    def mine(self, *, block_only=False):
        self.retry_pending()
        assignment = json.loads(request(self.address, "job", self.miner))
        job, header, block, share = (bytes.fromhex(assignment[k]) for k in
                                     ("job", "header", "block_target", "share_target"))
        if (sha256(header).digest() != job or len(block) != 32 or len(share) != 32
                or header[-32:] != block or not bytes(32) < block <= share
                or (assignment["lane"], assignment["stride"]) != (self.miner, 2)):
            raise ValueError("invalid Q19 work assignment")
        last, = self.db.execute("SELECT MAX(nonce) FROM finds WHERE job=?", (job,)).fetchone()
        start = self.miner if last is None else int.from_bytes(last, "big") + 2
        for n in range(start, 1 << 20, 2):
            nonce = n.to_bytes(8, "big")
            digest = sha256d(header + nonce)
            if digest <= (block if block_only else share):
                row = (job, nonce, block, share, digest <= block)
                with self.db:
                    self.db.execute("INSERT INTO finds VALUES(?,?,?,?,?,NULL)", row)
                return self.deliver(*row)
        raise ValueError("lab search range exhausted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="SQLite file for this miner and pool")
    parser.add_argument("--miner", required=True, type=int, choices=(0, 1))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()
    with closing(Miner(args.state, args.miner, (args.host, args.port))) as miner:
        print(json.dumps({"replayed": miner.retry_pending()}), flush=True)
        for line in sys.stdin:
            command = line.strip()
            if command == "retry":
                print(json.dumps({"replayed": miner.retry_pending()}), flush=True)
            elif command in ("share", "block"):
                print(miner.mine(block_only=command == "block").decode("ascii"), flush=True)
            else:
                raise ValueError("expected share, block or retry")


if __name__ == "__main__":
    main()
