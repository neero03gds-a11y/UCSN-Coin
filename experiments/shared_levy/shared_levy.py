"""ECO-R004/Q69 isolated hypothesis. Not a node protocol or approved consensus rule."""
import hashlib
import json
import sqlite3
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

DOMAIN = "UCSN-ECO-R004-Q69-experiment-v2-fixed-half"
FIXED_SHARE_BPS = 5000
LIMIT = 2**63-1  # SQLite lab bound, not a network currency bound
FIELDS = {"network", "sender", "recipient", "amount", "bps", "sender_share_bps", "operations", "nonce", "expires"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def payment_id(intent):
    return hashlib.sha256(encode([DOMAIN, intent])).hexdigest()


def message(intent, role):
    return encode([DOMAIN, role, intent])


def hex_field(value, length):
    require(type(value) is str and len(value) == length and bytes.fromhex(value).hex() == value, "invalid identifier")


def integer(value, low=0, high=LIMIT):
    require(type(value) is int and low <= value <= high, "integer outside experimental bounds")


def terms(i):
    # Generalized arithmetic is retained only for comparison; execute enforces the approved split.
    require(type(i) is dict and set(i) == FIELDS, "wrong intent fields")
    for k in ("network", "sender", "recipient"):
        hex_field(i[k], 64)
    hex_field(i["nonce"], 32)
    require(i["sender"] != i["recipient"], "distinct parties required")
    integer(i["amount"], 1)
    # Discounted commission and associated M02-M05 effects are deliberately outside Q69.
    integer(i["bps"], 50, 10000)
    integer(i["sender_share_bps"], 0, 10000)
    integer(i["operations"])
    integer(i["expires"], 1)
    gross = i["amount"]
    levy = gross*i["bps"]//10000
    sender_levy = levy*i["sender_share_bps"]//10000
    recipient_levy = levy-sender_levy
    debit = gross+sender_levy+i["operations"]
    integer(debit)
    return dict(gross=gross, levy=levy, sender_levy=sender_levy, recipient_levy=recipient_levy,
                operations=i["operations"], sender_debit=debit, recipient_credit=gross-recipient_levy)


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=15)
    db.execute("PRAGMA synchronous=FULL")
    return db


def initialize(path, network, balances):
    hex_field(network,64)
    require(type(balances) is dict and balances, "opening balances required")
    for owner, amount in balances.items():
        hex_field(owner,64)
        integer(amount)
    integer(sum(balances.values()))
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE system(id INTEGER PRIMARY KEY CHECK(id=1), network TEXT NOT NULL, pool INTEGER NOT NULL CHECK(pool>=0), operations INTEGER NOT NULL CHECK(operations>=0), total INTEGER NOT NULL)")
        db.execute("CREATE TABLE balances(owner TEXT PRIMARY KEY, balance INTEGER NOT NULL CHECK(balance>=0))")
        db.execute("CREATE TABLE receipts(sender TEXT NOT NULL, nonce TEXT NOT NULL, payment TEXT NOT NULL UNIQUE, receipt TEXT NOT NULL, PRIMARY KEY(sender,nonce))")
        db.execute("INSERT INTO system VALUES(1,?,0,0,?)",(network,sum(balances.values())))
        db.executemany("INSERT INTO balances VALUES(?,?)",sorted(balances.items()))
        db.commit()


def snapshot(path):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        _, network, pool, ops, total = db.execute("SELECT * FROM system").fetchone()
        balances = dict(db.execute("SELECT owner,balance FROM balances ORDER BY owner"))
        receipts = [json.loads(row[0]) for row in db.execute("SELECT receipt FROM receipts ORDER BY payment")]
        require(sum(balances.values())+pool+ops == total, "supply differs")
        return dict(network=network, balances=balances, pool=pool, operations=ops, receipts=receipts)


def execute(path, witness, now, checkpoint=lambda _: None):
    require(type(witness) is dict and set(witness) == {"intent","approvals"}, "exactly two approvals required")
    i = witness["intent"]
    t = terms(i)
    require(i["sender_share_bps"] == FIXED_SHARE_BPS, "joint levy split must be 50/50")
    integer(now)
    approvals = witness["approvals"]
    require(type(approvals) is dict and set(approvals) == {"sender","recipient"}, "exactly two approvals required")
    for role in ("sender","recipient"):
        hex_field(approvals[role],128)
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(i[role])).verify(bytes.fromhex(approvals[role]),message(i,role))
    pid = payment_id(i)
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            network,pool,ops,total = db.execute("SELECT network,pool,operations,total FROM system").fetchone()
            require(i["network"] == network,"foreign experiment network")
            prior = db.execute("SELECT payment,receipt FROM receipts WHERE sender=? AND nonce=?",(i["sender"],i["nonce"])).fetchone()
            if prior:
                require(prior[0] == pid,"nonce already used for another intent")
                db.commit()
                return json.loads(prior[1])  # a finalized receipt remains valid after expiry
            require(now < i["expires"],"expired intent")
            sender = db.execute("SELECT balance FROM balances WHERE owner=?",(i["sender"],)).fetchone()
            recipient = db.execute("SELECT balance FROM balances WHERE owner=?",(i["recipient"],)).fetchone()
            require(sender is not None and recipient is not None,"unknown party")
            require(sender[0] >= t["sender_debit"],"insufficient sender funds")
            db.execute("UPDATE balances SET balance=balance-? WHERE owner=?",(t["sender_debit"],i["sender"]))
            checkpoint("after_debit")
            db.execute("UPDATE balances SET balance=balance+? WHERE owner=?",(t["recipient_credit"],i["recipient"]))
            checkpoint("after_credit")
            db.execute("UPDATE system SET pool=pool+?,operations=operations+? WHERE id=1",(t["levy"],t["operations"]))
            checkpoint("after_pool")
            receipt = dict(payment=pid,status="finalized",**t)
            db.execute("INSERT INTO receipts VALUES(?,?,?,?)",(i["sender"],i["nonce"],pid,encode(receipt).decode()))
            checkpoint("after_receipt")
            current = db.execute("SELECT pool,operations FROM system").fetchone()
            require(db.execute("SELECT sum(balance) FROM balances").fetchone()[0]+sum(current)==total,"supply differs")
            db.commit()
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise
        checkpoint("after_commit")
        return receipt
