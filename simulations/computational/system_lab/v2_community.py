"""WS06 trial profile and vote transitions, replayed from certified S05 blocks."""
from copy import deepcopy
from urllib.parse import urlsplit

from model import require
from wallet import recently_active
from h3_wallet_replica import digest, encode
from v2_rounds import verify

DOMAIN = "UCSN-S05-community-v1"
FEATURE = "ws06-v1"
KINDS = ("publish", "new-activity", "withdraw", "data_vote", "trust_vote")
ROLES = ("individual", "business", "charity", "state")
COMMON = {"role", "name", "about", "website", "documents"}
ORG = {"registry", "tax_id", "registration_id", "has_tax_id", "has_registration_id"}
STATE = {"institution", "institution_id", "has_institution_id", "listed_address"}


def web_link(value):
    require(type(value) is str and 0 < len(value) <= 1024 and all(ord(c) > 32 for c in value),
            "invalid public source link")
    url = urlsplit(value)
    require(url.scheme in ("https", "http") and url.hostname and not url.username and not url.password,
            "expected a public HTTP(S) link")


def check_card(card, owner):
    require(type(card) is dict and card.get("role") in ROLES and len(encode(card)) <= 8192, "invalid card")
    role = card["role"]
    fields = COMMON | (ORG if role in ("business", "charity") else STATE if role == "state" else set())
    require(set(card) <= fields, "unknown or inapplicable profile field")
    for field, value in card.items():
        if field.startswith("has_"):
            require(type(value) is bool, "identifier declaration must be boolean")
        elif field == "documents":
            require(type(value) is list and len(value) <= 8, "invalid document links")
            for link in value:
                web_link(link)
        elif field in ("website", "registry"):
            web_link(value)
        else:
            require(type(value) is str and value.strip() == value and 0 < len(value) <= 1024, "invalid profile text")
    if role in ("business", "charity"):
        require(card.get("registry") or card.get("website"), "a public source is required")
        identifiers = ("tax_id", "registration_id")
    elif role == "state":
        require(card.get("name") and card.get("institution") and card.get("website")
                and card.get("listed_address") == owner, "official name, institution, website and matching address required")
        identifiers = ("institution_id",)
    else:
        identifiers = ()
    for field in identifiers:
        require(card.get("has_" + field) is (field in card), "identifier missing or inconsistent: " + field)


class Registry:
    def __init__(self):
        self.cards = {}
        self.opted_out = set()
        self.ballots = {}
        self.archived = {}

    def summary(self, target, viewer, version=None):
        history = self.cards.get(target, [])
        if version is not None:
            require(type(version) is int and 1 <= version <= len(history), "unknown profile version")
        rev = len(history) if version is None else version
        entry = history[rev - 1] if rev else {"card": None, "activity": 0}
        result = dict(version=rev, latest=len(history), **entry, ratings=None)
        if rev < len(history):
            result["ratings"] = self.archived[(target, rev)]
            return result
        if entry["card"] and entry["card"]["role"] != "individual":
            ratings = {}
            for kind, scope in (("data_vote", rev), ("trust_vote", entry["activity"])):
                votes = self.ballots.get((target, kind, scope), {})
                ratings[kind] = dict(yes=sum(votes.values()), no=len(votes)-sum(votes.values()), own=votes.get(viewer))
            result["ratings"] = ratings
        return result

    def transition(self, event, now, wallet, prior_transfer):
        sender, target, kind = (event[k] for k in ("sender", "target", "kind"))
        current = self.summary(target, sender)
        require(type(event["version"]) is int and event["version"] == current["version"], "stale profile version")
        value = event["value"]
        updated = deepcopy(self)
        if kind == "participation":
            require(sender == target and type(value) is bool, "signed own participation choice required")
            require(value == (sender in self.opted_out), "participation already in requested state")
            if value:
                updated.opted_out.remove(sender)
            else:
                updated.opted_out.add(sender)
        elif kind in ("publish", "new-activity", "withdraw"):
            require(sender == target, "profile owner signature required")
            if kind == "withdraw":
                require(current["card"] and value is None, "no current card to withdraw")
            else:
                check_card(value, sender)
            if current["version"]:
                ratings = current["ratings"]
                updated.archived[target, current["version"]] = (
                    {k: dict(v, own=None) for k, v in ratings.items()} if ratings else None)
            activity = current["activity"] + int(kind == "new-activity" or not current["version"])
            updated.cards.setdefault(target, []).append(dict(card=value, activity=activity))
        else:
            require(kind in ("data_vote", "trust_vote") and (value is None or type(value) is bool),
                    "invalid vote")
            require(sender != target and current["ratings"] is not None, "ineligible target")
            scope = current["version"] if kind == "data_vote" else current["activity"]
            votes = updated.ballots.setdefault((target, kind, scope), {})
            if value is None:
                require(sender in votes, "no active vote")
                del votes[sender]
            else:
                require(sender not in self.opted_out, "voluntary exit")
                if kind == "data_vote":
                    require(recently_active(now, wallet.last_owner_activity), "recent owner activity required")
                else:
                    require(prior_transfer, "completed payment between wallets required")
                votes[sender] = value
        return updated


def publication_fee(event, rates):
    if event["kind"] not in ("publish", "new-activity"):
        return 0
    rate = next(rate for start, rate in reversed(rates) if start <= event["height"])
    # Hex Ed25519 signatures have a fixed width. Iterate because the approved fee
    # itself is part of the signed wire message and can grow by a decimal digit.
    atoms = 0
    while True:
        size = len(encode(dict(intent=dict(event, fee_atoms=atoms), sig="0"*128)))
        total = (size * rate + 1023) // 1024
        if total == atoms:
            return atoms
        atoms = total


def verify_message(witness, network, system, policy):
    owners = policy["owners"]
    priced = policy["community"] == "ws06-v2"
    require(type(witness) is dict and set(witness) == {"intent", "sig"}, "invalid signed system message")
    event = witness["intent"]
    fields = {"network", "system", "sender", "target", "height", "prev", "producer", "kind", "value", "version"}
    if priced:
        fields.add("fee_atoms")
    kinds = (*KINDS, "participation") if priced else KINDS
    require(type(event) is dict and set(event) == fields and event["kind"] in kinds and event["network"] == network
            and event["system"] == system and event["sender"] in owners and event["target"] in owners
            and type(event["producer"]) is int and 0 <= event["producer"] < 3 and type(event["height"]) is int
            and 0 < event["height"] < 2**60 and type(event["prev"]) is str and len(event["prev"]) == 64
            and len(encode(event)) <= 12288, "invalid or foreign system intent")
    if priced:
        require(type(witness["sig"]) is str and len(witness["sig"]) == 128
                and bytes.fromhex(witness["sig"]).hex() == witness["sig"], "invalid signature encoding")
        require(type(event["fee_atoms"]) is int and
                event["fee_atoms"] == publication_fee(event, policy["profile_rates"]), "incorrect approved data fee")
    verify(event["sender"], [DOMAIN, event], witness["sig"])
    return event


def merkle(leaves, index=0):
    """The sibling path includes side tags. Leaves bind their own target and version."""
    path = []
    level = leaves
    while len(level) > 1:
        if len(level) % 2:
            level = [*level, level[-1]]
        sibling = index ^ 1
        path.append(["left" if sibling < index else "right", level[sibling]])
        level = [digest([DOMAIN, "branch", level[i], level[i+1]]) for i in range(0, len(level), 2)]
        index //= 2
    return level[0], path


def proof(registry, owners, target=None, version=None):
    wallets = []
    inner = []
    for owner in owners:
        count = len(registry.cards.get(owner, []))
        versions = []
        for rev in range(1, count+1) if count else [0]:
            data = registry.summary(owner, "", rev or None)
            versions.append(digest([DOMAIN, "card", owner, rev, data["activity"], data["card"],
                                    public_ratings(data["ratings"])]))
        version_root, path = merkle(versions, (version or count or 1)-1 if owner == target else 0)
        if owner == target:
            inner = path
        wallets.append(digest([DOMAIN, "wallet", owner, count, version_root]))
    root, outer = merkle(wallets, owners.index(target) if target else 0)
    return dict(root=root, versions=inner, wallets=outer)


def public_ratings(ratings):
    return None if ratings is None else {kind: {k: v[k] for k in ("yes", "no")} for kind, v in ratings.items()}
