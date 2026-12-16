"""Genesis-bound data messages for the UCSN research networks (W03.12)."""
import argparse
import hmac
import json
from pathlib import Path

from model import HERE, require, uint
from adaptive_sim import initial_blocks
from h3_wallet_replica import digest, encode, decode
from h3_l2_replica import wire_sign

NETWORK = "ucsn-system-lab"
VARIANTS = ("r2_v1", "r2_v2", "dag2")
TYPES = ("profile", "data_vote", "trust_vote")


def work_profile(scenario, variant=None):
    if "work_profile" not in scenario:
        return None
    # Keep the optional research module out of historical runs.
    import sys
    root = str(HERE.parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)
    from experiments.mining import auxpow, q17_work
    from experiments.mining import q15_v2_work
    from experiments.mining import q15_active48
    if scenario["work_profile"] == q15_active48.PROFILE:
        require(variant == "r2_v2" and __debug__, "48-block multi-work requires the v2 lab")
        return q15_active48
    if scenario["work_profile"] == q15_v2_work.PROFILE:
        require(variant == "r2_v2" and __debug__, "Q15 multi requires the v2 lab")
        return q15_v2_work
    if scenario["work_profile"] == q17_work.PROFILE:
        require(variant == "r2_v2" and __debug__, "Q17 requires the v2 lab")
        return q17_work
    require(scenario["work_profile"] == auxpow.PROFILE and __debug__, "unsupported work profile")
    return auxpow


def identity(scenario, variant):
    require(variant in VARIANTS, "unknown lab network variant")
    # Bind the actual bootstrap blocks and opening parameters, never later workload.
    bootstrap = initial_blocks("dag2" if variant == "dag2" else "3D")
    fields = ["UCSN-genesis-manifest-v1", NETWORK, variant, [b.h.hex() for b in bootstrap],
              scenario["opening"], scenario["policy"]]
    unit = scenario.get("time_unit", "s")
    require(unit in ("s", "ms"), "unknown clock unit")
    if unit == "ms":
        fields.append(dict(time_unit=unit, tie_break="epoch/order"))
    profile = work_profile(scenario, variant)
    if profile:
        fields.append(dict(work_profile=profile.PROFILE, target=profile.TARGET, chain=profile.CHAIN))
    if profile and hasattr(profile, "PARAMETERS"):
        fields.append(profile.PARAMETERS)
    genesis = digest(fields)
    return dict(network=NETWORK, version=1, variant=variant, genesis=genesis,
                system_address="ucsn-sys-v1-" + digest(["UCSN-system-address-v1", NETWORK, variant, genesis]))


def join(local, advertised):
    require(encode(local) == encode(advertised), "foreign network or invalid genesis system address")
    return local["system_address"]


def sign_message(address, keys, kind, source, subject, sequence, value):
    body = dict(version=1, destination=address, kind=kind, source=source, subject=subject,
                sequence=sequence, value=value, fee=dict(payer=source, unit="lab-encoded-bytes"))
    return dict(body, signature=wire_sign(keys, source, ["UCSN-system-message-v1", body]))


class SystemState:
    def __init__(self, address, owners):
        self.address, self.owners = address, owners
        self.entries = {}
        self.publisher_bytes = {}

    def apply(self, messages):
        """Apply a proposed checkpoint in deterministic stream and revision order."""
        require(type(messages) is list, "system messages must be a list")
        validated = []
        for message in messages:
            require(type(message) is dict and set(message) == {"version", "destination", "kind", "source",
                    "subject", "sequence", "value", "fee", "signature"}, "bad system envelope")
            src, target, version = message["source"], message["subject"], message["sequence"]
            kind, value = message["kind"], message["value"]
            require(message["destination"] == self.address and type(message["version"]) is int
                    and message["version"] == 1 and kind in TYPES, "wrong system address, type or version")
            require(uint(src) and src in self.owners and uint(target) and target in self.owners
                    and uint(version) and version > 0, "unknown actor or malformed revision")
            require(encode(message["fee"]) == encode(dict(payer=src, unit="lab-encoded-bytes")),
                    "publisher cost mismatch")
            if kind == "profile":
                require(src == target and type(value) is str and 0 < len(value.encode()) <= 1024,
                        "invalid public profile")
            else:
                require(src != target and type(value) is bool, "invalid independent vote")
            body = {k: v for k, v in message.items() if k != "signature"}
            expected = wire_sign(self.owners, src, ["UCSN-system-message-v1", body])
            require(type(message["signature"]) is str and message["signature"].isascii()
                    and hmac.compare_digest(message["signature"], expected), "invalid system signature")
            validated.append((f"{kind}/{target}/{src}", version, message))
        entries = self.entries.copy()
        costs = self.publisher_bytes.copy()
        for key, revision, message in sorted(validated, key=lambda item: item[:2]):
            last = entries.get(key)
            require(revision == (last["sequence"] + 1 if last else 1), "system replay, conflict or gap")
            entries[key] = message
            publisher = str(message["source"])
            costs[publisher] = costs.get(publisher, 0) + len(encode(message))
        self.entries, self.publisher_bytes = entries, costs
        return digest([self.address, self.entries, self.publisher_bytes])


def verify_graph_data(peer, block_id, packet, address, owners):
    """Recover the preceding publication streams from this block peer's local bytes."""
    if type(block_id) is not int or type(packet) is not dict or set(packet) != {"address", "messages", "state"}:
        return False
    if packet["address"] != address:
        return False
    state = SystemState(address, owners)
    for k in range(peer.initial, block_id):
        raw = peer.raw(k)
        if raw is None:
            return None
        previous = decode(raw).get("system")
        if previous is not None:
            if state.apply(previous["messages"]) != previous["state"]:
                return False
    return state.apply(packet["messages"]) == packet["state"]


def block_messages(block, variant):
    by_variant = block["system_messages"]
    require(type(by_variant) is dict and set(by_variant) <= set(VARIANTS)
            and variant in by_variant, "missing or unknown system-message network")
    messages = by_variant[variant]
    require(type(messages) is list and messages, "expected non-empty system messages")
    return messages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, default=HERE / "scenario.json")
    parser.add_argument("--variant", choices=VARIANTS, required=True)
    parser.add_argument("--peer", type=Path, help="check a peer announcement against local genesis")
    args = parser.parse_args()
    network = identity(json.loads(args.scenario.read_text()), args.variant)
    if args.peer:
        join(network, json.loads(args.peer.read_text()))
    print(json.dumps(network, sort_keys=True))


if __name__ == "__main__":
    main()
