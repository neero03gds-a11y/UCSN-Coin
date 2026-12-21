"""Read-only timing hooks on the designated receiving full node in a loopback trial."""
from pathlib import Path
import json
import sys
from time import monotonic
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "simulations/computational/system_lab"))
import v2_node as v2

def run(output, argv):
    save = v2.Node.save_settlement
    advance = v2.Node.advance
    seen = set()
    with open(output, "x", buffering=1) as stream:
        def record(height, kind):
            now = monotonic()
            if (height, kind) not in seen:
                seen.add((height, kind))
                print(json.dumps([height, kind, now]), file=stream)

        def save_and_time(node, packet):
            save(node, packet)
            evidence = packet["settlement"]
            if len(evidence.get("hold", {})) >= 2:
                kind = "bundled" if len(evidence.get("credit", {})) >= 2 else "separate"
                record(packet["body"]["height"], kind)

        def advance_and_time(node, body, root):
            advance(node, body, root)
            record(body["height"], "credited")

        v2.Node.save_settlement = save_and_time
        v2.Node.advance = advance_and_time
        v2.main(["serve", *argv])

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2:])
