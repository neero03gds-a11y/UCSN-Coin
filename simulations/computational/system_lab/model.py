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
from economy import Config, Economy, DAY, PERIOD, fee
from wallet import allocate_rewards, Wallet, food_index, transfer, maintenance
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


def check_commission_rate(bps, exempt):
    if exempt:
        require(bps == 0, "exited sender requires zero commission")
    else:
        require(bps == 25 or 50 <= bps <= 10000, "unsupported fee")


def uint(value):
    return type(value) is int and value >= 0


def clock(previous, votes, unit="s"):
    require(unit in ("s", "ms"), "unknown clock unit")
    require(len(votes) == 3 and all(map(uint, votes)), "three clock observations required")
    t = median(votes)
    # Millisecond ties follow the signed batch epoch and its committed order.
    scale = 1000 if unit == "ms" else 1
    require((t > previous or (scale == 1000 and t == previous))
            and t <= previous + 366 * DAY * scale, "non-monotone or excessive clock step")
    return t


class EconomyState:
    def __init__(self, policy, opening, *, unit="s", indexed=False, split_operations=False):
        require(unit in ("s", "ms"), "unknown clock unit")
        self.unit = unit
        self.split_operations = split_operations
        self.miner_fee_reserves = {}
        self.epoch = 0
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
            self.wallets[k] = Wallet(k, self.seconds(created), amount)
        self.book.circulating = sum(self.balances())
        self.book.normal -= self.book.circulating
        self.last = -1
        self.boundary = PERIOD
        self.index = None
        self.reports = {}
        self.samples = (0, 0)
        self.buffer = 0
        self.seen = set()
        self.exited = set()
        self.shared_levy = False
        self.sender_exit_commission = False
        self.rewards = None
        if indexed:
            from rewards import RewardIndex
            self.rewards = RewardIndex(self.wallets)
        self.verify()

    def seconds(self, tick):
        # The monetary model uses exact seconds, including fractional durations.
        return Fraction(tick, 1000) if self.unit == "ms" else tick

    def balances(self):
        return [w.balance for w in self.wallets.values()]

    def snapshot(self):
        extra = dict(time_unit=self.unit, epoch=self.epoch) if self.unit == "ms" else {}
        if self.miner_fee_reserves:
            extra["miner_fee_reserves"] = self.miner_fee_reserves
        return plain(dict(**extra, policy=asdict(self.cfg), book=asdict(self.book), last=self.last,
                          boundary=self.boundary, index=self.index, reports=self.reports,
                          samples=self.samples, buffer=self.buffer, seen=sorted(self.seen),
                          wallets=[asdict(self.rewards.view(k) if self.rewards else w)
                                   for k, w in self.wallets.items()]))

    def verify(self):
        b = self.book
        renewable = b.verify(self.cfg.total_atoms)
        require(min(self.balances()) >= 0 and sum(self.balances()) == b.circulating,
                "circulation differs from wallet balances")
        claims = sum((self.rewards.view(k) if self.rewards else w).pending
                     for k, w in self.wallets.items())
        reserved = sum(entry["amount"] for entry in self.miner_fee_reserves.values())
        require(b.pending == self.buffer + b.fee_carry + claims + reserved
                and self.buffer >= 0, "unbacked distribution")
        return renewable

    def requests(self, block, now):
        result = {}
        miner = block["miner"]
        require(uint(miner) and miner in self.wallets and self.wallets[miner].created <= now,
                "unknown miner")
        require(len(block["payments"]) <= 3, "L2 batch capacity")
        for p in block["payments"]:
            require(len(p) == 5 or (self.split_operations and len(p) == 6),
                    "expected five payment fields or a v2 payment with operations fee")
            n, s, d, amount, bps = p[:5]
            ops = p[5] if len(p) == 6 else 0
            require(all(map(uint, p)) and s != d and amount > 0, "invalid payment")
            check_commission_rate(bps, self.sender_exit_commission and s in self.exited)
            require(all(k in self.wallets and self.wallets[k].created <= now for k in (s, d)),
                    "unknown or future wallet")
            require(n not in self.seen and n not in result, "duplicate transaction")
            # SerializedLedger requires the submitting node to be tx % 3.
            require(miner < 3 and n % 3 == miner, "producer mismatch")
            result[n] = dict(tx=n, source=s, destination=d, amount=amount,
                             bps=bps, fee=fee(amount, bps), ops=ops)
        intent = block.get("external_payment", {}).get("intent", {})
        if "levy_split" in intent:
            require(self.shared_levy and len(result) == 1, "shared payment requires enabled network")
            order = next(iter(result.values()))
            require(order["bps"] == 50, "invalid shared levy rate")
            order["recipient_fee"] = order["fee"] - order["fee"] // 2
        return result

    def apply_step(self, block, outcomes, published, *, producers=None, members=(), profile_charge=None):
        """One certified epoch may finish without a graph block."""
        require(published == (any(outcomes.values()) or "system_messages" in block or bool(members) or bool(producers)),
                "publication disagrees with certified outcomes")
        if published:
            return self.apply(block, list(outcomes), outcomes, members=members, producers=producers,
                              profile_charge=profile_charge)
        tick = clock(self.last, block["clock"], self.unit)
        now = self.seconds(tick)
        requests = self.requests(block, now)
        require(requests.keys() == outcomes.keys() and all(v is False for v in outcomes.values()),
                "incomplete rejection set")
        # A final checkpoint can release the prior fee reserve even without a new block.
        miner_fees = self._pay_operations({}, (), now)
        self.seen.update(requests)
        self.last = tick
        self.epoch += 1
        self.verify()
        return plain(dict(**miner_fees, height=self.book.height, time=tick, published=False,
                          normal=0, activity=[0, 0], remint=[0, 0], charged=0,
                          net={}, paid={}, state=digest(self.snapshot())))

    def apply(self, block, order, outcomes, *, producers=None, members=(), profile_charge=None):
        tick = clock(self.last, block["clock"], self.unit)
        now = self.seconds(tick)
        requests = self.requests(block, now)
        require(sorted(order) == sorted(requests) == sorted(outcomes), "incomplete order")
        miner = block["miner"]
        b = self.book
        closed = []
        while self.boundary <= now:
            closed.append(b.calendar_boundary(self.boundary))
            self.index, count, retained = food_index(self.reports, self.index)
            self.samples = (count, retained)
            self.reports.clear()
            self.boundary += PERIOD
        for k, value in block.get("reports", []):
            require(uint(k) and k in self.wallets and self.wallets[k].created <= now and
                    uint(value) and value and k not in self.reports, "invalid price report")
            self.reports[k] = value

        if self.rewards:
            self.rewards.advance(now)
        opening = self.balances()
        delta = Counter()
        charged = 0
        funded_operations = {}
        for n in order:
            r = requests[n]
            s, d, a = r["source"], r["destination"], r["amount"]
            if self.rewards:
                self.rewards.settle(s)
                self.rewards.settle(d)
            recipient_fee = r.get("recipient_fee", 0)
            event = transfer(self.wallets, s, d, None, now, a, r["bps"], r["ops"], recipient_fee=recipient_fee)
            require(event.fulfilled is outcomes[n] and event.commission == r["fee"],
                    "certified result disagrees with economy")
            if event.fulfilled:
                if self.rewards:
                    self.rewards.refresh(s, now)
                delta[s] -= event.debit
                delta[d] += a - recipient_fee
                charged += event.commission
                if event.operations:
                    funded_operations[n] = event.operations
        if profile_charge is not None:
            number, payer, atoms = profile_charge
            require(not order and uint(atoms) and atoms > 0 and self.wallets[payer].balance >= atoms,
                    "insufficient funds for profile publication")
            self.wallets[payer].balance -= atoms
            delta[payer] -= atoms
            funded_operations[number] = atoms
        self.seen.update(order)
        operations = sum(funded_operations.values())
        require([v + delta[i] for i, v in enumerate(opening)] == self.balances()
                and sum(delta.values()) == -(charged + operations), "netting disagreement")
        b.circulating -= charged + operations
        b.collect(charged)
        b.pending += operations
        miner_fees = self._pay_operations(funded_operations, members, now)
        totals = Counter()
        credited_wallets = set()
        block_rewards = []
        if members:
            require(producers is None, "provide committed members or producer identities")
            producers = [(member["h"], member["root"]) for member in members]
        for block_hash, producer in producers or [(None, miner)]:
            normal, am, ac, rm, rc, eligible, credited = self._reward_block(producer, now)
            totals.update(dict(normal=normal, am=am, ac=ac, rm=rm, rc=rc))
            credited_wallets.update(credited)
            if block_hash is not None:
                block_rewards.append(dict(hash=block_hash, miner=producer, normal=normal,
                                          activity=am, remint=rm))
        normal, am, ac, rm, rc = (totals[key] for key in ("normal", "am", "ac", "rm", "rc"))
        credited = sorted(credited_wallets)
        paid, paid_fees = {}, {}
        for k, w in self.wallets.items():
            w.reference.expire(now)
            due = (w.paid_at if w.paid_at is not None else w.created) + PERIOD
            if due <= now:
                if self.rewards:
                    self.rewards.settle(k)
                w.paid_at = due + (now - due) // PERIOD * PERIOD
                if w.pending:
                    paid[k] = w.pending
                    paid_fees[k] = w.fee_pending
                    b.pending -= w.pending
                    b.circulating += w.pending
                    w.receive(now, w.pending, "distribution")
                    w.pending = w.fee_pending = 0
        self.last = tick
        self.epoch += 1
        renewable = self.verify()
        operating_income = sum(p["amount"] for p in miner_fees.get("operations_payouts", []))
        coverage = maintenance(normal + am + rm + operating_income, 1, block.get("cost_atoms"))
        return plain(dict(**miner_fees, **({"block_rewards": block_rewards} if len(block_rewards) > 1 else {}),
                          height=b.height, time=tick, closed=closed, charged=charged,
                          net=dict(delta), normal=normal, activity=[am, ac], remint=[rm, rc],
                          eligible=eligible, credited=credited, season_over=b.season_over,
                          paid_fees=paid_fees, fee_carry=b.fee_carry,
                          paid=paid, index=self.index,
                          coverage=coverage, renewable=renewable, circulating=b.circulating,
                          pending=b.pending, state=digest(self.snapshot())))

    def _pay_operations(self, funded, members, now):
        """Settle accepted siblings before releasing prior-checkpoint reserves to their first miner."""
        if not funded and not self.miner_fee_reserves:
            return {}
        charged = sum(funded.values())
        expiring = set(self.miner_fee_reserves)
        payouts = []

        def credit(tx, block_hash, miner, amount, reason):
            self.wallets[miner].receive(now, amount, "operations")
            self.book.pending -= amount
            self.book.circulating += amount
            payouts.append(dict(tx=tx, block=block_hash, miner=miner, amount=amount, reason=reason))

        for block in members:
            for tx in block["tx"]:
                if tx in funded:
                    total = funded.pop(tx)
                    remaining = total // 2
                    credit(tx, block["h"], block["root"], total - remaining, "first")
                    if remaining:
                        self.miner_fee_reserves[tx] = dict(amount=remaining, coord=block["coord"],
                                                           first_hash=block["h"], miner=block["root"])
                else:
                    reserve = self.miner_fee_reserves.get(tx)
                    if (reserve is not None and block["coord"] == reserve["coord"]
                            and block["h"] != reserve["first_hash"]):
                        credit(tx, block["h"], block["root"], reserve["amount"], "sibling")
                        del self.miner_fee_reserves[tx]
                        expiring.discard(tx)
        require(not funded, "funded operations fee without an accepted block")
        for tx in sorted(expiring):
            reserve = self.miner_fee_reserves.pop(tx)
            credit(tx, reserve["first_hash"], reserve["miner"], reserve["amount"], "release")
        return dict(operations_charged=charged, operations_payouts=payouts,
                    operations_reserved=sum(entry["amount"] for entry in self.miner_fee_reserves.values()))

    def _reward_block(self, miner, now):
        """Advance the existing mining schedule once for this authenticated producer."""
        b, cfg = self.book, self.cfg
        cycle, offset = divmod(b.height, cfg.block_cycle)
        normal = self.engine.normal_reward(cycle, offset, 1)
        am, ac = self.engine.activity_reward(offset, 1)
        b.normal -= normal
        b.activity -= am + ac
        b.circulating += normal + am
        b.pending += ac
        rm, rc = b.remint(now)
        producer = self.wallets[miner]
        producer.receive(now, normal, "normal_mining")
        producer.receive(now, am, "activity")
        producer.receive(now, rm, "remint", remint_is_income=True)
        if self.rewards:
            self.buffer = self.rewards.allocate(b, ac, rc, self.buffer)
            eligible, credited = self.rewards.details()
        else:
            participants = ({k: w for k, w in self.wallets.items() if k not in self.exited}
                            if self.exited else self.wallets)
            if not self.exited or any(w.created <= now for w in participants.values()):
                self.buffer, eligible, credited = allocate_rewards(b, participants, now, ac, rc, self.buffer)
            else:
                self.buffer += ac
                b.fee_carry += rc
                eligible, credited = [], []
        b.height += 1
        if b.height % cfg.block_cycle == 0:
            b.block_boundary(self.engine.schedule)
        return normal, am, ac, rm, rc, eligible, credited
