"""Loopback transport for Q19 direct and three-algorithm jobs and receipts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import logging
import os
import subprocess
import time
from socketserver import StreamRequestHandler, ThreadingTCPServer
from threading import Lock

from q19_pool import BitcoinUnavailable, Pool, multi


class PoolLink(StreamRequestHandler):
    def handle(self):
        try:
            request = json.loads(self.rfile.readline(4096))
            miner = request["miner"]
            if type(miner) is not int or not 0 <= miner < multi.STRIDE:
                raise ValueError("unknown worker")
            with closing(Pool(self.server.path, initialize=False)) as pool:
                if request["op"] == "job":
                    result = multi.canonical(pool.assignment(miner, request.get("mode", "direct")))
                elif request["op"] == "next-job":
                    result = multi.canonical(pool.next_assignment(miner, request["mode"]))
                elif request["op"] == "submit":
                    key = bytes.fromhex(request["job"])
                    with self.server.publication:
                        _, result = pool.submit_receipt(key, miner, request["nonce"], request.get("proof"))
                        if result is None:
                            raise ValueError("invalid share")
                        if self.server.before_ack and not self.server.before_ack(result):
                            return
                else:
                    raise ValueError("unknown operation")
        except BitcoinUnavailable:
            result = b'{"status":"unavailable","mode":"aux"}'
        except (ValueError, KeyError, TypeError):
            result = b'{"error":"invalid request or share"}'
        self.wfile.write(result + b"\n")


def deliver(path, directory, rows):
    with closing(Pool(path, initialize=False)) as pool:
        pool.deliver_parents(directory, rows)


class PoolServer(ThreadingTCPServer):
    def service_actions(self):
        if self.delivery is not None and self.delivery.done():
            try:
                self.delivery.result()
            except (OSError, subprocess.SubprocessError, RuntimeError) as error:
                logging.warning("Bitcoin regtest delivery deferred: %s", error)
                self.next_delivery = time.monotonic() + 1
            self.delivery = None
        if not self.publication.acquire(blocking=False):
            return
        try:
            self.pool.publish_pending()
            if self.directory and self.delivery is None and time.monotonic() >= self.next_delivery:
                rows = self.pool.pending_parents()
                if rows:
                    self.delivery = self.executor.submit(deliver, self.path, self.directory, rows)
        finally:
            self.publication.release()


def serve(path, ready, before_ack=None, *, port=0):
    """One SQLite connection per handler; Core RPC never owns the local mining listener."""
    with closing(Pool(path)) as pool, PoolServer(("127.0.0.1", port), PoolLink) as server, ThreadPoolExecutor(1) as executor:
        server.pool, server.path = pool, path
        server.before_ack = before_ack
        server.directory = os.environ.get("UCSN_Q15_REGTEST_DIR")
        server.executor, server.delivery = executor, None
        server.next_delivery = 0
        server.publication = Lock()
        server.service_actions()
        ready(server.server_address)
        server.serve_forever(poll_interval=.1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args(argv)
    serve(args.db, lambda address: print(address[1], flush=True), port=args.port)


if __name__ == "__main__":
    main()
