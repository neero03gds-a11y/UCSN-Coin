# S06 · Rotating network partitions, wallet failover and operation costs

[Magyar](S06_ROTATION.md) · [Sprint](SPRINTS.en.md#s06) · [Q25](QUESTIONS.en.md#q25) · [Q27–Q28](QUESTIONS.en.md#q27) · [Q67](QUESTIONS.en.md#q67)

**2026-12-17, R2-P9 v2.** Three individually keyed voters ran from published S05 kit `53cceef` in separate Linux network namespaces, with M01–M03 test genesis. An external test client verified the same signed orders and certificates. Both GitHub runs passed: [first](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092155792) · [expanded](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50093035381) · [durable log summary](../../experiments/testnet/evidence/s06-rotation-20261217.json). Full reports and package provenance are in run artifacts.

## Partition and wallet

- An initial 25-basis-point payment finalized everywhere. A, B and C were then successively disconnected; the other two voters finalized 50, 125 and 25 basis point payments, respectively. Isolated checkpoints and economy views stayed unchanged, the missing receipt remained unknown; rejoining restored agreement.
- With all three separate, the fifth presigned order stayed pending. The observed no-quorum interval was 6.93 and 7.42 s, respectively, including the deliberate 3 s wait and verification calls. Checkpoint, balances and certified economic view did not change. Rejoining A and B completed the existing order with no new signature or resubmission. After another split of B, C caught up from A.
- All five receipts, final block/checkpoint and balances agreed. Anna and Bela finished at 3,945,710 and 1,049,290 atoms, with no holds. Kernel process identities were unchanged. Resubmission did not post again.
- Q25: the same external test client, holding disposable keys and saved orders, queried all three nodes' balances, incoming/outgoing history and receipts, and verified economic Merkle roots, block votes and settlement quorums. Pending orders did not alter the finalized economy projection. This is not a Cake UI test.

## Q67 · Linux namespace interface counters

First-run raw totals across all three voters. Host-side veth RX is voter egress and TX is voter ingress; do NOT sum them as unique traffic, since peer traffic appears twice. Includes background traffic, TCP/IP and interface overhead, and verification polling. Isolated local namespace RPCs use loopback, not veth counters.

| Operation | Time (ms) | Voter egress (B) | Voter ingress (B) | node.db growth (B) |
|---|---:|---:|---:|---:|
| Idle before | 3000 | 159714 | 162170 | 0 |
| Connected 25 bp payment | 373 | 101215 | 97905 | 40960 |
| A isolated, payment | 339 | 57974 | 55225 | 24576 |
| A catch-up | 625 | 32684 | 31063 | 0 |
| B isolated, payment | 477 | 78131 | 75102 | 28672 |
| B catch-up | 871 | 62392 | 60658 | 0 |
| C isolated, payment | 477 | 66520 | 63497 | 24576 |
| C catch-up | 464 | 68230 | 66756 | 0 |
| A/B pair reconnects | 480 | 81649 | 78868 | 16384 |
| A/C pair after repeated split | 160 | 11902 | 11060 | 8192 |
| Idle after | 3000 | 194872 | 195292 | 0 |

Idle egress was ~53–65 kB/s across all three voters, not per payment. Reports include CPU clock ticks, RSS pages and SQLite file sizes. Zero file growth does not mean zero disk writes: SQLite may reuse allocated pages. No automatic idle subtraction or Wh measurement.

## Q67 · Exact signed application messages

The expanded run completed 8 request variants × 3 concurrency levels × 30 requests = **720** requests. The live TCP client counted canonical newline-terminated application bytes and verified the responder and nonce-bound signature. Sizes exclude TCP/IP overhead, peer traffic and idle traffic. Page limits of 1 and 25 do not mean 25 records were returned: the fixture has two incoming and three outgoing transfers.

| Request | Median request (B) | Median response (B) | Median signed roundtrip (ms), concurrency 1 / 5 / 15 |
|---|---:|---:|---:|
| Balance | 219 | 559 | 0.89 / 2.82 / 7.22 |
| Incoming history, limit 1 | 237 | 1088 | 0.95 / 2.99 / 7.70 |
| Incoming history, limit 25 | 238 | 1492 | 1.17 / 3.25 / 7.35 |
| Outgoing history, limit 1 | 234 | 1088 | 0.96 / 2.91 / 7.74 |
| Outgoing history, limit 25 | 235 | 1906 | 1.34 / 3.39 / 8.53 |
| Receipt | 748 | 557 | 1.15 / 3.25 / 8.05 |
| Economic proof | 219 | 10494 | 1.25 / 3.67 / 9.27 |
| Idempotent submission | 739 | 557 | 1.19 / 3.15 / 8.12 |

At 10,494 bytes, the economic proof response is largest. Caching a verified checkpoint certificate, sending it again only on checkpoint changes, is a candidate for research, not a protocol change in this trial. Concurrency may shorten batch completion while increasing each request's latency.

**Limits:** One GitHub Linux host, five registered accounts, five finalized payments and brief selected loads; not multiple physical machines. R2-P9 v1 and DAG-2 did not run this standalone TCP-node trial. Durability, clock skew, permanent loss, physical networks, full history pages, further message classes and actual energy remain open. No production TPS or operating fee is established.

Reproduce: [workflow](../../.github/workflows/s06-rotation.yml) · [test script](../../experiments/testnet/s06_rotation.py).
