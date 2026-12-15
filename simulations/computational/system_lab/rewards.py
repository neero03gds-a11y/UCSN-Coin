"""Event-driven alternative to wallet.allocate_rewards. Amounts are whole atoms."""
from bisect import insort
from copy import copy
from heapq import heapify, heappop, heappush

from model import PERIOD


class RewardIndex:
    """Independent activity and fee totals. Read-only projections preserve lazy accrual."""

    def __init__(self, wallets):
        self.wallets = wallets
        self.queue = [(w.created, k) for k, w in wallets.items()]
        heapify(self.queue)
        self.next_change = {k: w.created for k, w in wallets.items()}
        self.created = []
        self.regular = set()
        self.activity = self.fees = self.opening = 0
        self.cursor = {}
        self.now = None
        self.checks = 0

    def _totals(self, k):
        if k in self.regular:
            return self.opening, self.activity, self.fees
        return self.opening, 0, 0

    def _credit(self, w):
        k = w.identifier
        if k not in self.cursor:
            return
        a, b, c = self._totals(k)
        x, y, z = self.cursor[k]
        amount = a - x + b - y + c - z
        w.pending += amount
        w.earned += amount
        w.fee_pending += c - z
        w.fee_earned += c - z

    def view(self, k):
        w = copy(self.wallets[k])
        self._credit(w)
        return w

    def settle(self, k):
        self._credit(self.wallets[k])
        self.cursor[k] = self._totals(k)

    def advance(self, now):
        if self.now is not None and now < self.now:
            raise ValueError("reward clock reversal")
        self.now = now
        while self.queue and self.queue[0][0] <= now:
            when, k = heappop(self.queue)
            if self.next_change.get(k) != when:
                continue
            if k not in self.cursor:
                insort(self.created, k)
            self.refresh(k, when)

    def refresh(self, k, now):
        """Close the old interval before changing eligibility, including exact ties."""
        w = self.wallets[k]
        self.settle(k)
        prior = self.next_change.pop(k, None)
        self.checks += 1
        if w.eligible(now):
            self.regular.add(k)
        else:
            self.regular.discard(k)
        self.cursor[k] = self._totals(k)
        if w.last_owner_activity is not None:
            expires = w.last_owner_activity + PERIOD
            start = max(w.last_owner_activity, w.excluded_until)
            event = start if now < start < expires else expires
            if now < event:
                self.next_change[k] = event
                if prior != event:
                    heappush(self.queue, (event, k))
                # Repeated renewals leave stale heap entries. Bound them by population.
                if len(self.queue) > 2 * len(self.wallets):
                    self.queue = [(t, key) for key, t in self.next_change.items()]
                    heapify(self.queue)

    def allocate(self, ledger, activity, fees, carry):
        """Update totals without enumerating the ordinary eligible set."""
        self.open_amount = activity if ledger.block_previous is None else 0
        self.extra = []
        if self.open_amount:
            # Opening-stage dust follows the reference rotation over existing IDs.
            count = len(self.created)
            each, dust = divmod(self.open_amount, count)
            self.opening += each
            first = ledger.opening_activity_cursor
            for i in range(dust):
                k = self.created[(first + i) % count]
                w = self.wallets[k]
                w.pending += 1
                w.earned += 1
                self.extra.append(k)
            ledger.opening_activity_cursor = (first + dust) % count
        carry += activity - self.open_amount
        ledger.fee_carry += fees
        self.shared = False
        if self.regular:
            part, carry = divmod(carry, len(self.regular))
            fee, ledger.fee_carry = divmod(ledger.fee_carry, len(self.regular))
            self.activity += part
            self.fees += fee
            self.shared = bool(part or fee)
        return carry

    def details(self):
        """Only the comparative lab asks for complete recipient lists each block."""
        credited = self.regular.copy() if self.shared else set()
        if self.open_amount:
            credited.update(self.created if self.open_amount >= len(self.created) else self.extra)
        return sorted(self.regular), sorted(credited)
