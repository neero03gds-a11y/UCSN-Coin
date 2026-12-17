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
import v2_payment as payment
import v2_settlement as settlement


class Replay:
    def __init__(self, scenario, owners):
        self.owners = owners
        self.engine = opening(scenario, variant="r2_v2")
        self.prev = anchor(scenario, "r2_v2")
        self.rules = work_profile(scenario, "r2_v2").Rules(identity(scenario, "r2_v2"), encode)
        self.blocks = list(initial_blocks("3D"))
        self.initial = len(self.blocks)
        self.masks = init_masks(self.blocks)
        self.known = set(range(self.initial))
        self.index = LightBitmapIndex()
        self.accepted = {n: self.known for n in range(3)}
        self.rng = {}

    def derive(self, witness, *, payload=None):
        intent = witness["intent"]
        order = self.owners[intent["source"]].check(witness)
        height = len(self.blocks) - self.initial + 1
        require(intent["prev"] == self.prev and intent["height"] == height, "wrong proposal anchor")
        block = payment.block_input(witness, self.engine.last, self.engine.unit)
        miner = intent["producer"]
        timestamp = block["clock"][0]
        now_ms = timestamp * (1000 if self.engine.unit == "s" else 1)
        tick = now_ms // TICK_MS
        # The same committed prefix and signed instruction select the same R2-P9 parents on every peer.
        instruction = digest([settlement.NATIVE, self.prev, witness])
        self.rng[miner] = Random(int(digest([settlement.NATIVE, self.prev, miner]), 16))
        selection = select_light(self, miner, tick, self.index)
        require(selection is not None, "no eligible R2 parents")
        coord, parents, geometric, temporal = selection
        graph_block = make_block(self.blocks, now_ms / 1000, coord, parents, (order["tx"],), int(instruction, 16))
        candidate = dict(as_parent(graph_block), root=miner, geom=list(geometric), temp=list(temporal),
                         parent_hashes=[self.blocks[p].h.hex() for p in parents],
                         payment=order, instruction=instruction)
        if payload is None:
            payload = decode(self.rules.seal(candidate, block["work_mode"]))
        else:
            require(isinstance(payload, dict) and "work" in payload and
                    encode({k: v for k, v in payload.items() if k != "work"}) == encode(candidate),
                    "wrong network payment block")
        # transition verifies the PoW, its anchor, and the per-lane target before changing the ledger.
        change = self.rules.transition([payload], payload, now_ms)
        result = self.engine.apply_step(block, {order["tx"]: True}, True, members=[payload])
        body = dict(profile=settlement.NATIVE, height=height, prev=self.prev, input=block,
                    payload=payload, q17=change, result=result)
        self.prev = digest(body)
        self.rules.commit(body, self.prev)
        new_mask(self.blocks, self.masks, parents, graph_block.id)
        self.blocks.append(graph_block)
        self.known.add(graph_block.id)
        return body


def build(scenario, owners, rows, witness):
    # Rebuild from immutable committed rows in the mining thread. Never share a speculative replay.
    replay = Replay(scenario, owners)
    for _, root, raw in rows:
        prior = decode(raw)["body"]
        replay.derive(prior["input"]["external_payment"], payload=prior["payload"])
        require(replay.prev == root, "local producer history mismatch")
    return replay.derive(witness)
