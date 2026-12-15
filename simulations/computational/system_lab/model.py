"""Block-driven adapter for the SIM-013 wallet and supply ledgers."""
import sys
from dataclasses import asdict
from collections import Counter, deque
from fractions import Fraction
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
GEOM = HERE.parent / "block_geometry"
sys.path[:0] = [str(HERE.parent / "daily_simulator"), str(GEOM / "T05_integrated_scheduling"),
                str(GEOM / "I01_R2_DAG2_integrated" / "engine")]
from economy import Config, Economy, DAY, PERIOD, fee, share
from wallet import Wallet, food_index, transfer, maintenance
from h3_wallet_replica import digest

def plain(obj):
    if isinstance(obj, Fraction):
        return [obj.numerator, obj.denominator]
    if isinstance(obj, (tuple, list, deque)):
        return [plain(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
    return obj


def require(condition, message):
    if not condition:
        raise ValueError(message)


def uint(value):
    return type(value) is int and value >= 0


def clock(previous, votes):
    require(len(votes) == 3 and all(map(uint, votes)), "three clock observations required")
    t = median(votes)
    require(t > previous and t <= previous + 366 * DAY, "non-monotone or excessive clock step")
    return t


class EconomyState:
    def __init__(self, policy, opening):
        require(set(policy) <= {"normal_percent", "miner_percent", "activity_ratio",
                  "activity_steps", "block_cycle", "total_atoms"}, "unsupported policy")
        require(all(uint(v) for k,v in policy.items() if k != "activity_ratio"),
                "policy amounts must be integers")
        self.cfg = Config(name="system-lab", genesis="normal_reward", **policy)
        self.engine = Economy(self.cfg)
        self.book = self.engine.ledger
        # A funded test snapshot comes from the normal reserve, never extra supply.
        self.wallets = {}
        for k, (created, amount) in enumerate(opening):
            require(uint(created) and uint(amount) and (not created or not amount), "opening")
            self.wallets[k] = Wallet(k, created, amount)
        self.book.circulating = sum(self.balances())
        self.book.normal -= self.book.circulating
        self.last = -1
        self.boundary = PERIOD
        self.index = None
        self.reports = {}
        self.samples = (0, 0)
        self.buffer = 0
        self.seen = set()
        self.verify()

    def balances(self):
        return [w.balance for w in self.wallets.values()]

    def snapshot(self):
        return plain(dict(policy=asdict(self.cfg), book=asdict(self.book), last=self.last,
                          boundary=self.boundary, index=self.index, reports=self.reports,
                          samples=self.samples, buffer=self.buffer, seen=sorted(self.seen),
                          wallets=[asdict(w) for w in self.wallets.values()]))

    def verify(self):
        b = self.book
        renewable = b.verify(self.cfg.total_atoms)
        require(min(self.balances()) >= 0 and sum(self.balances()) == b.circulating,
                "circulation differs from wallet balances")
        require(b.pending == self.buffer + sum(w.pending for w in self.wallets.values())
                and self.buffer >= 0, "unbacked distribution")
        return renewable

    def requests(self, block, now):
        result = {}
        miner = block["miner"]
        require(uint(miner) and miner in self.wallets and self.wallets[miner].created <= now,
                "unknown miner")
        require(0 < len(block["payments"]) <= 3, "L2 batch capacity")
        for p in block["payments"]:
            n, s, d, amount, bps = p
            require(all(map(uint, p)) and s != d and amount > 0, "invalid payment")
            require(bps == 25 or 50 <= bps <= 10000, "unsupported fee")
            require(all(k in self.wallets and self.wallets[k].created <= now for k in (s, d)),
                    "unknown or future wallet")
            require(n not in self.seen and n not in result, "duplicate transaction")
            # SerializedLedger requires the submitting node to be tx % 3.
            require(miner < 3 and n % 3 == miner, "producer mismatch")
            result[n] = dict(tx=n, source=s, destination=d, amount=amount,
                             fee=fee(amount, bps), ops=0)
        return result

    def apply(self, block, order, outcomes):
        now = clock(self.last, block["clock"])
        requests = self.requests(block, now)
        require(sorted(order) == sorted(requests) == sorted(outcomes), "incomplete order")
        miner = block["miner"]
        b, cfg = self.book, self.cfg
        rates = {p[0]: p[-1] for p in block["payments"]}
        closed = []
        while self.boundary <= now:
            closed.append(b.calendar_boundary(self.boundary, cfg.miner_percent))
            self.index, count, retained = food_index(self.reports, self.index)
            self.samples = (count, retained)
            self.reports.clear()
            self.boundary += PERIOD
        for k, value in block.get("reports", []):
            require(uint(k) and k in self.wallets and self.wallets[k].created <= now and
                    uint(value) and value and k not in self.reports, "invalid price report")
            self.reports[k] = value

        opening = self.balances()
        delta = Counter()
        charged = 0
        for n in order:
            r = requests[n]
            s, d, a = r["source"], r["destination"], r["amount"]
            event = transfer(self.wallets, s, d, miner, now, a, rates[n])
            require(event.fulfilled is outcomes[n] and event.commission == r["fee"],
                    "certified result disagrees with economy")
            if event.fulfilled:
                delta[s] -= event.debit
                delta[d] += a
                charged += event.commission
        self.seen.update(order)
        require([v + delta[i] for i, v in enumerate(opening)] == self.balances()
                and sum(delta.values()) == -charged, "netting disagreement")
        b.circulating -= charged
        b.calendar_fee += charged
        b.block_fee += charged
        # Calendar time and logical mining height are independent.
        cycle, offset = divmod(b.height, cfg.block_cycle)
        normal = self.engine.normal_reward(cycle, offset, 1)
        am = share(b.activity_miner, offset, 1, cfg.block_cycle)
        ac = share(b.activity_community, offset, 1, cfg.block_cycle)
        b.normal -= normal
        b.activity -= am + ac
        b.circulating += normal + am
        b.pending += ac
        rm, rc = b.remint(now)
        producer = self.wallets[miner]
        producer.receive(now, normal + am, "normal_mining")
        producer.receive(now, rm, "remint", remint_is_income=True)
        b.height += 1
        if b.height % cfg.block_cycle == 0:
            b.block_boundary(self.engine.schedule)
        self.buffer += rc + ac
        eligible = [w for w in self.wallets.values() if w.created <= now and w.eligible(now)]
        if eligible:
            part, self.buffer = divmod(self.buffer, len(eligible))
            for w in eligible:
                w.pending += part
                w.earned += part
        paid = {}
        for k, w in self.wallets.items():
            w.reference.expire(now)
            due = (w.paid_at if w.paid_at is not None else w.created) + PERIOD
            if due <= now:
                w.paid_at = due + (now - due) // PERIOD * PERIOD
                if w.pending:
                    paid[k] = w.pending
                    b.pending -= w.pending
                    b.circulating += w.pending
                    w.receive(now, w.pending, "distribution")
                    w.pending = 0
        self.last = now
        renewable = self.verify()
        coverage = maintenance(normal + am + rm, 1, block.get("cost_atoms"))
        return plain(dict(height=b.height, time=now, closed=closed, charged=charged,
                          net=dict(delta), normal=normal, activity=[am, ac], remint=[rm, rc],
                          eligible=[w.identifier for w in eligible], paid=paid, index=self.index,
                          coverage=coverage, renewable=renewable, circulating=b.circulating,
                          pending=b.pending, state=digest(self.snapshot())))
