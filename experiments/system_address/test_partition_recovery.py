"""Small partition tests using the real three-member L2 stores and messages."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from test_admission_recovery import AdmissionCase
from network import batch


class PartitionCase(AdmissionCase):
    def pairs(self):
        for n, node in self.nodes.items():
            for i, body in enumerate(self.packets):
                if i != n:
                    node.ingest(body)

    def advance(self):
        with patch.object(self.nodes[2], "load", side_effect=AssertionError("read isolated store")), \
             patch.object(self.nodes[2], "save", side_effect=AssertionError("wrote isolated store")):
            return self.protocol.advance_partition(1, self.requests, [0, 1])


class Partition(PartitionCase):
    def test_wait_for_original(self):
        before = self.split()
        self.assertFalse(self.advance())
        self.assertEqual(before, [node.load() for node in self.nodes.values()])
        self.assertEqual(len(self.protocol.agree(1, self.requests)), 3)

    def test_singleton_cannot_order_even_with_all_originals(self):
        for packet in self.packets:
            self.nodes[2].ingest(packet)
        with patch.object(self.protocol, "dispatch", side_effect=AssertionError("singleton sent")):
            self.assertFalse(self.protocol.advance_partition(1, self.requests, [2]))
        self.assertTrue(all(not node.load()["rounds"] for node in self.nodes.values()))

    def test_loss_before_vote_then_retry(self):
        self.pairs()
        with patch.object(self.protocol, "dispatch", return_value=None):
            self.assertFalse(self.advance())
        self.assertTrue(all(not node.load()["rounds"] for node in self.nodes.values()))
        self.assertTrue(self.advance())

    def test_repeated_loss_during_rejoin(self):
        self.pairs()
        self.assertTrue(self.advance())
        dispatch = self.protocol.dispatch
        with patch.object(batch.Node, "start", side_effect=AssertionError("new vote")):
            for kind, reason in (("request", "incomplete returning admission"),
                                 ("cert", "order recovery incomplete")):
                def drop(nodes, messages):
                    dispatch(nodes, [m for m in messages if m["kind"] != kind])

                with patch.object(self.protocol, "dispatch", drop):
                    with self.assertRaisesRegex(ValueError, reason):
                        self.protocol.agree(1, self.requests)
                self.assertEqual(self.nodes[2].load()["epoch"], 0)
                self.assertFalse((self.protocol.path / "window1").exists())
            self.assertEqual(len(self.protocol.agree(1, self.requests)), 3)

    def test_invalid_return_is_rejected_before_relay(self):
        self.pairs()
        self.assertTrue(self.advance())
        original = {n: node.load() for n, node in self.nodes.items()}
        for name, edit in (
            ("vote", lambda s: s["rounds"].update({"1": {}})),
            ("deferred", lambda s: s["deferred"].append({})),
            ("history", lambda s: s.update(root="0"*64)),
            ("extra", lambda s: s["pending"].update({"extra": self.packets[2]})),
            ("signature", lambda s: next(iter(s["pending"].values())).update(signature="0"*64)),
        ):
            changed = deepcopy(original)
            edit(changed[2])
            with self.subTest(case=name), patch.object(self.protocol, "dispatch",
                    side_effect=AssertionError("premature relay")), self.assertRaises(ValueError):
                self.protocol.repair_partial_order(1, self.requests, changed)
        self.assertEqual(original, {n: node.load() for n, node in self.nodes.items()})


class InterruptedVote(PartitionCase):
    def test_disconnect_during_vote_before_either_certificate(self):
        self.pairs()
        # A second interruption loses all responses after the two local starts.
        dispatch = self.protocol.dispatch

        def no_replies(nodes, messages):
            dispatch(nodes, [m for m in messages if m["kind"] != "resp"])

        with patch.object(self.protocol, "dispatch", no_replies):
            with self.assertRaisesRegex(ValueError, "incomplete partition order"):
                self.advance()
        self.assertTrue(all("1" in self.nodes[n].load()["rounds"] for n in (0, 1)))
        self.assertEqual(len(self.nodes[2].load()["pending"]), 2)
        original = {n: node.load() for n, node in self.nodes.items()}
        for name, edit in (
            ("proposal", lambda s: s["rounds"]["1"].update(v="[]")),
            ("missing", lambda s: s["pending"].popitem()),
            ("phase", lambda s: s["rounds"]["1"].update(phase="unknown")),
        ):
            changed = deepcopy(original)
            edit(changed[1])
            with self.subTest(case=name), patch.object(self.protocol, "dispatch",
                    side_effect=AssertionError("premature relay")), self.assertRaises(ValueError):
                self.protocol.recover_admission(1, self.requests, changed)
        self.assertEqual(original, {n: node.load() for n, node in self.nodes.items()})
        self.assertEqual(len(self.protocol.agree(1, self.requests)), 3)
        self.assertEqual(self.protocol.mesh.stats["order_rounds_resumed"], 2)
        self.assertEqual(self.protocol.mesh.stats["order_late_starts"], 1)


class InterruptedVoteV2(InterruptedVote):
    variant = "r2_v2"


class InterruptedVoteDAG(InterruptedVote):
    variant = "dag2"


if __name__ == "__main__":
    unittest.main()
