"""Cross-process test fixture for Q19 miners and standalone S05 voters."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import json
import os
from pathlib import Path
import sqlite3
import time

from q19_client import request
from q19_pool import multi
from test_q15_v2 import regtest
from test_q19_client import Worker
from test_q19_regtest import event, listener


def wait_job(address, miner, mode, old):
    end = time.monotonic() + 20
    while time.monotonic() < end:
        reply = json.loads(request(address, "job", miner, mode=mode))
        if "job" in reply and reply["job"] != old:
            return reply
        time.sleep(.05)
    raise TimeoutError("no new Q19 job")


def aux_find(job):
    terms = job["terms"]
    target = int(job["block_target"], 16)
    if "bitcoin" in terms:
        target = min(target, int(terms["bitcoin"]["target"], 16))
    for nonce in range(job["lane"], 1 << 20, job["stride"]):
        proof, value = multi.calculate(bytes.fromhex(job["header"]), terms, nonce)
        if int.from_bytes(value, "big") <= target:
            return dict(job=job["job"], nonce=nonce, proof=proof)
    raise AssertionError("no AuxPoW winner in test range")


def run(test, full):
    keys = test.enable_payments(settlement=True)
    db, core = test.root / "pool.db", test.root / "core"
    modes = ("aux", "kawpow", "randomx") if full else ("aux",)
    with ExitStack() as stack, ThreadPoolExecutor(2) as threads:
        if full:
            daemon = stack.enter_context(regtest(core))
        reader, arm, stop = listener(stack, db, "stored")
        address = event(reader)
        _, a, _ = test.start(0, pool_db=db)
        _, b, _ = test.start(1, [a])
        _, c, _ = test.start(2, [a])
        bodies = []
        records = []
        last_find = None
        for height, mode in enumerate(modes, 1):
            miner = multi.MODES.index(mode)
            # Ignore the prior candidate's job if this lane had one.
            prior = json.loads(request(address, "job", miner, mode=mode)).get("job")
            workers = stack.enter_context(ExitStack())
            if mode != "aux":
                worker = Worker(workers, test.root, miner, address, follow=mode)
                test.assertEqual(json.loads(request(address, "next-job", miner, mode=mode)), {"status": "idle"})
            order = test.sign_payment(a, keys[3], 10000)
            submit = threads.submit(test.call, a, "submit", payment=order)
            job = wait_job(address, miner, mode, prior)
            if mode == "aux":
                find = aux_find(job)
                arm.set()
                sent = threads.submit(request, address, "submit", miner, **find)
                boundary, ack = event(reader)
                test.assertEqual(boundary, "stored")
                stop()
                with test.assertRaises((ConnectionError, OSError)):
                    sent.result(timeout=10)
                test.assertEqual(test.call(a)["height"], 0)
                reader, _, _ = listener(stack, db)
                address = event(reader)
                test.assertEqual(request(address, "submit", miner, **find), ack)
                if full:
                    raw = bytes.fromhex(find["proof"]["header"]) + b"\x01" + bytes.fromhex(find["proof"]["coinbase"])
                    block_hash = multi.sha256d(raw[:80])[::-1].hex()
                    until = time.monotonic() + 15
                    while multi.bitcoin.rpc(core, "getbestblockhash") != block_hash and time.monotonic() < until:
                        time.sleep(.1)
                    test.assertEqual(multi.bitcoin.rpc(core, "getblock", block_hash, "0"), raw.hex())
                    multi.bitcoin.rpc(core, "stop")
                    test.assertEqual(daemon.wait(timeout=20), 0)
            else:
                test.assertEqual(json.loads(request(address, "job", 0, mode="aux"))["status"], "unavailable")
                ack = worker.reply(timeout=450)
                job_id, nonce, stored = worker.rows()[0]
                test.assertEqual(stored, ack)
                with closing(sqlite3.connect(worker.path)) as client_db:
                    proof, = client_db.execute("SELECT proof FROM find_proofs WHERE job=? AND nonce=?",
                                               (job_id, nonce)).fetchone()
                find = dict(job=job_id.hex(), nonce=int.from_bytes(nonce, "big"), proof=json.loads(proof))
            test.assertTrue(json.loads(ack)["winner"])
            test.assertEqual(json.loads(ack)["job"], job["job"])
            try:
                submit.result(timeout=120)
            except ValueError as error:
                if "awaiting pool work" not in str(error):
                    raise
                test.call(a, "submit", payment=order)
            # Native proof verification also runs on each independent voter.
            final = test.wait(a, height, timeout=120)
            for port in (a, b, c):
                test.assertEqual(test.wait(port, height, timeout=120), final)
                body = test.call(port, "get", requester=keys[4], height=height)["body"]
                test.assertEqual(body["payload"]["work"]["proof"], find["proof"])
                test.assertEqual(body["payload"]["work"]["mode"], mode)
                test.assertEqual(body["q17"]["blocks"][0]["target"], int(job["block_target"], 16))
                test.assertEqual(body["result"]["normal"], 50 * 100000000)
                test.assertEqual(test.call(port, "submit", payment=order)["status"], "finalized")
                test.assertEqual(test.call(port), final)
            test.assertEqual(json.loads(request(address, "next-job", miner, mode=mode)), {"status": "idle"})
            workers.close()
            records.append(dict(height=height, mode=mode, receipt=json.loads(ack),
                                checkpoint=final["checkpoint"], balances_atoms=final["balances"],
                                base_reward_atoms=body["result"]["normal"]))
            bodies.append(body)
            test.assertEqual(request(address, "submit", miner, **find), ack)
            if last_find:
                old_miner, previous, old_ack = last_find
                test.assertEqual(request(address, "submit", old_miner, **previous), old_ack)
            last_find = miner, find, ack
        _, fresh, _ = test.start("pool-reader", [b])
        test.assertEqual(test.wait(fresh, len(modes), timeout=120), final)
        for h, body in enumerate(bodies, 1):
            test.assertEqual(test.call(fresh, "get", requester=keys[4], height=h)["body"], body)
        test.assertEqual(final["balances"][3:], [5000000 - len(modes)*10055, len(modes)*10000])
        if full and os.environ.get("UCSN_MINING_REPORT"):
            report = dict(blocks=records, bitcoin_regtest_block=block_hash,
                          late_reader_checkpoint=test.call(fresh)["checkpoint"],
                          final_height=final["height"], verified_voters=3)
            Path(os.environ["UCSN_MINING_REPORT"]).write_text(json.dumps(report, indent=2) + "\n")
