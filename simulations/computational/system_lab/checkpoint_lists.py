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


def verify_lists(messages, context, round_number, *, partial=False):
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
    if not partial:
        require(voters == set(old.MEMBERS), "incomplete checkpoint list round")
    return holders


def exchange_votes(mesh, votes):
    inboxes = [[] for _ in votes]
    for i, message in enumerate(votes):
        for j, inbox in enumerate(inboxes):
            mesh.message(SYSTEM, i, j, message, inbox.append)
    mesh.drain()
    return inboxes


def retry_delay(mesh, slots):
    # All traffic from the last attempt has drained. Advance the lab's idle clock.
    mesh.t += slots
    mesh.stats["checkpoint_retry_slots"] += slots
    mesh.stats["checkpoint_automatic_retries"] += 1
    return min(slots * 2, 64)


def confirmed_votes(mesh, votes, context, number):
    received = [{} for _ in votes]
    delay = 1
    while True:
        for known, incoming in zip(received, exchange_votes(mesh, votes), strict=True):
            verify_lists(incoming, context, number, partial=True)
            for message in incoming:
                member = message["vote"]["member"]
                require(known.setdefault(member, message) == message, "conflicting checkpoint list vote")
        if all(len(known) == len(votes) for known in received):
            return [verify_lists(known.values(), context, number) for known in received]
        delay = retry_delay(mesh, delay)


def common_lists(mesh, peers, candidates, context, journals, batch_hash, evidence=None, *, before_revote=None):
    candidates = [journal.prepare_list(context, batch_hash, keys, evidence)
                  for journal, keys in zip(journals, candidates, strict=True)]
    saved = [journal.pending()["agreed"] for journal in journals]
    if all(keys is not None for keys in saved):
        unions = [[tuple(key) for key in keys] for keys in saved]
    else:
        proposals = [list_vote(i, context, 0, keys) for i, keys in enumerate(candidates)]
        verify_lists(proposals, context, 0)
        if all(keys == candidates[0] for keys in candidates):
            return candidates

        inventories = confirmed_votes(mesh, proposals, context, 0)
        unions = [sorted(holders) for holders in inventories]
        fetch_missing(mesh, peers, inventories)
        if before_revote is not None:
            before_revote()
        for journal, keys in zip(journals, unions, strict=True):
            journal.prepare_revote(context, keys)

    for peer, keys in zip(peers, unions, strict=True):
        require(all(peer.raw(k, h) is not None for k, h in keys), "pending block unavailable")
    votes = [list_vote(i, context, 1, keys) for i, keys in enumerate(unions)]
    for keys, endorsements in zip(unions, confirmed_votes(mesh, votes, context, 1), strict=True):
        require(sorted(endorsements) == keys and
                all(len(voters) == len(peers) for voters in endorsements.values()),
                "checkpoint lists still differ")
    mesh.stats["checkpoint_list_revotes"] += 1
    return unions


def fetch_missing(mesh, peers, inventories):
    delay = 1
    while True:
        downloaded = [[] for _ in peers]
        before = mesh.stats["block_hops"]
        for i, holders in enumerate(inventories):
            for (k, h), sources in holders.items():
                if peers[i].raw(k, h) is not None:
                    continue
                sender = min(sources)
                raw = peers[sender].raw(k, h)
                require(raw is not None, "advertised block missing")
                mesh.message(BLOCK, sender, i, decode(raw), downloaded[i].append)
        mesh.drain()
        mesh.stats["checkpoint_fetch_hops"] += mesh.stats["block_hops"] - before
        for peer, blocks in zip(peers, downloaded, strict=True):
            for block in sorted(blocks, key=lambda b: (b["k"], b["h"])):
                status = peer.accept(encode(block))
                require(status in ("accepted", "duplicate", None), "invalid fetched block")
        if all(all(peer.raw(k, h) is not None for k, h in holders)
               for peer, holders in zip(peers, inventories, strict=True)):
            return
        delay = retry_delay(mesh, delay)
