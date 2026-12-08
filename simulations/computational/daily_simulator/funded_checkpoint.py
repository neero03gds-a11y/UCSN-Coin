"""Durable V1 checkpoint and event journal. Commit each group as one transaction."""
import json
from collections import deque
from dataclasses import asdict, fields
from fractions import Fraction

from funded import Funded
from simulate import encode, restore
from wallet import Reference, Wallet


def snapshot(model):
    wallets = []
    for wallet in model.wallets.values():
        reference = wallet.reference
        data = {field.name: getattr(wallet, field.name) for field in fields(Wallet)
                if field.name != "reference"}
        data["reference"] = dict(incoming=list(reference.incoming), outgoing=list(reference.outgoing),
                                 received=reference.received, sent=reference.sent,
                                 origin=reference.origin)
        wallets.append(data)
    return dict(ledger=asdict(model.ledger), wallets=wallets, due=model.due,
                previous_participants=model.previous_participants, unallocated=model.unallocated, food_reference=model.food_reference,
                food_count=model.food_count, food_retained=model.food_retained)


def restore_funded(config, actors, data):
    model = Funded(config, actors)
    model.ledger = restore(config, data["ledger"]).ledger
    for data_wallet in data["wallets"]:
        values = data_wallet.copy()
        reference = values.pop("reference").copy()
        for direction in ("incoming", "outgoing"):
            reference[direction] = deque(map(tuple, reference[direction]))
        values["excluded_until"] = Fraction(values["excluded_until"])
        wallet = Wallet(**values, reference=Reference(**reference))
        model.wallets[wallet.identifier] = wallet
    model.previous_participants = tuple(data.get("previous_participants", ()))
    model.due = list(map(tuple, data["due"]))
    model.unallocated = data["unallocated"]
    reference = data["food_reference"]
    model.food_reference = None if reference is None else Fraction(reference)
    model.food_count, model.food_retained = data["food_count"], data["food_retained"]
    model.verify()
    return model


class Journal:
    def __init__(self, database, identity):
        self.database = database
        database.executescript("""
            CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), identity TEXT);
            CREATE TABLE IF NOT EXISTS saves (next_day INTEGER PRIMARY KEY, worlds TEXT);
            CREATE TABLE IF NOT EXISTS days (
                day INTEGER, scenario TEXT, data TEXT, PRIMARY KEY(day, scenario));
            CREATE TABLE IF NOT EXISTS events (
                day INTEGER, scenario TEXT, sequence INTEGER, timestamp INTEGER,
                sender INTEGER, recipient INTEGER, data TEXT,
                PRIMARY KEY(day, scenario, sequence));
            CREATE INDEX IF NOT EXISTS sender_history ON events(scenario, sender, day);
            CREATE INDEX IF NOT EXISTS recipient_history ON events(scenario, recipient, day);
        """)
        with database:
            database.execute("INSERT OR IGNORE INTO meta VALUES (1, ?)", (encode(identity),))
            actual = database.execute("SELECT identity FROM meta WHERE id=1").fetchone()[0]
            if actual != encode(identity):
                raise ValueError("Checkpoint source/code/config identity mismatch")

    def resume(self, models):
        saved = self.database.execute(
            "SELECT next_day, worlds FROM saves ORDER BY next_day DESC LIMIT 1"
        ).fetchone()
        if not saved:
            return 0, models
        index, payload = saved
        data = json.loads(payload)
        return index, [restore_funded(model.config, model.actors, data[model.config.name])
                       for model in models]

    def record_day(self, index, scenario, row):
        self.database.execute("INSERT INTO days VALUES (?, ?, ?)", (index, scenario, encode(row)))

    def record_event(self, index, scenario, sequence, result, weight):
        data = dict(asdict(result), historical_count_weight=weight)
        self.database.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)",
                              (index, scenario, sequence, result.timestamp, result.sender,
                               result.recipient, encode(data)))

    def commit(self, index, models):
        worlds = {model.config.name: snapshot(model) for model in models}
        self.database.execute("INSERT INTO saves VALUES (?, ?)", (index, encode(worlds)))
        self.database.execute("DELETE FROM saves WHERE next_day NOT IN "
                              "(SELECT next_day FROM saves ORDER BY next_day DESC LIMIT 2)")

    def rows(self):
        for scenario, data in self.database.execute(
            "SELECT scenario, data FROM days ORDER BY day, scenario"
        ):
            yield scenario, json.loads(data)
