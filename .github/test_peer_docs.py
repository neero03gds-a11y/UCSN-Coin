import unittest
from unittest.mock import patch

import check_peer_docs as check


class ReviewTests(unittest.TestCase):
    def test_change_classes(self):
        old = {"old": 1, "same": 2, "edited": 3}
        new = {"new": 1, "same": 2, "edited": 4}
        self.assertEqual(check.changes(old, new),
                         [("M", "edited"), ("A", "new"), ("D", "old")])

    def test_public_documents_only(self):
        files = ["README.md", "docs/new", "decisions/hu/rules.json", "research/report.md",
                 ".github/ucsn-reviewed.json", "app/main.py"]
        tree = [{"path": p, "type": "blob", "mode": "100644", "sha": "a"*40} for p in files]
        with patch.object(check, "fetch", return_value={"truncated": False, "tree": tree}):
            self.assertEqual(set(check.documents("peer", "a"*40)), set(files[:4]))
        with patch.object(check, "fetch", return_value={"truncated": True, "tree": tree}):
            with self.assertRaises(ValueError):
                check.documents("peer", "a"*40)

    def test_pins(self):
        for local in check.PEERS:
            with self.assertRaises(ValueError):
                check.review(local, {})
        with self.assertRaises(ValueError):
            check.revision("main")
