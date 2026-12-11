# H3 kísérleti hangolási nyilvántartás / H3 experimental tuning register

2026-12-11. Branch-local supplement to the [main tuning register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/TUNING_REGISTER.md). The root register does not exist on this research branch; the main file is not modified. Preserve prior archived controls. See [RECOVERY_H0_H5.md](RECOVERY_H0_H5.md) and [DEVELOPMENT_CHECKPOINT.md](DEVELOPMENT_CHECKPOINT.md) for precise evidence and sequence.

| ID | Type | Evidence and remaining work | Treatment gate |
|---|---|---|---|
| H3-PROOF | FOCUSED VERIFIED / CONTROL | H3.2b 16/16, run 48817503411; 895 B max frame, 78 frames including wallet consensus; 3 frames max credit envelope. Integer conservation verified. Fixed fixture fee, static membership, test HMAC; no finalized economic rule. | Retain regression; real policy and identity dependencies before full economic/finality claims. |
| H3-BRIDGE | FOCUSED VERIFIED / CONTROL | H3.2c 22/22, run 48823642946; 34 bridge fragments, 23062 serialized bytes in one crash/retry case, separate wallet consensus traffic excluded. Local commit replay, durable inbox/outbox, certified receipt; no duplicate credit. | Retain regression; paired engine tests next. |
| H3-FRAME | TUNE | Experimental 1000 B frame, 600 B chunk, 32 frames/envelope, 128 incomplete envelopes, 100 ticks TTL; 2,457,600 B stored payload bound per assembly instance, Python and JSON overhead not measured. Partial buffers volatile, no global actor memory cap. | Shared transport functional validation first; later tune cap, TTL, retransmission, actual memory and proof bytes. |
| H3-SCHEDULE | BLOCKER | All consensus and transfer fragments need shared M1 event scheduling and CPU/link/port accounting; current focused consensus uses complete-batch assembly, pending_offers materializes full backlog; no actual timeout/rank/backpressure. | H3.3 before integrated H3 claim. |
| H3-AUTH | BLOCKER | Replace actual T04.1 reservation authorization with certified replicated decision; preserve request order, exact debit and destination credit proofs, conservation, and match both ledger policies without using oracle as authorizer. | H3.3, both R2-P9/DAG2 legacy/open controls. |
| H3-RECOVERY | BLOCKER / DEPENDENCY | Hold release/abort, local commit log loss, actor recovery, competing coordinators; no atomicity claim spanning wallet and bridge DB. Delivery assumes local committed log survives; disk loss H5. | H3 correctness/abort, then H4 and H5 according to approved sequence. |
| H3-COST | TUNE | Source/recipient duplicate retransmission, batching, persistent row pruning, SQLite I/O/CPU, proof size, key isolation, coordinator ranking/timeout/hysteresis. Host test durations not protocol latency. | After functional parity; no unrelated optimization now. |

A tesztadatok célzott bizonyítékok, nem teljes rendszerbeli P95 vagy fizikai költség. Az integrált H3 még nincs lezárva, a H4 nem indulhat előtte. All findings are experimental and no production protocol parameter or financial rule is adopted.


## H3.3a / H3.3b.1 update — 2026-12-11

| ID | Type | Evidence and remaining work | Treatment gate |
|---|---|---|---|
| H3-M1-PROBE | INTEGRATED DIAGNOSTIC VERIFIED | Run 48833615538, 4/4 legacy/open R2/DAG2, actual shared M1 proof fragments and CPU tasks, separate test balances. 126 fragments, 76,890 encoded B, 46 modeled CPU units. Does not close actual workload authorization. Preserve archived raw rows. | H3.3b.2 actual workload transport. |
| H3-SLOT | FOCUSED VERIFIED | Run 48834944117, 27/27 including five new scheduler cases. Two overlapping holds settle exactly; deferred reject; certified incoming funds; callback only after certificate. Two-hold fixture 270 fragments, 161,754 encoded B, no original M1 workload. | Actual T04.1 source/settlement callback integration next. |
| H3-AUTH | BLOCKER REMAINS | Scheduler now available; engine source role still not switched from owner projection. Preserve causal admission, predecessor order and deterministic fee validation; all accepted/rejected original requests need actual certificates, matched financial hashes and shared physical accounting. | H3.3b.2 both adapters. |
| H3-ACK/PUMP | DEPENDENCY / TUNE | H0 scheduler waits all commit ACKs before callback; static leader and volatile admission/callback records. No failover under missing third member; explicit takeover, recovery of callback state and abort needed. Avoid premature credit projection. CPU charge/poll/TTL and real storage costs remain experimental. | H3.3c correctness first, H5 durable recovery; later tuning. |

HU: Az új célzott teszt nem zárja le a teljes H3-at. A következő kapu a meglévő közös motor tényleges pénzügyi döntési határának cseréje, nem újabb külön próbaátutalás. EN: no new economic or final protocol parameter adopted.
