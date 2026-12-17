"""Network-bound listening addresses for the three configured S05 voters."""
from ipaddress import ip_address

from h3_wallet_replica import decode, encode
from model import require
from v2_rounds import signature, verify

DOMAIN = "UCSN-S05-voter-contact-v1"


class PeerBook:
    def __init__(self, node):
        self.db = node.log.db
        self.network = node.network
        self.voters = node.voters
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS voter_contacts(member TEXT PRIMARY KEY, contact BLOB NOT NULL)")
        self.contacts = {}
        for (raw,) in self.db.execute("SELECT contact FROM voter_contacts"):
            record = decode(raw)
            self.validate(record)
            self.contacts[record["member"]] = record

    def validate(self, record):
        require(type(record) is dict and set(record) == {"member", "host", "port", "seq", "sig"},
                "invalid voter contact")
        member, host, port, seq = (record[k] for k in ("member", "host", "port", "seq"))
        require(member in self.voters and type(host) is str and len(host) <= 64
                and type(port) is int and 0 < port <= 65535
                and type(seq) is int and 0 < seq < 2**63, "invalid voter contact")
        addr = ip_address(host)
        require(str(addr) == host and not addr.is_unspecified and not addr.is_multicast, "invalid advertised IP")
        verify(member, [DOMAIN, self.network, member, host, port, seq], record["sig"])

    def accept(self, records):
        require(type(records) is list and len(records) <= len(self.voters), "invalid contact list")
        updates = {}
        seen = set()
        for record in records:
            self.validate(record)
            member = record["member"]
            require(member not in seen, "duplicate voter contact")
            seen.add(member)
            prior = self.contacts.get(member)
            if prior and record["seq"] == prior["seq"]:
                require(record == prior, "conflicting voter contact")
            if not prior or record["seq"] > prior["seq"]:
                updates[member] = record
        if updates:
            with self.db:
                self.db.executemany("INSERT OR REPLACE INTO voter_contacts VALUES(?, ?)",
                                    ((m, encode(r)) for m, r in updates.items()))
            self.contacts.update(updates)

    def publish(self, member, key, address):
        host, port = address
        prior = self.contacts.get(member)
        if prior and (prior["host"], prior["port"]) == address:
            return
        seq = prior["seq"] + 1 if prior else 1
        sig = signature(key, [DOMAIN, self.network, member, host, port, seq])
        self.accept([dict(member=member, host=host, port=port, seq=seq, sig=sig)])

    def address(self, member):
        record = self.contacts.get(member)
        return (record["host"], record["port"]) if record else None
