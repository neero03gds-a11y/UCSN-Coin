"""S05 proposals mined from an owner-signed intent. Phase quorums travel with the selected block."""
from dataclasses import replace
from random import Random

from checkpoint import anchor, opening
from adaptive_sim import initial_blocks
from h3_i3b1_certified_blocks import LightBitmapIndex, TICK_MS, make_block, select_light
from h3_i3b3_local_blocks import as_parent, parent_block
from h3_wallet_replica import decode, digest, encode
from selection_links import init_masks, new_mask
from model import require
from system_address import identity, work_profile
import v2_community as community
import v2_economic_view as economic
import v2_payment as payment
import v2_settlement as settlement
from v2_rounds import verify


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
        self.height = 0
        self.previous_payment = None
        self.initial = len(self.blocks)
        self.masks = init_masks(self.blocks)
        self.known = set(range(self.initial))
        self.index = LightBitmapIndex()
        self.accepted = {n: self.known for n in range(3)}
        self.rng = {}

    def graph_candidate(self, witness, transactions, content, timestamp, miner):
        # The signed proposal determines the spatial site. Independent producers at
        # that site bind their own identity into the block before doing work.
        leader = witness["intent"]["producer"]
        instruction = digest([settlement.NATIVE, self.prev, witness])
        if miner != leader:
            instruction = digest([payment.Q18, instruction, miner])
        self.rng[leader] = Random(int(digest([settlement.NATIVE, self.prev, leader]), 16))
        now_ms = timestamp * (1000 if self.engine.unit == "s" else 1)
        selection = select_light(self, leader, now_ms // TICK_MS, self.index)
        require(selection is not None, "no eligible R2 parents")
        coord, parents, geometric, temporal = selection
        graph = make_block(self.blocks, now_ms / 1000, coord, parents, transactions, int(instruction, 16))
        return dict(as_parent(graph), root=miner, geom=list(geometric), temp=list(temporal),
                    parent_hashes=[self.blocks[p].h.hex() for p in parents], **content, instruction=instruction)

    def verify_siblings(self, entries, witness, transactions, content, timestamp):
        require(self.policy.get("q18") == payment.Q18 and isinstance(entries, list) and 1 <= len(entries) <= 2,
                "unexpected sibling group")
        miners = {witness["intent"]["producer"]}
        approvals = {}
        blocks = []
        for entry in entries:
            block = entry["block"]
            miner = block["root"]
            require(type(miner) is int and miner in range(3) and miner not in miners, "invalid sibling producer")
            candidate = self.graph_candidate(witness, transactions, content, timestamp, miner)
            require(encode({k: v for k, v in block.items() if k != "work"}) == encode(candidate)
                    and block["work"]["anchor"] == self.rules.tip, "wrong sibling template or anchor")
            verify(self.policy["owners"][miner], sibling_message(witness, block), entry["signature"])
            approvals[block["h"]] = entry["signature"]
            blocks.append(block)
            miners.add(miner)
        return sorted(blocks, key=lambda b: b["h"]), approvals

    def late_member(self, entry):
        require(self.policy.get("q18_late") == payment.Q18_LATE and self.previous_payment is not None,
                "no eligible previous payment")
        witness, primary, rewarded = self.previous_payment
        block = entry["block"]
        miner = block["root"]
        require(type(miner) is int and miner in range(3) and miner not in rewarded, "sibling already rewarded or unknown")
        # Reconstruct the original job from the finalized primary and its actual
        # parents. The original wire slot is retained even though the graph grew.
        instruction = digest([payment.Q18, primary["instruction"], miner])
        graph = make_block(self.blocks, primary["t"], tuple(primary["coord"]), primary["parents"],
                           tuple(primary["tx"]), int(instruction, 16))
        template = dict(primary, **as_parent(graph))
        template.update(k=primary["k"], root=miner, instruction=instruction)
        del template["work"]
        require(encode({k: v for k, v in block.items() if k != "work"}) == encode(template)
                and block["work"]["anchor"] == primary["work"]["anchor"]
                and self.rules.check(template, block["work"]), "invalid historical sibling work")
        verify(self.policy["owners"][miner], sibling_message(witness, block), entry["signature"])
        return block

    def choose_late(self, offers):
        # A bad optional peer reply cannot invalidate the other miner's work.
        chosen = {}
        for entry in offers:
            try:
                block = self.late_member(entry)
                candidate = dict(block=block, signature=entry["signature"])
                key = block["root"]
                if key not in chosen or encode(candidate) < encode(chosen[key]):
                    chosen[key] = candidate
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
                continue
        return sorted(chosen.values(), key=lambda e: e["block"]["h"])

    def derive(self, witness, *, payload=None, system=False, pool_db=None, siblings=(), late=()):
        intent = witness["intent"]

        height = self.height + 1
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
        candidate = self.graph_candidate(witness, transactions, content, timestamp, miner)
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
        additional, approvals = [], {}
        if siblings:
            require(not system, "unexpected system siblings")
            additional, approvals = self.verify_siblings(siblings, witness, transactions, content, timestamp)
        previous = []
        if late:
            require(type(late) is list and 1 <= len(late) <= 2, "invalid late group size")
            previous = [self.late_member(e) for e in late]
            require(len({b["root"] for b in previous}) == len(previous)
                    and previous == sorted(previous, key=lambda b: b["h"]), "duplicate or unordered late sibling")
        members = sorted([payload, *additional, *previous], key=lambda b: (b["k"], b["h"]))
        change = self.rules.transition(members, payload, now_ms)
        result = self.engine.apply_step(block, {} if system else dict.fromkeys(transactions, True),
                                        True, members=members, profile_charge=charge)
        body = dict(profile=settlement.NATIVE, height=height, prev=self.prev, input=block,
                    payload=payload, q17=change, result=result)
        if previous:
            body["q18_late"] = [dict(block=b, signature=e["signature"]) for b, e in zip(previous, late)]
        if additional:
            body.update(siblings=additional, q18_approvals=approvals)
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
        self.height = height
        self.previous_payment = None
        if not system and self.policy.get("q18_late") == payment.Q18_LATE:
            self.previous_payment = witness, payload, {miner, *(b["root"] for b in additional)}
        # Parallel blocks can share a wire slot k. The full hash distinguishes
        # them; assign consecutive graph positions in finalized Q18 order.
        for member in members:
            graph = replace(parent_block(member), id=len(self.blocks))
            new_mask(self.blocks, self.masks, graph.parents, graph.id)
            self.blocks.append(graph)
            self.known.add(graph.id)
        return body


def sibling_message(witness, block):
    return [payment.Q18, "block", witness["intent"]["network"], digest(witness), digest(block)]


def saved_siblings(body):
    return [dict(block=b, signature=body["q18_approvals"][b["h"]]) for b in body.get("siblings", [])]


def committed_replay(scenario, owners, rows):
    # The miner thread must not share speculative state with a live voter.
    replay = Replay(scenario, owners)
    for _, root, raw in rows:
        prior = decode(raw)["body"]
        is_system = "system_message" in prior["input"]
        replay.derive(prior["input"]["system_message" if is_system else "external_payment"],
                      payload=prior["payload"], system=is_system, siblings=saved_siblings(prior), late=prior.get("q18_late", []))
        require(replay.prev == root, "local producer history mismatch")
    return replay


def prepare_mined_payment(scenario, owners, rows, witness, miner, pool_db):
    replay = committed_replay(scenario, owners, rows)
    intent = witness["intent"]
    require(intent["prev"] == replay.prev and intent["height"] == replay.height + 1, "stale mining job")
    order = owners[intent["source"]].check(witness)
    timestamp = payment.next_tick(replay.engine.last, replay.engine.unit)
    candidate = replay.graph_candidate(witness, (order["tx"],), {"payment": order}, timestamp, miner)
    raw = replay.rules.seal_from_pool(candidate, pool_db, timeout=100) if pool_db else replay.rules.seal(candidate, "aux")
    return replay, decode(raw)


def build(scenario, owners, rows, witness, *, system=False, pool_db=None, payload=None, offers=()):
    replay = committed_replay(scenario, owners, rows)
    return replay.derive(witness, system=system, pool_db=pool_db, payload=payload, late=replay.choose_late(offers))
