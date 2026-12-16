import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("cryptography"), "Q17 lab requires cryptography")
class PoolIdentityTests(unittest.TestCase):
    def test_cross_pool_and_request_isolation(self):
        import q17_neighbor_probe as q
        key = q.Ed25519PrivateKey.from_private_bytes(b"2" * 32)
        pool = key.public_key().public_bytes_raw()
        signed = q.make_sample(3, 10, 11, signing_key=key)
        request = q.REQUEST.pack(1, pool, 8, 3)
        response = q.wrap(request, signed)
        self.assertTrue(q.check_reply(request, response, 3, 11, pool))
        self.assertFalse(q.check_reply(request, response, 3, 11, q.POOL_ID))
        self.assertFalse(q.check_reply(request, q.wrap(request, q.make_sample(3,10,11)), 3, 11, pool))
        self.assertFalse(q.check_reply(q.REQUEST.pack(1, pool, 9, 3), response, 3, 11, pool))

    def test_pool_bursts_share_one_scheduler(self):
        from q17_multipool import TrialMesh, SystemProbe, previous as q
        mesh = TrialMesh(period=8)
        mesh.t = 39
        keys = [q.KEY, q.Ed25519PrivateKey.from_private_bytes(b"2" * 32)]
        probes = []
        for i,key in enumerate(keys):
            pool = key.public_key().public_bytes_raw()
            request = q.REQUEST.pack(1, pool, i, 1)
            probes.append(SystemProbe(mesh, request, lambda t:t//40, i, expected_pool=pool))
            probes[-1].launch()
        mesh.drain()
        for i,probe in enumerate(probes):
            probe.offer(q.make_sample(1, 0, i, signing_key=keys[i]))
        mesh.drain()
        self.assertEqual(mesh.cpu.period, 8)
        self.assertEqual([p.verdict for p in probes], ["on_time", "on_time"])
        self.assertLessEqual(mesh.cpu.report()["cpu_max_node_slot_msu"], 8000)
