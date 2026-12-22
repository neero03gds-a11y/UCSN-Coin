"""Reproducible, synthetic UCSN redistribution experiment. Python 3.12, standard library."""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "simulations/computational/system_lab"
sys.path.insert(0, str(LAB))
from model import EconomyState, PERIOD, DAY, transfer, fee
from rewards import RewardIndex
from ucsn_units import ATOMS

SOURCE = "daafe70486b3ba4905dea80f838f1cdaae9fc6d6"
SEED = 20261222
POLICY = json.loads((LAB / "scenario.json").read_text())["policy"]
OPS = 5
MONTHS = 12
START = 9900
SIZES = (1, 2, 5, 10, 100)
# Only for evaluating alerts, never passed to the detector.
LABELS = {
    "business": (0, 1000), "resident": (1000, 7000), "family": (7000, 8500),
    "legitimate_multi": (8500, 9000), "ring": (9000, 9200),
    "fan_out": (9200, 9400), "minimal": (9400, 9600),
    "coordinated": (9600, 9800), "imitated": (9800, 10000)
}


def workload(month, seed):
    rng = random.Random(seed + month)
    rows = []
    def add(source, destination, amount, second=None):
        when = rng.randrange(1, PERIOD) if second is None else second
        rows.append((when, source, destination, amount))

    def shop(source, count):
        for _ in range(count):
            add(source, rng.randrange(1000), rng.randint(1, 100) * (ATOMS // 100))

    # Payments to and from verified businesses. The first three also receive mining income.
    for source in range(1000):
        for _ in range(3):
            add(source, rng.randrange(1000, 9000), rng.randint(1, 8) * ATOMS)
    for source in range(1000, 7000):
        shop(source, rng.randint(1, 6))
    for base in range(7000, 8500, 3):
        time = rng.randrange(1, 23 * DAY)
        for member in (base + 1, base + 2):
            add(base, member, ATOMS, time + rng.randrange(1800))
            add(member, base, rng.choice([25, 50, 100]) * (ATOMS // 100),
                time + rng.randrange(3600, 6 * DAY))
        for source in range(base, base + 3):
            shop(source, rng.randint(1, 4))
    for base in range(8500, 9000, 2):
        time = rng.randrange(1, 22 * DAY)
        add(base, base + 1, ATOMS, time)
        add(base + 1, base, ATOMS, time + rng.randrange(1, 7 * DAY))
        shop(base, rng.randint(1, 4))
        shop(base + 1, rng.randint(0, 2))

    # Five synthetic strategies. Each group of five is one owner except the last 100.
    for base in range(9000, 9200, 5):
        time = rng.randrange(1, 26 * DAY)
        for i in range(5):
            add(base + i, base + (i + 1) % 5, ATOMS, time)
            time += rng.randrange(10, 12 * 3600)
    for base in range(9200, 9400, 5):
        time = rng.randrange(1, 5 * DAY)
        for i in range(1, 5):
            add(base, base + i, ATOMS, time + rng.randrange(3600))
            add(base + i, base, ATOMS, PERIOD - rng.randrange(1, 4 * DAY))
    for source in range(9400, 9600):
        add(source, rng.randrange(1000), rng.randint(100, 500))
    for base in range(9600, 9800, 5):
        time = PERIOD - rng.randrange(3600, 2 * DAY)
        merchant = rng.randrange(1000)
        amount = rng.randint(1, 20) * (ATOMS // 100)
        for i in range(5):
            add(base + i, merchant, amount, time + rng.randrange(1800))
    for source in range(9800, START):
        shop(source, rng.randint(1, 6))
    # Reuse the same 100 purchases, order and amounts in every paired trial.
    for i in range(100):
        add(START + i, rng.randrange(1000), ATOMS // 10, rng.randrange(1, PERIOD))
    rows.sort()
    return rows


def suspicion(rows):
    """Emit signals from month-local public flows only. The caller supplies no owner labels."""
    private = defaultdict(list)
    outgoing = defaultdict(list)
    batches = defaultdict(list)
    signals = defaultdict(set)
    for t, src, dst, amount in rows:
        if src < 1000:
            continue
        outgoing[src].append((t, dst, amount))
        if dst >= 1000:
            private[src].append((t, dst, amount))
        if t >= PERIOD - 2 * DAY:
            batches[dst, amount, t // 3600].append(src)
    for sources in batches.values():
        if len(set(sources)) >= 3:
            for src in sources:
                signals[src].add("synchronized")
    for src, payments in outgoing.items():
        if len(payments) == 1 and payments[0][2] <= 1000:
            signals[src].add("tiny")
        if len(set(d for _, d, _ in payments)) == 1:
            signals[src].add("one_destination")
    for src, payments in private.items():
        for t, dst, amount in payments:
            stack = [(dst, t, [src, dst])]
            while stack:
                node, last, path = stack.pop()
                for time, other, value in private[node]:
                    if time <= last or amount != value:
                        continue
                    if other == src:
                        for member in path:
                            signals[member].add("return")
                            if time - t <= DAY:
                                signals[member].add("fast")
                    elif len(path) < 5 and other not in path:
                        stack.append((other, time, path + [other]))
        if len(set(dst for _, dst, _ in payments)) >= 3:
            for _, dst, _ in payments:
                if any(other == src for _, other, _ in private[dst]):
                    signals[src].add("hub")
                    signals[dst].add("hub")
    return signals


def evaluate(seed):
    hits = Counter()
    indicators = Counter()
    for month in range(MONTHS):
        for wallet, flags in suspicion(workload(month, seed)).items():
            indicators.update(flags)
            if flags & {"tiny", "synchronized", "hub", "fast"} or {"return", "one_destination"} <= flags:
                hits[wallet] += 1
    results = []
    for threshold in (1, 3, 6, 9, 12):
        counts = {name: sum(hits[k] >= threshold for k in range(lo, hi))
                  for name, (lo, hi) in LABELS.items() if name != "business"}
        fp = sum(counts[g] for g in ("resident", "family", "legitimate_multi"))
        tp = sum(counts.values()) - fp
        results.append(dict(seed=seed, months_required=threshold, tp=tp, fp=fp,
                            tn=8000-fp, fn=1000-tp, **counts))
    # An ordinary holder and a malicious owner can leave exactly identical observations.
    twins = [(100, 2001, 2002, ATOMS), (200, 2002, 2003, ATOMS), (300, 2003, 2001, ATOMS)]
    return dict(results=results, signal_months=dict(sorted(indicators.items())),
                identical_flows={k: sorted(v) for k, v in suspicion(twins).items()})


class BatchIndex(RewardIndex):
    """All wallets exist from t=0. Batch the rotating opening dust until the common payday."""
    opening_atoms = 0

    def allocate(self, ledger, activity, fees, carry):
        if ledger.block_previous is None:
            self.opening_atoms += activity
            activity = 0
        return super().allocate(ledger, activity, fees, carry)

    def details(self):
        # Recipient lists are unnecessary for the accounting-only replay.
        return [], []

    def flush(self, ledger):
        n = len(self.wallets)
        each, dust = divmod(self.opening_atoms, n)
        start = ledger.opening_activity_cursor
        for k, w in self.wallets.items():
            self.settle(k)
            extra = each + int((k - start) % n < dust)
            w.pending += extra
            w.earned += extra
        ledger.opening_activity_cursor = (start + dust) % n
        self.opening_atoms = 0


def block(state, now, rows, operations=OPS, business_count=1000):
    """Replay confirmed transfers in time order; charge the five-atom operation fee to the sender."""
    book = state.book
    if state.boundary <= now:
        book.calendar_boundary(state.boundary)
        state.boundary += PERIOD
    index = state.rewards
    index.advance(now)
    miner = book.height % 3
    for src, dst, amount in rows:
        index.settle(src)
        index.settle(dst)
        tx = transfer(state.wallets, src, dst, miner, now, amount, 25 if src < business_count else 50, operations)
        assert tx.fulfilled, (now, src, dst, amount, state.wallets[src].balance)
        index.refresh(src, now)
        book.circulating -= tx.commission
        book.collect(tx.commission)
    state._reward_block(miner, now)


def payday(state, now):
    state.rewards.flush(state.book)
    for w in state.wallets.values():
        w.reference.expire(now)
        w.paid_at = now
        state.book.pending -= w.pending
        state.book.circulating += w.pending
        w.receive(now, w.pending, "distribution")
        w.pending = w.fee_pending = 0
    state.verify()


def crosscheck():
    # Compare against full EconomyState.apply, including calendar, opening and discount.
    funds = [[0, 200 * ATOMS] for _ in range(12)]
    policy = dict(POLICY, block_cycle=9)
    slow = EconomyState(policy, funds)
    fast = EconomyState(policy, funds, indexed=True)
    fast.rewards = BatchIndex(fast.wallets)
    # Six business IDs and six private IDs exercise both levy rates.
    for i in range(36):
        now = (i // 12) * PERIOD + (i % 12 + 1) * PERIOD // 12
        miner = i % 3
        src, dst = 3 + i % 5, 8 + i % 3
        amount = 100000 * (1 + i // 9)
        row = dict(miner=miner, clock=[now]*3, payments=[[i, src, dst, amount, 25 if src < 6 else 50]])
        slow.apply(row, [i], {i: True})
        block(fast, now, [(src, dst, amount)], operations=0, business_count=6)
        if now % PERIOD == 0:
            payday(fast, now)
            assert fast.book == slow.book
            assert fast.buffer == slow.buffer
            for key, w in fast.wallets.items():
                ref = slow.wallets[key]
                assert (w.earned, w.fee_earned, w.balance) == (ref.earned, ref.fee_earned, ref.balance)


def run(case):
    strategy, n, seed = case
    funds = [[0, (2000 if i < 1000 else 500)*ATOMS] for i in range(START)]
    # The primary wallet must be able to pay all 100 purchases even with 99 idle siblings.
    secondary = 250 * ATOMS // (n - 1) if n > 1 else 0
    funds.append([0, 500 * ATOMS - secondary * (n - 1)])
    funds.extend([[0, secondary] for _ in range(n - 1)])
    state = EconomyState(POLICY, funds, indexed=True)
    state.rewards = BatchIndex(state.wallets)
    owner = [state.wallets[i] for i in range(START, START+n)]
    previous = previous_fees = 0
    records = []
    for month in range(MONTHS):
        rows = workload(month, seed)
        ring_cost = 0
        # Identical background and block schedule, including stable order at tied timestamps.
        used_times = set()
        loop_count = 0
        for t, src, dst, amount in rows:
            if src >= START:
                src = START + ((src - START) % n if strategy == "split" else 0)
            payments = [(src, dst, amount)]
            if strategy == "loop" and loop_count < n and t not in used_times:
                used_times.add(t)
                payments.append((START+loop_count, START+(loop_count+1) % n, ATOMS // 100))
                ring_cost += fee(ATOMS // 100, 50) + OPS
                loop_count += 1
            block(state, month*PERIOD + t, payments)
        assert loop_count == (n if strategy == "loop" else 0)
        end = (month+1) * PERIOD
        block(state, end, [])
        opening = state.rewards.opening_atoms
        cursor = state.book.opening_activity_cursor
        count = len(funds)
        part, dust = divmod(opening, count)
        opening_owner = sum(part + int((w.identifier-cursor) % count < dust) for w in owner)
        payday(state, end)
        earned = sum(w.earned for w in owner)
        fees = sum(w.fee_earned for w in owner)
        assert sum(w.balance for w in owner) == (500*ATOMS + earned -
            (month+1)*(10*ATOMS + ATOMS//20 + 100*OPS + ring_cost))
        records.append(dict(strategy=strategy, wallets=n, month=month+1, population=count,
                            height=state.book.height, transfers=len(rows)+(n if ring_cost else 0),
                            purchases=100, purchase_atoms=10*ATOMS, extra_cost_atoms=ring_cost,
                            opening_atoms=opening_owner, fee_reward_atoms=fees-previous_fees,
                            activity_atoms=earned-previous-fees+previous_fees,
                            reward_atoms=earned-previous, community_fees_collected=state.book.batches[-1].community,
                            balance_atoms=sum(w.balance for w in owner)))
        previous, previous_fees = earned, fees
    return records


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if not __debug__:
        parser.error("keep Python assertions enabled")
    args.out.mkdir(exist_ok=True, parents=True)
    crosscheck()
    cases = [(strategy, n, SEED) for strategy in ("split", "loop") for n in SIZES
             if strategy == "split" or n > 1]
    cases.append(("idle", 100, SEED))
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        trials = list(pool.map(run, cases))
        flags = list(pool.map(evaluate, range(SEED, SEED + 5)))
    baseline_rewards = sum(record["reward_atoms"] for record in trials[0])
    totals = []
    for trial in trials:
        row = dict(strategy=trial[0]["strategy"], wallets=trial[0]["wallets"])
        for field in ("opening_atoms", "fee_reward_atoms", "activity_atoms", "reward_atoms", "extra_cost_atoms"):
            row[field] = sum(r[field] for r in trial)
        row["net_gain_atoms"] = row["reward_atoms"] - row["extra_cost_atoms"] - baseline_rewards
        assert row["net_gain_atoms"] == trial[-1]["balance_atoms"] - trials[0][-1]["balance_atoms"]
        for rec, baseline in zip(trial, trials[0], strict=True):
            assert rec["height"] == baseline["height"]
            if row["strategy"] == "split":
                assert rec["community_fees_collected"] == baseline["community_fees_collected"]
            rec["net_gain_atoms"] = rec["balance_atoms"] - baseline["balance_atoms"]
        totals.append(row)
    assert all(t["reward_atoms"] >= 0 for t in totals)
    assert totals[0]["net_gain_atoms"] == 0
    full = next(t for t in trials if t[0]["population"] == 10000 and t[0]["strategy"] == "split")
    assert sum(r["opening_atoms"] for r in full) == totals[-1]["opening_atoms"]
    write_csv(args.out / "cycles.csv", [rec for trial in trials for rec in trial])
    write_csv(args.out / "detector.csv", [r for f in flags for r in f["results"]])
    summary = dict(source=SOURCE, seed=SEED, policy=POLICY, atoms_per_coin=ATOMS,
                   months=MONTHS, case_totals=totals, detector=flags[0],
                   transactions_10000=sum(r["transfers"] for r in full))
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(totals, indent=2))


if __name__ == "__main__":
    main()
