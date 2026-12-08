# T01 – BTC nyersadatgyűjtési feladat / BTC raw acquisition task
2026-12-08 · SIM-013 v0.2 · S01/T01 · READY FOR LOCAL OPERATOR / helyi indításra előkészítve, még nem fut.

## Hatókör / Scope
A felhasználó javaslata alapján a T01 nyersadatgyűjtés a P00 kutatási specifikáció kidolgozásával párhuzamosan megkezdhető. Ez csak a letöltési sorrend módosítása: a validációs, motorfejlesztési és törlési kapuk változatlanok. / Begin T01 raw acquisition in parallel with P00 specification. Only acquisition order changes; validation, engine and deletion gates remain.

Bitcoin mainnet, inclusive heights 0–999 (1000 blocks), 1 GB decimal maximum raw-data budget. Minimum free HDD space 50 GB. No T02, no processing-triggered deletion, no modification of existing smoke-test files. Retain all acquired raw blocks until separate approval. No automatic dispatch from this document.

## Forrás / Source
Pilot source: Blockstream Esplora https://blockstream.info/api
Documentation: https://github.com/Blockstream/esplora/blob/master/API.md
Previous local btc_download smoke job 70717be81acb4bd8a175f7f5ca0e1f3a succeeded for /block-height/0; that downloaded a hash, not the full genesis block. Public API is a pilot source, not a bulk-archive commitment. Observe provider access conditions and rate limits; do not circumvent restrictions. If unavailable, pause and report; source changes require recording and review.

1. GET /block-height/{height} for canonical block hash; GET /block/{hash}/raw for binary block. Keep source URLs in manifest. Use existing approved local BTC downloader or operator-reviewed local acquisition mechanism; do not change MCP execution/network/raw access restrictions.
2. Pin the height-999 hash from source before collection and verify at completion. Mainnet genesis anchor: 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f.
3. Save independent raw block binaries in D:\UCSN\data\raw\T01\ (MCP raw/T01), e.g. 00000000_<blockhash>.bin. No raw-data commits to Git. Local operator creates directory. Store per-block manifest containing height, block hash, previous hash, SHA-256 of raw bytes, byte count, source URL(s), UTC retrieval time, and relative filename; use atomic completion markers where supported. Do not overwrite or delete completed valid files.
4. Download sequentially with conservative throttling; honour Retry-After, back off transient errors, stop on repeated failures or unexpected responses. Verify expected header hash (double SHA-256 of first 80 bytes, reversed display order), previous-header hash continuity, genesis anchor, pinned terminal hash and file checksum. Header validation is not full transaction/Merkle or consensus validation; those belong to subsequent S02/S03. Check bounds and free space before writes and count actual total bytes including temporary files. Resume by rechecking existing data/manifest and continuing at first missing height. On discrepancy stop without destructive repair.
5. Produce D:\UCSN\results\T01_acquisition_status.json (MCP results/T01_acquisition_status.json) with state (running/paused/failed/complete), verified block count, last contiguous height/hash, fixed terminal hash, total raw bytes, elapsed time, retries, source, UTC updated_at, error if any, and manifest path. Record collector version and source-access conditions; completion only if all 1000 heights are contiguous and acquisition checks pass. No claim of full BTC control validation.
6. Codi: review task, use approved local acquisition mechanism, start T01 and expose job status/results. Cseti: read status/manifest and inspect data via permitted MCP operations. No deletion or permissions expansion.

## Status
Task specification only. No process has been started by this document. The cloud MCP is scoped file access without execution; local operator action is required.

## Collector implementation – 2026-12-08
Source: [t01_collect.py](t01_collect.py), v0.1.0, Git commit 77869ae. Local path: D:\UCSN\project\simulations\computational\t01_collect.py. SHA-256: 9bcaf4917873054fef5d6e644fa5b7ea3c2aec6f7a7020d153fb8ea291908232.

The standalone standard-library Python collector implements sequential Esplora HTTPS acquisition, pinning, header and previous-hash checks, no-overwrite publication, per-block manifests, bounded retries, a disk budget, process locking, resume and status reports. It does NOT integrate the existing single-file btc_download job API because its invocation contract is not available through MCP. Codi must review and approve the local execution/network/raw-write mechanism; if standalone acquisition is not allowed, adapt it to the existing approved downloader rather than relaxing sandbox restrictions.

Local operator commands (Python 3.10+):
```powershell
py -3 "D:\UCSN\project\simulations\computational\t01_collect.py" --self-test
py -3 "D:\UCSN\project\simulations\computational\t01_collect.py" --root "D:\UCSN" --run
```
Run the second command only after successful self-test and local approval; use the installed approved Python executable if py is unavailable. The self-test uses synthetic temporary data, checks interruption/resume, completion, repeated invocation and corruption detection; it does not establish historical validity or live API access. Source copies were verified identical; actual self-test and Windows execution have not yet been observed. No production download has been started by this documentation change.
