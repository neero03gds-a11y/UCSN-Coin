"""Reproduce the full-scan and indexed allocation controls with separate fee carry."""
import json
from model import require
from economy import Ledger
from wallet import Wallet, allocate_rewards
from rewards import RewardIndex


def compare(count, rounds=100):
    def group():
        return {k: Wallet(k, 0, last_owner_activity=0) for k in range(count)}

    reference, indexed = group(), group()
    a, b = [Ledger(0, 0, block_previous=1) for _ in range(2)]
    index = RewardIndex(indexed)
    index.advance(0)
    initial = index.checks
    left = right = 0
    visits = 0
    for i in range(rounds):
        activity = 2*count + (3 if i == 0 else 0)
        fees = 3*count + (7 if i == 0 else 0)
        left, eligible, _ = allocate_rewards(a, reference, i, activity, fees, left)
        visits += len(eligible)
        index.advance(i)
        right = index.allocate(b, activity, fees, right)
        require((left, a.fee_carry) == (right, b.fee_carry) == (3, 7), "carry mismatch")
    require(all(index.view(k) == w for k, w in reference.items()), "reward claims differ")
    require(all(w.pending == 0 for w in indexed.values()), "projection changed stored claims")
    require(index.checks == initial == count, "unexpected rescan")
    return dict(wallets=count, rounds=rounds, reference_eligible_visits=visits,
                index_initial_checks=initial, index_followup_checks=index.checks-initial,
                pending_per_wallet=index.view(0).pending, fee_pending_per_wallet=index.view(0).fee_pending,
                activity_carry=right, fee_carry=b.fee_carry)


if __name__ == "__main__":
    print(json.dumps([compare(n) for n in (100, 1000, 10000)], indent=2))
