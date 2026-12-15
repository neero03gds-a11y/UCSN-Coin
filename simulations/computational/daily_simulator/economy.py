"""Deterministic R1 aggregate ledger for M01 and M06–M09."""
from dataclasses import dataclass, field
from fractions import Fraction

from history import ATOMS

MINER_PERCENT = 33
DAY = 86400
PERIOD = 30 * DAY


def block_time(n, count, timing):
    denominator = count if timing == "end_aligned" else count + 1
    return (n * DAY - 1) // denominator


def fee(amount, bps):
    if amount < 0 or not 0 <= bps <= 10_000:
        raise ValueError("Invalid fee inputs")
    return amount * bps // 10_000


def growth(current, previous):
    # Positive movement is required even with a zero reference. Avoid floats.
    return previous is not None and current > previous and 10 * current >= 11 * previous


def reward_split(total):
    miner = total * MINER_PERCENT // 100
    return miner, total - miner


def steps(total, ratio, count):
    weights = [ratio ** index for index in range(count)]
    units = [int(total * weight / sum(weights)) for weight in weights]
    units[-1] += total - sum(units)
    return units


def share(budget, start, count, width):
    return budget * (start + count) // width - budget * start // width


@dataclass(frozen=True)
class Config:
    name: str
    normal_percent: int = 70
    miner_percent: int = MINER_PERCENT
    fee_bps: int = 50
    gap_factor: str = "1"
    activity_ratio: str = "1.33"
    activity_steps: int = 8
    block_cycle: int = 210_000
    total_atoms: int = 30_000_000 * ATOMS
    genesis: str = "clock_only"
    timing: str = "interior"
    normalization: str = "nominal"

    def __post_init__(self):
        if not (self.name and 0 <= self.normal_percent <= 100
                and self.miner_percent == MINER_PERCENT and 0 <= self.fee_bps <= 10_000
                and 1 <= self.activity_steps <= 64 and self.block_cycle > 0
                and self.total_atoms > 0 and Fraction(self.gap_factor) > 0
                and Fraction(self.activity_ratio) > 0
                and self.genesis in ("clock_only", "normal_reward")
                and self.timing in ("interior", "end_aligned")
                and self.normalization in ("nominal", "stock_ratio")):
            raise ValueError(f"Invalid scenario: {self.name}")


@dataclass
class Batch:
    start: int
    miner: int
    community: int
    opening: bool = False
    miner_taken: int = 0
    community_taken: int = 0

    def remint(self, timestamp):
        elapsed = max(0, min(PERIOD, timestamp - self.start))
        miner = self.miner * elapsed // PERIOD
        community = self.community * elapsed // PERIOD
        delta = (miner - self.miner_taken, community - self.community_taken)
        self.miner_taken, self.community_taken = miner, community
        return delta


@dataclass
class Ledger:
    normal: int
    activity: int
    circulating: int = 0
    pending: int = 0
    calendar_fee: int = 0
    calendar_previous: int | None = None
    block_fee: int = 0
    block_previous: int | None = None
    height: int = 0
    next_step: int = 0
    activity_miner: int = 0
    activity_community: int = 0
    opening_remint: int = 0
    opening_activity_cursor: int = 0
    opening_fee_cursor: int = 0
    batches: list[Batch] = field(default_factory=list)

    @classmethod
    def open(cls, config):
        normal = config.total_atoms * config.normal_percent // 100
        return cls(normal, config.total_atoms - normal)

    def verify(self, cap):
        renewable = self.calendar_fee + sum(b.miner + b.community - b.miner_taken
                                             - b.community_taken for b in self.batches)
        categories = (self.normal, self.activity, self.circulating, self.pending, renewable)
        if sum(categories) != cap or min(categories[:2] + categories[3:]) < 0:
            raise ArithmeticError("R1 allocation identity violated")
        return renewable

    def calendar_boundary(self, timestamp):
        total = self.calendar_fee
        first = self.calendar_previous is None
        miner, community = (reward_split(total) if first or growth(total, self.calendar_previous)
                            else (total, 0))
        self.batches.append(Batch(timestamp, miner, community, opening=first))
        self.calendar_previous, self.calendar_fee = total, 0
        return total, miner, total - miner

    def block_boundary(self, schedule):
        grew = growth(self.block_fee, self.block_previous)
        closed = self.block_fee
        self.block_previous, self.block_fee = closed, 0
        # M09 keeps the existing stage count. Split the whole successful
        # cycle once, including a final singleton, without reusing any stage.
        remaining = len(schedule) - self.next_step
        count = min(remaining, int(not self.normal) + int(grew))
        budget = sum(schedule[self.next_step:self.next_step + count])
        self.next_step += count
        self.activity_miner, self.activity_community = (reward_split(budget) if grew
                                                       else (budget, 0))
        return closed, grew

    def remint(self, timestamp):
        miner = community = 0
        self.opening_remint = 0
        for batch in self.batches:
            first, second = batch.remint(timestamp)
            if batch.opening:
                self.opening_remint += second
            miner += first
            community += second
        self.batches = [batch for batch in self.batches if timestamp < batch.start + PERIOD]
        self.circulating += miner
        self.pending += community
        return miner, community


class Economy:
    def __init__(self, config, ledger=None):
        self.config = config
        self.initial_normal = config.total_atoms * config.normal_percent // 100
        self.schedule = steps(config.total_atoms - self.initial_normal,
                              Fraction(config.activity_ratio), config.activity_steps)
        self.ledger = ledger or Ledger.open(config)
        if ledger is None:
            # Reserve A1 once. Its block-by-block release debits the finite pot.
            self.ledger.activity_miner, self.ledger.activity_community = reward_split(self.schedule[0])
            self.ledger.next_step = 1

    def activity_reward(self, offset, blocks):
        ledger, cfg = self.ledger, self.config
        width = cfg.block_cycle
        if ledger.block_previous is None and cfg.genesis == "clock_only" and width > 1:
            # Height zero is not mined in this historical replay mode.
            offset -= 1
            width -= 1
        return (share(ledger.activity_miner, offset, blocks, width),
                share(ledger.activity_community, offset, blocks, width))

    def normal_reward(self, cycle, offset, blocks):
        remaining = self.ledger.normal
        width = self.config.block_cycle
        rate = self.initial_normal // (2 * width) >> cycle
        if rate:
            return min(remaining, blocks * rate)
        # Exact terminal residue spread over the first zero-rate cycle.
        first_zero = (self.initial_normal // (2 * width)).bit_length()
        if cycle != first_zero:
            return 0
        residue = self.initial_normal - sum(
            width * (self.initial_normal // (2 * width) >> epoch)
            for epoch in range(first_zero)
        )
        if self.config.genesis == "clock_only":
            residue += self.initial_normal // (2 * width)
        return min(remaining, share(residue, offset, blocks, width))

    def advance(self, day_index, day, volume, origin):
        cfg, ledger = self.config, self.ledger
        boundary = ledger.calendar_boundary(day_index * DAY) if (
            day_index and day_index % 30 == 0) else None
        if cfg.normalization == "stock_ratio":
            volume = volume * cfg.total_atoms // (21_000_000 * ATOMS)
        collected = fee(volume, cfg.fee_bps)
        ledger.circulating -= collected
        ledger.calendar_fee += collected
        remaining = day.blocks
        processed = normal = activity_miner = activity_community = 0
        closed = []
        genesis = int(day_index == 0 and cfg.genesis == "normal_reward")
        # Genesis policy may mint at height zero; the four BTC halvings use height,
        # so the first post-genesis cycle contains heights 1 through width-1.
        if genesis:
            normal += self.normal_reward(0, 0, 1)
            activity_miner, activity_community = self.activity_reward(0, 1)
            ledger.activity -= activity_miner + activity_community
            if cfg.block_cycle == 1:
                ledger.block_boundary(self.schedule)
        while remaining:
            height = ledger.height + 1
            cycle, offset = divmod(height, cfg.block_cycle)
            count = min(remaining, cfg.block_cycle - offset)
            segment_fee = share(collected, processed, count, day.blocks)
            ledger.block_fee += segment_fee
            subsidy = self.normal_reward(cycle, offset, count)
            if processed == 0:
                subsidy = min(subsidy, ledger.normal - normal)
            normal += subsidy
            ledger.normal -= normal if processed == 0 else subsidy
            miner, community = self.activity_reward(offset, count)
            activity_miner += miner
            activity_community += community
            ledger.activity -= miner + community
            processed += count
            remaining -= count
            ledger.height += count
            if (ledger.height + 1) % cfg.block_cycle == 0:
                closing, grew = ledger.block_boundary(self.schedule)
                closed.append(dict(cycle=cycle + 1, height=ledger.height, fees=closing,
                                   growth=grew, next_step=ledger.next_step))
        if not day.blocks:
            ledger.normal -= normal
            ledger.block_fee += collected
        ledger.circulating += normal + activity_miner
        ledger.pending += activity_community
        miner, community = ledger.remint(day_index * DAY + block_time(
            day.blocks, day.blocks, cfg.timing)) if day.blocks else (0, 0)
        renewable = ledger.verify(cfg.total_atoms)
        return dict(time=day.time.isoformat(), blocks=day.blocks, height=ledger.height,
                    demand_tx=day.tx, demand_atoms=volume, volume_origin=origin,
                    fee_atoms=collected, normal_issued=normal,
                    activity_miner=activity_miner, activity_community=activity_community,
                    remined_miner=miner, remined_community=community,
                    circulating_atoms=ledger.circulating, pending_atoms=ledger.pending,
                    renewable_atoms=renewable, normal_remaining=ledger.normal,
                    activity_remaining=ledger.activity, calendar_closed=boundary,
                    block_closed=closed)
