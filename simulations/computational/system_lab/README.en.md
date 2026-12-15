# UCSN-Coin integrated research prototype

[Magyar](README.md) · [Measured results](evidence/summary.json) · [Decision map](../../../docs/en/09_CURRENT_SOURCES.md) · [Integration plan](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)

The lab runs a local, single-process network simulation. Public fixture keys authenticate simulated messages. Use test balances only. No public payment network, real mining, exchange service or multi-machine deployment is involved.

## Run from the repository root

Use Python 3.11 or 3.12 with assertions enabled and a fresh output directory.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-run
python ucsn.py verify ucsn-run/fault/threshold/33 --control ucsn-run/clean/threshold/33
python ucsn.py verify ucsn-run/fault/33 --control ucsn-run/clean/33
```

The suite runs the original network, atomic settlement and daily simulator tests plus the integration tests. It compares three variants across the standard and [10% threshold](threshold.json) scenarios with and without faults, then checks the compressed supply schedule. It writes summary.json after independent replay. The verifier opens original journals read-only and reconstructs the economic state from two matching copies. It checks signatures, order, local parents, original commands, balances and distributions. Performance counters are observations outside the certified economic state.

```bash
python ucsn.py test
python ucsn.py run --out example
python ucsn.py run --out control --clean
python ucsn.py regression --out i4b2a.jsonl
```

## Execution and limits

Three replicas exchange signed logical times and choose their median. Owner-signed requests go through the original L2 agreement, hold, debit, credit or certified refusal. The original R2-P9 or DAG-2 selector produces a serialized block. Each of 64 SQLite peers checks the parent data and proof chain. P9 selection has a second exact comparison. Net wallet postings retain individual receipts, commission and activity. The signed journal binds the original block and the separate economic state. Each financial window starts from the preceding balances.

Fault runs pause initial traffic for 12 slots and isolate one wallet actor in windows 1, 2 and 5, after ordering. Two replicas continue. The actor catches up from delivered decision certificates. Duplicate replay must leave balances intact. An interrupted SQLite write in the second window must roll back. The separate [competition test](competition.py) covers two individually funded, mutually unaffordable holds for the same slot. It reopens replicas and verifies a single decision with full membership and each single omission. Its scope ends at reservation.

The stable FCC profile uses 536 directed edges for R2-P9 v1 and DAG-2. R2-P9 v2 can use 20 extra relay edges. These conditions do not establish a matched-capacity ranking. The staged harness uses the original selectors, class scheduler, endpoint CPU and proof logic with a smaller, static transport adapter. It does not concurrently exercise every C6 fault and routing feature.

## Monetary assumptions

The [decision register](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) takes precedence over earlier descriptions. M01–M05 use the single-commission M06 profile with U = 0, rolling 365-day volume, additive fractional exclusions, a filtered food index and owner activity independent of balance. Automatic rewards do not activate eligibility. M06 splits the first 30 days of levies 33/67. The first M08 stage also starts immediately at 33/67, even at zero turnover. Each opening community share reaches all existing wallets with rotating remainder atoms. Later cycles compare actual levies against their own prior period. Both sources use a 33/67 miner/community split at growth of at least 10%. Below threshold miners receive all M06 levies and M08 defers while normal issuance continues. Time releases funds over the next cycle, including catch-up after pauses. After startup, whole shares accrue to eligible wallets and dust remains pooled. Payment occurs on the first available block at or after each creation-based 30-day due date.

M07–M09 retain normal halvings, conditional increasing activity steps, deferral and continued production. After normal exhaustion the prototype splits the next two stages together or the last single stage 33/67 on success. On failure it allocates one available stage to miners. M10 compares mining revenue against synthetic costs. The final dynamic fee formula remains open. The 210,000-block interval and 1.33 factor follow the research baseline. The 30 million cap, 70/30 split, eight steps, 10⁻⁸ unit, fee floor, treatment of renewable miner income and precise payout ordering are experimental. Opening balances are charged against the normal reserve. [Compressed issuance](accelerated.json) uses two-block intervals and a small supply to reach terminal cases.

For custom inputs pass a copy of [scenario.json](scenario.json) with --scenario to run. The opening list gives creation seconds and initial atoms by wallet index. Future wallets start at zero. The first three wallets are test producers. Each payment lists unique ID, sender, recipient, amount and basis points (25, 50 or above 50). Each batch holds 1–3 requests with ID modulo 3 equal to the producer, including at least one successful transfer. Clock entries are three simulated second counts. Reports are wallet/value pairs.

## Historical control

```bash
python ucsn.py historical --out reference --c5-zip c5.zip
python ucsn.py historical --out full-control --execute
```

The first command pins the exact [C5 artifact](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49410204493/artifacts/16818514435) by digest, checks three certificate chains and computes net reference postings for the historical 720 requests. Without the archive, the runner rebuilds B1 and C5 locally. The long --execute option also invokes the original three C6 wallet and block runs, comparison and I4b2a regression. Historical inputs retain their original fees. The C5 reference audit alone cannot establish C6 completion.

I4–I6 remain open for concurrent admission, the full original fault matrix, matched physical budgets, sustained scale and wider economic testing. I7 simplification and deferred fintech integrations have not started.
