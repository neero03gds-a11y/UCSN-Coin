"""Externally signed transfers for the standalone, three-voter S05 development network."""
from contextlib import ExitStack
from pathlib import Path
import tempfile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import v2_settlement as settlement
from model import fee, require, uint
from network import Protocol, decode, encode
from continuation import restore_producer
from checkpoint import CheckpointReplay
from system_address import identity, work_profile
from h3_wallet_replica import digest

DOMAIN = "UCSN-S05-external-payment-v1"
FIELDS = {"network", "prev", "height", "producer", "source", "destination", "amount", "bps", "ops", "nonce"}
PROFILE = "q15-active48-v2-lab-v1"
EXIT_COMMISSION = "sender-participation-v1"
RECEIVER_REQUESTS = "until-held-v2"
Q18 = "q18-same-checkpoint-v1"
Q18_LATE = "q18-next-checkpoint-v1"
SHARED_LEVY = "gross-half-50bps-v1"
WALLET_ECONOMY = "m02-m03-proof-v1"


def check_policy(policy, scenario):
    require(isinstance(policy, dict) and {"owners", "ops"} <= set(policy) <= {"owners", "ops", "settlement", "community", "profile_rates", "exit_commission", "wallet_economy", "shared_levy", "q18", "q18_late", "receiver_requests"}
            and policy.get("settlement", settlement.LEGACY) in (settlement.LEGACY, settlement.NATIVE)
            and uint(policy["ops"]) and policy["ops"] < 2**64, "invalid payment policy")
    if "receiver_requests" in policy:
        require(policy.get("settlement") == settlement.NATIVE and policy["receiver_requests"] == RECEIVER_REQUESTS,
                "invalid receiver request policy")
    if "q18_late" in policy:
        require(policy.get("q18") == Q18 and policy["q18_late"] == Q18_LATE, "invalid late Q18 policy")
    if "q18" in policy:
        require(policy.get("settlement") == settlement.NATIVE and policy["q18"] == Q18, "invalid Q18 policy")
    if "shared_levy" in policy:
        require(policy.get("settlement") == settlement.NATIVE and policy.get("wallet_economy") == WALLET_ECONOMY
                and policy["shared_levy"] == SHARED_LEVY, "invalid shared levy configuration")
    if "wallet_economy" in policy:
        require(policy.get("community") == "ws06-v2" and policy["wallet_economy"] == WALLET_ECONOMY,
                "invalid wallet economy policy")
    if "exit_commission" in policy:
        require(policy.get("community") == "ws06-v2" and policy["exit_commission"] in (EXIT_COMMISSION, "legacy"),
                "invalid exit commission policy")
    if policy.get("community") == "ws06-v2":
        rates = policy.get("profile_rates")
        require(type(rates) is list and 0 < len(rates) <= 256, "missing profile tariff")
        last = 0
        for row in rates:
            require(type(row) is list and len(row) == 2 and all(uint(n) for n in row)
                    and last < row[0] < 2**53 and 0 < row[1] <= 10**9, "invalid profile tariff")
            last = row[0]
        require(rates[0][0] == 1, "profile tariff must start at height one")
    else:
        require("profile_rates" not in policy, "tariff requires ws06-v2")
    if "community" in policy:
        require(policy["community"] in ("ws06-v1", "ws06-v2") and policy.get("settlement") == settlement.NATIVE
                and len(set(policy["owners"])) == len(policy["owners"]), "invalid WS06 network policy")
    keys = policy["owners"]
    require(isinstance(keys, list) and len(keys) == len(scenario["opening"]), "one public key per account required")
    for key in keys:
        require(isinstance(key, str) and len(key) == 64 and bytes.fromhex(key).hex() == key, "invalid owner key")
    require(scenario.get("work_profile") == PROFILE, "active48 work profile required for direct payments")


def terms(intent):
    tx = 3 * intent["height"] + intent["producer"]
    order = dict(tx=tx, source=intent["source"], destination=intent["destination"], amount=intent["amount"],
                bps=intent["bps"], fee=fee(intent["amount"], intent["bps"]), ops=intent["ops"])
    if intent.get("levy_split") == SHARED_LEVY:
        require(intent["bps"] == 50, "shared levy requires 50 bps")
        order["recipient_fee"] = order["fee"] - order["fee"] // 2
    return order


class Owner:
    def __init__(self, public_key, network, policy, account):
        self.key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key))
        self.network, self.policy, self.account = network, policy, account

    def check(self, witness):
        require(type(witness) is dict and "intent" in witness, "invalid signed payment")
        i = witness["intent"]
        require(type(i) is dict and i.get("network") == self.network, "wrong payment domain")
        shared = "levy_split" in i
        required = {"intent", "sig", "recipient_sig"} if shared else {"intent", "sig"}
        require(set(witness) == required, "missing or unexpected payment approval")
        if shared:
            require(self.policy.get("shared_levy") == SHARED_LEVY == i["levy_split"] and i["bps"] == 50,
                    "shared levy disabled or invalid terms")
        shape = FIELDS | ({"levy_split"} if shared else set())
        if "receiver_request" in i:
            require(not shared and self.policy.get("receiver_requests") == RECEIVER_REQUESTS
                    and i["receiver_request"] == i["nonce"], "invalid receiver request")
            shape.add("receiver_request")
        keyed = set(i) == shape | {"source_key", "destination_key"}
        require((not shared and set(i) == FIELDS) or (keyed and self.policy.get("settlement") == settlement.NATIVE),
                "invalid signed payment fields")
        require(all(uint(i[k]) for k in ("height", "producer", "source", "destination", "amount", "bps", "ops"))
                and 0 < i["height"] < 2**60 and i["producer"] < 3 and i["source"] == self.account
                and i["destination"] < len(self.policy["owners"]) and i["source"] != i["destination"]
                and 0 < i["amount"] < 2**64 and i["ops"] == self.policy["ops"]
                and (50 <= i["bps"] <= 10000 or (i["bps"] == 25 and self.policy.get("wallet_economy") == WALLET_ECONOMY)
                     or (i["bps"] == 0 and self.policy.get("exit_commission") == EXIT_COMMISSION)),
                "invalid signed payment terms")
        if keyed:
            owners = self.policy["owners"]
            require(i["source_key"] == owners[i["source"]] and i["destination_key"] == owners[i["destination"]],
                    "payment key does not match registered account")
        for field, length in (("nonce", 32), ("prev", 64)):
            value = i[field]
            require(type(value) is str and len(value) == length and bytes.fromhex(value).hex() == value,
                    "invalid payment identifier")
        try:
            self.key.verify(bytes.fromhex(witness["sig"]), encode([DOMAIN, i]))
            if shared:
                recipient = Ed25519PublicKey.from_public_bytes(bytes.fromhex(i["destination_key"]))
                recipient.verify(bytes.fromhex(witness["recipient_sig"]), encode([SHARED_LEVY, "recipient", i]))
        except InvalidSignature:
            raise ValueError("invalid owner signature") from None
        return terms(i)

    def verify_request(self, request, witness):
        try:
            return self.check(witness) == request
        except (ValueError, KeyError, TypeError):
            return False


def next_tick(last, unit):
    # S05 lab clock uses the Q17 target interval, expressed in the configured unit.
    from experiments.mining.q17_work import INTERVAL_MS
    return max(last, 0) + (INTERVAL_MS if unit == "ms" else INTERVAL_MS // 1000)


def block_input(witness, last, unit):
    i = witness["intent"]
    r = terms(i)
    tick = next_tick(last, unit)
    return dict(miner=i["producer"], clock=[tick] * 3, work_mode="aux", external_payment=witness,
                payments=[[r[k] for k in ("tx", "source", "destination", "amount", "bps", "ops")]])


def build(scenario, owners, rows, witness):
    """Build one fresh mined candidate from the committed local graph, without invoking the lab runner."""
    height = len(rows) + 1
    manifest = identity(scenario, "r2_v2")
    profile = work_profile(scenario, "r2_v2")
    with tempfile.TemporaryDirectory() as work, ExitStack() as stack:
        path = Path(work)
        replay = CheckpointReplay(scenario, "r2_v2", ":memory:", stack, owners=owners)
        bodies = []
        for h, root, raw in rows:
            body = decode(raw)["body"]
            replay.check_parent(h, body["prev"])
            replay.derive(h, body["payload"], [], body["batch"], body["rejected"], block=body["input"])
            require(replay.prev == root, "local producer history mismatch")
            bodies.append(body)
        block = block_input(witness, replay.engine.last, replay.engine.unit)
        protocol = Protocol(stack, path, "r2_v2", height, False, len(owners), owners=owners)
        for peer in protocol.blocks.peers:
            peer.work_rules = profile.Rules(manifest, encode)
        if bodies:
            restore_producer(protocol, replay, bodies, path)
        protocol.time_unit = replay.engine.unit
        times = protocol.synchronize(height, replay.engine.last, block["clock"])
        requests = replay.engine.requests(block, replay.engine.seconds(times[0]))
        tx, = requests
        certs = protocol.agree(height, requests, witnesses={tx: witness})
        outcomes, rejected, _ = protocol.settle(height, replay.engine.balances(), certs)
        require(outcomes == {tx: True} and not rejected, "payment could not settle")
        protocol.blocks.work_mode = block["work_mode"]
        payload = protocol.publish(block["miner"], outcomes)
        return replay.derive(height, payload, [], certs[0], {}, block=block)


def receipt(body, status):
    witness = body["input"]["external_payment"]
    r = terms(witness["intent"])
    result = dict(status=status, payment=digest([DOMAIN, witness["intent"]]), height=body["height"],
                checkpoint=digest(body), block=body["payload"]["h"], amount=r["amount"], commission=r["fee"],
                operations=r["ops"], debit=settlement.debit_amount(r))
    if "recipient_fee" in r:
        result.update(sender_levy=r["fee"] - r["recipient_fee"], recipient_levy=r["recipient_fee"],
                      credit=settlement.credit_amount(r))
    return result
