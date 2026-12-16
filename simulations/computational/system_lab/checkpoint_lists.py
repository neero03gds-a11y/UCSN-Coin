"""Reconcile checkpoint candidates between the v2 lab voters before financial posting."""
from collections import defaultdict

from checkpoint import attest, sign
from model import require
from network import BLOCK, SYSTEM, old
from h3_wallet_replica import digest, encode, decode


def list_vote(member, context, round_number, keys):
    keys = [list(pair) for pair in keys]
    value = ["UCSN-checkpoint-list-v1", context, round_number, keys]
    return dict(keys=keys, vote=attest(member, digest(value)))


def verify_lists(messages, context, round_number):
    holders = defaultdict(list)
    voters = set()
    for message in messages:
        keys, vote = message["keys"], message["vote"]
        member = vote["member"]
        value = ["UCSN-checkpoint-list-v1", context, round_number, keys]
        pairs = [tuple(key) for key in keys]
        require(pairs == sorted(set(pairs)) and member in old.MEMBERS and member not in voters
                and vote["signature"] == sign(member, digest(value)), "invalid checkpoint list vote")
        voters.add(member)
        for key in pairs:
            holders[key].append(member)
    require(voters == set(old.MEMBERS), "incomplete checkpoint list round")
    return holders


def exchange_votes(mesh, votes):
    inboxes = [[] for _ in votes]
    for i, message in enumerate(votes):
        for j, inbox in enumerate(inboxes):
            mesh.message(SYSTEM, i, j, message, inbox.append)
    mesh.drain()
    return inboxes


def common_lists(mesh, peers, candidates, context):
    proposals = [list_vote(i, context, 0, keys) for i, keys in enumerate(candidates)]
    verify_lists(proposals, context, 0)
    if all(keys == candidates[0] for keys in candidates):
        return candidates

    # Deliver the signed inventories to each voter. Each builds its own union.
    inboxes = exchange_votes(mesh, proposals)
    unions = []
    downloaded = [[] for _ in peers]
    before = mesh.stats["block_hops"]
    for i, inbox in enumerate(inboxes):
        holders = verify_lists(inbox, context, 0)
        keys = sorted(holders)
        unions.append(keys)
        for k, h in keys:
            if peers[i].raw(k, h) is not None:
                continue
            sender = min(holders[k, h])
            raw = peers[sender].raw(k, h)
            require(raw is not None, "advertised block missing")
            mesh.message(BLOCK, sender, i, decode(raw), downloaded[i].append)
    mesh.drain()
    mesh.stats["checkpoint_fetch_hops"] += mesh.stats["block_hops"] - before
    for i, blocks in enumerate(downloaded):
        for block in sorted(blocks, key=lambda b: (b["k"], b["h"])):
            require(peers[i].accept(encode(block)) in ("accepted", "duplicate"), "invalid fetched block")
        require(all(peers[i].raw(k, h) is not None for k, h in unions[i]), "incomplete block union")

    votes = [list_vote(i, context, 1, keys) for i, keys in enumerate(unions)]
    for i, inbox in enumerate(exchange_votes(mesh, votes)):
        endorsements = verify_lists(inbox, context, 1)
        require(sorted(endorsements) == unions[i] and
                all(len(voters) == len(peers) for voters in endorsements.values()),
                "checkpoint lists still differ")
    mesh.stats["checkpoint_list_revotes"] += 1
    return unions
