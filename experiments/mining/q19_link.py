"""Loopback transport for Q19 direct and three-algorithm jobs and receipts."""
import argparse
from contextlib import closing
import json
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


def serve(path, ready, before_ack=None, *, port=0):
    """One request per TCP connection. Optional delivery hook runs after durable commit."""
    with closing(Pool(path)) as pool, TCPServer(("127.0.0.1", port), PoolLink) as server:
        server.pool = pool
        server.before_ack = before_ack
        ready(server.server_address)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    serve(args.db, lambda address: print(address[1], flush=True), port=args.port)
