"""Loopback transport for Q19 direct and three-algorithm jobs and receipts."""
import argparse
from contextlib import closing
import json
import logging
import os
import subprocess
import time
from socketserver import StreamRequestHandler, TCPServer

from q19_pool import Pool, multi


class PoolLink(StreamRequestHandler):
    def handle(self):
        try:
            request = json.loads(self.rfile.readline(4096))
            miner = request["miner"]
            if type(miner) is not int or not 0 <= miner < multi.STRIDE:
                raise ValueError("unknown worker")
            pool = self.server.pool
            if request["op"] == "job":
                result = multi.canonical(pool.assignment(miner, request.get("mode", "direct")))
            elif request["op"] == "submit":
                key = bytes.fromhex(request["job"])
                _, result = pool.submit_receipt(key, miner, request["nonce"], request.get("proof"))
                if result is None:
                    raise ValueError("invalid share")
                if self.server.before_ack and not self.server.before_ack(result):
                    return
            else:
                raise ValueError("unknown operation")
        except (ValueError, KeyError, TypeError):
            result = b'{"error":"invalid request or share"}'
        self.wfile.write(result + b"\n")


class PoolServer(TCPServer):
    def service_actions(self):
        if time.monotonic() < self.next_delivery:
            return
        try:
            self.pool.forward_pending(self.directory)
        except (OSError, subprocess.SubprocessError) as error:
            logging.warning("Bitcoin regtest delivery deferred: %s", error)
            self.next_delivery = time.monotonic() + 1


def serve(path, ready, before_ack=None, *, port=0):
    """One request per TCP connection. Optional delivery hook runs after durable commit."""
    with closing(Pool(path)) as pool, PoolServer(("127.0.0.1", port), PoolLink) as server:
        server.pool = pool
        server.before_ack = before_ack
        server.directory = os.environ.get("UCSN_Q15_REGTEST_DIR")
        server.next_delivery = 0
        server.service_actions()
        ready(server.server_address)
        server.serve_forever(poll_interval=.1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    serve(args.db, lambda address: print(address[1], flush=True), port=args.port)
