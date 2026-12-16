"""Standalone R2-P9 v2 development node. One process, identity and journal per peer."""
import argparse
import asyncio
from contextlib import ExitStack, closing
import json
import logging
import os
from pathlib import Path
import secrets
import sqlite3

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from checkpoint import CheckpointReplay, Journal, anchor, quorum as check_lab_finality
from h3_transfer_proofs import payment_network
from h3_wallet_replica import decode, digest, encode
from model import require
from system_address import identity

VERSION = "ucsn-s05-r2_v2-1"
LIMIT = 4 * 1024 * 1024
INVALID = (ValueError, KeyError, TypeError, IndexError, AssertionError, OverflowError, AttributeError)


def local_key(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "identity.db"
    require(path.is_file() or not (directory / "node.db").exists(), "missing identity for an existing journal")
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS identity(id INTEGER PRIMARY KEY CHECK(id=1), seed BLOB NOT NULL)")
        row = db.execute("SELECT seed FROM identity WHERE id=1").fetchone()
        if row:
            return Ed25519PrivateKey.from_private_bytes(row[0])
        key = Ed25519PrivateKey.generate()
        db.execute("INSERT INTO identity VALUES(1,?)", (key.private_bytes_raw(),))
        return key


def public(key):
    return key.public_key().public_bytes_raw().hex()


def signature(key, message):
    return key.sign(encode(message)).hex()


def verify(member, message, value):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(member)).verify(bytes.fromhex(value), encode(message))
    except InvalidSignature:
        raise ValueError("invalid signature") from None


def load_config(path):
    config = decode(path.read_bytes())
    require(set(config) == {"version", "genesis", "voters"} and config["version"] == VERSION,
            "wrong v2 configuration")
    voters = config["voters"]
    require(isinstance(voters, list) and len(voters) == len(set(voters)) == 3, "three distinct voters required")
    for voter in voters:
        require(bytes.fromhex(voter).hex() == voter and len(voter) == 64, "invalid voter key")
    genesis = config["genesis"]
    require({"policy", "opening"} <= genesis.keys() <= {"policy", "opening", "work_profile", "time_unit"},
            "expected genesis parameters without future blocks")
    return dict(genesis, blocks=[]), sorted(voters)


class Node:
    def __init__(self, directory, config, stack):
        self.key = local_key(directory)
        self.member = public(self.key)
        self.scenario, self.voters = load_config(config)
        manifest = identity(self.scenario, "r2_v2")
        self.network = digest([VERSION, manifest, self.voters])
        stack.enter_context(payment_network(manifest))
        lock = stack.enter_context(closing(sqlite3.connect(directory / "running.lock", timeout=0)))
        lock.execute("BEGIN EXCLUSIVE")
        self.log = stack.enter_context(closing(Journal(directory / "node.db", verify_quorum=self.quorum)))
        db = self.log.db
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS binding(id INTEGER PRIMARY KEY CHECK(id=1), network, owner)")
            db.execute("INSERT OR IGNORE INTO binding VALUES(1,?,?)", (self.network, self.member))
            require(db.execute("SELECT network,owner FROM binding").fetchone() == (self.network, self.member),
                    "journal belongs to a different network or key")
            db.execute("CREATE TABLE IF NOT EXISTS own_vote(height INTEGER PRIMARY KEY, packet BLOB NOT NULL)")
        self.cache = ExitStack()
        stack.callback(self.cache.close)
        self.restore()

    def votes(self, root, votes):
        require(isinstance(votes, list) and 1 <= len(votes) <= 3, "invalid vote count")
        members = set()
        for vote in votes:
            member = vote["member"]
            require(member in self.voters and member not in members, "unknown or duplicate voter")
            verify(member, [VERSION, "vote", self.network, root], vote["signature"])
            members.add(member)
        return members

    def quorum(self, root, votes):
        require(len(self.votes(root, votes)) >= 2, "missing voter quorum")

    def restore(self):
        self.cache.close()
        self.replay = CheckpointReplay(self.scenario, "r2_v2", ":memory:", self.cache)
        self.height, self.tip, self.block = 0, anchor(self.scenario, "r2_v2"), None
        self.balances = self.replay.engine.balances()
        self.staged = None
        for height, root, raw in self.log.records():
            record = decode(raw)
            require(height == self.height + 1 and root == digest(record["body"]), "invalid local journal")
            check_lab_finality(root, record["source_votes"])
            self.quorum(root, record["votes"])
            self.derive(record["body"], root)
            self.advance(record["body"], root)
        require(not self.height or self.balances == self.log.balances(), "local balances differ from replay")

    def derive(self, body, root):
        require(type(body["height"]) is int and body["height"] == self.height + 1 and body["prev"] == self.tip,
                "disconnected checkpoint")
        expected = self.replay.derive(body["height"], body["payload"], body.get("siblings", []),
                                      body["batch"], body["rejected"], block=body["input"])
        require(encode(expected) == encode(body) and self.replay.prev == root, "invalid v2 checkpoint")

    def advance(self, body, root):
        self.height, self.tip = body["height"], root
        if body["payload"] is not None:
            self.block = body["payload"]["h"]
        self.balances = self.replay.engine.balances()
        self.staged = None

    def packet(self, height):
        require(type(height) is int and 0 < height < 2**63, "invalid height")
        db = self.log.db
        row = db.execute("SELECT body FROM commits WHERE height=?", (height,)).fetchone()
        if not row:
            row = db.execute("SELECT packet FROM own_vote WHERE height=?", (height,)).fetchone()
        return decode(row[0]) if row else None

    def receive(self, body, votes, source_votes, *, local=False):
        require(len(encode(body)) <= LIMIT - 8192, "checkpoint exceeds S05 frame limit")
        root = digest(body)
        check_lab_finality(root, source_votes)
        members = set() if local else self.votes(root, votes)
        if body["height"] <= self.height:
            row = self.log.db.execute("SELECT root FROM commits WHERE height=?", (body["height"],)).fetchone()
            require(row == (root,), "conflicting finalized checkpoint")
            return
        require(body["height"] == self.height + 1 and body["prev"] == self.tip, "missing predecessor")
        pending = self.packet(self.height + 1)
        if pending and digest(pending["body"]) != root:
            require(len(members) >= 2, "already voted for a different candidate")
        if self.member not in self.voters and len(members) < 2:
            return
        try:
            if self.staged != root:
                if self.staged is not None:
                    self.restore()
                self.derive(body, root)
                self.staged = root
            if len(members) < 2 and self.member not in members:
                if pending:
                    own = pending["votes"][0]
                else:
                    own = dict(member=self.member, signature=signature(self.key, [VERSION, "vote", self.network, root]))
                    # Persist before making a vote visible to any peer. Survives process termination.
                    with self.log.db:
                        self.log.db.execute("INSERT INTO own_vote VALUES(?,?)",
                                            (body["height"], encode(dict(body=body, votes=[own], source_votes=source_votes))))
                votes = [*votes, own]
            if len(votes) >= 2:
                self.log.commit(dict(body=body, source_votes=source_votes,
                                     votes=sorted(votes, key=lambda v: v["member"])),
                                self.replay.engine.snapshot())
                self.advance(body, root)
                with self.log.db:
                    self.log.db.execute("DELETE FROM own_vote WHERE height<=?", (self.height,))
        except Exception:
            self.restore()
            raise

    def handle(self, request):
        require(request["network"] == self.network, "foreign network")
        op = request["op"]
        if op == "status":
            return dict(height=self.height, checkpoint=self.tip, block=self.block, balances=self.balances)
        if op == "get":
            verify(request["requester"], [VERSION, "get", self.network, request["nonce"], request["height"]],
                   request["signature"])
            return self.packet(request["height"])
        if op == "offer":
            require(self.member in self.voters, "only configured voters propose")
            record = request["record"]
            body = record["body"]
            verify(self.member, [VERSION, "offer", self.network, digest(record)], request["signature"])
            self.receive(body, [], record["votes"], local=True)
            return self.handle(dict(network=self.network, op="status"))
        raise ValueError("unknown request")


def endpoint(value):
    host, sep, port = value.rpartition(":")
    if not sep or not host or not port.isdecimal() or not 0 <= int(port) <= 65535:
        raise argparse.ArgumentTypeError("expected HOST:PORT")
    return host, int(port)


async def close_writer(writer):
    writer.close()
    try:
        await writer.wait_closed()
    except OSError:
        pass


async def call(address, network, op, *, requester=None, **args):
    nonce = secrets.token_hex(16)
    request = dict(network=network, nonce=nonce, op=op, **args)
    if requester is not None:
        request.update(requester=public(requester), signature=signature(
            requester, [VERSION, "get", network, nonce, args["height"]]))
    async with asyncio.timeout(8):
        reader, writer = await asyncio.open_connection(*address, limit=LIMIT)
        try:
            writer.write(encode(request) + b"\n")
            await writer.drain()
            reply = decode(await reader.readline())
            if "error" in reply:
                raise ValueError(reply["error"])
            data = reply["data"]
            verify(reply["member"], [VERSION, "reply", digest(request), digest(data)], reply["signature"])
            return reply["member"], data
        finally:
            await close_writer(writer)


async def serve(node, listen, peers):
    async def connected(reader, writer):
        try:
            async with asyncio.timeout(8):
                try:
                    request = decode(await reader.readline())
                    data = node.handle(request)
                    msg = [VERSION, "reply", digest(request), digest(data)]
                    reply = dict(member=node.member, data=data, signature=signature(node.key, msg))
                except INVALID as exc:
                    reply = dict(error=str(exc))
                writer.write(encode(reply) + b"\n")
                await writer.drain()
        except (TimeoutError, OSError):
            pass
        finally:
            await close_writer(writer)

    async def follow(address):
        while True:
            try:
                height = node.height + 1
                _, packet = await call(address, node.network, "get", requester=node.key, height=height)
                if packet and node.height < height:
                    require(packet["body"]["height"] == height, "wrong response height")
                    node.receive(packet["body"], packet["votes"], packet["source_votes"])
                if node.height >= height:
                    continue
            except (OSError, *INVALID) as exc:
                logging.debug("peer %s: %s", address, exc)
            await asyncio.sleep(.2)

    server = await asyncio.start_server(connected, *listen, limit=LIMIT)
    async with server, asyncio.TaskGroup() as group:
        print(json.dumps(dict(node=node.member, network=node.network, port=server.sockets[0].getsockname()[1])), flush=True)
        for peer in peers:
            group.create_task(follow(peer))
        await server.serve_forever()


def main(argv=None):
    if not __debug__:
        raise RuntimeError("v2 verification requires normal Python mode")
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    init = sub.add_parser("key", help="initialize or print this node's public identity")
    init.add_argument("--dir", type=Path, required=True)
    start = sub.add_parser("serve")
    start.add_argument("--dir", type=Path, required=True)
    start.add_argument("--config", type=Path, required=True)
    start.add_argument("--listen", type=endpoint, default=("127.0.0.1", 0))
    start.add_argument("--peer", type=endpoint, action="append", default=[])
    for action in ("status", "offer"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--connect", type=endpoint, required=True)
        cmd.add_argument("--network", required=True)
        if action == "offer":
            cmd.add_argument("--dir", type=Path, required=True)
            cmd.add_argument("record", type=Path)
    args = cli.parse_args(argv)
    if args.action == "key":
        print(public(local_key(args.dir)))
    elif args.action == "serve":
        with ExitStack() as stack:
            asyncio.run(serve(Node(args.dir, args.config, stack), args.listen, args.peer))
    else:
        fields = {}
        if args.action == "offer":
            record = decode(args.record.read_bytes())
            key = local_key(args.dir)
            fields = dict(record=record, signature=signature(key, [VERSION, "offer", args.network, digest(record)]))
        member, data = asyncio.run(call(args.connect, args.network, args.action, **fields))
        print(json.dumps(dict(node=member, **data)))
