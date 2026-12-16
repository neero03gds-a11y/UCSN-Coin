"""Two-worker direct SHA-256d pool for the Q19 laboratory trial."""
from fractions import Fraction
from hashlib import sha256
import json
import sqlite3

if __package__:
    from .work import LIMIT, sha256d
else:
    from work import LIMIT, sha256d


def share_target(block_target):
    return min((1 << 256) - 1, block_target * 16)


def work_weight(share_limit):
    """Expected hashes per valid share, with an inclusive 256-bit threshold."""
    return Fraction(1 << 256, share_limit + 1)


def receipt(key, miner, raw_nonce, block_limit, share_limit, winner):
    weight = work_weight(int.from_bytes(share_limit, "big"))
    fields = dict(version=1, job=key.hex(), miner=miner, nonce=raw_nonce.hex(),
                  block_target=block_limit.hex(), share_target=share_limit.hex(), winner=bool(winner),
                  work=[str(weight.numerator), str(weight.denominator)])
    return json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("ascii")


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

    def issue(self, job, *, share_limit=None):
        header = job.header()
        key = sha256(header).digest()
        limit = share_target(job.target) if share_limit is None else share_limit
        if type(limit) is not int or not job.target <= limit < (1 << 256):
            raise ValueError("invalid pool share target")
        limit_bytes = limit.to_bytes(32, "big")
        with self.db:
            self.db.execute("INSERT INTO jobs VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING",
                            (key, header, job.target.to_bytes(32, "big"),
                             limit_bytes))
            stored, = self.db.execute("SELECT share_target FROM jobs WHERE id=?", (key,)).fetchone()
            if stored != limit_bytes:
                raise ValueError("cannot change the share target of an issued job")
        return key

    def submit(self, key, miner, nonce):
        status, _ = self.submit_receipt(key, miner, nonce)
        return status

    def submit_receipt(self, key, miner, nonce):
        """Return the original canonical receipt even when the acknowledgement was lost."""
        if (type(miner) is not int or miner not in (0, 1) or type(nonce) is not int
                or not 0 <= nonce < LIMIT or nonce % 2 != miner):
            return "invalid", None
        raw = nonce.to_bytes(8, "big")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            job = self.db.execute("SELECT header,target,share_target FROM jobs WHERE id=?", (key,)).fetchone()
            if job is None:
                return "invalid", None
            header, block_limit, share_limit = job
            digest = sha256d(header + raw)
            if digest > share_limit:
                return "invalid", None
            prior = self.db.execute("SELECT winner FROM shares WHERE job=? AND nonce=?", (key, raw)).fetchone()
            if prior is not None:
                return "duplicate", receipt(key, miner, raw, block_limit, share_limit, prior[0])
            winner = digest <= block_limit and self.block_proof(key) is None
            self.db.execute("INSERT INTO shares VALUES(?,?,?,?)", (key, raw, miner, winner))
        return ("block" if winner else "share"), receipt(key, miner, raw, block_limit, share_limit, winner)

    def credited_work(self, miner):
        counts = self.db.execute("""
            SELECT jobs.share_target, count(*) FROM shares JOIN jobs ON shares.job = jobs.id
            WHERE miner=? GROUP BY jobs.share_target
        """, (miner,))
        return sum((n * work_weight(int.from_bytes(limit, "big")) for limit, n in counts), Fraction())

    def block_proof(self, key):
        """Recover the same direct proof for delivery even if the pool exits after committing it."""
        row = self.db.execute("SELECT nonce FROM shares WHERE job=? AND winner=1", (key,)).fetchone()
        return key + row[0] if row else None
