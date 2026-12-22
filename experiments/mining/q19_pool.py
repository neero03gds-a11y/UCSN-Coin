"""Durable Q19 laboratory pool for direct work and three active48 branches."""
from fractions import Fraction
from hashlib import sha256
import json
import os
import sqlite3
import subprocess

if __package__:
    from . import q19_multi as multi
    from .work import LIMIT, sha256d
else:
    import q19_multi as multi
    from work import LIMIT, sha256d


def share_target(block_target):
    return min((1 << 256) - 1, block_target * 16)


def work_weight(share_limit):
    """Expected hashes per valid share, with an inclusive 256-bit threshold."""
    return Fraction(1 << 256, share_limit + 1)


def receipt(key, miner, raw_nonce, block_limit, share_limit, winner, mode=None):
    weight = work_weight(int.from_bytes(share_limit, "big"))
    fields = dict(version=1, job=key.hex(), miner=miner, nonce=raw_nonce.hex(),
                  block_target=block_limit.hex(), share_target=share_limit.hex(), winner=bool(winner),
                  work=[str(weight.numerator), str(weight.denominator)])
    if mode is not None:
        fields.update(version=2, mode=mode)
    return json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("ascii")


class BitcoinUnavailable(Exception):
    """No current Bitcoin template could be issued. Other lanes remain usable."""


class Pool:
    def __init__(self, path, *, initialize=True):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        if not initialize:
            return
        self._upgrade_lane_jobs()
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                id BLOB PRIMARY KEY, header BLOB NOT NULL, target BLOB NOT NULL, share_target BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS shares(
                job BLOB NOT NULL REFERENCES jobs(id), nonce BLOB NOT NULL, miner INTEGER NOT NULL,
                winner INTEGER NOT NULL, PRIMARY KEY(job, nonce));
            CREATE UNIQUE INDEX IF NOT EXISTS first_block ON shares(job) WHERE winner=1;
            CREATE TABLE IF NOT EXISTS lane_jobs(
                job BLOB PRIMARY KEY REFERENCES jobs(id), template BLOB NOT NULL,
                mode TEXT NOT NULL, terms BLOB NOT NULL);
            CREATE INDEX IF NOT EXISTS candidate_lanes ON lane_jobs(template,mode);
            CREATE TABLE IF NOT EXISTS bitcoin_candidates(
                template BLOB PRIMARY KEY, header BLOB NOT NULL, terms BLOB NOT NULL);
            CREATE INDEX IF NOT EXISTS lane_latest ON lane_jobs(mode);
            CREATE TABLE IF NOT EXISTS selected_blocks(
                template BLOB PRIMARY KEY, job BLOB UNIQUE NOT NULL REFERENCES lane_jobs(job), proof BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS pending_publication(
                template BLOB PRIMARY KEY REFERENCES selected_blocks(template));
            CREATE TABLE IF NOT EXISTS bitcoin_blocks(
                hash TEXT PRIMARY KEY, block BLOB NOT NULL, status TEXT NOT NULL DEFAULT 'pending');
            CREATE INDEX IF NOT EXISTS bitcoin_pending ON bitcoin_blocks(status);
        """)

    def _upgrade_lane_jobs(self):
        # The old UNIQUE(template,mode) allowed only one Bitcoin parent per
        # UCSN candidate. Preserve issued keys, row order and referencing tables.
        def old_schema():
            return any(row[3] == "u" for row in self.db.execute("PRAGMA index_list(lane_jobs)"))
        if not old_schema():
            return
        self.db.execute("PRAGMA foreign_keys=OFF")
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                if old_schema():
                    self.db.execute("""CREATE TABLE lane_jobs_new(
                        job BLOB PRIMARY KEY REFERENCES jobs(id), template BLOB NOT NULL,
                        mode TEXT NOT NULL, terms BLOB NOT NULL)""")
                    self.db.execute("INSERT INTO lane_jobs_new SELECT * FROM lane_jobs ORDER BY rowid")
                    self.db.execute("DROP TABLE lane_jobs")
                    self.db.execute("ALTER TABLE lane_jobs_new RENAME TO lane_jobs")
                    if self.db.execute("PRAGMA foreign_key_check").fetchone():
                        raise ValueError("invalid Q19 lane job references")
        finally:
            self.db.execute("PRAGMA foreign_keys=ON")

    def close(self):
        self.db.close()

    def issue(self, job, *, share_limit=None):
        with self.db:
            return self._issue(job, share_limit, None)

    def _issue(self, job, share_limit, terms):
        header = job.header()
        key = multi.key_for(header, terms)
        limit = share_target(job.target) if share_limit is None else share_limit
        if type(limit) is not int or not job.target <= limit < (1 << 256):
            raise ValueError("invalid pool share target")
        limit_bytes = limit.to_bytes(32, "big")
        self.db.execute("INSERT INTO jobs VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING",
                        (key, header, job.target.to_bytes(32, "big"), limit_bytes))
        stored, = self.db.execute("SELECT share_target FROM jobs WHERE id=?", (key,)).fetchone()
        if stored != limit_bytes:
            raise ValueError("cannot change the share target of an issued job")
        return key

    def issue_candidate(self, rules, candidate):
        """Publish local work and persist all inputs needed to issue BTC work later."""
        template = sha256(rules.encode([rules.network.hex(), rules.tip, candidate])).digest()
        # Reopening the child candidate never needs Bitcoin Core. A new BTC
        # assignment fetches its own parent; old submissions retain theirs.
        exists = "SELECT 1 FROM lane_jobs WHERE template=?"
        if self.db.execute(exists, (template,)).fetchone():
            return template
        directory = os.environ.get("UCSN_Q15_REGTEST_DIR")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute(exists, (template,)).fetchone():
                return template
            for mode in multi.MODES:
                job = rules.job(candidate, rules.tip, mode, rules.state.lanes[mode].target)
                terms = dict(mode=mode, height=candidate["k"], network=rules.network.hex())
                if mode == "aux" and directory:
                    self.db.execute("INSERT INTO bitcoin_candidates VALUES(?,?,?)",
                                    (template, job.header(), multi.canonical(terms)))
                else:
                    self._issue_lane(template, job, terms)
        return template

    def _issue_lane(self, template, job, terms):
        parent = terms.get("bitcoin")
        limit = max(share_target(job.target), int(parent["target"], 16)) if parent else None
        key = self._issue(job, limit, terms)
        self.db.execute("INSERT INTO lane_jobs VALUES(?,?,?,?) ON CONFLICT(job) DO NOTHING",
                        (key, template, terms["mode"], multi.canonical(terms)))
        return key

    def _current_candidate(self):
        # Every candidate has exactly one KAWPOW job, including pre-upgrade data.
        return self.db.execute("SELECT template FROM lane_jobs WHERE mode='kawpow' ORDER BY rowid DESC LIMIT 1").fetchone()

    def _aux_job(self):
        current = self._current_candidate()
        if current is None:
            raise BitcoinUnavailable()
        base = self.db.execute("SELECT header,terms FROM bitcoin_candidates WHERE template=?", current).fetchone()
        if base is None:
            # Previously issued regtest jobs carry the immutable inputs in their terms.
            prior = self.db.execute("""SELECT job,header,terms FROM lane_jobs JOIN jobs ON id=job
                                    WHERE template=? AND mode='aux' ORDER BY lane_jobs.rowid DESC LIMIT 1""", current).fetchone()
            if prior is None:
                raise BitcoinUnavailable()
            terms = json.loads(prior[2])
            if "bitcoin" not in terms:
                return prior[0]
            del terms["bitcoin"]
            header = prior[1]
        else:
            header, raw = base
            terms = json.loads(raw)
        directory = os.environ.get("UCSN_Q15_REGTEST_DIR")
        if not directory:
            raise BitcoinUnavailable()
        try:
            terms["bitcoin"] = multi.bitcoin.template_terms(directory)
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            raise BitcoinUnavailable() from error
        # Core can be slow. Only publish if this is still the current child, and
        # retain every previously issued job for delayed shares and receipts.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self._current_candidate() != current:
                raise BitcoinUnavailable()
            return self._issue_lane(current[0], multi.unpack(header), terms)

    def next_assignment(self, miner, mode):
        if mode not in multi.MODES:
            raise ValueError("unknown mining mode")
        candidate = self._current_candidate()
        if candidate is None or self.db.execute(
                "SELECT 1 FROM selected_blocks WHERE template=?", candidate).fetchone():
            return {"status": "idle"}
        return self.assignment(miner, mode)

    def assignment(self, miner, mode):
        if type(miner) is not int or not 0 <= miner < multi.STRIDE:
            raise ValueError("unknown worker")
        if mode == "direct":
            if miner not in (0, 1):
                raise ValueError("invalid direct worker")
            row = self.db.execute("""SELECT id,header,target,share_target,NULL FROM jobs
                WHERE NOT EXISTS (SELECT 1 FROM lane_jobs WHERE job=id) ORDER BY rowid DESC LIMIT 1""").fetchone()
        elif mode == "aux":
            key = self._aux_job()
            row = self.db.execute("""SELECT id,header,target,share_target,terms FROM lane_jobs
                                     JOIN jobs ON id=job WHERE id=?""", (key,)).fetchone()
        elif mode in multi.MODES:
            row = self.db.execute("""SELECT id,header,target,share_target,terms FROM lane_jobs
                JOIN jobs ON id=job WHERE mode=? ORDER BY lane_jobs.rowid DESC LIMIT 1""", (mode,)).fetchone()
        else:
            raise ValueError("unknown work mode")
        if row is None:
            raise ValueError("no issued job")
        key, header, target, limit, terms = row
        assignment = dict(job=key.hex(), header=header.hex(), block_target=target.hex(),
                          share_target=limit.hex(), lane=miner, stride=2 if terms is None else multi.STRIDE)
        if terms is not None:
            assignment["terms"] = json.loads(terms)
        return assignment

    def selected(self, template):
        row = self.db.execute("""SELECT mode,proof FROM selected_blocks JOIN lane_jobs USING(job)
                                 WHERE selected_blocks.template=? AND NOT EXISTS
                                 (SELECT 1 FROM pending_publication p WHERE p.template=selected_blocks.template)""", (template,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def submit(self, key, miner, nonce, proof=None):
        status, _ = self.submit_receipt(key, miner, nonce, proof)
        return status

    def submit_receipt(self, key, miner, nonce, proof=None):
        """Validate against the immutable job before serializing duplicate/winner decisions."""
        row = self.db.execute("""SELECT header,target,share_target,terms,template FROM jobs
                                 LEFT JOIN lane_jobs ON job=id WHERE id=?""", (key,)).fetchone()
        if row is None:
            return "invalid", None
        header, block_limit, share_limit, spec, template = row
        terms = json.loads(spec) if spec is not None else None
        mode = terms["mode"] if terms else None
        stride = multi.STRIDE if terms else 2
        if (type(miner) is not int or not 0 <= miner < stride or type(nonce) is not int
                or not 0 <= nonce < (1 << 32 if mode == "aux" else LIMIT) or nonce % stride != miner):
            return "invalid", None
        raw = nonce.to_bytes(8, "big")
        if terms is None:
            if proof is not None:
                return "invalid", None
            digest = sha256d(header + raw)
        else:
            if type(proof) is not dict:
                return "invalid", None
            expected, digest = multi.calculate(header, terms, nonce)
            if multi.canonical(proof) != multi.canonical(expected):
                return "invalid", None
        if digest > share_limit:
            return "invalid", None
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            prior = self.db.execute("SELECT winner FROM shares WHERE job=? AND nonce=?", (key, raw)).fetchone()
            if prior is not None:
                return "duplicate", receipt(key, miner, raw, block_limit, share_limit, prior[0], mode)
            parent = terms.get("bitcoin") if terms else None
            if parent and int.from_bytes(digest, "big") <= int(parent["target"], 16):
                block = bytes.fromhex(proof["header"]) + b"\x01" + bytes.fromhex(proof["coinbase"])
                self.db.execute("INSERT INTO bitcoin_blocks(hash,block) VALUES(?,?) ON CONFLICT(hash) DO NOTHING",
                                (digest.hex(), block))
            winner = digest <= block_limit
            if winner and terms:
                inserted = self.db.execute("""INSERT INTO selected_blocks VALUES(?,?,?)
                                           ON CONFLICT(template) DO NOTHING""", (template, key, multi.canonical(proof)))
                winner = inserted.rowcount == 1
                if winner and parent:
                    self.db.execute("INSERT INTO pending_publication VALUES(?)", (template,))
            elif winner:
                winner = self.block_proof(key) is None
            self.db.execute("INSERT INTO shares VALUES(?,?,?,?)", (key, raw, miner, winner))
        return ("block" if winner else "share"), receipt(key, miner, raw, block_limit, share_limit, winner, mode)

    def publish_pending(self):
        if self.db.execute("SELECT 1 FROM pending_publication LIMIT 1").fetchone():
            with self.db:
                self.db.execute("DELETE FROM pending_publication")

    def pending_parents(self):
        return self.db.execute("SELECT hash,block FROM bitcoin_blocks WHERE status='pending' ORDER BY rowid").fetchall()

    def deliver_parents(self, directory, rows):
        for parent_hash, raw in rows:
            result = multi.bitcoin.rpc(directory, "submitblock", raw.hex())
            if result in ("", "duplicate"):
                # Also covers a process exit after Core accepted the block but
                # before SQLite recorded delivery. Verify the actual block bytes.
                if multi.bitcoin.rpc(directory, "getblock", parent_hash, "0") != raw.hex():
                    raise RuntimeError("Bitcoin Core returned different block bytes")
                status = "accepted"
            elif result.startswith("inconclusive") or result == "duplicate-inconclusive":
                continue
            else:
                status = "rejected: " + result
            with self.db:
                self.db.execute("UPDATE bitcoin_blocks SET status=? WHERE hash=? AND status='pending'",
                                (status, parent_hash))

    def credited_work(self, miner, mode="direct"):
        counts = self.db.execute("""
            SELECT jobs.share_target, count(*) FROM shares JOIN jobs ON shares.job = jobs.id
            LEFT JOIN lane_jobs ON lane_jobs.job=jobs.id
            WHERE miner=? AND COALESCE(lane_jobs.mode,'direct')=? GROUP BY jobs.share_target
        """, (miner, mode))
        return sum((n * work_weight(int.from_bytes(limit, "big")) for limit, n in counts), Fraction())

    def block_proof(self, key):
        """Recover the same direct proof for delivery even if the pool exits after committing it."""
        row = self.db.execute("""SELECT nonce FROM shares WHERE job=? AND winner=1
                                 AND NOT EXISTS (SELECT 1 FROM lane_jobs WHERE lane_jobs.job=shares.job)""",
                              (key,)).fetchone()
        return key + row[0] if row else None
