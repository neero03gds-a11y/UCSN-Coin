"""One-process CPU time for saved proofs, excluding block decoding and I/O."""
import json
from pathlib import Path
from statistics import median
from time import process_time_ns

from auxpow import Job, valid

if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("dual_results.json").read_text())["runs"]
    for kind in ("direct", "aux"):
        pairs = []
        for row in rows:
            for packet in row["packets"]:
                if packet["proof"]["kind"] == kind:
                    raw = bytes.fromhex(packet["job"])
                    job = Job(raw[24:56], raw[56:88], int.from_bytes(raw[-32:], "big"))
                    pairs.append((job, packet["proof"]))
        times = []
        for _ in range(7):
            start = process_time_ns()
            for _ in range(200):
                for job, proof in pairs:
                    if not valid(job, proof):
                        raise ValueError("unexpected rejection")
            times.append((process_time_ns() - start) / (200 * len(pairs) * 1000))
        print(kind, "median CPU microseconds per proof", round(median(times), 3))
