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


## H3-COMM-01 — kommunikációs többletköltség / Communication overhead (2026-12-11)

OWNER-approved deferred tuning task (TUNE, not a functional blocker). Baseline: H3.3b.1, [run 48834944117](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48834944117), 27/27 focused tests passed (22 regressions + 5 new). Two overlapping holds and two completed transfers produced 270 encoded fragments and 161,754 serialized bytes total (arithmetic average 135 fragments / 80,877 B per transfer in this fixture). This includes the fixture's certification and delivery traffic; it is not measured full-network or hop-weighted traffic. H3.3a separate diagnostic: 126 fragments, 76,890 B, run 48833615538; different workload, not a direct performance comparison.

Hangolási feladat: az eredeti kontroll megtartása mellett külön mérni a prepare/promise, accept/vote, commit/ACK, tárcaközi offer/receipt, retry, felzárkóztatás és fragmentálás forgalmát. Vizsgálni a 2/3 hitelesített döntés és mindhárom replika nyugtájának bevárása közötti különbséget; a késői replika megbízható felzárkóztatása és a tartós kézbesítés kötelező marad. További jelöltek: ismételt bizonyítékok hivatkozásalapú vagy tömörebb kódolása, kötegelt nyugtázás, indokolatlan ismétlés és polling csökkentése, adaptív retry/timeout, tartós napló és proof cache kezelése. Egyik sem elfogadott protokollváltoztatás. Mérendő: eredeti és új változat azonos workload és hibatrace mellett, mindkét ledgeren (R2-P9 / DAG-2), bájt és csomagrész/tranzakció, hop-szorzott bájt, CPU/IO, memória, P50/P95/P99, sikeresség, függő kérelmek és helyreállítási idő. A teljes pénzmegőrzés, pontosan egyszeri jóváírás, quorum-szabályok, hitelesített bizonyítéklánc és tartós helyreállítás nem lazítható. A 1000 B frame-limit és közös fizikai kapacitás változatlan kontroll.

Treatment gate: H3.3b.2 actual financial integration, H3.3c coordinator recovery and H4–H5 correctness first; defer nonblocking cost optimization until the accumulated integrated system has been validated, with targeted optimization after T10 per DEVELOPMENT_SEQUENCE.md. If a correctness or capacity blocker arises during integration, handle that specific blocker at its gate. No new test, code change or research branch launched by this register entry.

EN: retain the 270-fragment / 161,754-byte fixture as evidence, not network throughput. Measure message classes separately, compare quorum completion with all-replica acknowledgments while preserving durable catch-up, investigate proof encoding, batching, retries/polling and storage overhead. Matched workload/fault trace and resource budgets across both primary ledgers; no weakening of financial or quorum correctness. Defer nonblocking optimization; continue the approved functional sequence.


### H3-COMM-01 — larger H0 baseline (2026-12-11)

Run 48856539095, seed403 corridor/H0, 720 requests/656 successes per arm. Legacy 83,381 fragments / 50,724,423 encoded B, open 83,225 / 50,616,247 B; P95 102.17 s both; hop-kB/request 240.276389 vs 222.372222; modeled CPU 23500.5 vs 23450.25. Full drain 153.38 s, zero completions in 30 arrival ticks. Severe backlog is a performance limitation, not failed financial parity. No new fast edge activated. Retain the raw archive and compare only against matched workloads. H3.3c correctness first; no nonblocking tuning now.


### H3.3c.2a — verified service-outage smoke (2026-12-11)

H3-COMM-01 / TUNE: [run 48872538659](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48872538659), 8/8 matched rows. H0→fault drain 12.07→17.60 s, P95 unchanged 8.80 s; legacy H3 CPU 1653.75→1684.50, open 1653.50→1689.50 modeled units; 128 dropped fragments charged per fault arm. Open fault hop-kB/request 274.5417→241.6875 relative to legacy. Defer sync/retry/poll/CPU-charge optimization until functional gates; do not infer physical performance. H3 dependency: node-wide wallet-service outage, physical node loss, autonomous leadership and stale leader handling; no stale pump occurred in this smoke. Active leader delivery drained, dormant follower outboxes and durable client recovery remain open. Preserve [raw rows](h3_shared_takeover_verified_48872538659.jsonl) and prior H0 controls; no new final parameters.


### H3.3c.2b — node-wide wallet-service outage baseline (2026-12-11)

H3-COMM-01 / TUNE: [run 48877922193](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48877922193), 8/8 matched rows. H0→fault drain 12.07→16.82 s, payment P95 8.80 s unchanged; legacy H3 CPU 1735.50→2123.00, open 1739.25→2124.50 proxy units. Fault open hop-kB/request 289.1042 vs legacy 322.0208 (-10.22%), 1234 dropped fragments/653866 B charged per fault arm. All six replaced leaders progressed, 17 callbacks during outage; stale pump not exercised. Preserve [raw rows](h3_node_services_verified_48877922193.jsonl). No physical cost estimate, no performance tuning now. DEPENDENCY: actual physical-node resource interruption (CPU/ports/transit/local dispatch/block roles), recovery semantics for ordinary engine packets, then autonomous timeout/election and old-leader reactivation. Distinguish temporary retained-state service pause from packet loss/retry and H5 durable recovery; no new final parameters.
