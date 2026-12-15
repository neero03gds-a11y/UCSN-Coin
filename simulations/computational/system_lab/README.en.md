# UCSN-Coin integrated research prototype

[How the three prototypes work](../../../docs/prototype/README.en.md) · [Source branches and change log](../../../docs/prototype/SOURCES.md)

[8 decimal places](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

[Magyar](README.md) · [Three-system results](evidence/comparison.md) · [Previous results](evidence/summary.json) · [Decision map](../../../docs/en/09_CURRENT_SOURCES.md) · [Integration plan](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)

The lab runs a local, single-process network simulation. Public fixture keys authenticate simulated messages. Use test balances only. No public payment network, real mining, exchange service or multi-machine deployment is involved.

The [S02 results](../../../docs/prototype/BOUNDED.md#english) track backpressure, retries and final posting per ID. The 12-place limit applies to pending requests at each receiver in this experiment.

**[S02.4 · Sustained load](../../../docs/prototype/SUSTAINED.md#english)** A dedicated experiment uses the shared economic and financial implementation. Persistent ingress queues and archiving of completed voting rounds are enabled only in the experiment. Default execution is unchanged.

**[S02.3 · Settlement during isolation](../../../docs/prototype/PARTITION_SETTLEMENT.md#english)** The dedicated experiment isolates one ordering and wallet endpoint after clock agreement. The shared runner uses saved signed requests. Block publication follows verified certificate replay and returnee catch-up.

**[S02.2 time, state and allocation](../../../docs/prototype/S02_2.md#english)** Top-level `"time_unit": "ms"` selects integer milliseconds for every `clock` sample and wallet creation time in `opening`. Integer seconds remain the default. The unit is bound to genesis. The shared runner uses cumulative allocation and replay checks it with the original model. Each block database retains accepted system-message state.

**[S02.1 compatibility](../../../docs/prototype/S02_1.md#english)** Payment signatures now cover network identity and the commission rate. Scenario input is unchanged. Use a fresh notice state directory for new runs. Retain the matching code revision to verify historical journals and signatures. Journal sequence numbers can advance without a graph block for empty or fully rejected batches.

<a id="three-systems"></a>

## Three-system comparison

Keep R2-P9 v1, R2-P9 v2 and DAG-2 in every shared feature comparison. R2-P9 v1 and DAG-2 use the 536 directed edges of the shared network. R2-P9 v2 has 20 extra directed edges for system messages. Both R2 variants cross-check P9 selection. DAG-2 uses its own parent selector. The [earlier N-SN study](../block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) is a separate experiment.

The [suite](suite.py) requires all three outcomes, identical inputs and fault settings within each comparison, matching certified order, block-by-block economic results and recovered balances. Missing or divergent results fail the comparison. Successful sibling results are retained. The [GitHub workflow](../../../.github/workflows/ucsn-system-lab-comparison.yml) runs on code changes to the `prototype` branch. See the [local comparison](evidence/comparison.md) and [raw summary](evidence/comparison.json) from 2026-12-15. These 14-block trials and the [720-request C6 run](../block_geometry/T05_integrated_scheduling/C6_RETRY.md) use different workloads.

## DAG reference with eight decimal places

Run from the repository root. The optional profile reuses the 14-block script with a supply of 180 billion UCSN and 1,260,000,000 reward-bearing blocks per period. The default script retains the historical 30 million comparison. Both use integer atoms at 100,000,000 atoms per UCSN.

```bash
python ucsn.py run --dag8 --out dag8-fault
python ucsn.py run --dag8 --clean --out dag8-clean
python ucsn.py verify dag8-fault/33 --control dag8-clean/33
```

New SQLite journals store each balance as eight unsigned big-endian bytes. The reader also accepts legacy nonnegative integer balances. Parse JSON amounts as exact integers. [Tests](test_precision.py) cover a one-atom payment, fees, the full normal reserve in cycle batches and reopening a balance above signed 64-bit range. The existing final remainder can still raise the last reward.

## Run from the repository root

Use Python 3.11 or 3.12 with assertions enabled and a fresh output directory.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-run
python ucsn.py verify ucsn-run/fault/threshold/33 --control ucsn-run/clean/threshold/33
python ucsn.py verify ucsn-run/fault/dag8/33 --control ucsn-run/clean/dag8/33
```

The suite runs the original network, atomic settlement and daily simulator tests plus the integration tests. It compares three variants across the DAG reference, historical baseline, [10% threshold](threshold.json) and compressed supply schedule with and without faults for a total of 24 runs. It writes comparison.md and summary.json after independent replay. The verifier opens original journals read-only and reconstructs the economic state from two matching copies. It checks signatures, order, local parents, original commands, balances and distributions. Performance counters are observations outside the certified economic state.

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

The [decision register](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) takes precedence over earlier descriptions. M01–M05 use the single-commission M06 profile with U = 0, rolling 365-day volume, additive fractional exclusions, a filtered food index and owner activity independent of balance. Automatic rewards do not activate eligibility. M06 recycles all levies through blocks for eligible users until both original reserves run out. Levies collected thereafter split 33/67 regardless of growth. The final issuing block still belongs to the season. The user share remains reserved when there are no eligible wallets. The remint and activity fields distinguish recycled levies from new issuance. The paid_fees field isolates actual user levy payouts. The season_over flag describes the state after the block.

M08 alone waives eligibility at launch. Every activated stage splits 33/67. From the second assessment period onward, at least 10% levy growth activates a single stage for the following cycle. A miss defers it even after normal depletion. M10 compares mining revenue against synthetic costs. The final dynamic fee formula remains open. The historical BTC profile uses a 210,000-block interval and a 1.33 multiplier. The 30 million cap, 70/30 split, eight steps, fee floor, treatment of renewable miner income and precise payout ordering are experimental. Opening balances are charged against the normal reserve. [Compressed issuance](accelerated.json) uses two-block intervals and a small supply to reach terminal cases.

For custom inputs pass a copy of [scenario.json](scenario.json) with --scenario to run. The opening list gives creation times in the selected unit and initial atoms by wallet index. Future wallets start at zero. The first three wallets are test producers. Each payment lists unique ID, sender, recipient, amount and basis points (25, 50 or above 50). Each batch holds 1–3 requests with ID modulo 3 equal to the producer, including at least one successful transfer. Clock entries are three simulated second counts. Reports are wallet/value pairs.

## Historical control

```bash
python ucsn.py historical --out reference --c5-zip c5.zip
python ucsn.py historical --out full-control --execute
```

The first command pins the exact [C5 artifact](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49410204493/artifacts/16818514435) by digest, checks three certificate chains and computes net reference postings for the historical 720 requests. Without the archive, the runner rebuilds B1 and C5 locally. The long --execute option also invokes the three updated C6 wallet and block runs, comparison and I4b2a regression. Historical inputs retain their original fees. The C5 reference audit alone cannot establish C6 completion.

I4–I6 remain open for concurrent admission, the full original fault matrix, matched physical budgets, sustained scale and wider economic testing. I7 simplification and deferred fintech integrations have not started.
