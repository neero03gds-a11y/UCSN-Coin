import unittest
from types import SimpleNamespace
from v2_community import Registry, check_card


class ProfileRules(unittest.TestCase):
    def test_four_roles_sources_and_identifiers(self):
        check_card({"role": "individual"}, "owner")
        for role in ("business", "charity"):
            for tax in (True, False):
                for registered in (True, False):
                    card = dict(role=role, registry="https://example.org/entity", has_tax_id=tax,
                                has_registration_id=registered)
                    if tax:
                        card["tax_id"] = "T"
                    if registered:
                        card["registration_id"] = "R"
                    check_card(card, "owner")
                    with self.assertRaises(ValueError):
                        check_card(dict(card, has_tax_id=not tax), "owner")
        state = dict(role="state", name="Country", institution="Office", website="https://example.org",
                     listed_address="owner", has_institution_id=False)
        check_card(state, "owner")
        for change in (dict(listed_address="different"), dict(website="file:///tmp/test"), dict(has_institution_id=True)):
            with self.assertRaises(ValueError):
                check_card(dict(state, **change), "owner")
        for invalid in (dict(role="individual", tax_id="T"), dict(role="charity", has_tax_id=False,
                        has_registration_id=False), dict(state, trust=99)):
            with self.assertRaises(ValueError):
                check_card(invalid, "owner")

    def test_activity_boundary_tie_replacement_withdrawal(self):
        registry = Registry()
        wallet = SimpleNamespace(last_owner_activity=0)
        def act(sender, kind, value, now=0):
            nonlocal registry
            registry = registry.transition(dict(target="owner", sender=sender, kind=kind, value=value,
                                                version=len(registry.cards.get("owner", []))), now, wallet, prior_transfer=False)
        act("owner", "publish", dict(role="business", website="https://example.org", has_tax_id=False,
                                     has_registration_id=False))
        act("a", "data_vote", True, 30*86400-1)
        act("b", "data_vote", False)
        ratings = lambda: registry.summary("owner", "a")["ratings"]
        self.assertEqual(ratings()["data_vote"], dict(yes=1, no=1, own=True))
        with self.assertRaises(ValueError):
            act("a", "data_vote", False, 30*86400)
        with self.assertRaises(ValueError):
            act("owner", "data_vote", True)
        with self.assertRaises(ValueError):
            act("a", "trust_vote", True)
        act("a", "data_vote", None, 30*86400)
        act("b", "data_vote", None)
        self.assertEqual(ratings()["data_vote"], dict(yes=0, no=0, own=None))
