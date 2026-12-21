"""S05 proposals mined from an owner-signed intent. Phase quorums travel with the selected block."""
from random import Random

from checkpoint import anchor, opening
from adaptive_sim import initial_blocks
from h3_i3b1_certified_blocks import LightBitmapIndex, TICK_MS, make_block, select_light
from h3_i3b3_local_blocks import as_parent
from h3_wallet_replica import decode, digest, encode
from selection_links import init_masks, new_mask
from model import require
from system_address import identity, work_profile
import v2_community as community
import v2_economic_view as economic
import v2_payment as payment
import v2_settlement as settlement


class Replay:
    def __init__(self, scenario, owners):
        self.first_transfers = {}
        self.owners = owners
        self.policy = owners[0].policy
        self.system = identity(scenario, "r2_v2")["system_address"]
        self.community = community.Registry() if "community" in self.policy else None
        self.engine = opening(scenario, variant="r2_v2")
        self.engine.shared_levy = self.policy.get("shared_levy") == payment.SHARED_LEVY
        self.engine.sender_exit_commission = self.policy.get("exit_commission") == payment.EXIT_COMMISSION
        self.prev = anchor(scenario, "r2_v2")
        self.rules = work_profile(scenario, "r2_v2").Rules(identity(scenario, "r2_v2"), encode)
        self.blocks = list(initial_blocks("3D"))
        self.free_builder = None
        if self.policy.get("block_structure") == payment.FREE_BUILD:
            from v3_native_geometry import FreeBuilder
            self.free_builder = FreeBuilder(self.blocks)
        self.initial = len(self.blocks)
        self.masks = init_masks(self.blocks)
        self.known = set(range(self.initial))
        self.index = LightBitmapIndex()
        self.accepted = {n: self.known for n in range(3)}
        self.rng = {}

    def derive(self, witness, *, payload=None, system=False, pool_db=None, build_at=None, build_mode=None):
        intent = witness["intent"]

        height = len(self.blocks) - self.initial + 1
        require(intent["prev"] == self.prev and intent["height"] == height, "wrong proposal anchor")
        charge = None
        if system:
            require(self.community is not None, "community messages disabled")
            keys = self.policy["owners"]
            community.verify_message(witness, self.owners[0].network, self.system, self.policy)
            tick = payment.next_tick(self.engine.last, self.engine.unit)
            wallet = self.engine.wallets[keys.index(intent["sender"])]
            pair = tuple(sorted((keys.index(intent["sender"]), keys.index(intent["target"]))))
            self.community = self.community.transition(intent, self.engine.seconds(tick), wallet, pair in self.first_transfers)
            block = dict(miner=intent["producer"], clock=[tick]*3, work_mode="aux", payments=[], system_message=witness)
            transactions, content = (), {"system_message": digest(witness)}
            if intent.get("fee_atoms", 0):
                number = 3 * height + intent["producer"]
                transactions = (number,)
                charge = (number, keys.index(intent["sender"]), intent["fee_atoms"])
            if intent["kind"] == "participation":
                self.engine.exited = {keys.index(key) for key in self.community.opted_out}
        else:
            order = self.owners[intent["source"]].check(witness)
            block = payment.block_input(witness, self.engine.last, self.engine.unit)
            transactions, content = (order["tx"],), {"payment": order}
        miner = intent["producer"]
        timestamp = block["clock"][0]
        now_ms = timestamp * (1000 if self.engine.unit == "s" else 1)
        tick = now_ms // TICK_MS
        # The same committed prefix and signed instruction select the same R2-P9 parents on every peer.
        instruction = digest([settlement.NATIVE, self.prev, witness])
        if self.free_builder is None:
            self.rng[miner] = Random(int(digest([settlement.NATIVE, self.prev, miner]), 16))
            selection = select_light(self, miner, tick, self.index)
            require(selection is not None, "no eligible R2 parents")
            coord, parents, geometric, temporal = selection
        else:
            if payload is not None:
                require(isinstance(payload, dict) and isinstance(payload.get("coord"), list),
                        "missing v3 block coordinate")
                build_at = payload["coord"]
                build_mode = payload.get("requested_parent_mode")
            coord, parents, geometric, temporal, mode = self.free_builder.select(
                self.blocks, now_ms, instruction, build_at, build_mode)
            if build_mode is not None:
                content["requested_parent_mode"] = build_mode
            content["parent_mode"] = mode
            instruction = digest([payment.FREE_BUILD, instruction, mode, coord, now_ms,
                                  [self.blocks[p].h.hex() for p in parents]])
        graph_block = make_block(self.blocks, now_ms / 1000, coord, parents, transactions, int(instruction, 16))
        candidate = dict(as_parent(graph_block), root=miner, geom=list(geometric), temp=list(temporal),
                         parent_hashes=[self.blocks[p].h.hex() for p in parents],
                         **content, instruction=instruction)
        if payload is None:
            if pool_db is None:
                payload = decode(self.rules.seal(candidate, block["work_mode"]))
            else:
                payload = decode(self.rules.seal_from_pool(candidate, pool_db, timeout=100))
        else:
            require(isinstance(payload, dict) and "work" in payload and
                    encode({k: v for k, v in payload.items() if k != "work"}) == encode(candidate),
                    "wrong network payment block")
        # transition verifies the PoW, its anchor, and the per-lane target before changing the ledger.
        change = self.rules.transition([payload], payload, now_ms)
        result = self.engine.apply_step(block, {} if system else dict.fromkeys(transactions, True),
                                        True, members=[payload], profile_charge=charge)
        body = dict(profile=settlement.NATIVE, height=height, prev=self.prev, input=block,
                    payload=payload, q17=change, result=result)
        if self.community is not None:
            body["community_root"] = community.proof(self.community, self.policy["owners"])["root"]
        if self.policy.get("wallet_economy") == payment.WALLET_ECONOMY:
            body["economic_root"] = economic.proof(economic.views(self.engine, self.policy["owners"]))["root"]
        if self.policy.get("community") == "ws06-v2":
            body["exited"] = sorted(self.engine.exited)
        self.prev = digest(body)
        if not system:
            pair = tuple(sorted((intent["source"], intent["destination"])))
            if pair not in self.first_transfers:
                evidence = dict(height=height, checkpoint=self.prev, block=payload["h"])
                self.first_transfers = {**self.first_transfers, pair: evidence}
        self.rules.commit(body, self.prev)
        new_mask(self.blocks, self.masks, parents, graph_block.id)
        if self.free_builder is not None:
            self.free_builder.append(graph_block, now_ms)
        self.blocks.append(graph_block)
        self.known.add(graph_block.id)
        return body


def build(scenario, owners, rows, witness, *, system=False, pool_db=None, build_at=None, build_mode=None):
    # Rebuild from immutable committed rows in the mining thread. Never share a speculative replay.
    replay = Replay(scenario, owners)
    for _, root, raw in rows:
        prior = decode(raw)["body"]
        is_system = "system_message" in prior["input"]
        replay.derive(prior["input"]["system_message" if is_system else "external_payment"],
                      payload=prior["payload"], system=is_system)
        require(replay.prev == root, "local producer history mismatch")
    return replay.derive(witness, system=system, pool_db=pool_db, build_at=build_at, build_mode=build_mode)
