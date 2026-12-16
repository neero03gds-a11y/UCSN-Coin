"""Transactional system-message index for one local block store."""
from copy import copy
from model import require
from system_address import SystemState
from h3_wallet_replica import encode, decode, digest


class SystemIndex:
    def __init__(self, peer, address, owners):
        self.peer = peer
        self.state = SystemState(address, owners)
        self.tip = peer.initial - 1
        self.candidate = None
        db = peer.db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS system_tip(
              id INTEGER PRIMARY KEY CHECK(id=1), address TEXT, k INTEGER, hash TEXT, root TEXT);
            CREATE TABLE IF NOT EXISTS system_entries(stream TEXT PRIMARY KEY, message BLOB);
            CREATE TABLE IF NOT EXISTS publisher_costs(publisher TEXT PRIMARY KEY, cost INTEGER);
        """)
        row = db.execute("SELECT address,k,hash,root FROM system_tip WHERE id=1").fetchone()
        if row is None:
            # A pre-index store can be reconstructed by full journal recovery.
            require(not db.execute("SELECT 1 FROM blocks WHERE k>=? LIMIT 1", (peer.initial,)).fetchone(),
                    "missing system index, rebuild from verified journals")
            with db:
                db.execute("INSERT INTO system_tip VALUES(1,?,?,NULL,?)",
                           (address, self.tip, digest([address, {}, {}])))
        else:
            addr, self.tip, block_hash, root = row
            self.state.entries = {key: decode(raw) for key, raw in
                                  db.execute("SELECT stream,message FROM system_entries")}
            self.state.publisher_bytes = dict(db.execute("SELECT publisher,cost FROM publisher_costs"))
            require(addr == address and self.tip >= peer.initial - 1 and
                    digest([address, self.state.entries, self.state.publisher_bytes]) == root,
                    "invalid system index")
            if self.tip >= peer.initial:
                raw = peer.raw(self.tip, block_hash)
                body = decode(raw) if raw else {}
                require(body.get("h") == block_hash and body.get("system", {}).get("state") == root
                        and body["system"].get("address") == address, "unbound system index")
        peer.system_index = self
        peer.check_system = self.check

    def reopen(self, peer):
        return SystemIndex(peer, self.state.address, self.state.owners)

    def check(self, k, packet):
        """Validate a proposal without publishing its state to readers."""
        self.candidate = None
        if (type(packet) is not dict or set(packet) != {"address", "messages", "state"}
                or packet["address"] != self.state.address or not packet["messages"] or k <= self.tip):
            return False
        if k > self.tip + 1:
            # Financial-only blocks may arrive out of order. Never skip a gap.
            count, = self.peer.db.execute("SELECT count(DISTINCT k) FROM blocks WHERE k>? AND k<?",
                                          (self.tip, k)).fetchone()
            if count != k - self.tip - 1:
                return None
        proposed = copy(self.state)
        if proposed.apply(packet["messages"]) != packet["state"]:
            return False
        self.candidate = (k, packet, proposed)
        return True

    def write(self, block):
        """Called inside the very same SQLite transaction as the accepted block."""
        db = self.peer.db
        k, packet, proposed = self.candidate
        require(db.in_transaction and k == block["k"] and packet == block["system"],
                "system proposal mismatch")
        updated = db.execute("UPDATE system_tip SET k=?,hash=?,root=? WHERE id=1 AND k=?",
                             (k, block["h"], packet["state"], self.tip))
        require(updated.rowcount == 1, "stale system proposal")
        keys = {f'{m["kind"]}/{m["subject"]}/{m["source"]}' for m in packet["messages"]}
        sources = {str(m["source"]) for m in packet["messages"]}
        db.executemany("INSERT OR REPLACE INTO system_entries VALUES(?,?)",
                       [(key, encode(proposed.entries[key])) for key in sorted(keys)])
        db.executemany("INSERT OR REPLACE INTO publisher_costs VALUES(?,?)",
                       [(src, proposed.publisher_bytes[src]) for src in sorted(sources)])

    def committed(self):
        self.tip, _, self.state = self.candidate
        self.candidate = None
