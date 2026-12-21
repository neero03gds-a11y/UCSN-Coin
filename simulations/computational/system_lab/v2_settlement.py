"""Ordered S05 voter attestations for a single selected external payment."""
from h3_wallet_replica import digest
from model import require
from v2_rounds import signature, verify

LEGACY = "network-v1"
NATIVE = "network-v2"
PROFILE = NATIVE
DOMAIN = "UCSN-S05-network-settlement-v1"
PHASES = ("hold", "debit", "credit")


def credit_amount(order):
    return order["amount"] - order.get("recipient_fee", 0)


def debit_amount(order):
    return credit_amount(order) + order["fee"] + order["ops"]


def statements(network, body, root):
    if body.get("profile") == NATIVE:
        # The proposal contains proposed terms only. Each statement commits to the actual
        # operation and its predecessor, independently of which two voters signed it.
        order = body["payload"]["payment"]
        total = debit_amount(order)
        commands = {"hold": [order["source"], total], "debit": [order["source"], total],
                    "credit": [order["destination"], credit_amount(order)]}
    else:
        proof, = body["payload"]["proofs"]
        commands = {phase: proof[phase]["command"] for phase in PHASES}
    previous = digest(body["input"]["external_payment"])
    result = {}
    for phase in PHASES:
        message = [DOMAIN, network, body["height"], body["prev"], root, phase, previous, commands[phase]]
        result[phase] = message
        previous = digest(message)
    return result


def checked(evidence, messages, voters):
    require(isinstance(evidence, dict) and set(evidence) <= set(PHASES), "invalid settlement evidence")
    eligible = True
    for phase in PHASES:
        votes = evidence.get(phase, {})
        require(isinstance(votes, dict) and set(votes) <= set(voters), "unknown settlement voter")
        require(eligible or not votes, "missing preceding settlement quorum")
        for member, sig in votes.items():
            verify(member, messages[phase], sig)
        eligible = len(votes) >= 2
    return eligible


def merge(saved, incoming):
    return {p: {**saved.get(p, {}), **incoming.get(p, {})} for p in PHASES}


def attest_next(evidence, messages, member, key):
    for phase in PHASES:
        votes = evidence[phase]
        if len(votes) < 2:
            if member not in votes:
                votes[member] = signature(key, messages[phase])
            break
