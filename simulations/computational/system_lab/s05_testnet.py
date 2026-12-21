"""Build the closed three-voter S05 test configuration and compare signed node results."""
import argparse
import asyncio
import json
from pathlib import Path

import v2_node as node

HERE = Path(__file__).resolve().parent


def configure(args):
    voters = sorted(args.voters)
    owners = [*voters, args.anna, args.bela]
    for key in owners:
        if len(key) != 64 or bytes.fromhex(key).hex() != key:
            raise ValueError("use a 32-byte lowercase hex public key")
    if len(set(owners)) != 5:
        raise ValueError("five distinct public keys required")
    scenario = json.loads((HERE / "scenario.json").read_text())
    del scenario["blocks"]
    scenario["work_profile"] = node.payment.PROFILE
    scenario["opening"][3:] = [[0, 5000000], [0, 0]]
    policy = dict(owners=owners, ops=5, settlement=node.settlement.NATIVE,
                  community="ws06-v2", profile_rates=[[1, 17]], exit_commission=node.payment.EXIT_COMMISSION)
    if args.receiver_requests:
        policy["receiver_requests"] = node.payment.RECEIVER_REQUESTS
    if getattr(args, "wallet_economy", False):
        policy["wallet_economy"] = node.payment.WALLET_ECONOMY
    if getattr(args, "shared_levy", False):
        policy["wallet_economy"] = node.payment.WALLET_ECONOMY
        policy["shared_levy"] = node.payment.SHARED_LEVY
    if getattr(args, "q18_late", False):
        policy["q18_late"] = node.payment.Q18_LATE
    if getattr(args, "q18_siblings", False) or "q18_late" in policy:
        policy["q18"] = node.payment.Q18
    node.payment.check_policy(policy, scenario)
    config = dict(version=node.VERSION, genesis=scenario, voters=voters, payments=policy)
    with args.config.open("x", encoding="utf-8") as output:
        json.dump(config, output, indent=2)
        output.write("\n")
    return dict(config=str(args.config), network=node.digest(node.network_binding(dict(scenario, blocks=[]), voters, policy)))


async def compare(args):
    scenario, voters, policy = node.load_config(args.config)
    network = node.digest(node.network_binding(scenario, voters, policy))
    orders = []
    for path in args.order:
        raw = json.loads(path.read_bytes())
        orders.append(raw.get("payment", raw))
    ids = [node.digest([node.payment.DOMAIN, w["intent"]]) for w in orders]
    node.require(len(set(ids)) == len(ids), "duplicate expected order")

    async def inspect(address):
        member, state = await node.call(address, network, "status")
        node.require(member in voters, "unexpected voter")
        receipts = []
        for witness, expected in zip(orders, ids):
            _, receipt = await node.call(address, network, "payment-receipt", expected_member=member, payment=witness)
            terms = node.payment.terms(witness["intent"])
            node.require(receipt["status"] == "finalized" and receipt["payment"] == expected
                         and receipt["height"] == witness["intent"]["height"] <= state["height"]
                         and (receipt["amount"], receipt["commission"], receipt["operations"], receipt["debit"])
                         == (terms["amount"], terms["fee"], terms["ops"], node.settlement.debit_amount(terms)),
                         "expected payment has no matching final receipt")
            receipts.append(receipt)
        _, end = await node.call(address, network, "status", expected_member=member)
        node.require(end == state, "state changed during comparison; retry")
        return member, state, receipts

    results = await asyncio.gather(*(inspect(address) for address in args.connect))
    node.require({r[0] for r in results} == set(voters), "three distinct configured voters required")
    _, state, receipts = results[0]
    node.require(all(r[1:] == (state, receipts) for r in results), "voter states or receipts differ")
    node.require(not any(state["reserved"]), "outstanding reservations")
    return dict(network=network, voters=voters, state=state, receipts=receipts)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    config = sub.add_parser("config")
    config.add_argument("--config", type=Path, required=True)
    config.add_argument("--voters", nargs=3, required=True)
    config.add_argument("--anna", required=True)
    config.add_argument("--bela", required=True)
    config.add_argument("--wallet-economy", action="store_true", help="enable M02/M03 discount and certified economic view on a new network")
    config.add_argument("--shared-levy", action="store_true", help="enable dual-approved 50/50 payments and economic views")
    config.add_argument("--receiver-requests", action=argparse.BooleanOptionalAction, default=True,
                        help="enforce once-only durable QR payment requests on new networks (default: enabled)")
    config.add_argument("--q18-siblings", action="store_true", help="enable co-mined sibling groups in native checkpoints")
    config.add_argument("--q18-late", action="store_true", help="enable same-checkpoint and next-checkpoint sibling admission")
    check = sub.add_parser("compare")
    check.add_argument("--config", type=Path, required=True)
    check.add_argument("--connect", nargs=3, type=node.endpoint, required=True)
    check.add_argument("--order", type=Path, action="append", default=[])
    args = cli.parse_args(argv)
    print(json.dumps(configure(args) if args.action == "config" else asyncio.run(compare(args))))
