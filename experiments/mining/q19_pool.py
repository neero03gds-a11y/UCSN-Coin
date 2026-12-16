"""Two-worker direct SHA-256d pool for the Q19 laboratory trial."""
from hashlib import sha256
import sqlite3

if __package__:
    from .work import LIMIT, sha256d
else:
    from work import LIMIT, sha256d


def share_target(block_target):
    return min((1 << 256) - 1, block_target * 16)


class Pool:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                id BLOB PRIMARY KEY, header BLOB NOT NULL, target BLOB NOT NULL, share_target BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS shares(
                job BLOB NOT NULL REFERENCES jobs(id), nonce BLOB NOT NULL, miner INTEGER NOT NULL,
                winner INTEGER NOT NULL, PRIMARY KEY(job, nonce));
            CREATE UNIQUE INDEX IF NOT EXISTS first_block ON shares(job) WHERE winner=1;
        """)

    def close(self):
        self.db.close()

    def issue(self, job):
        header = job.header()
        key = sha256(header).digest()
        with self.db:
            self.db.execute("INSERT INTO jobs VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING",
                            (key, header, job.target.to_bytes(32, "big"),
                             share_target(job.target).to_bytes(32, "big")))
        return key

    def submit(self, key, miner, nonce):
        """Credit each (issued job, nonce) once. A second solution is still a valid share."""
        if (type(miner) is not int or miner not in (0, 1) or type(nonce) is not int
                or not 0 <= nonce < LIMIT or nonce % 2 != miner):
            return "invalid"
        raw = nonce.to_bytes(8, "big")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            job = self.db.execute("SELECT header,target,share_target FROM jobs WHERE id=?", (key,)).fetchone()
            if job is None:
                return "invalid"
            header, block_limit, share_limit = job
            digest = sha256d(header + raw)
            if digest > share_limit:
                return "invalid"
            prior = self.db.execute("SELECT 1 FROM shares WHERE job=? AND nonce=?", (key, raw)).fetchone()
            if prior:
                return "duplicate"
            winner = digest <= block_limit and self.block_proof(key) is None
            self.db.execute("INSERT INTO shares VALUES(?,?,?,?)", (key, raw, miner, winner))
        return "block" if winner else "share"

    def block_proof(self, key):
        """Recover the same direct proof for delivery even if the pool exits after committing it."""
        row = self.db.execute("SELECT nonce FROM shares WHERE job=? AND winner=1", (key,)).fetchone()
        return key + row[0] if row else None
