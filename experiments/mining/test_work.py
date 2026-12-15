"""Reproduce the lab results and check the proposed Q15 byte format."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from work import Job, LIMIT, lanes, search, verify

CASES = json.loads(Path(__file__).with_name("vectors.json").read_text(encoding="utf-8"))


def unpack(v):
    header = bytes.fromhex(v["header"])
    return Job(header[-96:-64], header[-64:-32], int.from_bytes(header[-32:], "big"))


class WorkTest(unittest.TestCase):
    def test_reference_format_and_minimum(self):
        for case in CASES:
            for v in case["vectors"]:
                job = unpack(v)
                header = job.header()
                self.assertEqual(header.hex(), v["header"])
                self.assertEqual(header[:-96], b"UCSN-S04-LAB-SHA256D-v1\x00")
                self.assertEqual(job.target, (1 << 244) - 1)
                proof = bytes.fromhex(v["proof"])
                nonce = v["nonce"].to_bytes(8, "big")
                self.assertEqual(proof, sha256(header).digest() + nonce)
                self.assertEqual(sha256(sha256(header + nonce).digest()).hexdigest(), v["sha256d"])
                self.assertEqual(search(job, range(65536)), proof)
                self.assertEqual(verify(job, proof), "valid")
                self.assertEqual(verify(job, proof), "valid")  # pure, no payout side effects
                self.assertEqual(verify(job, proof[:32] + bytes(8)), "above-target")

    def test_all_foreign_pairs_and_single_field_changes(self):
        vectors = [v for case in CASES for v in case["vectors"]]
        self.assertEqual(len({v["header"] for v in vectors}), 12)
        for v in vectors:
            job, proof = unpack(v), bytes.fromhex(v["proof"])
            for other in vectors:
                if other is not v:
                    self.assertEqual(verify(unpack(other), proof), "different-job")
            for changed in (replace(job, manifest_hash=bytes(32)),
                            replace(job, block_hash=bytes(32)), replace(job, target=job.target+1)):
                self.assertEqual(verify(changed, proof), "different-job")

    def test_strict_input_and_exhaustion(self):
        v = CASES[0]["vectors"][0]
        job, proof = unpack(v), bytes.fromhex(v["proof"])
        for bad in (None, True, proof.hex(), bytearray(proof), proof[:-1], proof+b"\x00",
                    {"auxpow": proof}):
            self.assertEqual(verify(job, bad), "malformed")
        for bad in (False, True, 0, -1, 1 << 256, 1.0):
            with self.assertRaises(ValueError):
                replace(job, target=bad)
        with self.assertRaises(ValueError):
            replace(job, block_hash=bytes(31))
        for bad in (True, -1, LIMIT):
            with self.assertRaises(ValueError):
                search(job, [bad])
        self.assertIsNone(search(job, range(v["nonce"])))

    def test_target_is_inclusive(self):
        job = unpack(CASES[0]["vectors"][0])
        for offset, result in ((-1, "valid"), (0, "valid"), (1, "above-target")):
            with patch("work.sha256d", return_value=(job.target + offset).to_bytes(32, "big")):
                proof = sha256(job.header()).digest() + bytes(8)
                self.assertEqual(verify(job, proof), result)
                self.assertEqual(search(job, range(1)), proof if offset <= 0 else None)

    def test_partition_coverage_and_bounds(self):
        for start, stop in ((0, 0), (0, 3), (11, 104), (LIMIT-11, LIMIT), (0, 65536)):
            for count in (1, 2, 7):
                self.assertEqual(sorted(n for lane in lanes(start, stop, count) for n in lane),
                                 list(range(start, stop)))
        for args in ((1, 0, 1), (-1, 1, 1), (0, LIMIT+1, 1), (0, 1, 0), (0, 1, True)):
            with self.assertRaises(ValueError):
                lanes(*args)

    def test_regenerate_from_journals(self):
        from trial import run
        self.assertEqual(run(), CASES)
