"""V1 wallet accounting primitives. Time is integer seconds since simulation genesis."""
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from statistics import median

from economy import DAY, PERIOD, fee

WINDOW = 365 * DAY
REFERENCE_INCOME = frozenset({"transfer", "normal_mining", "operations"})


def recently_active(now, last):
    return last is not None and 0 <= now - last < PERIOD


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
    fee_earned: int = 0
    fee_pending: int = 0
    paid_at: int | None = None
    reference: Reference = field(default_factory=Reference)

    def eligible(self, now):
        return recently_active(now, self.last_owner_activity) and self.excluded_until <= now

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


def transfer(wallets, sender_id, recipient_id, operator_id, now, amount, bps, operations=0, *, recipient_fee=0):
    """Charge the complete transfer. With operator_id=None the caller settles operations separately."""
    if amount <= 0 or operations < 0 or sender_id == recipient_id:
        raise ValueError("Invalid transfer")
    sender, recipient = wallets[sender_id], wallets[recipient_id]
    operator = wallets[operator_id] if operations and operator_id is not None else None
    commission = fee(amount, bps)
    if not 0 <= recipient_fee <= commission:
        raise ValueError("Invalid recipient levy")
    debit = amount + commission - recipient_fee + operations
    fulfilled = sender.balance >= debit
    if fulfilled:
        sender.balance -= debit
        sender.reference.record(now, amount, incoming=False)
        sender.last_owner_activity = now
        if bps == 25:
            sender.discount(now, amount)
        recipient.receive(now, amount - recipient_fee, "transfer")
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


def allocate_rewards(ledger, wallets, now, activity, fees, carry):
    """Only the opening activity stage waives ordinary eligibility."""
    regular = [w for w in wallets.values() if w.created <= now and w.eligible(now)]
    first_activity = activity if ledger.block_previous is None else 0
    credited = set()

    def credit(w, amount, fee_amount=0):
        if amount:
            w.pending += amount
            w.earned += amount
            w.fee_pending += fee_amount
            w.fee_earned += fee_amount
            credited.add(w.identifier)

    def opening(amount, cursor):
        if amount == 0:
            return cursor
        # All existing wallets share equally, including miners and inactive owners.
        group = sorted((w for w in wallets.values() if w.created <= now),
                       key=lambda w: w.identifier)
        each, dust = divmod(amount, len(group))
        for i, w in enumerate(group):
            credit(w, each + int((i - cursor) % len(group) < dust))
        return (cursor + dust) % len(group)

    ledger.opening_activity_cursor = opening(first_activity, ledger.opening_activity_cursor)
    # Keep undistributed fees and activity dust separate, including when
    # every wallet is inactive. Neither remainder goes to the producer.
    carry += activity - first_activity
    ledger.fee_carry += fees
    if regular:
        part, carry = divmod(carry, len(regular))
        fee_part, ledger.fee_carry = divmod(ledger.fee_carry, len(regular))
        for w in regular:
            credit(w, part + fee_part, fee_part)
    return carry, [w.identifier for w in regular], sorted(credited)
