# UCSN Coin – Kaspa Tech: technology requirements and development study

> **Current rules** · [8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)
>
> The one-decimal examples below reproduce the original study. Use 100,000,000 atoms per UCSN for new calculations.

**T01 / T01.10 · v0.2 · 8 December 2026 · RESEARCHING (theoretical option; not ACCEPTED/INTEGRATED)**  
[Hungarian primary version](README.md)

## 1. Scope and problem

T01 is a separate research track investigating feasibility of a possible Rusty Kaspa-based native decentralized UCSN payment network. It continues the local T01 v0.1 study of 2026-12-08 and the T01.9 denomination investigation; this is a standalone implementation-start requirements record. Kaspa is not selected. This is not a fork, protocol specification or authorization to begin development. Existing philosophical/economic/technical studies remain unchanged; reconciliation is not amendment.

Internal sources: [philosophy](../../docs/en/01_PHILOSOPHY.md), [original technological study](../../docs/en/05_TECHNOLOGICAL_CONCEPT.md), [K01–K12](../../docs/en/06_COMPATIBILITY_RESEARCH.md), [M01–M10, 2026-12-07](../en/2026-12-07_mathematical_economic_concept.md), [SIM-013 requirements](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). M01–M10 is the mapping baseline, not a final integrated specification.

Research assumptions: 10 BPS, 180bn UCSN at 70/30%, one decimal, initial nominal subsidy 50 UCSN, nominal halving period 126,000,000 seconds, 1.33 activity multiplier and eight studied activity steps. The 80/20% variant and alternative supply and levy rates remain parameterized comparisons. Supply, rounding, time basis and practical divisibility remain to be verified. No value amends the original economic study.

> [Updated unit for this example · 0.00000001 UCSN](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8)

## 2. Technology selection: reuse, adaptation, custom development

| Area | Primary research candidate | Why/how |
|---|---|---|
| Consensus/P2P | Rusty Kaspa v2.1.0, GHOSTDAG, PoW | Existing network and concurrent block production are the starting point; integrate UCSN economic state separately. |
| Economic accounting | UTXO + native Rust economic state | UTXO for ownership, separate consensus state for temporal participant data. A single global covenant UTXO for all economic state could serialize updates. Compare account-only and separate stateful UTXO/covenant alternatives before selection. |
| Execution | Existing Kaspa concurrency + static conflict graph/Rayon; Block-STM/Calvin principles | Measure the simple approach first. Block-STM is an execution pattern; Aptos/Move VM is not needed. |
| Accounting/state | RocksDB + sparse Merkle tree/state root, undo/redo | RocksDB is local storage; authentication requires a distinct consensus commitment. |
| Community payout | Custom cumulative reward index; complete reference algorithm | Equal eligibility, not stake-weighted staking. Optimize only after oracle equivalence. |
| Payments | Single-phase UTXO; optional TigerBeetle-style two-phase state machine | Banking principle, not banking server. Reservation does not necessarily accelerate network throughput. |
| KIP-21/covenants/ZK | Native Kaspa proof facilities | Optional application sequencing/audit proofs. Not an economic state machine or independent sharding. |
| Identity/aid | Native keys, optional W3C VC 2.0 | Economic ID distinct from personal identity; minimal disclosure. |
| Future operation | PoW + M06/M10; optional CometBFT/VRF study | Second consensus and external price feed are not initial prototype requirements. |

Do not initially add a general smart contract VM, separate central TigerBeetle/OpenCBDC service, independent financial ledger or bridge, sharding, second consensus or ZK proof for every payment. External algorithms are references, not automatically compatible packages. Keep Bitcoin/Namecoin/AuxPoW, BCH and OpenCBDC/Calvin as comparison tracks. Kaspa selection is a separate measurement decision.

## 3. Proposed execution architecture

```mermaid
flowchart TD
 A["Wallet / POS / RPC"] --> B["P2P and mempool"]
 B --> C["BlockDAG / GHOSTDAG: canonical acceptance order"]
 C --> D["Deterministic UTXO + economic transition"]
 D --> E["Levy / eligibility / index"]
 D --> F["Normal / activity / renewable reserves"]
 E --> G["State delta + receipt"]
 F --> G
 G --> H["Consensus-validated state commitment"]
 H --> I["Atomic storage + undo/redo + pruning"]
 H --> J["Wallet state / audit / confirmation"]
```

Start the economic engine as a pure function with an in-memory single-threaded oracle. The Kaspa adapter and state commitment then validate payment and economic transition together; the local database does not decide money creation. Account for each new operation's resource cost (signatures, writes, expiries, commitments, bytes) in consensus or transaction mass limits. DAG reordering can change the accepted sequence; state must be replayed. PoW acceptance is not absolute instant finality.

## 4. Development work packages

P0 = foundation/reference; P1 = complete economic functionality; P2 = network integration and scale; P3 = optional/future. Names and interfaces are proposed, not existing Kaspa crates. Dependencies are logical; co-design KT06 and KT09.

### KT00 — Upstream baseline and isolated development network (P0)

**Purpose and rationale:** Establish what can actually be reused without adopting the existing Kaspa network or currency. Release notes and master code are not equivalent to a reproduced tagged build.

**Reuse / candidate technology:** Rusty Kaspa v2.1.0, release short commit 01b532e [S1–S3]. Cargo.lock, Rust toolchain, existing Docker/Simpa/tests.

**Implementation tasks:** Pin full commit, lockfile, toolchain, platforms, licenses and dependencies (SBOM); map consensus and economic data flow. Build an unmodified baseline/devnet; only in an isolated experimental fork set genesis, network magic, address prefix, ports, network ID, seeds and denomination. Never connect to Kaspa mainnet. Measure PoW/DAA/K sensitivity; mining hardware and hash algorithm are separate decisions.

**Deliverable / acceptance criteria:** Versioned source map, build instructions, dependency inventory and reproducible multi-node devnet; upstream test report. Identical test-vector results on two machines.

**Dependencies:** —.

### KT01 — Canonical execution adapter and economic state machine (P0)

**Purpose and rationale:** M01–M10 cannot be wallet logic or a central service. Every full node must compute the same economic state from the accepted DAG order.

**Reuse / candidate technology:** GHOSTDAG, existing UTXO and virtual state; native pure Rust state transition [S1,S4].

**Implementation tasks:** Experimental `ucsn-economics` crate: `apply(previous_state, ordered_events, rules, consensus_context) -> state_delta + receipts`; no network, files, wall clock or random dependencies. Define payment, mining reward, community entitlement, donation, price report and system event types. Adapt accepted transactions and mergeset events; atomic UTXO plus economic validation and delta. Version economic rules and event schemas; specify exact coinbase/economic event ordering. State root attaches to a defined consensus state, not the mempool.

**Deliverable / acceptance criteria:** Single-threaded reference implementation; exact accept/reject rules for each event; invalid economic transition cannot modify UTXOs. Byte-identical state/receipts and root for identical input.

**Dependencies:** KT00.

### KT02 — Denomination, arithmetic and supply conservation (P0)

**Purpose and rationale:** With one decimal, halvings, percentage levies and community division do not always yield whole atomic units. Rounding must not arbitrarily change money supply.

**Reuse / candidate technology:** Rust `u64` amounts, checked `u128` intermediates, explicit fixed-point/rational reference; upstream arithmetic policy [S2].

**Implementation tasks:** 1 UCSN = 10 atoms; initial 180bn / 70–30% research configuration is 1.8 trillion atoms (not final supply). Parameterized supply/epochs; rational levy rate. Cumulative difference for issuance; separate fee remainder and community entitlement accounting. Internal fractional claims are not spendable atoms. Compare immediate rounding, aggregated fee remainders and collateralized deferred settlement; prohibiting small transfers is not approved. Ownership, backing, closure and overflow bounds for remainders are specification gates. No floating point or silent saturating arithmetic for monetary values. Check Smax = SB + SA + SF + SR + SP (explicit route for any separate fee); reserved SF, claims and backing are not double-counted.

**Deliverable / acceptance criteria:** Golden vectors for boundaries, 0.1 UCSN unit, percentage fee, multi-billion amounts and full issuance curve; zero atomic supply discrepancy; documented rounding decision required before integration.

**Dependencies:** KT01.

### KT03 — Consensus time, epochs and scheduled events (P0)

**Purpose and rationale:** 10 BPS is not a deterministic wall clock. 30/365-day economic rules and mining cycles require identical boundaries on every node.

**Reuse / candidate technology:** Kaspa DAA score, consensus-derived time/median-past-time candidates, native epoch scheduler [S3,S5].

**Implementation tasks:** Separate `EconomicClock` and `EpochScheduler`: compare DAA-equivalent, consensus-time and accepted economic-event-count variants. 1.26bn blocks is the nominal equivalent of 126m seconds, not a raw block-count rule. Specify genesis anchor, monotonic time on a canonical branch, tie-breaking and boundary event ordering, 30-day network and staggered user cycles, 365-day window and catch-up across missed epochs. Bounded-resource replayable expiry index (time + ID); backlog cannot delay logical eligibility. Restore clock and events on reorg.

**Deliverable / acceptance criteria:** Tests: 29/30/31 days, 364/365/366 days, multiple boundary events, differing local clocks, production pause, reorg and 1/10 BPS comparison. All nodes derive the same epochs and eligibility times.

**Dependencies:** KT01, KT02.

### KT04 — UTXO, economic identifier and eligibility prerequisites (P0)

**Purpose and rationale:** An HD wallet may use multiple addresses; address, key, economic participant and identity are distinct. M02–M05 need persistent wallet-level association.

**Reuse / candidate technology:** Kaspa wallet/cryptography, BIP32-style HD keys, native key-authenticated `EconomicId`; alternative stateful covenant UTXO [S1,S2,S6].

**Implementation tasks:** Specify economic ID creation, owner signature, address rotation, multiple inputs/outputs, joint/multisig wallets, key rotation and recovery. Identify economic sender/recipient, change outputs, self-transfers and protocol credits; not every UTXO output is economic income. Compare privacy cost of public stable IDs with verifiable less-linkable alternatives. Participant unit and wallet merging remain open; no mandatory personal identity for normal payments.

**Deliverable / acceptance criteria:** Rotating addresses, restored keys, multi-input/change, protocol credits: consistent economic history and ownership; verifiable ID binding on all nodes; documented privacy trade-off.

**Dependencies:** KT01.

### KT05 — Transaction and levy accounting engine (M01) (P1)

**Purpose and rationale:** Kaspa's existing input-output fee and coinbase rewards differ from UCSN's levy that becomes re-mineable later.

**Reuse / candidate technology:** UTXO validation, mempool, mining templates, protocol reserves; custom `LevyRouter` [S1,S5].

**Implementation tasks:** Signed intended amount(s), r and max debit; validate T, J, K and optional U. J goes into protocol reserve; U, if retained, takes a separate path, not both immediate miner fees. Atomic UTXO, levy reserve and M02/M03 activity event; fee-free protocol payouts as a restricted transaction type. Review miner mempool selection/mass cost especially without U; same normal/discount rates for all actors. Static/dynamic r variants; joint levy is outside accepted M01.

**Deliverable / acceptance criteria:** Recipient receives T, sender debit and reserves reconcile; test fee-free protocol operations, discounted/higher rates, multi-output, U-free/U variants and DAG duplicates.

**Dependencies:** KT01–KT04.

### KT06 — Rolling turnover, timed exclusion and activity (M02/M03/M05) (P1)

**Purpose and rationale:** Global wallet scans on every block are impractical, but the current eligible population and each participant's turnover must remain exact.

**Reuse / candidate technology:** Sparse time buckets, ordered event index, rolling sums, generation-tagged expiry records; custom `EligibilityEngine`.

**Implementation tasks:** Per ID store first credit, latest owner activity, incoming/outgoing turnover, exclusion end, eligibility and payout state. For an exact rolling 365-day interval, boundary buckets require detailed events or exact expiry index; daily approximation only by approval. M02 classifications (exclude community credits, incoming precedence), M03 `D=Tk/F*N` plus remaining time; M05 30-day inactivity, no minimum balance. Before entry/exit settle the old eligibility interval against KT09's index. Maintain exact global N via expiry events, not lazy wallet reads alone; aggregate count deltas at a shared boundary without losing individual intervals.

**Deliverable / acceptance criteria:** Match a slow full-history reference; mass simultaneous expiries and reactivation; automatic payout is not new activity; exclusion never seizes funds; N always exact.

**Dependencies:** KT03–KT05; KT09 interfész / interface.

### KT07 — Community subsistence index (M04) (P1)

**Purpose and rationale:** Median and filtered mean must agree across nodes for identical inputs; sorting on every transaction is unnecessary at scale.

**Reuse / candidate technology:** Ordered histogram or augmented order-statistic tree with counts and sums; native `IndexEngine`.

**Implementation tasks:** Authenticated voluntary fee-free report (1/ID/30-day epoch), canonical positive range and reporting events. Epoch snapshot: count repeated values separately, rational midpoint for even-sized median, ±50% filter and checked mean, public report count. No data: last valid index, no fabricated initial value; empty filtered set remains open. M04 is not an eligibility threshold. Compare simple batched sorting; replace only based on measurements.

**Deliverable / acceptance criteria:** M04 reference example and extremes, even/odd, repeated/missing reports and empty filter; identical index and counts; normal payment does not wait on index sorting.

**Dependencies:** KT02–KT04.

### KT08 — Three reserves and mining issuance (M06–M10) (P1)

**Purpose and rationale:** Rusty Kaspa's coinbase calculates its DAA-based subsidy and mergeset fees; UCSN has two original reserves and a renewable pool. Recycling is not new money.

**Reuse / candidate technology:** `consensus/src/processes/coinbase.rs`: `CoinbaseManager::calc_block_subsidy`, `expected_coinbase_transaction`, `BlockRewardData` integration anchors [S5]; native `IssuanceEngine` and `RenewableReserve`.

**Implementation tasks:** M07 normal halving, M08 1.33 increasing steps (preferred 70/30 and alternative 80/20 parameterized), first reference then comparison, successful condition activates next epoch; M09 deferral and remaining steps after normal exhaustion, community priority for final step on success. M06 compare 30-day collected J against previous cycle; 50/50 or 33/67 when growing, otherwise 100% miners; time-proportional next-cycle release, backlog during block pauses, preserve historical splits. Track original reserve, issued budget, available-but-unmined amount, already rewarded amount and community reserve. Canonical reward event ID, DAA/mergeset integration, coinbase payload, mining template, acceptance and maturity; distinguish entitlement, reward acceptance and spendability. Normal exhaustion and community entitlement assignment over block pauses remain open. Not a simple subsidy table replacement.

**Deliverable / acceptance criteria:** M06–M10 simulation vectors (growth, stagnation, decline, pauses, both reserves exhausted, one remaining step), concurrent blue/red mergeset, duplicates and reorg; atomically conserved supply and no double reward.

**Dependencies:** KT02, KT03, KT05.

### KT09 — Community settlement: cumulative index (M06/M08) (P1)

**Purpose and rationale:** Entitlement may accrue each block, but one million wallets × 10 BPS = ten million individual writes/s. Direct crediting is not a scalable baseline assumption.

**Reuse / candidate technology:** Custom reward accumulator/cumulative index and exact rational reference; no stake weighting or external smart contract. M06 7.5–7.7.

**Implementation tasks:** Separate C reserves by origin, global per-eligible index `I += C/N` (N>0), participant index checkpoint, accrued entitlement and remainder. Settle the prior state before entry/exit, accrue only over eligible intervals. KT03/06 determine event ordering. Use fixed-point index only with proven error/supply bounds; variable-N fractions must not silently transfer to new participants. Specify N=0, old cohort residues, boundary eligibility changes, C during block pauses and unspent claims. Three economically equivalent prototypes: A staggered 30-day, B direct oracle, C cumulative scheduled/on-demand settlement. A remains current baseline, C is not approved. Protocol payout is fee-free; no external payout key.

**Deliverable / acceptance criteria:** Compare B oracle with A/C at changing population, 0/1/10^6 eligibles and indivisibility; every ID's eligibility interval and backed claim agree under approved rounding; O(1) global update per reward event, O(changes) eligibility work, measured payout load.

**Dependencies:** KT02, KT03, KT06, KT08.

### KT10 — Deterministic parallel execution (P2)

**Purpose and rationale:** Parallel BlockDAG production does not automatically parallelize economic updates. UCSN's shared reserves and turnover metrics introduce additional conflicts.

**Reuse / candidate technology:** Rust/Rayon or existing upstream worker pool; Calvin static access principle; Block-STM optimistic versioned reads/reexecution; OpenCBDC workload patterns [S7–S10].

**Implementation tasks:** First measure native sequential and upstream parallel validation. A: conflict graph for signatures, independent UTXOs and EconomicId read/write sets, ordered commit. B: Block-STM-style optimistic versioned state, validation, reexecution and deterministic fallback. Aggregate J, reserve and turnover partial sums only in associative, rule-compatible segments; epoch boundaries, eligibility count, dynamic fee and reward-index dependencies may remain serial. Do not import Aptos VM, Calvin replication or OpenCBDC central ordering. KIP-21 lane commitment is not sharding. GHOSTDAG supplies order; executor must not change it.

**Deliverable / acceptance criteria:** 1/2/4/8/16/32 workers as available, disjoint and hot-wallet load, 0–100% conflicts, epoch boundary; byte-identical root to sequential reference in every run; measure speedup, retries, memory. Adopt the more complex engine only on measured benefit.

**Dependencies:** KT01, KT05–KT09, KT11.

### KT11 — Authenticated state, atomic storage, reorg and pruning (P0/P2)

**Purpose and rationale:** 365-day and accrued economic state cannot be recovered from current UTXOs alone. A local index or DB snapshot is not by itself authenticated consensus state.

**Reuse / candidate technology:** Existing Kaspa database/indexes/pruning/IBD; RocksDB WriteBatch, snapshot and WAL; sparse Merkle tree/versioned state root; separate KIP-21 sequencing commitment pattern [S1,S2,S6,S11].

**Implementation tasks:** Canonical encoding, key namespaces and domain separation: UTXOs, economic IDs, rolling state, reserves, epoch/meta, claims and scheduled events (or unambiguously reconstructible indexes). Candidate separate economic_root tied to a consensus-validated state commitment; exact header or alternative binding point remains to be studied. KIP-21 sequencing SMT is not an economic-state commitment. Atomic state delta + undo/redo log, joint commit protocol for UTXO and economic state; across DBs WriteBatch is insufficient, use journal/crash recovery. Extend pruning proof/IBD with authenticated economic checkpoint, verified state chunks, window boundaries and rollback horizon; roll back to common state and replay new mergeset. Full and pruned nodes agree. Archive/search indexes are not consensus authorities.

**Deliverable / acceptance criteria:** Power-loss at each commit stage, restart, reorg at epoch/eligibility boundary, fresh node sync from verified checkpoint, corrupted snapshot rejection, full/pruned agreement; CPU/RAM/SSD and sync-time measurements. P0: in-memory commitment; P2: persistence and pruning.

**Dependencies:** KT01–KT03; perzisztencia / persistence: KT05–KT09.

### KT12 — Fast payments and deferred settlement (P3)

**Purpose and rationale:** Merchants need fast feedback, but mempool admission is not a funds guarantee. Two separate L1 operations may be slower and costlier.

**Reuse / candidate technology:** Visa/Mastercard conceptual separation; TigerBeetle two-phase reserve/post/void/expiry; native UTXO or covenant locking [S6,S12].

**Implementation tasks:** Baseline A: atomic payment with received/accepted/risk-threshold states; B: `reserve(T+J+U,max,expiry,recipient)`, `settle(reserve_id)`, `release/expire` in canonical order, value/levy changes only under signed conditions, exactly-once settlement; C: batched settlement if beneficial. Reservation also has consensus risk; neither admission nor a server guarantees finality. Reserved funds are a subset of SF; levy/M02/M05 event timing must follow approved economic rule (initial study: settlement). Expiry uses consensus clock. Separate L2/payment channels only later, preserving levies and individual activity.

**Deliverable / acceptance criteria:** Funds cannot be spent twice; replayed settlement cannot create new levy; expiry/reorg works; compare A/B/C p50/p95/p99 admission/reserve/acceptance/finality threshold, TPS, bytes/payment and cost. Integrate only on net benefit.

**Dependencies:** KT03, KT05, KT10, KT11.

### KT13 — Wallet, API, explorer and payment integration (P2)

**Purpose and rationale:** Users need actual spendable balance, levy and accrued entitlement; merchants need unambiguous payment status.

**Reuse / candidate technology:** Rusty Kaspa `wallet`, `rpc`, WASM SDK, notification/indexes; custom native RPC schema [S1,S2].

**Implementation tasks:** New network addresses, signed UCSN operation types, fee preview and atom amounts serialized as strings (JS precision risk). RPC: economic_state/proof, quote, submit, tx_status, eligibility, accrued/payable, cycles, supply audit, optional reserve/settle, event subscription with rollback notifications. Wallet distinguishes spendable/reserved/immature/claim; rebuildable explorer. POS/webshop test integration, idempotent invoice reference. Protocol version negotiation, authenticated queries; self-custody.

**Deliverable / acceptance criteria:** End-to-end payment, donation and community payout; offline/reconnected wallet, reorg, large JS amount, protocol version; explorer figures agree with validated node state.

**Dependencies:** KT04–KT11; opcionálisan / optionally KT12.

### KT14 — Aid attestations and verified roles (P3)

**Purpose and rationale:** Aid needs verifiable use and voluntarily verified recipients; ordinary payments must not depend on a central identity provider.

**Reuse / candidate technology:** W3C VC 2.0, signed credentials and status/revocation; optional Kaspa KIP-21 sequencing proofs [S6,S13].

**Implementation tasks:** Native or off-chain signed aid profile, document hash and tx reference, issuer/status, expiry/revocation and credential verification. Personal data stays off public ledger; only required evidence on-chain. Donations remain ordinary economic payments with proper M02 classification, no automatic fee privilege. Issuer trust is a separate rule; VC alone does not establish truth or uniqueness. Separate application layer, not a prerequisite for payment prototype.

**Deliverable / acceptance criteria:** Donation/audit trail, credential expiry/revocation, voluntary disclosure, identical levy logic for aid and ordinary wallets; no personal records on-chain.

**Dependencies:** KT04, KT05, KT13.

### KT15 — Network sustainability, resource costs and consensus alternatives (M10) (P3)

**Purpose and rationale:** After issuance the renewable pool must provide a funding basis. Technical costs of production and decentralization need separate measurement.

**Reuse / candidate technology:** Existing PoW/DAA, metrics, mining/Stratum infrastructure; M10 cost model. CometBFT/VRF and hybrid transition are separate theoretical candidates [S1,S2,S14].

**Implementation tasks:** Measure node resources and miner revenue with separate U and renewable miner share variants. Evaluate actual revenue, preceding-cycle effects and zero turnover using M10 results; no sustainability guarantee. Keep PoW in first prototype. If a later validator transition remains necessary, specify membership, rotation, finality, threshold, pre/post-transition state continuity, activation and recovery separately. CometBFT is not a plug-in replacement; no second consensus is preselected.

**Deliverable / acceptance criteria:** Sustainability measurement report and M10 cost inputs; distinguish operation and mining; PoW baseline versus alternative consensus only in separate prototype. M10 economic condition is necessary, not sufficient.

**Dependencies:** KT00, KT08, KT10, KT11.

### KT16 — Testing, benchmarking and release infrastructure (P0–P3)

**Purpose and rationale:** Economic simulation and real multi-node network execution provide different evidence. Every change must be compared with the baseline and M01–M10 reference.

**Reuse / candidate technology:** Upstream Simpa, unit/integration/nextest and bench; candidates Proptest, cargo-fuzz/loom, CI, metrics, reproducible loadgen [S1,S15].

**Implementation tasks:** Export versioned test vectors from M01–M10 and SIM-013 event sequences; compare slow oracle and native Rust. Property tests for supply, rounding, deterministic replay, concurrency, failures, reorg, large time jumps, expiries and snapshot/IBD. Fuzz decoder and transitions; varying CPU/OS/worker counts, CI lockfile builds and dependency/license review. Measure end-to-end accepted economic TPS (not raw tx/s or BPS), p50/p95/p99, hash/commit time, I/O, RSS, disk, WAN, reorg, resync, payout load and backlog. Record hardware, seeds, traffic mix, epochs, duration and git SHA. Mainnet requires separate review and approval, protocol activation plan.

**Deliverable / acceptance criteria:** Measurement reports and machine-comparable state-root/receipt vectors; every critical invariant holds on tested paths; zero reference divergence. This does not prove complete safety or economic sustainability.

**Dependencies:** KT00; minden csomaghoz / across all packages.

## 5. M01–M10 coverage and state structures

| Economic research | Work package |
|---|---|
| M01 – levy/payment | KT02, KT04, KT05, optional KT12 |
| M02 – rolling reference | KT03, KT04, KT06 |
| M03 – exclusion time | KT02, KT03, KT06 |
| M04 – subsistence index | KT03, KT04, KT07 |
| M05 – activity | KT03, KT04, KT06, KT09 |
| M06 – renewable reserve | KT03, KT05, KT08, KT09 |
| M07 – normal issuance | KT02, KT03, KT08 |
| M08 – activity issuance | KT03, KT08, KT09 |
| M09 – epoch transitions | KT03, KT08 |
| M10 – sustainability | KT05, KT08, KT15, KT16 |
| All M | KT01, KT10, KT11, KT13, KT16 |

Proposed state types (not wire format): EconomicState{schema_version, clock, reserves, levy_epochs, issuance_steps, eligible_count, reward_indices, index_state, wallets, expiry_queue}; WalletEconomicState{id, reference_start, turnover_in/out, last_owner_activity, excluded_until, eligible, reward_checkpoints, accrued_claims, next_due, fee_remainder}; EconomicEvent{canonical_position, id, type, actor, amount, consensus_time}; StateDelta{utxo_diff, economic_diff, receipts, prev_root, next_root, undo}. Distinguish consensus values from derived indexes; bounds and serialization belong to KT01/KT11.

### 5.1. Specification decision gates

- D1: exact eligible unit and economic ID; address rotation, change and multi-party economic semantics.
- D2: unified levy vs separate U; M01 exact immediate debit vs 0.1 UCSN atomic resolution. Cumulative remainder is not an implicit solution. Dynamic r formula and impact on growth trigger.
- D3: consensus time, epoch order, normal exhaustion, DAA/mergeset canonical reward event and community assignment during block pauses.
- D4: A/B/C community settlement, N=0, remainder and prior eligible cohort, payout availability; prove economic equivalence.
- D5: PoW/DAA parameters, exact state commitment, pruning proof and sync format; final source version and license.
- D6: M04 edge cases, M05 exact activity event; credential role and privacy.
- D7: need for fast payment, finality-risk criterion, reserve/settle accounting event. No changes to M01–M10 without measurements and approval.

## 6. Development sequence and measurement gates

| Phase | Goal | Exit condition |
|---|---|---|
| F0 – source and comparison | KT00, KT16 baseline; comparison plan with unmodified Kaspa and original Bitcoin candidate | Reproducible build, exact source map, real baseline TPS/latency/resources, license inventory. |
| F1 – pure reference | KT01–04 + in-memory KT11; test vectors for decision gates | Unified state, atomic supply conservation, reproducible consensus time and rollback. |
| F2 – economic engine | KT05–09, full M01–M10 mapping, oracle | Economic vectors match; M06/A/B/C allocation and rounding verified under the rule to be selected. |
| F3 – experimental devnet | Isolated network adapter, KT11 persistence/pruning, minimal KT13 wallet/RPC | Multiple nodes agree on roots; sync, reorg, restart and fresh-node tests succeed. |
| F4 – optimization | KT10, KT16 load, KT13 merchant integration; KT12 only if needed | Parallel/batched variants demonstrably improve throughput, remain deterministic/economically equivalent; node resource use meets selected limits. |
| F5 – conditional decision | KT14–15; Kaspa vs alternative architectures and M10 results | Joint approval, separate protocol specification, further review; no automatic mainnet launch. |

### 6.1. Load and acceptance matrix

Target load steps: 100, 1,000, 10,000, 50,000 economic TPS (not promised capacity; measure saturation too). 1, 10 and other node counts as appropriate; distinguish single-machine in-process simulation and actual multi-machine WAN/devnet. Compare baseline / sequential economic engine / parallel engine / optional fast payments A-B-C. 10^3, 10^5, 10^6 economic IDs, varying active fractions, traffic/payout waves; average and hot-wallet transactions, 30/365-day boundaries and multiple missed cycles. At an illustrative 250-byte transaction, sustained 10,000 TPS is 216 GB/day of raw data only, not an actual UCSN storage estimate. Measure new state, DAG, network replication and DB write amplification.

Critical test gates: (i) zero atomic supply discrepancy; (ii) identical receipts/roots from identical order across single/multi-thread and architectures; (iii) entitlement/backing matches oracle; (iv) reorg/rejoin matches clean replay; (v) p95/p99 and resource cost documented; (vi) count real accepted payments, not raw blocks or execution operations. No mandatory TPS, latency or hardware ceiling has been imposed; set them after baseline.

## 7. Reconciliation with first study (not amendment)

| Philosophical principle | Classification | Relationship |
|---|---|---|
| I/1–2 sovereignty, freedom; V autonomy | Preserve | Self-custody, voluntary participation, no central authorizer. |
| I/3–4 equality, verifiable trust | Preserve | Same rules, independent node validation, no wealth-weighted distribution. |
| I/7 transparency/privacy | Extend/reconcile | Authenticated economic state; privacy implications of stable ID remain open. |
| II/8–9 independent unit and finite supply | Preserve/extend | New native network, three distinct reserves; 180bn and one decimal are research scaling only. |
| II/10 operation, separate fee and trust transition | Reconcile | M06/M10 renewable reserve and omission of U are research directions, not automatic philosophical amendments. Continuing PoW is a proposed first-prototype choice only. |
| II/11 holding and saving | Preserve | No inactivity confiscation, minimum balance or holding fee. |
| II/12–13 levy and voluntary extra | Preserve/extend | Native levy choice and atomic accounting; no extra community privilege. |
| III/14 community pool | Reconcile | M06 miner/community renewable reserve differs from original exclusive community pool; approval required before integration. |
| III/15 activity-driven redistribution | Reconcile | 30-day cycle and separation of accrual from payout are technical research. |
| III/16–17 equal fee-free share | Preserve | Cumulative/batched algorithm requires equivalent economic entitlement. |
| IV decentralized aid | Extend | Voluntary verification, auditable aid trail and personal-data protection. |

## 8. Decisions, limitations and start status

User decision: Kaspa is only a theoretical alternative, this is separate research, existing studies must not be changed by it. Investigate one-decimal scaling while preserving ratios. KT IDs, phases, Rust crate names, test steps and technical priorities are proposed editorial/design choices. No final technology, license, protocol, rounding decision or development authorization. Economic abuse modeling is outside scope; basic consensus and accounting correctness testing remains an engineering requirement.

We checked the public v2.1.0 release notes, workspace description, concrete master coinbase functions and documentation for related algorithms. No complete pinned v2.1.0 call-graph, license or dependency audit; some upstream file/directory retrievals were unavailable. No build, code execution, economic simulation, benchmark or integration was performed. Windows is not required for GitHub documentation. The study is detailed enough to plan F0/F1 research but is not a production implementation specification because of open decision gates.

## Források / Sources

Az upstream dokumentáció és nyilvános forráskód megtekintésének dátuma / upstream documentation and public source inspection: 2026-12-08. A konkrét külső könyvtárverziók és a teljes licencek lezárása a KT00 feladata / exact library versions and full license review belong to KT00.

- S1 — [Rusty Kaspa official repository, workspace and benchmarking documentation](https://github.com/kaspanet/rusty-kaspa) — ISC upstream; Simpa, testing, wallet, RPC, mining, P2P.
- S2 — [Rusty Kaspa v2.1.0 release](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.1.0) — release short commit 01b532e; P2P v11, chunked IBD, post-Toccata changes, arithmetic policy and ZK SDK.
- S3 — [KIP-14: Crescendo](https://github.com/kaspanet/kips/blob/master/kip-0014.md) — BPS transition and consensus parameters.
- S4 — [PHANTOM GHOSTDAG, AFT 2021](https://doi.org/10.1145/3479722.3480990) — ordering model; original consensus research, not a proof of modified UCSN.
- S5 — [Rusty Kaspa coinbase implementation (master inspection)](https://github.com/kaspanet/rusty-kaspa/blob/master/consensus/src/processes/coinbase.rs) — observed calc_block_subsidy, expected_coinbase_transaction, mergeset reward inputs. Exact pinned-release call graph remains to be reproduced.
- S6 — [KIP-21 partitioned sequencing commitment](https://github.com/kaspanet/kips/blob/master/kip-0021.md) — active-lane SMT, ordered accepted transactions; not independent state execution/sharding.
- S7 — [Block-STM paper, 2022/PPoPP 2023](https://arxiv.org/abs/2203.06871) — deterministic ordered optimistic execution; published engine benchmark is not UCSN network capacity.
- S8 — [Calvin research, Thomson et al.](https://www.cs.umd.edu/~abadi/papers/calvin-sigmod12.pdf) — deterministic scheduling; conceptual comparison, not direct code integration.
- S9 — [MIT DCI OpenCBDC transaction processor](https://github.com/mit-dci/opencbdc-tx) — transaction-processing research, not a permissionless consensus replacement.
- S10 — [Rayon API and concurrency library](https://docs.rs/rayon/latest/rayon/) — CPU data-parallel primitives, not consensus ordering.
- S11 — [RocksDB basic operations](https://github.com/facebook/rocksdb/wiki/Basic-Operations) — persistent KV store and atomic batch primitives; state authentication is separate.
- S12 — [TigerBeetle two-phase transfers](https://docs.tigerbeetle.com/coding/two-phase-transfers/) — reserve/post/void/expiry semantics; no external TigerBeetle consensus in UCSN.
- S13 — [W3C Verifiable Credentials Data Model v2.0](https://www.w3.org/TR/vc-data-model/) — credential proof format; not identity truth or uniqueness.
- S14 — [CometBFT](https://github.com/cometbft/cometbft) and [RFC 9381 VRF](https://www.rfc-editor.org/rfc/rfc9381) — optional future consensus research from prior UCSN compatibility plan, not selected or fully evaluated.
- S15 — [Proptest documentation](https://proptest-rs.github.io/proptest/) — property testing; supplemental fuzzing and concurrency tools remain candidates.

S1–S7, S9–S13 and S15 were inspected at documentation/source/abstract level; S8 and S14 are research references from the previous UCSN plan (not line-by-line audits). Several upstream subdirectory/tag and raw-file requests were unavailable, so no complete pinned code call graph or dependency verification is claimed. No code was cloned, built, changed or benchmarked for this study.
