# UCSN T05–T10 development checkpoint / Fejlesztési állapot

2026-12-11 · Research branch only · Owner-directed sequential development.

## State / Állapot

- DNET long corridor/H0 **VERIFIED**. Run 48801614285, job 150040835374, 12/12 rows, matching input and financial state hashes per phase; raw archive `deterministic_long_corridor_h0_48801614285.jsonl`, commit 504bf6a89a223104b4e8ae806cb89a1482294548; report commit cc005d20db1134e2121136df873e5dd297078e0d. R2 open P95 27.93→22.99 s (-17.69%), cost 72.515→69.785 (-3.76%); DAG2 open 27.86→22.77 s (-18.27%), cost 72.011→69.749 (-3.14%). 4320 requests / 3761 success / 559 reject each evaluation arm, 7522 atomic postings, zero route inference, all original edges and financial invariants intact. One seed, H0 corridor, proxy cost only; no universal or finality claim. Preserve legacy controls and open configuration.
- T05/H3 local wallet replica state machine **FOCUSED VERIFIED**, not integrated. Module commit 2451729dd5c23beccdbe59f9037b757f14c2378e, tests 789a507792cd75fb84b510c7ec41de6c1064015e, workflow cfce38ed13bbaa9bc410588b5e13d68c78d0fb29. [Run 48812697336](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48812697336), job 150080024453, 6/6 named tests OK; archived `h3_wallet_replica_focused_48812697336.txt` commit 6a9fb1343a48fd776e4af3d13ec02787a3467a42. [Recovery report](RECOVERY_H0_H5.md) commit 7478a71ddc164368b3963fdfbcf67cdef2ce3bb3. No new active test at this checkpoint. No unexpected failure.
- Main untouched during this checkpoint. All prior raw/control files preserved.

## Next actionable gate / Következő konkrét kapu

H3.2: create explicit message-event adapter for the new WalletReplica, with authenticated coordinator/ballot binding, durable proposals/retry/outbox, prepare/promise/accept/vote/certified commit/catch-up; test takeover before decision and after majority accept, stale leader, minority, duplicate and recovered replica. Reuse earlier focused H3 pilots as diagnostic controls. Read the last two sections of RECOVERY_H0_H5.md before editing. The prior fixture authorizer is not a real cross-region proof; add actual certificate binding before the integrated financial claim. Do not copy already-authorized owner balances into replicas after the fact. The current run_durable_integration.py patch calls persist_hold after book.reserve, and run_quorum_integration.py calls protocol.begin(j,auth[j]) later; change the actual authorization boundary for H3, preserving T04.1 ordering and financial invariants. Legacy simulator projections/oracle are checks only. Every new protocol message must enter shared network/CPU accounting; measure/fragment actual proof envelopes at 1000 B packet limit. First focused adapter test, then paired R2-P9/DAG2 integrated regression with open deterministic and legacy controls. Only then H4, H5, T06, T07–T09, complete M01–M10, T10. No new parallel research or optimization. If a correctness/dependency blocker becomes unexpected or cannot be resolved, stop and document, do not advance.

## Tuning deferred / Későbbi hangolás

DNET local/faulted long performance, OFF observer removal, real link setup/keepalive/energy/IO/heap/telemetry and physical RTT; H3 timeout, coordinator ranking/hysteresis, per-wallet storage overhead, actual proof bytes, SQLite CPU/I/O, full actor/physical recovery and outbox crash atomicity. Per-wallet 2/3 replica-set choice is a research treatment, not final protocol. H3 fixture authentication is deliberately not real source-debit proof; no finality, production readiness, financial rule changes or live deployment claimed.

## Next run handling

Read this checkpoint first; the previous DNET run and H3.1 focused tests are closed, do not rerun or overwrite their archives. Continue H3.2 directly, one active measurement at a time. Record commits/run IDs/actual results here; when running, check status only until finished. Keep the approved research branch and preserve the main documents. 
