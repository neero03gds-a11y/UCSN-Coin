#!/usr/bin/env python3
"""SIM-013 S02 T01 binary parser and exact ledger pilot (Python 3.10+).
Reads completed raw/T01 only; writes a separate SQLite database and status.
Not a Bitcoin consensus validator. Production historical extensions are separate.
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import struct
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

VERSION = "0.1.0"
SCHEMA_VERSION = "t01-ledger-v1"
GENESIS = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
ZERO = "0"*64
END = 999
MAX_MONEY = 21_000_000 * 100_000_000
MAX_RAW = 4_000_000
RESERVE = 50_000_000_000
DB_CAP = 1_000_000_000


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dsha(b):
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def display(b):
    return b[::-1].hex()


def need(condition, message):
    if not condition:
        raise ValueError(message)


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, n):
        need(0 <= n <= len(self.data)-self.pos, "Truncated serialization")
        start = self.pos
        self.pos += n
        return self.data[start:self.pos]

    def integer(self, n, signed=False):
        return int.from_bytes(self.take(n), "little", signed=signed)

    def compact(self):
        tag = self.integer(1)
        if tag < 253:
            return tag
        n = {253: 2, 254: 4, 255: 8}[tag]
        value = self.integer(n)
        need(value >= {253:253, 254:65536, 255:4294967296}[tag],
             "Noncanonical CompactSize")
        return value

    def blob(self):
        return self.take(self.compact())

    def count(self, minimum_bytes):
        n = self.compact()
        need(n <= (len(self.data)-self.pos)//minimum_bytes, "Impossible item count")
        return n


def parse_tx(r):
    start = r.pos
    version = r.integer(4, signed=True)
    segwit = r.data[r.pos:r.pos+1] == b"\0"
    if segwit:
        need(r.take(2) == b"\0\1", "Unsupported SegWit marker/flag")
    body_start = r.pos
    inputs = []
    for _ in range(r.count(41)):
        inputs.append(dict(prev=display(r.take(32)), vout=r.integer(4),
                           script=r.blob(), sequence=r.integer(4), witness=b""))
    need(bool(inputs), "Empty transaction inputs")
    outputs = []
    for _ in range(r.count(9)):
        value = r.integer(8)
        need(value <= MAX_MONEY, "Output exceeds money range")
        outputs.append((value, r.blob()))
    need(bool(outputs) and sum(x[0] for x in outputs)<=MAX_MONEY, "Invalid outputs")
    body_end = r.pos
    if segwit:
        has_witness = False
        for item in inputs:
            begin = r.pos
            count = r.count(1)
            has_witness |= count > 0
            for _ in range(count):
                r.blob()
            item["witness"] = r.data[begin:r.pos]
        need(has_witness, "Superfluous witness marker")
    lock_start = r.pos
    locktime = r.integer(4)
    whole = r.data[start:r.pos]
    stripped = (r.data[start:start+4] + r.data[body_start:body_end]
                + r.data[lock_start:r.pos])
    txid, wtxid = display(dsha(stripped)), display(dsha(whole))
    coinbase = len(inputs)==1 and inputs[0]["prev"]==ZERO and inputs[0]["vout"]==0xffffffff
    need(coinbase or all(not (x["prev"]==ZERO and x["vout"]==0xffffffff)
                         for x in inputs), "Null input in non-coinbase")
    return dict(txid=txid, wtxid=wtxid, version=version, locktime=locktime,
                inputs=inputs, outputs=outputs, coinbase=coinbase, segwit=segwit,
                size=len(whole), weight=3*len(stripped)+len(whole))


def merkle(leaves):
    need(bool(leaves), "Empty Merkle tree")
    leaves = list(leaves)
    while len(leaves)>1:
        need(all(leaves[i]!=leaves[i+1] for i in range(0,len(leaves)-1,2)),
             "Mutated Merkle tree")
        if len(leaves)%2:
            leaves.append(leaves[-1])
        leaves = [dsha(leaves[i]+leaves[i+1]) for i in range(0,len(leaves),2)]
    return leaves[0]


def parse_block(data):
    need(81 <= len(data) <= MAX_RAW, "Invalid block length")
    r = Reader(data)
    header = r.take(80)
    txs = [parse_tx(r) for _ in range(r.count(10))]
    need(r.pos==len(data), "Trailing bytes in block")
    need(txs and txs[0]["coinbase"] and not any(t["coinbase"] for t in txs[1:]),
         "Coinbase position invalid")
    need(len({t["txid"] for t in txs})==len(txs), "Duplicate txid in block")
    need(merkle(bytes.fromhex(t["txid"])[::-1] for t in txs)==header[36:68],
         "Merkle root mismatch")
    # T01 predates SegWit. General witness commitment checks are not claimed.
    weight = 4*(len(data)-sum(t["size"] for t in txs))+sum(t["weight"] for t in txs)
    return dict(
                hash=display(dsha(header)), prev=display(header[4:36]),
                version=struct.unpack_from("<i",header,0)[0], merkle=display(header[36:68]),
                timestamp=struct.unpack_from("<I",header,68)[0],
                bits=struct.unpack_from("<I",header,72)[0],
                nonce=struct.unpack_from("<I",header,76)[0],
                size=len(data), weight=weight, txs=txs)


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS blocks(
 height INTEGER PRIMARY KEY, hash TEXT UNIQUE NOT NULL, prev_hash TEXT NOT NULL,
 version INTEGER, merkle_root TEXT, timestamp_raw INTEGER, median_time_past INTEGER,
 bits INTEGER, nonce INTEGER, size INTEGER, weight INTEGER, tx_count INTEGER,
 raw_ref TEXT, raw_sha256 TEXT);
CREATE TABLE IF NOT EXISTS transactions(
 height INTEGER, tx_index INTEGER, txid TEXT, wtxid TEXT, version INTEGER, locktime INTEGER,
 coinbase INTEGER, segwit INTEGER, size INTEGER, weight INTEGER, input_count INTEGER,
 output_count INTEGER, input_sat INTEGER, output_sat INTEGER, fee_sat INTEGER,
 PRIMARY KEY(height,tx_index), UNIQUE(txid));
CREATE TABLE IF NOT EXISTS inputs(
 height INTEGER, tx_index INTEGER, vin INTEGER, prev_txid TEXT, prev_vout INTEGER,
 script_sig BLOB, sequence INTEGER, witness_serialized BLOB, creation_height INTEGER,
 creation_tx_index INTEGER, resolved_sat INTEGER, resolved_script BLOB,
 PRIMARY KEY(height,tx_index,vin));
CREATE TABLE IF NOT EXISTS outputs(
 height INTEGER, tx_index INTEGER, vout INTEGER, txid TEXT, value_sat INTEGER,
 script_pubkey BLOB, coinbase INTEGER, excluded_reason TEXT,
 PRIMARY KEY(height,tx_index,vout));
CREATE TABLE IF NOT EXISTS utxo(
 txid TEXT, vout INTEGER, creation_height INTEGER, creation_tx_index INTEGER,
 value_sat INTEGER, script_pubkey BLOB, coinbase INTEGER,
 PRIMARY KEY(txid,vout));
CREATE TABLE IF NOT EXISTS accounting(
 height INTEGER PRIMARY KEY, subsidy_limit_sat INTEGER, coinbase_sat INTEGER,
 fee_sat INTEGER, net_issuance_sat INTEGER, excluded_sat INTEGER,
 utxo_count INTEGER, utxo_value_sat INTEGER, cumulative_subsidy_limit_sat INTEGER,
 cumulative_net_issuance_sat INTEGER, cumulative_excluded_sat INTEGER);
"""


def setup(db, pin):
    db.executescript(SCHEMA)
    expected = {"schema": SCHEMA_VERSION, "chain": "bitcoin-mainnet",
                "end_height": str(END), "terminal_hash": pin}
    with db:
        old = dict(db.execute("SELECT key,value FROM meta"))
        if old:
            need(old==expected, "Existing database identity/schema mismatch")
        else:
            need(db.execute("SELECT count(*) FROM blocks").fetchone()[0]==0,
                 "Database missing identity")
            db.executemany("INSERT INTO meta VALUES (?,?)",expected.items())


def subsidy(height):
    n = height//210000
    return (50*100_000_000)>>n if n<64 else 0


def excluded(height, script):
    if height==0:
        return "genesis"
    if len(script)>10000 or script[:1]==b"\x6a":
        return "provably_unspendable"
    return None


def apply_block(db, height, block, raw_ref, raw_sha):
    """Atomic SQLite transaction per block. No script/signature validation."""
    need(0<=height<=END, "T01 range only")
    need(not any(t["segwit"] for t in block["txs"]), "Unexpected SegWit in T01")
    prev = db.execute("SELECT height,hash FROM blocks ORDER BY height DESC LIMIT 1").fetchone()
    need((prev is None and height==0 and block["prev"]==ZERO) or
         (prev is not None and height==prev[0]+1 and block["prev"]==prev[1]),
         "Noncontiguous database state")
    if height==0:
        need(block["hash"]==GENESIS, "Wrong genesis anchor")
    old = db.execute("""SELECT utxo_count,utxo_value_sat,cumulative_subsidy_limit_sat,
        cumulative_net_issuance_sat,cumulative_excluded_sat FROM accounting
        ORDER BY height DESC LIMIT 1""").fetchone() or (0,0,0,0,0)
    count, value, cumul_limit, cumul_net, cumul_excluded = old
    # MTP of previous blocks for this height; early chain uses available timestamps.
    timestamps = sorted(x[0] for x in db.execute(
        "SELECT timestamp_raw FROM blocks ORDER BY height DESC LIMIT 11"))
    mtp = timestamps[len(timestamps)//2] if timestamps else None
    fees = excluded_sum = coinbase_sum = 0
    with db:
        db.execute("INSERT INTO blocks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (height,block["hash"],block["prev"],block["version"],block["merkle"],
                    block["timestamp"],mtp,block["bits"],block["nonce"],block["size"],
                    block["weight"],len(block["txs"]),raw_ref,raw_sha))
        for i,tx in enumerate(block["txs"]):
            incoming = 0
            for j,item in enumerate(tx["inputs"]):
                resolved = (None,None,None,None)
                if not tx["coinbase"]:
                    row = db.execute("""SELECT creation_height,creation_tx_index,value_sat,
                        script_pubkey,coinbase FROM utxo WHERE txid=? AND vout=?""",
                        (item["prev"],item["vout"])).fetchone()
                    need(row is not None, "Missing or double-spent prevout")
                    ch,ci,sat,script,cb = row
                    need(not cb or height-ch>=100, "Immature coinbase spend")
                    db.execute("DELETE FROM utxo WHERE txid=? AND vout=?",
                               (item["prev"],item["vout"]))
                    incoming += sat
                    count -= 1
                    value -= sat
                    resolved = (ch,ci,sat,script)
                db.execute("INSERT INTO inputs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (height,i,j,item["prev"],item["vout"],item["script"],
                            item["sequence"],item["witness"],*resolved))
            outgoing = sum(x[0] for x in tx["outputs"])
            fee = None if tx["coinbase"] else incoming-outgoing
            if tx["coinbase"]:
                coinbase_sum = outgoing
            else:
                need(0<=incoming<=MAX_MONEY and fee>=0, "Invalid transaction balance")
                fees += fee
            db.execute("INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (height,i,tx["txid"],tx["wtxid"],tx["version"],tx["locktime"],
                        int(tx["coinbase"]),int(tx["segwit"]),tx["size"],tx["weight"],
                        len(tx["inputs"]),len(tx["outputs"]),
                        None if tx["coinbase"] else incoming,outgoing,fee))
            for j,(sat,script) in enumerate(tx["outputs"]):
                why = excluded(height,script)
                db.execute("INSERT INTO outputs VALUES (?,?,?,?,?,?,?,?)",
                           (height,i,j,tx["txid"],sat,script,int(tx["coinbase"]),why))
                if why is not None:
                    excluded_sum += sat
                else:
                    db.execute("INSERT INTO utxo VALUES (?,?,?,?,?,?,?)",
                               (tx["txid"],j,height,i,sat,script,int(tx["coinbase"])))
                    count += 1
                    value += sat
        limit = subsidy(height)
        net = coinbase_sum-fees
        need(coinbase_sum<=limit+fees,"Coinbase exceeds permitted subsidy plus fees")
        need(count>=0 and 0<=value<=MAX_MONEY,"UTXO accounting out of range")
        need(value==old[1]+net-excluded_sum,"UTXO stock reconciliation failed")
        db.execute("INSERT INTO accounting VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (height,limit,coinbase_sum,fees,net,excluded_sum,count,value,
                    cumul_limit+limit,cumul_net+net,cumul_excluded+excluded_sum))
    return count,value


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def publish(path, obj):
    tmp = path.with_name(path.name+"."+uuid4().hex+".part")
    with tmp.open("x",encoding="utf-8") as file:
        json.dump(obj,file,indent=2,sort_keys=True)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    os.replace(tmp,path)


def load_block(raw, height, prev):
    manifests = list(raw.glob(f"{height:08d}_*.json"))
    binaries = list(raw.glob(f"{height:08d}_*.bin"))
    need(len(manifests)==len(binaries)==1,"Missing or ambiguous raw/manifest")
    m = read_json(manifests[0])
    name = f"{height:08d}_{m['hash']}.bin"
    need(binaries[0].name==name and manifests[0].stem==binaries[0].stem,
         "Raw/manifest name mismatch")
    need(binaries[0].stat().st_size<=MAX_RAW,"Oversized block")
    data = binaries[0].read_bytes()
    digest = sha(data)
    need(m["height"]==height and m["filename"]==name and m["bytes"]==len(data)
         and m["sha256"]==digest and m["previous_hash"]==prev,
         "Manifest integrity mismatch")
    block = parse_block(data)
    need(block["hash"]==m["hash"] and block["prev"]==prev,"Header/chain mismatch")
    return block,name,digest


def run(root):
    raw = root/"data"/"raw"/"T01"
    output = root/"data"/"derived"/"T01"
    results = root/"results"
    acquisition = read_json(results/"T01_acquisition_status.json")
    pin = read_json(raw/"segment.json")
    terminal = pin["terminal_hash"]
    need(pin["chain"]=="bitcoin-mainnet" and pin["start_height"]==0
         and pin["end_height"]==END and pin["genesis_hash"]==GENESIS,
         "Wrong segment identity")
    need(acquisition["state"]=="complete" and acquisition["verified_block_count"]==1000
         and acquisition["last_contiguous_height"]==END
         and acquisition["terminal_hash"]==terminal
         and acquisition["last_contiguous_hash"]==terminal,
         "Acquisition incomplete: retain raw and wait for complete T01")
    output.mkdir(parents=True,exist_ok=True)
    results.mkdir(parents=True,exist_ok=True)
    need(shutil.disk_usage(output).free>=RESERVE,"Insufficient disk reserve")
    status_file = results/"T01_processing_status.json"
    db_path = output/"ledger_v1.sqlite"
    started = time.monotonic()
    count,previous = 0,ZERO

    def status(state,error=None,**extra):
        publish(status_file,dict(state=state,version=VERSION,schema=SCHEMA_VERSION,
            processed_blocks=count,expected_blocks=1000,last_height=count-1 if count else None,
            last_hash=previous if count else None,terminal_hash=terminal,
            elapsed_seconds=round(time.monotonic()-started,2),
            updated_at=datetime.now(timezone.utc).isoformat(),db=str(db_path),
            error=error,scope="T01 parser/ledger only; no full consensus or independent control",
            **extra))

    db = sqlite3.connect(db_path,timeout=1)
    try:
        # Single local operator execution; database locks reject overlapping writes.
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        page_size = db.execute("PRAGMA page_size").fetchone()[0]
        db.execute(f"PRAGMA max_page_count={DB_CAP//page_size}")
        need(db.execute("PRAGMA quick_check").fetchone()[0]=="ok","SQLite integrity error")
        setup(db,terminal)
        existing = dict(db.execute("SELECT height,hash FROM blocks"))
        need(set(existing)==set(range(len(existing))) and len(existing)<=1000,
             "Existing database has noncontiguous heights")
        status("running")
        for h in range(END+1):
            need(shutil.disk_usage(output).free>=RESERVE+16_000_000,"Disk reserve")
            block,name,digest = load_block(raw,h,previous)
            if h==0:
                need(block["hash"]==GENESIS,"Genesis mismatch")
            if h in existing:
                row = db.execute("SELECT hash,raw_sha256,tx_count FROM blocks WHERE height=?",
                                 (h,)).fetchone()
                need(row==(block["hash"],digest,len(block["txs"])),"Saved block mismatch")
            else:
                apply_block(db,h,block,name,digest)
            previous = block["hash"]
            count += 1
            if count%10==0 or count==1000:
                status("running")
        need(previous==terminal,"Terminal hash mismatch")
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","SQLite integrity error")
        last = db.execute("SELECT * FROM accounting WHERE height=?",(END,)).fetchone()
        need(last is not None,"Missing final accounting")
        actual_count,actual_value = db.execute(
            "SELECT count(*),coalesce(sum(value_sat),0) FROM utxo").fetchone()
        need((actual_count,actual_value)==(last[6],last[7]),"Final UTXO scan mismatch")
        need(actual_value==last[9]-last[10],"Cumulative issuance reconciliation")
        stats = {table:db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                 for table in ("blocks","transactions","inputs","outputs","utxo")}
        need(stats["blocks"]==1000 and db.execute(
            "SELECT count(*) FROM accounting").fetchone()[0]==1000,
            "Incomplete accounting")
        need(stats["transactions"]==db.execute("SELECT sum(tx_count) FROM blocks").fetchone()[0],
             "Transaction count reconciliation")
        db.close()
        db = None
        digest = hashlib.sha256()
        with db_path.open("rb") as file:
            for chunk in iter(lambda:file.read(1024*1024),b""):
                digest.update(chunk)
        status("complete",counts=stats,utxo_value_sat=actual_value,
               cumulative_subsidy_limit_sat=last[8],cumulative_net_issuance_sat=last[9],
               cumulative_excluded_sat=last[10],db_sha256=digest.hexdigest(),
               db_bytes=db_path.stat().st_size)
        print(status_file)
    except KeyboardInterrupt:
        status("paused","Operator interrupted")
        raise
    except Exception as exc:
        status("failed",str(exc))
        raise
    finally:
        if db is not None:
            db.close()


GENESIS_RAW = bytes.fromhex(
    "01000000"+"00"*32+
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    "29ab5f49ffff001d1dac2b7c"
    "01" "01000000" "01"+"00"*32+
    "ffffffff4d04ffff001d010445"
    "5468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f7220"
    "6f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73"
    "ffffffff01" "00f2052a01000000" "43"
    "4104678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61de"
    "b649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5fac"
    "00000000")


def synthetic_tx(height, prev=None, fee=0):
    # Non-consensus synthetic fixture; only parser/ledger tests.
    if prev is None:
        inp = b"\0"*32+b"\xff"*4+b"\x02"+height.to_bytes(2,"little")+b"\xff"*4
        sat = 50*100_000_000+fee
    else:
        inp = bytes.fromhex(prev)[::-1]+b"\0"*4+b"\0"+b"\xff"*4
        sat = 50*100_000_000-fee
    return b"\x01\0\0\0\x01"+inp+b"\x01"+sat.to_bytes(8,"little")+b"\x01\x51"+b"\0"*4


def synthetic_block(prev,h,txs):
    header = (b"\x01\0\0\0"+bytes.fromhex(prev)[::-1]+merkle(dsha(t) for t in txs)
              +struct.pack("<III",1231006505+h*600,0x1d00ffff,h))
    return header+bytes([len(txs)])+b"".join(txs)


def self_test():
    g = parse_block(GENESIS_RAW)
    need(len(GENESIS_RAW)==285 and g["hash"]==GENESIS,"Genesis fixture")
    need(g["txs"][0]["outputs"][0][0]==50*100_000_000,"Genesis subsidy")
    db = sqlite3.connect(":memory:")
    setup(db,"synthetic")
    need(apply_block(db,0,g,"fixture",sha(GENESIS_RAW))==(0,0),"Genesis excluded")
    previous = g["hash"]
    first = None
    for h in range(1,101):
        raw = synthetic_block(previous,h,[synthetic_tx(h)])
        b = parse_block(raw)
        if h==1:
            first = b["txs"][0]["txid"]
        apply_block(db,h,b,"fixture",sha(raw))
        previous=b["hash"]
    # Height 101: block-1 coinbase is mature; 1000 sat paid as fee.
    raw = synthetic_block(previous,101,[synthetic_tx(101,fee=1000),
                                         synthetic_tx(101,prev=first,fee=1000)])
    b = parse_block(raw)
    apply_block(db,101,b,"fixture",sha(raw))
    need(db.execute("SELECT fee_sat FROM accounting WHERE height=101").fetchone()[0]==1000,
         "Fee fixture")
    need(db.execute("SELECT count(*) FROM utxo WHERE txid=?",(first,)).fetchone()[0]==0,
         "Spent UTXO not removed")
    try:
        parse_block(raw[:-1]+bytes([raw[-1]^1]))
    except ValueError:
        pass
    else:
        raise AssertionError("Corruption not detected by Merkle validation")
    duplicate = synthetic_block(b["hash"],102,[synthetic_tx(102,fee=1000),
                                              synthetic_tx(102,prev=first,fee=1000)])
    try:
        apply_block(db,102,parse_block(duplicate),"fixture",sha(duplicate))
    except ValueError:
        need(db.execute("SELECT max(height) FROM blocks").fetchone()[0]==101,
             "Failed block not rolled back")
    else:
        raise AssertionError("Double spend accepted")
    need(subsidy(209999)==5_000_000_000 and subsidy(210000)==2_500_000_000,
         "Halving formula")
    db.close()
    print("PASS: real genesis bytes, synthetic ledger, Merkle corruption, mature spend, fee, rollback, halving")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(r"D:\UCSN"))
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--self-test",action="store_true")
    modes.add_argument("--run",action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        else:
            run(args.root)
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"T01 processing failed: {exc}",file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
