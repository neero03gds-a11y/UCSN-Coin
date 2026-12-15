# UCSN-Coin · How the three prototypes work

[Coin ↔ Wallet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [Wallet register](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md) · [Sprints](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.en.md) · [Open items](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/QUESTIONS.en.md)

[Ten sprints to testnet preparation](SPRINTS.en.md) · [Decision and verification register](QUESTIONS.en.md) · [S03 equal capacity measurements](../../experiments/equal_capacity/S03.md#english) · [S04 mining trial](../../experiments/mining/README.md#english) · [Mining options](../../experiments/mining/README.md#ranking) · [Direct and merged work](../../experiments/mining/DUAL.md#english)

**[Q14](QUESTIONS.en.md#q14) · 2026-12-15.** R2-P9 v2 leads development. All three variants remain under comparison. The final choice follows S07 hardware measurements. [Cake Wallet integration and the Coin reference test](SPRINTS.en.md#s05)

[Magyar](README.md) · [Source branches and change tracking](SOURCES.md) · [Run guide](../../simulations/computational/system_lab/README.en.md) · [Decision map](../en/09_CURRENT_SOURCES.md)

**Does changing the block structure or the message routes change the financial outcome?** We test this with three configurations that share wallet logic and an economic engine. In the short trials the same inputs produced the same transaction order and balances, including after recovery.

This guide describes the [15 December 2026 baseline](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d125989a4d322e729c0ecd1526e980746ed57bfd). A single Python process simulates a network using public test keys. The results below apply to this workload.

The shared runner supports opt-in durable hold notices and resumes settlement on restart. [Results and reproduction](../../experiments/hold_notice/INTEGRATED.md).

## Why keep all three?

| Variant | Implementation | Question |
|---|---|---|
| **R2-P9 v1** · `r2_v1` | R2 picks two nearby spatial parents on the FCC lattice and can add a temporal parent. P9 accelerates selection and the test checks the result independently. User messages, system messages and blocks share 536 directed edges. | How much traffic and waiting do we see when all traffic shares the available routes? This is the baseline. |
| **R2-P9 v2** · `r2_v2` | Same R2 selection and P9 check, with 20 additional directed edges for system messages, 556 in total. | How much does dedicated capacity change the wait compared with v1? Does accounting stay consistent? |
| **DAG-2** · `dag2` | Selects two parents without the R2 spatial constraint. Uses the same 536 edges as v1. | What changes when we switch the parent selector on the same network as v1? |

The v2 versus DAG-2 comparison changes both the selector and capacity. We cannot attribute the timing difference to either one alone. The [earlier N-SN experiment](../../simulations/computational/block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) used a different set of three systems.

## Following a transfer

| Stage | What happens and why | Implementation |
|---|---|---|
| 1. Input and time | The runner submits the same requests to each variant. The median of three signed clock samples provides a common logical time for time-dependent rules. | [Entry point](../../ucsn.py) · [Runner](../../simulations/computational/system_lab/run.py) · [Scenario](../../simulations/computational/system_lab/scenario.json) |
| 2. Ordering and funds | L2 establishes the request order. Wallet replicas reserve, debit and credit in that order. Insufficient funds yield a certified rejection, so replay can reconstruct every decision. | [L2](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) · [Wallet](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_wallet_replica.py) · [Proofs](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_transfer_proofs.py) |
| 3. Blocks and delivery | The selector builds a block from accepted transfers. Each of the 64 simulated receivers checks its local history and the supplied proofs. | [Network](../../simulations/computational/system_lab/network.py) · [Local blocks](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py) |
| 4. Settlement | Replicas recompute transfers, levies, eligibility and issuance from the previous state. A signed checkpoint ties the block to its outcome. | [Model](../../simulations/computational/system_lab/model.py) · [Economic engine](../../simulations/computational/daily_simulator/economy.py) · [Wallet rules](../../simulations/computational/daily_simulator/wallet.py) |
| 5. Recovery | Two matching journals out of three suffice for replay. Verification rebuilds blocks and balances. Runtime counters are measured separately. | [SQLite journal](../../simulations/computational/system_lab/checkpoint.py) · [Replay](../../simulations/computational/system_lab/verify.py) |

## Shared economic engine

We track [decisions on main](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md) and [runner settings](../../simulations/computational/system_lab/README.en.md) separately. Each research profile applies the same economic settings to all three networks.

| Area | Rule and implementation |
|---|---|
| [M01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · sender cost | The recipient receives T. The sender pays T + levy + U. The normal rate is 0.50%, the reduced rate is 0.25% and voluntary increases are possible. The single-charge experiment sets U = 0. |
| [M02–M05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m02-reference) · eligibility | The model uses a rolling 365-day reference, cumulative proportional exclusion and filtered index reports. Eligibility depends on owner activity and exclusion, with no balance threshold. Automatic payouts alone cannot activate a wallet. Wallets have staggered 30-day payout dates. |
| [M06 and M09](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) · recurring levy | The system collects previously issued funds for 30 days and returns them to blocks over the next 30 days in proportion to elapsed time. Eligible users receive 100% while either reserve remains. Once both are empty, miners receive 33% and eligible users 67%. No growth threshold applies. Undistributed funds carry forward. |
| [M07–M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m07-m08) · new issuance | Normal issuance halves. Successive activity stages use a 1.33 multiplier. Eight stages are a lab setting. Each active issuance stage allocates 33% to miners and 67% to the community. All existing wallets participate in the first stage even at zero activity. The first cycle also sets the reference. Starting at the end of cycle two, levy growth of at least 10% over the immediately preceding equal-length block cycle unlocks one stage in the next cycle, subject to normal eligibility. A missed threshold delays all remaining stages without doubling up. [Latest clarification](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) |
| [M10](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-coverage) · coverage | The model compares miner receipts with assumed costs. Actual operating costs and the final dynamic fee formula remain open. |

**Crossing the season boundary.** The prototype fixes the split at collection time. The block releasing the final reserve still belongs to the season. If 2,100 of 4,400 atoms were collected afterwards, miners receive 2,100 × 33% = 693 atoms. The user pool receives 3,707 atoms. Remining preserves total supply. [Accelerated case](../../simulations/computational/system_lab/accelerated.json) · [Check](../../simulations/computational/system_lab/suite.py)

## What the tests establish

**Four profiles × three variants × two modes = 24 trials.** Each produced 14 blocks, 28 successful transfers and 14 expected rejections. Within each profile the inputs, order, financial outcomes per block and recovered balances matched. A missing or failed variant leaves the comparison incomplete.

| Profile | Purpose |
|---|---|
| [dag8](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) | The 180 billion UCSN research reference allocates 126 billion to normal and 54 billion to activity issuance, with 1,260,000,000 eligible blocks per cycle. Ten blocks per second is an assumption. All three variants run this profile. |
| `standard` | Reproduces the historical 30 million UCSN model with 210,000 blocks per cycle. Plain `run` selects it, while `run --dag8` selects the larger supply. Both use [eight decimal places](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8). |
| [threshold](../../simulations/computational/system_lab/threshold.json) | 1000 → 1100 reaches the threshold exactly. 1100 → 1209 falls one unit short. After a zero baseline the prototype requires a positive levy. |
| [compressed](../../simulations/computational/system_lab/accelerated.json) | Two-block cycles exercise exhaustion of both reserves and a mixed collection period. |

The fault trial pauses initial traffic for 12 ticks and drops a different wallet replica in windows 1, 2 and 5. It checks catch-up, single application of duplicate certificates and rollback of an interrupted SQLite write. A separate [competing reservations test](../../simulations/computational/system_lab/competition.py) exercises contention through the reservation stage only.

In `dag8` the clean and fault tick counts were 8866 / 9056 for v1, 4545 / 4653 for v2 and 8866 / 9056 for DAG-2. These are simulation ticks. Measuring speed at equal physical capacity remains open.

[CPU work and traffic per transfer](RESOURCES.md) · [Results](../../simulations/computational/system_lab/evidence/comparison.md) · [Raw data](../../simulations/computational/system_lab/evidence/comparison.json) · [GitHub run](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49460752219) · [Automated comparison](../../.github/workflows/ucsn-system-lab-comparison.yml)

### Reproduce

Run from the repository root with Python 3.11 or 3.12 and a fresh output directory. The last command checks the fault journals against the clean DAG reference.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-check
python ucsn.py verify ucsn-check/fault/dag8/33 --control ucsn-check/clean/dag8/33
```

## Early notification and recovery

The [separate hold receipt experiment](../../experiments/hold_notice/README.md) checks the owner request and two-vote reservation certificate at the recipient. A pending transfer can be displayed before credit. Direct delivery took a median of 5 / 6 / 5 ticks for v1 / v2 / DAG-2. Returning the stored proof repaired all 168 injected gaps in the 21 trials. Spendable credit still follows the normal protocol. The experiment leaves the default lab and C6 unchanged.

In the [acknowledgement and failover trial](../../experiments/hold_notice/FALLBACK.md), filtering notices on the shared last hop yielded 0/84 deliveries versus 84/84 with a link-disjoint relay. The 16-tick timeout worked in this fixture. Acknowledgement confirms storage. [Mandatory settlement after certified hold and launch](../../experiments/hold_notice/COMMITMENT.md#english) is an accepted requirement. Automated recovery still needs integration.

## Development status

- [S02 settlement trials](PAYMENT_OVERLAP.md) tested three signed requests arriving during settlement. The experimental scheduler advances locally on verified decisions. The default runner still drains all queues between stages.
- The [S02 publication trial](PUBLICATION_OVERLAP.md) starts the next vote after local block validation and signed clock exchange. The preceding journal must be committed before execution.
- The [S02 restart trial](PARTIAL_ORDER.md) reuses the saved order certificate to restore missing copies before the financial window opens. It requires two distinct signed votes and intact replica stores.
- The [S02 unfinished voting trial](UNFINISHED_ORDER.md) uses previously signed requests when every replica has the full batch. A replica retains the current phase and voting history, renews the request token and collects fresh responses. Settlement still requires a verified order.
- The [S02 admission trial](ADMISSION_RECOVERY.md) covers unequal queues before voting. Replicas relay surviving signed requests. A missing original requires explicit retransmission by the test client.
- The [S02 partition trial](PARTITION_RECOVERY.md) isolates one ordering replica. The pair can certify a complete batch. Settlement waits for rejoin.
- [S02.3](PARTITION_SETTLEMENT.md#english) isolates both ordering and wallet endpoints. With all signed requests, the pair can settle at L2 before rejoin. The returning peer verifies certificates in local dependency order. Publication waits for agreement.
- [Sustained load](SUSTAINED.md#english) measures local queues, voting during propagation and rejoin across 720 signed payment requests. The [results](../../experiments/system_address/sustained/summary.json) separate arrivals from final drain.
- The [S02 results](BOUNDED.md#english) track backpressure, retries and final posting per ID. The 12-place limit applies to pending requests at each receiver in this experiment.
- [S03](../../experiments/equal_capacity/S03.md#english) applies a rotating limit on v2 while keeping 1,072 aggregate frame opportunities. Queues, CPU, storage and recovery are measured separately. Physical costs remain open.
- **Separate workload.** The [720-request C6 experiment](../../simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) restores edge 1 → 2 at tick 165 instead of 300 to exercise contention on the shared routes. It has its own [execution and comparison results](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584). Its historical fees and sequential stages require separate interpretation.
- **Network work ahead.** The [I4–I7 plan](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) covers continuous parallel load, the full fault matrix, matched resources, sustained scaling measurements and then simplification. The short trial requires 1–3 requests per predefined window and at least one successful transfer. The lab runs no live payments, multi-host network or CPU/GPU miner.
- **Accounting questions.** Sub-atom levies and the final halving remainder are open. The [precision test](../../simulations/computational/system_lab/test_precision.py) accounts for the full normal reserve, but average rewards increase from 1 to 11 atoms in cycle 34.

For each addition, update the affected section in both languages and record it in the [shared log](SOURCES.md#updates). Keep each variant's results independently traceable.
