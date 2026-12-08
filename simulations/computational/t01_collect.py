#!/usr/bin/env python3
"""SIM-013 T01: operator-run, resumable BTC mainnet raw acquisition.

Python 3.10+, standard library only. Run locally after operator approval.
No MCP permission changes; no production raw-data deletion.
Header/continuity checks are acquisition checks, not consensus validation.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from uuid import uuid4

VERSION = "0.1.0"
API = "https://blockstream.info/api"
GENESIS = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
END = 999
CAP = 1_000_000_000
RESERVE = 50_000_000_000
MAX_BLOCK = 4_000_000
HASH = re.compile(r"[0-9a-f]{64}")


def utc():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def header_hash(data):
    if not 81 <= len(data) <= MAX_BLOCK:
        raise ValueError("Invalid raw block length")
    return hashlib.sha256(hashlib.sha256(data[:80]).digest()).digest()[::-1].hex()


def check_block(data, expected, previous):
    if header_hash(data) != expected:
        raise ValueError("Block header hash mismatch")
    if data[4:36][::-1].hex() != previous:
        raise ValueError("Previous block hash mismatch")


def json_bytes(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def publish(path, data, replace=False):
    """Write and fsync a unique staging file; never replace completed raw data."""
    tmp = path.with_name(path.name + "." + uuid4().hex + ".part")
    with tmp.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    if replace:
        os.replace(tmp, path)
    elif os.name == "nt":
        os.rename(tmp, path)  # Windows fails if destination exists.
    else:
        os.link(tmp, path)  # Atomic no-overwrite publication on POSIX.
        tmp.unlink()       # Only our temporary link, not the completed file.


@contextmanager
def process_lock(path):
    with path.open("a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if not lock.tell():
            lock.write(b"\0")
            lock.flush()
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield  # Closing the descriptor releases the lock, including on failure.


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Esplora:
    def __init__(self):
        self.opener = urllib.request.build_opener(NoRedirect())
        self.retries = 0

    def __call__(self, path, limit):
        url = API + path
        for attempt in range(5):
            time.sleep(1.0)  # Sequential conservative initial pacing.
            request = urllib.request.Request(
                url, headers={"User-Agent": "UCSN-SIM013-T01/0.1",
                              "Accept-Encoding": "identity"})
            try:
                with self.opener.open(request, timeout=30) as reply:
                    if reply.status != 200:
                        raise ValueError("Unexpected HTTP status")
                    data = reply.read(limit + 1)
                    if len(data) > limit:
                        raise ValueError("Response exceeds byte cap")
                    return data
            except urllib.error.HTTPError as error:
                if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                    raise
                delay = min(60, 2 ** (attempt + 1))
                retry_after = error.headers.get("Retry-After")
                if retry_after:
                    try:
                        seconds = int(retry_after)
                    except ValueError:
                        seconds = (parsedate_to_datetime(retry_after) -
                                   datetime.now(timezone.utc)).total_seconds()
                    delay = max(delay, seconds)
                if delay > 60:
                    raise RuntimeError("Provider requests a longer pause; stop")
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == 4:
                    raise
                delay = min(60, 2 ** (attempt + 1))
            self.retries += 1
            time.sleep(delay)
        raise RuntimeError("Retry limit reached")


def get_hash(fetch, height):
    value = fetch("/block-height/" + str(height), 128).decode("ascii").strip()
    if HASH.fullmatch(value) is None:
        raise ValueError("Unexpected height lookup response")
    return value


def acquire(root, fetch, end=END, cap=CAP, reserve=RESERVE):
    raw = root / "data" / "raw" / "T01"
    results = root / "results"
    raw.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    status_file = results / "T01_acquisition_status.json"
    with process_lock(results / "T01_acquisition.lock"):
        started = time.monotonic()
        used = sum(p.stat().st_size for p in raw.rglob("*") if p.is_file())
        total = count = 0
        previous = "0" * 64
        terminal = None

        def status(state, error=None):
            value = dict(state=state, version=VERSION, chain="bitcoin-mainnet",
                         start_height=0, end_height=end, verified_block_count=count,
                         last_contiguous_height=count - 1 if count else None,
                         last_contiguous_hash=previous if count else None,
                         terminal_hash=terminal, raw_block_bytes=total,
                         directory_bytes=used, cap_bytes=cap, reserve_bytes=reserve,
                         free_bytes=shutil.disk_usage(raw).free,
                         elapsed_seconds=round(time.monotonic() - started, 2),
                         retries=getattr(fetch, "retries", 0), updated_at=utc(),
                         source=API, manifest_path=str(raw), error=error,
                         validation="header_and_continuity_only")
            publish(status_file, json_bytes(value), replace=True)

        def save(path, data):
            nonlocal used
            if used + len(data) > cap:
                raise RuntimeError("T01 directory budget would be exceeded")
            if shutil.disk_usage(raw).free - len(data) < reserve:
                raise RuntimeError("HDD minimum free space would be breached")
            publish(path, data)
            used += len(data)

        def inspect(height, block_hash, data):
            check_block(data, block_hash, previous)
            if height == 0 and block_hash != GENESIS:
                raise ValueError("Wrong mainnet genesis")
            if height == end and block_hash != terminal:
                raise ValueError("Pinned terminal hash mismatch")

        try:
            if used > cap or shutil.disk_usage(raw).free < reserve:
                raise RuntimeError("Insufficient initial disk budget")
            status("running")
            pin_path = raw / "segment.json"
            remote_terminal = get_hash(fetch, end)
            if pin_path.exists():
                pin = read_json(pin_path)
                expected = dict(chain="bitcoin-mainnet", start_height=0,
                                end_height=end, source=API,
                                terminal_hash=remote_terminal, genesis_hash=GENESIS)
                if any(pin.get(k) != v for k, v in expected.items()):
                    raise ValueError("Existing segment pin conflicts with source/config")
            else:
                pin = dict(chain="bitcoin-mainnet", start_height=0, end_height=end,
                           source=API, terminal_hash=remote_terminal,
                           genesis_hash=GENESIS, created_at=utc(), version=VERSION)
                save(pin_path, json_bytes(pin))
            terminal = pin["terminal_hash"]
            status("running")

            for height in range(end + 1):
                prefix = f"{height:08d}_"
                manifests = list(raw.glob(prefix + "*.json"))
                binaries = list(raw.glob(prefix + "*.bin"))
                if len(manifests) > 1 or len(binaries) > 1:
                    raise ValueError(f"Ambiguous files at height {height}")
                if manifests:
                    record = read_json(manifests[0])
                    block_hash = record["hash"]
                    if not HASH.fullmatch(block_hash):
                        raise ValueError("Invalid manifest hash")
                    binary = raw / (prefix + block_hash + ".bin")
                    manifest = raw / (prefix + block_hash + ".json")
                    if manifests[0] != manifest or binaries != [binary]:
                        raise ValueError("Manifest/raw filename mismatch or missing block")
                    if binary.stat().st_size > MAX_BLOCK:
                        raise ValueError("Existing raw block too large")
                    data = binary.read_bytes()
                    inspect(height, block_hash, data)
                    expected = dict(height=height, hash=block_hash,
                                    previous_hash=previous, filename=binary.name,
                                    bytes=len(data), sha256=sha(data),
                                    height_url=API + f"/block-height/{height}",
                                    raw_url=API + f"/block/{block_hash}/raw")
                    if any(record.get(k) != v for k, v in expected.items()):
                        raise ValueError(f"Manifest checksum/metadata mismatch at {height}")
                else:
                    block_hash = get_hash(fetch, height)
                    binary = raw / (prefix + block_hash + ".bin")
                    manifest = raw / (prefix + block_hash + ".json")
                    data = fetch(f"/block/{block_hash}/raw", MAX_BLOCK)
                    inspect(height, block_hash, data)
                    if binaries:
                        # Recover a crash between binary and manifest publication.
                        if binaries != [binary] or binary.stat().st_size != len(data):
                            raise ValueError("Uncommitted raw file conflicts with source")
                        if binary.read_bytes() != data:
                            raise ValueError("Uncommitted raw file differs from source")
                    else:
                        save(binary, data)
                    record = dict(height=height, hash=block_hash,
                                  previous_hash=previous, filename=binary.name,
                                  bytes=len(data), sha256=sha(data), retrieved_at=utc(),
                                  height_url=API + f"/block-height/{height}",
                                  raw_url=API + f"/block/{block_hash}/raw", version=VERSION)
                    save(manifest, json_bytes(record))
                previous = block_hash
                count += 1
                total += len(data)
                status("running")

            if count != end + 1 or previous != terminal:
                raise ValueError("Incomplete chain")
            if get_hash(fetch, end) != terminal:
                raise ValueError("Source terminal changed")
            status("complete")
        except KeyboardInterrupt:
            status("paused", "Operator interrupted")
            raise
        except Exception as error:
            status("failed", str(error))
            raise
        return read_json(status_file)


def self_test():
    """Offline synthetic bodies: test acquisition plumbing, not BTC consensus."""
    header = bytes.fromhex(
        "01000000" + "00"*32 +
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a" +
        "29ab5f49ffff001d1dac2b7c")
    blocks = [header + b"\x01"]
    assert header_hash(blocks[0]) == GENESIS
    for i in (1, 2):
        blocks.append(b"\x01\0\0\0" + bytes.fromhex(header_hash(blocks[-1]))[::-1]
                      + bytes([i])*44 + b"\x01")
    hashes = [header_hash(b) for b in blocks]
    failed = False

    def fetch(path, limit):
        nonlocal failed
        if path.startswith("/block-height/"):
            return hashes[int(path.rsplit("/", 1)[1])].encode("ascii")
        h = path.split("/")[2]
        if h == hashes[1] and not failed:
            failed = True
            raise OSError("Simulated interruption")
        return blocks[hashes.index(h)]

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        try:
            acquire(root, fetch, end=2, cap=100_000, reserve=0)
        except OSError:
            pass
        else:
            raise AssertionError("Expected simulated interruption")
        p = root / "results" / "T01_acquisition_status.json"
        assert read_json(p)["verified_block_count"] == 1
        assert read_json(p)["state"] == "failed"
        result = acquire(root, fetch, end=2, cap=100_000, reserve=0)
        assert result["state"] == "complete" and result["verified_block_count"] == 3
        assert acquire(root, fetch, end=2, cap=100_000, reserve=0)["state"] == "complete"
        binary = root / "data" / "raw" / "T01" / ("00000001_" + hashes[1] + ".bin")
        binary.write_bytes(blocks[1][:-1] + b"\x02")  # Synthetic test only.
        try:
            acquire(root, fetch, end=2, cap=100_000, reserve=0)
        except ValueError:
            assert read_json(p)["state"] == "failed"
        else:
            raise AssertionError("Corruption was not detected")
    print("PASS: synthetic acquisition, restart, completion, checksum corruption")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(r"D:\UCSN"))
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--self-test", action="store_true")
    modes.add_argument("--run", action="store_true",
                       help="Explicit locally approved acquisition; uses host HTTPS")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    try:
        result = acquire(args.root, Esplora())
        print(json.dumps(result, indent=2))
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        print(f"T01 failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
