"""Integration regressions for shared-payment blocks on v2."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from q18_peer_order import (candidate, fixtures, initial_blocks, Rules, identity, encode,
                            decode, i1, payment_network, LocalBlocks, SystemIndex)
from h3_i3b3_local_blocks import frames, parent_block
from h3_i3b3_serialized_stage import SerializedLedger
from h3_l2_canonical import request_ref, decision_ref
from ucsn_units import ATOMS
from network import Mesh
from relaxed_links import fcc_distance


class SharedPaymentBlocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        data, (a, _) = fixtures(Path(tmp.name))
        cls.manifest = identity(data, "r2_v2")
        cls.rules = Rules(cls.manifest, encode)
        cls.genesis = initial_blocks("3D")
        cls.k = len(cls.genesis)
        cls.seed = a["seed"]
        cls.runtime = i1.Runtime(len(data["opening"]), 1)
        request = a["proofs"][0]["request"]["request"]
        cls.runtime.requests[request["tx"]] = request
        tick = a["tick"] + 1
        cls.a = candidate(a, a, 0, cls.k, tick, cls.rules, cls.genesis, "direct")
        cls.b = candidate(a, a, 1, cls.k, tick, cls.rules, cls.genesis, "aux")
        sibling = parent_block(decode(cls.b))
        # A child which specifically requires B at the colliding numeric slot.
        p = a["parents"][0]
        parents = {p:cls.genesis[p], cls.k:sibling}
        coord = next(b.coord for b in cls.genesis if all(
            1 <= fcc_distance(b.coord, parent.coord) <= 2 for parent in parents.values()))
        anchor = dict(a, parents=[p,cls.k], geom=[p,cls.k], temp=[], coord=list(coord),
                      parent_hashes=[v.h.hex() for v in parents.values()])
        cls.child = candidate(anchor, a, 1, cls.k+1, tick+1, cls.rules, parents, "aux")

    def test_interleaved_transport_and_missing_sibling(self):
        with TemporaryDirectory() as work, payment_network(self.manifest):
            mesh = Mesh("r2_v2", False)
            # Inject the already propagated frame streams at every receiver.
            with closing(SerializedLedger("r2", self.seed, mesh.base, {}, lambda *args: None,
                                          Path(work), {}, Counter(), parallel_blocks=True)) as ledger:
                def pieces(raw):
                    body = decode(raw)
                    return frames(raw, body["k"], body["root"])
                aa, bb, cc = map(pieces, (self.a, self.b, self.child))
                a, b = map(decode, (self.a, self.b))
                self.assertEqual((a["coord"], a["k"]), (b["coord"], b["k"]))
                self.assertNotEqual(a["h"], b["h"])
                self.assertEqual(a["tx"], b["tx"])
                self.assertEqual(a["proofs"], b["proofs"])
                proof, = a["proofs"]
                signed = proof["request"]["request"]
                self.assertEqual((signed["amount"], signed["fee"]), (10 * ATOMS, ATOMS // 20))
                for n, peer in enumerate(ledger.peers):
                    peer.runtime = self.runtime
                    peer.work_rules = self.rules
                    SystemIndex(peer, self.manifest["system_address"], self.runtime.owners)
                    left,right = (aa,bb) if n%2==0 else (bb,aa)
                    for packet in cc + left[:-1] + right[:-1] + [left[-1]]:
                        ledger.receive_bytes(n, packet, 1)
                    if n%2==0:
                        self.assertIsNone(peer.raw(self.k+1))
                    ledger.receive_bytes(n, right[-1], 2)
                    for packet in right:
                        ledger.receive_bytes(n, packet, 3)
                    self.assertFalse(ledger.waiting[n])
                    self.assertFalse(ledger.partial[n])
                    for raw in (self.a,self.b,self.child):
                        body = decode(raw)
                        self.assertEqual(peer.raw(body["k"],body["h"]),raw)
                    first = b if n % 2 else a
                    self.assertEqual(peer.db.execute("SELECT j,h,request,credit FROM first_payment").fetchall(),
                                     [(signed["tx"], first["h"], request_ref(signed), decision_ref(proof["credit"]))])
                ledger.audit_durable({0})

    def test_upgrade_legacy_store(self):
        with TemporaryDirectory() as work, payment_network(self.manifest):
            path = Path(work)/"old.db"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE blocks(k INTEGER PRIMARY KEY,h TEXT UNIQUE,body BLOB NOT NULL)")
                db.execute("CREATE TABLE recorded(j INTEGER PRIMARY KEY,k INTEGER NOT NULL)")
                db.execute("INSERT INTO blocks VALUES(?,?,?)",(self.k,decode(self.a)["h"],self.a))
                db.execute("INSERT INTO recorded VALUES(0,?)",(self.k,))
            for _ in range(2):
                with closing(LocalBlocks(path,"r2",self.seed,self.genesis,runtime=self.runtime,
                                         parallel_blocks=True)) as peer:
                    peer.work_rules = self.rules
                    self.assertIn(peer.accept(self.b),("accepted","duplicate"))
                    self.assertEqual(peer.db.execute("SELECT j,h FROM first_payment").fetchall(),
                                     [(0,decode(self.a)["h"])])
                    self.assertEqual(peer.snapshot()[1],[(0,self.k)])
