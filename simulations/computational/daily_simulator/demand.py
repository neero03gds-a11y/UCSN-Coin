"""Common deterministic representative transaction requests."""
from dataclasses import dataclass
from hashlib import sha256

from economy import DAY, share


@dataclass(frozen=True)
class Request:
    timestamp: int
    sender: int
    recipient: int
    amount: int
    fee_selector: int
    historical_count_weight: int


def draw(seed, day, index, domain, bound):
    payload = f"{seed}:{day}:{index}:{domain}".encode("ascii")
    return int.from_bytes(sha256(payload).digest()[:8], "big") % bound


def requests(seed, day, count, volume, population, maximum, distribution="equal"):
    if (min(day, count, volume) < 0 or population < 2 or maximum < 1
            or distribution not in ("equal", "skewed")):
        raise ValueError("Invalid common-demand configuration")
    if volume == 0:
        return
    if count == 0:
        raise ValueError("Positive demand with no transaction count")
    size = min(count, volume, maximum)
    weights = ([1] * size if distribution == "equal" else [
        1 + draw(seed, day, index, "weight", 100) ** 2 for index in range(size)
    ])
    width = sum(weights)
    offset = 0
    for index, weight in enumerate(weights):
        sender = draw(seed, day, index, "sender", population)
        recipient = draw(seed, day, index, "recipient", population - 1)
        if recipient >= sender:
            recipient += 1
        yield Request(
            day * DAY + (index + 1) * DAY // (size + 1),
            sender, recipient, 1 + share(volume - size, offset, weight, width),
            draw(seed, day, index, "fee", 10_000), share(count, index, 1, size),
        )
        offset += weight
