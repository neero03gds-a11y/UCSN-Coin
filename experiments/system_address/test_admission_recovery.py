"""Small admission regressions using the same verifier, stores and mesh as the trial."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from admission_recovery import NoticeProtocol, no_sign, scenario
from checkpoint import opening
from network import decode, old, request_proof, request_ref
from system_address import identity
from h3_transfer_proofs import payment_network


class AdmissionCase(unittest.TestCase):
    variant = "r2_v1"

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(TemporaryDirectory()))
        data = scenario(self.variant)
        stack.enter_context(payment_network(identity(data, self.variant)))
        self.protocol = NoticeProtocol(stack, root, self.variant, 1, False, len(data["opening"]),
                                       settlement_path=root)
        block = data["blocks"][0]
        self.requests = opening(data).requests(block, block["clock"][1])
        self.protocol.requests.update(self.requests)
        self.nodes = self.protocol.replicas
        self.packets = [decode(request_proof(self.protocol.runtime.owners[r["source"]], r))
                        for r in self.requests.values()]
        self.assertEqual(len(self.packets), 3)
        stack.enter_context(no_sign())

    def split(self):
        for n, packet in enumerate(self.packets):
            self.nodes[n].ingest(packet)
        return [node.load() for node in self.nodes.values()]


class Admission(AdmissionCase):
    def test_marker_blocks_accidental_fresh_submission_after_total_loss(self):
        self.protocol.mark_submission(1)
        with self.assertRaisesRegex(ValueError, "missing original signed request"):
            self.protocol.agree(1, self.requests)
        self.assertTrue(all(not node.load()["rounds"] for node in self.nodes.values()))

    def test_invalid_duplicate_blocks_relay_even_with_a_good_copy(self):
        self.split()
        packet = self.packets[0]
        node = self.nodes[2]
        node.ingest(packet)
        state = node.load()
        state["pending"][request_ref(packet["request"])]["signature"] = "0"*64
        node.save(state)
        with patch.object(self.protocol, "dispatch", side_effect=AssertionError("premature relay")):
            with self.assertRaisesRegex(ValueError, "invalid signed admission"):
                self.protocol.agree(1, self.requests)

    def test_lost_relays_leave_queues_intact_and_repair_can_retry(self):
        before = self.split()
        with patch.object(self.protocol, "dispatch", return_value=None):
            with self.assertRaisesRegex(ValueError, "incomplete admission"):
                self.protocol.agree(1, self.requests)
        self.assertEqual(before, [node.load() for node in self.nodes.values()])
        certs = self.protocol.agree(1, self.requests)
        self.assertEqual(len(certs), 3)
        for cert in certs:
            self.assertCountEqual(decode(cert["value"]), self.packets)
        self.assertTrue(all(not node.load()["pending"] for node in self.nodes.values()))


if __name__ == "__main__":
    unittest.main()
