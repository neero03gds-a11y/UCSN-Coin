"""Loopback job and receipt transport for the Q19 two-worker lab."""
from contextlib import closing
import json
from socketserver import StreamRequestHandler, TCPServer

from q19_pool import Pool


class PoolLink(StreamRequestHandler):
    def handle(self):
        try:
            request = json.loads(self.rfile.readline(4096))
            miner = request["miner"]
            if type(miner) is not int or miner not in (0, 1):
                raise ValueError("unknown worker")
            pool = self.server.pool
            if request["op"] == "job":
                row = pool.db.execute("SELECT id,header,target,share_target FROM jobs ORDER BY rowid DESC LIMIT 1").fetchone()
                if row is None:
                    raise ValueError("no issued job")
                key, header, target, limit = row
                result = json.dumps(dict(job=key.hex(), header=header.hex(), block_target=target.hex(),
                                         share_target=limit.hex(), lane=miner, stride=2)).encode("ascii")
            elif request["op"] == "submit":
                key = bytes.fromhex(request["job"])
                _, result = pool.submit_receipt(key, miner, request["nonce"])
                if result is None:
                    raise ValueError("invalid share")
                if self.server.before_ack and not self.server.before_ack(result):
                    return
            else:
                raise ValueError("unknown operation")
        except (ValueError, KeyError, TypeError):
            result = b'{"error":"invalid request or share"}'
        self.wfile.write(result + b"\n")


def serve(path, ready, before_ack=None):
    """One request per TCP connection. Optional delivery hook runs after durable commit."""
    with closing(Pool(path)) as pool, TCPServer(("127.0.0.1", 0), PoolLink) as server:
        server.pool = pool
        server.before_ack = before_ack
        ready(server.server_address)
        server.serve_forever()
