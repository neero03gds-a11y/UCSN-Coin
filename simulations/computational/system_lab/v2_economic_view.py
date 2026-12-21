"""Deterministic, checkpoint-bound wallet economy projection (S05 experimental policy)."""
from fractions import Fraction
from economy import DAY, PERIOD
from wallet import WINDOW
from h3_wallet_replica import digest

DOMAIN = "UCSN-S05-wallet-economy-v1"


def rational(value):
    f = Fraction(value)
    return [f.numerator, f.denominator]


def views(engine, owners):
    # The caller uses the finalized engine, or the candidate engine while constructing its root.
    now = max(0, engine.seconds(engine.last))
    rows = []
    for k, owner in enumerate(owners):
        w = engine.rewards.view(k) if engine.rewards else engine.wallets[k]
        ref = w.reference
        # The engine has expired its reference entries at the committed timestamp.
        # Avoid calling Reference.basis here: it mutates the ledger.
        received, sent = ref.received, ref.sent
        duration = max(DAY, min(WINDOW, 0 if ref.origin is None else now - ref.origin))
        participating = k not in engine.exited
        rows.append(dict(owner=owner, account=k, as_of_seconds=rational(now),
                         reference_incoming_atoms=received, reference_outgoing_atoms=sent,
                         reference_atoms=received or sent,
                         reference_source="incoming" if received else "outgoing" if sent else "none",
                         reference_period_seconds=rational(duration),
                         excluded_until_seconds=rational(w.excluded_until),
                         remaining_exclusion_seconds=rational(max(0, w.excluded_until-now)),
                         participating=participating,
                         eligible=participating and w.created <= now and w.eligible(now),
                         earned_atoms=w.earned, pending_atoms=w.pending, paid_atoms=w.earned-w.pending,
                         fee_earned_atoms=w.fee_earned, fee_pending_atoms=w.fee_pending,
                         fee_paid_atoms=w.fee_earned-w.fee_pending,
                         next_distribution_seconds=rational((w.paid_at if w.paid_at is not None else w.created)+PERIOD)))
    return rows


class ProofTree:
    """Merkle levels for one immutable committed economic projection."""

    def __init__(self, rows):
        level = [digest([DOMAIN, "leaf", row]) for row in rows]
        if not level:
            raise ValueError("empty economic projection")
        self.levels = [level]
        while len(level) > 1:
            level = [digest([DOMAIN, "branch", level[i], level[min(i + 1, len(level) - 1)]])
                     for i in range(0, len(level), 2)]
            self.levels.append(level)

    def proof(self, index):
        if not 0 <= index < len(self.levels[0]):
            raise ValueError("unknown account")
        path = []
        for level in self.levels[:-1]:
            sibling = min(index ^ 1, len(level) - 1)
            path.append(["left" if sibling < index else "right", level[sibling]])
            index //= 2
        return dict(root=self.levels[-1][0], path=path)


def proof(rows, index=0):
    return ProofTree(rows).proof(index)
