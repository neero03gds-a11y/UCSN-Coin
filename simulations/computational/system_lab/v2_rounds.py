"""Authenticated S05 ballots and the complete split certificate for a rotating runoff."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from model import require
from h3_wallet_replica import digest, encode

VERSION = "ucsn-s05-r2_v2-1"
DOMAIN = "UCSN-S05-checkpoint-ballot-v2"


def signature(key, message):
    return key.sign(encode(message)).hex()


def verify(member, message, value):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(member)).verify(bytes.fromhex(value), encode(message))
    except InvalidSignature:
        raise ValueError("invalid signature") from None


def message(network, vote):
    parts = [DOMAIN, network, vote["round"], vote["height"], vote["prev"], vote["producer"], vote["root"]]
    if vote["round"] == 2:
        parts.append(digest(vote["split"]))
    return parts


def ballot(key, member, network, body, split=None):
    vote = dict(member=member, height=body["height"], prev=body["prev"], root=digest(body),
                producer=body["input"]["miner"], round=1 if split is None else 2)
    if split is None:
        # Keep the existing root signature readable by first-round-only nodes.
        vote["signature"] = signature(key, [VERSION, "vote", network, vote["root"]])
        vote["context_signature"] = signature(key, message(network, vote))
    else:
        vote["split"] = split
        vote["signature"] = signature(key, message(network, vote))
    return vote


def check_fields(vote, number, roster):
    fields = {"member", "height", "prev", "producer", "root", "round", "signature"}
    fields.add("split" if number == 2 else "context_signature")
    require(set(vote) == fields and vote["member"] in roster and type(vote["round"]) is int
            and vote["round"] == number and type(vote["height"]) is int and vote["height"] > 0
            and type(vote["producer"]) is int and 0 <= vote["producer"] < 3, "invalid ballot fields")
    lengths = {"root": 64, "prev": 64, "signature": 128}
    if number == 1:
        lengths["context_signature"] = 128
    for field, length in lengths.items():
        value = vote[field]
        require(type(value) is str and len(value) == length and bytes.fromhex(value).hex() == value,
                "noncanonical ballot encoding")


def verify_ballot(vote, network):
    member = vote["member"]
    if vote["round"] == 1:
        verify(member, [VERSION, "vote", network, vote["root"]], vote["signature"])
        verify(member, message(network, vote), vote["context_signature"])
    else:
        verify(member, message(network, vote), vote["signature"])


def winner(split, roster, network, height, prev):
    require(isinstance(split, list) and len(split) == 3, "three first ballots required")
    # The wire certificate has one canonical order, independent of delivery order.
    for member, vote in zip(roster, split, strict=True):
        check_fields(vote, 1, roster)
        require(vote["member"] == member and (vote["height"], vote["prev"]) == (height, prev),
                "split members or checkpoint context disagree")
        verify_ballot(vote, network)
    require(len({v["root"] for v in split}) == 3 and {v["producer"] for v in split} == {0, 1, 2},
            "expected three distinct candidates from three producers")
    slot = (height - 1) % 3
    return next(v["root"] for v in split if v["producer"] == slot)


def check(vote, roster, network, root, body):
    number = vote["round"]
    require(number in (1, 2), "unknown vote round")
    check_fields(vote, number, roster)
    require(vote["root"] == root, "wrong ballot root")
    if body is not None:
        require((vote["height"], vote["prev"], vote["producer"]) ==
                (body["height"], body["prev"], body["input"]["miner"]), "ballot context mismatch")
    if number == 2:
        require(root == winner(vote["split"], roster, network, vote["height"], vote["prev"])
                and vote["producer"] == (vote["height"] - 1) % 3, "wrong runoff winner")
    verify_ballot(vote, network)
