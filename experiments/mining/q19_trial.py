"""Mine three real v2 lab candidates with two workers; optionally stop after the second."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from multiprocessing import get_context
from pathlib import Path
import sys
from unittest.mock import patch

from q19_pool import Pool, share_target
from trial import LAB, decode, encode, execute, require
from work import lanes, sha256d
from network import Protocol
from system_address import work_profile

PROFILE = "q17-retarget-v1"


def scenario():
    data = decode((LAB / "scenario.json").read_bytes())
    data.update(time_unit="ms", work_profile=PROFILE)
    data["blocks"] = [dict(miner=0, clock=[t-1, t, t+1], work_mode="direct",
                           payments=[[3*i, 1, 2, 1000, 50]])
                      for i, t in enumerate((1000, 9000, 10000))]
    return data


def mine(header, target, miner):
    ordinary = []
    for nonce in lanes(0, 1 << 20, 2)[miner]:
        value = int.from_bytes(sha256d(header + nonce.to_bytes(8, "big")), "big")
        if value <= target:
            if len(ordinary) == 2:
                return ordinary, nonce
        elif value <= share_target(target) and len(ordinary) < 2:
            ordinary.append(nonce)
    raise RuntimeError("two-worker search exhausted")


def late_submissions(pool, saved, current):
    key = bytes.fromhex(saved["key"])
    miner = saved["winner"]
    own, other = saved["work"][miner], saved["work"][1-miner]
    require(saved["target"] < current.target, "expected a real Q17 target change")
    # Prove the old pool limit matters with a value between the old and new limits.
    header = bytes.fromhex(saved["header"])
    for nonce in lanes(0, 1 << 20, 2)[0]:
        value = int.from_bytes(sha256d(header + nonce.to_bytes(8, "big")), "big")
        if share_target(saved["target"]) < value <= share_target(current.target):
            require(pool.submit(key, 0, nonce) == "invalid", "applied new limit to old work")
            break
    else:
        raise RuntimeError("missing boundary control")
    require(pool.submit(key, miner, own[0][0]) == "duplicate", "recredited old share")
    require(pool.submit(key, miner, own[1]) == "duplicate", "recredited old winning share")
    for worker, late in ((miner, own[0][1]), (1-miner, other[1])):
        require(pool.submit(key, worker, late) == "share", "missing valid late contribution")
        require(pool.submit(key, worker, late) == "duplicate", "duplicate late contribution")
    require(pool.block_proof(key) == key + own[1].to_bytes(8, "big"), "changed selected block proof")


def run(folder, count=3):
    data = scenario()
    data["blocks"] = data["blocks"][:count]
    rules_type = work_profile(data, "r2_v2").Rules
    delayed = folder / "second-worker-job.json"
    publish = Protocol.publish
    with closing(Pool(folder / "pool.db")) as pool, ProcessPoolExecutor(
            max_workers=2, mp_context=get_context("spawn")) as workers:
        def seal(rules, candidate, mode):
            require(mode == "direct", "direct pool trial")
            job = rules.job(candidate, rules.tip, rules.target)
            key = pool.issue(job)
            height = candidate["tx"][0] // 3 + 1
            futures = [workers.submit(mine, job.header(), job.target, i) for i in range(2)]
            found = [future.result() for future in futures]
            winner = (height - 1) % 2  # Control the delivery order independently of worker scheduling.
            if height == 3:
                late_submissions(pool, decode(delayed.read_bytes()), job)
            for miner, (ordinary, _) in enumerate(found):
                require(pool.submit(key, miner, ordinary[0]) == "share", "share rejected")
                require(pool.submit(key, miner, ordinary[0]) == "duplicate", "recredited share")
            solution = found[winner][1]
            require(pool.submit(key, winner, solution) == "block", "winning share rejected")
            require(pool.submit(key, winner, solution) == "duplicate", "recredited block")
            if height == 2:
                # The worker retains its own submissions across the pool process exit.
                delayed.write_bytes(encode(dict(key=key.hex(), header=job.header().hex(),
                                                target=job.target, winner=winner, work=found)))
            proof = dict(kind="direct", work=pool.block_proof(key).hex())
            return rules.encode(dict(candidate, work=dict(anchor=rules.tip, proof=proof)))

        def publish_and_retry(protocol, producer, results):
            current = publish(protocol, producer, results)
            key = bytes.fromhex(current["work"]["proof"]["work"])[:32]
            require(pool.block_proof(key).hex() == current["work"]["proof"]["work"], "pool/ledger mismatch")
            if current["tx"] == [6]:
                # Redeliver the previous winner after retarget, including on cold-started voters.
                old = decode((folder / "previous-block.json").read_bytes())
                held = decode(delayed.read_bytes())
                prior_key = bytes.fromhex(held["key"])
                candidate = dict(old)
                envelope = candidate.pop("work")
                nonce = held["work"][1-held["winner"]][1]
                extra = dict(envelope, proof=dict(kind="direct", work=(prior_key + nonce.to_bytes(8, "big")).hex()))
                old["work"]["proof"]["work"] = pool.block_proof(prior_key).hex()
                for peer in protocol.blocks.peers[:3]:
                    require(peer.work_rules.check(candidate, extra), "invalid alternate historical proof")
                    require(peer.accept(encode(dict(candidate, work=extra))) is False, "block counted twice")
                    require(peer.accept(encode(old)) == "duplicate", "redelivery created another block")
            if current["tx"] == [3]:
                (folder / "previous-block.json").write_bytes(encode(current))
            return current

        with patch.object(rules_type, "seal", seal), patch.object(Protocol, "publish", publish_and_retry):
            return execute(data, "r2_v2", folder / "node", faults=False)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    result = run(folder, int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    print(result.get("checkpoint") or result["replay"]["checkpoint"])
