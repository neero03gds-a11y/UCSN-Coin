"""V1 wallet accounting primitives. Time is integer seconds since simulation genesis."""
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from statistics import median

from economy import DAY, PERIOD, fee

WINDOW = 365 * DAY
REFERENCE_INCOME = frozenset({"transfer", "normal_mining", "operations"})


@dataclass
class Reference:
    incoming: deque = field(default_factory=deque)
    outgoing: deque = field(default_factory=deque)
    received: int = 0
    sent: int = 0
    origin: int | None = None

    def expire(self, now):
        for entries, field_name in ((self.incoming, "received"), (self.outgoing, "sent")):
            while entries and entries[0][0] <= now - WINDOW:
                _, amount = entries.popleft()
                setattr(self, field_name, getattr(self, field_name) - amount)
        if not (self.received or self.sent):
            self.origin = None

    def record(self, now, amount, incoming):
        if amount <= 0:
            raise ValueError("Reference flow must be positive")
        self.expire(now)
        if self.origin is None:
            self.origin = now
        if incoming:
            self.incoming.append((now, amount))
            self.received += amount
        else:
            self.outgoing.append((now, amount))
            self.sent += amount

    def basis(self, now):
        self.expire(now)
        elapsed = 0 if self.origin is None else now - self.origin
        return self.received or self.sent, max(DAY, min(WINDOW, elapsed))


@dataclass
class Wallet:
    identifier: int
    created: int
    balance: int = 0
    last_owner_activity: int | None = None
    excluded_until: Fraction = Fraction(0)
    pending: int = 0
    earned: int = 0
    paid_at: int | None = None
    reference: Reference = field(default_factory=Reference)

    def eligible(self, now):
        return (self.last_owner_activity is not None
                and 0 <= now - self.last_owner_activity < PERIOD
                and self.excluded_until <= now)

    def receive(self, now, amount, kind, remint_is_income=False):
        if amount < 0:
            raise ValueError("Negative credit")
        self.balance += amount
        if amount and (kind in REFERENCE_INCOME or (kind == "remint" and remint_is_income)):
            self.reference.record(now, amount, incoming=True)

    def discount(self, now, amount):
        reference, duration = self.reference.basis(now)
        self.excluded_until = max(now, self.excluded_until) + Fraction(amount * duration, reference)


@dataclass(frozen=True)
class Transfer:
    sender: int
    recipient: int
    timestamp: int
    amount: int
    bps: int
    commission: int
    operations: int
    debit: int
    fulfilled: bool


def transfer(wallets, sender_id, recipient_id, operator_id, now, amount, bps, operations=0):
    """Apply one funded transfer. Return the booked commission through the event."""
    if amount <= 0 or operations < 0 or sender_id == recipient_id:
        raise ValueError("Invalid transfer")
    sender, recipient = wallets[sender_id], wallets[recipient_id]
    operator = wallets[operator_id] if operations else None
    commission = fee(amount, bps)
    debit = amount + commission + operations
    fulfilled = sender.balance >= debit
    if fulfilled:
        sender.balance -= debit
        sender.reference.record(now, amount, incoming=False)
        sender.last_owner_activity = now
        if bps == 25:
            sender.discount(now, amount)
        recipient.receive(now, amount, "transfer")
        if operator is not None:
            operator.receive(now, operations, "operations")
    return Transfer(sender_id, recipient_id, now, amount, bps, commission,
                    operations, debit, fulfilled)


def food_index(reports, previous=None):
    """One positive report per actor per period. Equal values are separate reports."""
    values = [Fraction(value) for value in reports.values()]
    if any(value <= 0 for value in values):
        raise ValueError("Report must be positive")
    center = median(values) if values else None
    retained = [value for value in values if center / 2 <= value <= center * 3 / 2]
    value = sum(retained) / len(retained) if retained else previous
    return value, len(values), len(retained)


def maintenance(miner_atoms, price_per_atom=None, cost=None):
    """Compute necessary coverage for one period in explicit external units."""
    if miner_atoms < 0 or (price_per_atom is not None and price_per_atom < 0) or (
        cost is not None and cost < 0
    ):
        raise ValueError("Invalid maintenance inputs")
    if cost is None or price_per_atom is None:
        return None
    revenue = miner_atoms * Fraction(price_per_atom)
    return dict(revenue=revenue, cost=Fraction(cost), covered=revenue >= cost,
                ratio=None if cost == 0 else revenue / Fraction(cost))
