# T01 – S02.01–S02.03 feldolgozási pilot / Binary processing and ledger pilot
2026-12-08 · SIM-013 P00 v0.1 · PROPOSED / READY FOR LOCAL REVIEW
Implementation: [t01_process.py](t01_process.py) v0.1.0; commit 1da2f27d37f44f939dac0ea59797d902400707b9; SHA-256 003f5af1d3b700969e0d6339e34665cb395e5df4c50b71400053726d67d43654.
Local: D:\UCSN\project\simulations\computational\t01_process.py.

## State
T01 acquisition snapshot: 2026-12-08 11:18:28 UTC, failed after HTTP 429; 349/1000 verified headers, last height 348, 77027 raw bytes. Preserve existing files. Resume only when provider permits; no attempts to bypass rate limits. Collector has resume support. No change to collector or source in this task.

## Scope
S02 pilot: parse original blocks and transactions, CompactSize, scripts, SegWit serialization parsing (T01 ledger rejects SegWit, as historical range predates it), txid/wtxid, Merkle check, manifest hashes and continuity, exact integer-satoshi UTXO and fee accounting, coinbase maturity, genesis output exclusion, provably unspendable outputs, theoretical subsidy limit vs claimed reward and net issuance. Full consensus validation, modern witness commitments, historical duplicate-txid exceptions, independent S03 control checks and production partitioned event datasets remain separate work. The database is a pilot subset of the P00 schema, not a finished production data contract.

## Codi local execution
Only one processing instance at a time. Review source, run the self-test now; it uses only an in-memory SQLite fixture. Do not start historical processing until T01 acquisition status is complete (all 1000 blocks). Do not modify raw, permissions or existing collector. No network required for processing.
```powershell
py -3 "D:\UCSN\project\simulations\computational\t01_process.py" --self-test
py -3 "D:\UCSN\project\simulations\computational\t01_process.py" --root "D:\UCSN" --run
```
Second command only after successful self-test and complete acquisition, with local operator approval. If using the approved offline sandbox, use the matching mounted paths or adapt its approved invocation without extending permissions; direct host execution must be locally approved. On self-test failure report exact error and do not run historical processing.

## Output and acceptance
Input: D:\UCSN\data\raw\T01 and results/T01_acquisition_status.json. Output: derived/T01/ledger_v1.sqlite (tables blocks, transactions, inputs, outputs, utxo, accounting, meta) and results/T01_processing_status.json. SQLite block-level transactions support a restart from the committed prefix; existing block manifests are rechecked. Final status includes counts, UTXO value, cumulative issuance/exclusions, DB size and hash. Pilot uses 1 GB database cap and minimum 50 GB HDD reserve; journal overhead requires additional space. No raw-data deletion. Acceptance: self-test PASS, complete 1000 block range, matching pinned hash and manifests, no unexplained missing prevout/double spend, fee and subsidy constraints, UTXO stock reconciliation, SQLite integrity check. Next: independently cross-check reference data (S03), test interrupted/restarted historical runs and extend schema/era handling before broader use. Self-test and actual processing not yet observed; source copies verified only.
