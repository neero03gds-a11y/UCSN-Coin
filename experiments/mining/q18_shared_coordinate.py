"""Accounting fixture for two distinct accepted R2 blocks with the same payment."""
from itertools import permutations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"simulations/computational/system_lab"))
from model import Config, Economy, Wallet, require, transfer
from h3_wallet_replica import digest, encode
from ucsn_units import ATOMS
from auxpow import Rules, solve

RULES = Rules({"lab": "q18"}, encode)
PAYMENT = dict(id=17, sender=0, recipient=1, amount=10*ATOMS, bps=50)
TX = digest(PAYMENT)


def book(deliveries):
    # The fixture supplies the complete accepted pair. The sort makes reward
    # positions reproducible here; selecting a finalized DAG set is upstream.
    blocks = {}
    for body, proof in deliveries:
        require(RULES.check(body, proof), "invalid work")
        blocks[digest(body)] = body
    economy = Economy(Config(name="q18", genesis="normal_reward"))
    wallets = [Wallet(i, 0, 20*ATOMS if i == 0 else 0) for i in range(4)]
    economy.ledger.normal -= wallets[0].balance
    seen = set()
    rewards = {}
    for block_id, block in sorted(blocks.items()):
        miner = block["miner"]
        for tx in block["transactions"]:
            require(tx == TX, "unknown transaction")
            if tx in seen:
                continue
            payment = transfer(wallets, PAYMENT["sender"], PAYMENT["recipient"], miner, 1,
                               PAYMENT["amount"], PAYMENT["bps"])
            require(payment.fulfilled, "payment failed")
            economy.ledger.collect(payment.commission)
            seen.add(tx)
        cycle, offset = divmod(economy.ledger.height, economy.config.block_cycle)
        reward = economy.normal_reward(cycle, offset, 1)
        economy.ledger.normal -= reward
        economy.ledger.height += 1
        wallets[miner].receive(1, reward, "normal_mining")
        rewards[block_id] = reward
    return dict(blocks=len(blocks), transfers=len(seen), fees=economy.ledger.calendar_fee,
                rewards=rewards, balances=[w.balance for w in wallets])


def main():
    a, b = [dict(coord=[2, 0, 0], parents=["parent-a", "parent-b"], miner=i, transactions=[TX])
            for i in (2,3)]
    def delivery(body, mode):
        return body, solve(RULES.job(body), mode)
    first, second, alternate = delivery(a,"direct"), delivery(b,"aux"), delivery(a,"aux")
    reference = book([first, second])
    count = 0
    for order in permutations([first, second, alternate]):
        require(book([*order, order[0]]) == reference, "changed result after replay")
        count += 1
    require(reference["blocks"] == 2 and reference["transfers"] == 1, "wrong multiplicity")
    require(reference["balances"] == [995000000, 10*ATOMS, 50*ATOMS, 50*ATOMS]
            and reference["fees"] == 5000000, "wrong accounting")
    print(json.dumps(dict(arrival_orders=count, **reference), indent=2))


if __name__ == "__main__":
    main()
