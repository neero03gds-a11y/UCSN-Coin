"""Focused regressions for the opt-in Q17 transport lab."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("cryptography"), "Q17 lab requires cryptography")
class TestQ17SystemTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import q17_neighbor_probe
        from q17_system_transport import SystemProbe
        from q17_v2_load import MeasuredMesh
        cls.q17 = q17_neighbor_probe
        cls.probe_type = SystemProbe
        cls.mesh_type = MeasuredMesh

    def setUp(self):
        self.mesh = self.mesh_type("r2_v2")
        self.mesh.t = 39
        self.request = self.q17.REQUEST.pack(1, self.q17.POOL_ID, 123, 1)
        self.probe = self.probe_type(self.mesh, self.request, lambda t: t // 40, 123)
        self.probe.launch()
        self.mesh.drain()

    def test_return_path_and_freshness(self):
        self.probe.offer(self.q17.make_sample(0, 7, 123))
        self.probe.offer(self.q17.make_sample(1, 7, 122))
        self.assertNotIn("share_ready", self.probe.events)
        self.probe.offer(self.q17.make_sample(1, 7, 123))
        self.mesh.drain()
        self.assertEqual(self.probe.verdict, "on_time")
        self.assertEqual(len(self.mesh.system_edges), 9)
        self.assertTrue(set(self.mesh.system_edges) <= self.mesh.extra)

    def test_late_valid_proof(self):
        self.mesh.t = self.probe.deadline
        self.probe.offer(self.q17.make_sample(self.mesh.t // 40, 7, 123))
        self.mesh.drain()
        self.assertEqual(self.probe.verdict, "late")

    def test_expired_request_stays_unresolved(self):
        self.mesh.t = self.probe.deadline + 1
        self.probe.offer(self.q17.make_sample(self.mesh.t // 40, 7, 123))
        self.mesh.drain()
        self.assertIsNone(self.probe.verdict)
        self.assertNotIn("share_ready", self.probe.events)

    def test_other_classes_cannot_use_system_edges(self):
        from network import BLOCK, Mesh, USER
        for kind in (USER, BLOCK):
            with self.assertRaises(ValueError):
                Mesh.packet(self.mesh, kind, [0, 10], b"x", self.fail)

    def test_healthy_observation_sends_no_probe(self):
        phase, shares = self.q17.trace(402, 0)
        row = self.q17.episode("healthy", phase, shares, 402 << 32,
                               send_query=lambda *_: self.fail("unexpected Q17 request"))
        self.assertIsNone(row["sent"])


if __name__ == "__main__":
    unittest.main()
