"""V1 funded representative-wallet engine for bounded research fixtures."""
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush

from demand import draw, requests
from economy import ATOMS, DAY, PERIOD, Economy, block_time, share
from wallet import Wallet, food_index, maintenance, transfer


@dataclass(frozen=True)
class Actors:
    seed: int = 0
    maximum_wallets: int = 32
    addresses_per_wallet: int = 1_000_000
    max_requests: int = 128
    distribution: str = "equal"
    settlement: str = "offset"
    discount_share_bps: int = 0
    operating_atoms: int = 0
    remint_is_income: bool = True
    calibrate_activity: bool = False

    def __post_init__(self):
        if not (2 <= self.maximum_wallets <= 1024 and self.addresses_per_wallet > 0
                and 1 <= self.max_requests <= 10000 and 0 <= self.discount_share_bps <= 10000
                and self.operating_atoms >= 0 and self.settlement in ("offset", "block", "claim")):
            raise ValueError("Invalid actor configuration")

    def population(self, addresses):
        return min(self.maximum_wallets, max(2, (addresses + self.addresses_per_wallet - 1)
                                            // self.addresses_per_wallet))


class Funded(Economy):
    def __init__(self, config, actors):
        super().__init__(config)
        self.actors = actors
        self.wallets = {}
        self.due = []
        self.unallocated = 0
        self.food_reference = None
        self.food_count = 0
        self.food_retained = 0
        self.previous_participants = ()

    def ensure_wallets(self, count, timestamp):
        for identifier in range(len(self.wallets), count):
            self.wallets[identifier] = Wallet(identifier, timestamp)
            if self.actors.settlement == "offset":
                heappush(self.due, (timestamp + PERIOD, identifier))

    def participants(self, day_index, day, population, volume):
        if not self.actors.calibrate_activity:
            return tuple(range(population)), None
        if not day.wallets or day.active is None:
            target = 0
        else:
            target = min(population, (day.active * population + day.wallets // 2) // day.wallets)
        count = max(2, target) if volume else target
        offset = draw(self.actors.seed, day_index, 0, "activity-cohort", population)
        return tuple((offset + index) % population for index in range(count)), target

    def verify(self):
        ledger = self.ledger
        renewable = ledger.verify(self.config.total_atoms)
        if (ledger.circulating < 0
                or sum(wallet.balance for wallet in self.wallets.values()) != ledger.circulating
                or any(wallet.balance < 0 or wallet.pending < 0 for wallet in self.wallets.values())
                or sum(wallet.pending for wallet in self.wallets.values()) + self.unallocated != ledger.pending):
            raise ArithmeticError("Funded stock or liability discrepancy")
        return renewable

    def settle(self, wallet, timestamp):
        amount = wallet.pending
        if amount:
            wallet.pending = 0
            wallet.paid_at = timestamp
            wallet.receive(timestamp, amount, "community")
            self.ledger.pending -= amount
            self.ledger.circulating += amount
            self.verify()
        return amount

    def pay_due(self, timestamp):
        paid = 0
        while self.due and self.due[0][0] <= timestamp:
            due_at, identifier = heappop(self.due)
            paid += self.settle(self.wallets[identifier], due_at)
            heappush(self.due, (due_at + PERIOD, identifier))
        return paid

    def block(self, day_index, timestamp, population, genesis=False):
        ledger, cfg = self.ledger, self.config
        height = ledger.height if genesis else ledger.height + 1
        cycle, offset = divmod(height, cfg.block_cycle)
        normal = self.normal_reward(cycle, offset, 1)
        activity_miner = share(ledger.activity_miner, offset, 1, cfg.block_cycle)
        activity_community = share(ledger.activity_community, offset, 1, cfg.block_cycle)
        ledger.normal -= normal
        ledger.activity -= activity_miner + activity_community
        ledger.circulating += normal + activity_miner
        ledger.pending += activity_community
        miner_fee, community_fee = ledger.remint(timestamp)
        miner = self.wallets[draw(self.actors.seed, day_index, height, "miner", population)]
        miner.receive(timestamp, normal, "normal_mining")
        miner.receive(timestamp, activity_miner, "activity")
        miner.receive(timestamp, miner_fee, "remint", self.actors.remint_is_income)
        self.unallocated += activity_community + community_fee
        eligible = [wallet for wallet in self.wallets.values() if wallet.eligible(timestamp)] if (
            self.unallocated or self.actors.settlement == "block"
        ) else []
        if eligible and self.unallocated:
            each, self.unallocated = divmod(self.unallocated, len(eligible))
            for wallet in eligible:
                wallet.pending += each
                wallet.earned += each
        self.verify()
        paid = sum(self.settle(wallet, timestamp) for wallet in eligible) if (
            self.actors.settlement == "block"
        ) else 0
        ledger.height = height
        closed = ledger.block_boundary(self.schedule) if (height + 1) % cfg.block_cycle == 0 else None
        return normal, activity_miner, activity_community, miner_fee, community_fee, paid, closed

    def advance(self, day_index, day, volume, origin, reports=None, price=None, cost=None, on_transfer=None):
        cfg, actors, ledger = self.config, self.actors, self.ledger
        start = day_index * DAY
        population = actors.population(day.wallets)
        existing = len(self.wallets)
        self.ensure_wallets(population, start)
        calendar_closed = None
        if day_index and day_index % 30 == 0:
            calendar_closed = ledger.calendar_boundary(start, cfg.miner_percent)
            self.food_reference, self.food_count, self.food_retained = food_index(
                reports or {}, self.food_reference
            )
        if cfg.normalization == "stock_ratio":
            volume = volume * cfg.total_atoms // (21_000_000 * ATOMS)
        participants, target = self.participants(day_index, day, population, volume)
        previous = set(self.previous_participants)
        active = set(participants)
        self.previous_participants = participants
        demand = iter(requests(actors.seed, day_index, day.tx, volume, max(2, len(participants)),
                               actors.max_requests, actors.distribution))
        next_request = next(demand, None)
        totals = dict.fromkeys(("normal", "activity_miner", "activity_community", "remint_miner",
                                "remint_community", "paid", "fulfilled", "unfulfilled",
                                "fulfilled_atoms", "unfulfilled_atoms", "fees", "operations"), 0)
        closed_cycles = []
        sequence = 0

        def block_at(timestamp, genesis=False):
            totals["paid"] += self.pay_due(timestamp)
            *row, closed = self.block(day_index, timestamp, population, genesis)
            for key, amount in zip(("normal", "activity_miner", "activity_community",
                                    "remint_miner", "remint_community", "paid"), row):
                totals[key] += amount
            if closed is not None:
                closed_cycles.append((ledger.height, *closed))

        if day_index == 0 and cfg.genesis == "normal_reward":
            block_at(start, genesis=True)
        for block_index in range(1, day.blocks + 2):
            end = start + (block_time(block_index, day.blocks, cfg.timing)
                           if block_index <= day.blocks else DAY)
            while next_request is not None and next_request.timestamp < end:
                event = next_request
                totals["paid"] += self.pay_due(event.timestamp)
                if actors.settlement == "claim":
                    totals["paid"] += self.settle(self.wallets[event.sender], event.timestamp)
                bps = 25 if event.fee_selector < actors.discount_share_bps else cfg.fee_bps
                result = transfer(self.wallets, participants[event.sender], participants[event.recipient], 0,
                                  event.timestamp, event.amount, bps, actors.operating_atoms)
                key = "fulfilled" if result.fulfilled else "unfulfilled"
                totals[key] += event.historical_count_weight
                totals[key + "_atoms"] += event.amount
                if result.fulfilled:
                    ledger.circulating -= result.commission
                    ledger.calendar_fee += result.commission
                    ledger.block_fee += result.commission
                    totals["fees"] += result.commission
                    totals["operations"] += result.operations
                self.verify()
                if on_transfer is not None:
                    on_transfer(sequence, result, event.historical_count_weight)
                sequence += 1
                next_request = next(demand, None)
            if block_index <= day.blocks:
                block_at(end)
        totals["paid"] += self.pay_due(start + DAY - 1)
        for wallet in self.wallets.values():
            wallet.reference.expire(start + DAY - 1)
        balances = sorted(w.balance for w in self.wallets.values())
        wallet_count = len(balances)
        total = ledger.circulating
        gini_numerator = sum((2 * i - wallet_count + 1) * value for i, value in enumerate(balances))
        return dict(time=day.time.isoformat(), height=ledger.height, origin=origin,
                    demand_atoms=volume, historical_tx=day.tx,
                    renewable=self.verify(), pending=ledger.pending, circulating=total,
                    normal_remaining=ledger.normal, activity_remaining=ledger.activity,
                    wallets=wallet_count, modeled_participants=len(participants),
                    modeled_population=population, participant_target=target,
                    btc_addresses_with_balance=day.wallets, btc_active_addresses=day.active,
                    addresses_per_modeled_wallet=None if not day.wallets else str(Fraction(day.wallets, population)),
                    new_wallets=wallet_count - existing, inactive_wallets=wallet_count - len(active),
                    retained_participants=len(active & previous),
                    returning_participants=sum(i < existing for i in active - previous),
                    departed_participants=len(previous - active),
                    eligible=sum(w.eligible(start + DAY - 1) for w in self.wallets.values()),
                    gini=None if not total else str(Fraction(gini_numerator, wallet_count * total)),
                    velocity=None if not total else str(Fraction(totals["fulfilled_atoms"], total)),
                    food_index=None if self.food_reference is None else str(self.food_reference),
                    food_count=self.food_count, food_retained=self.food_retained,
                    maintenance=maintenance(totals["normal"] + totals["activity_miner"]
                                            + totals["remint_miner"] + totals["operations"], price, cost),
                    calendar_closed=calendar_closed, block_closed=closed_cycles, **totals)
