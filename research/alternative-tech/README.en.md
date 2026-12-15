# UCSN Coin – T02: alternative technological foundations and development requirements

> **Current rules** · [8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)
>
> The one-decimal examples below reproduce the original study. Use 100,000,000 atoms per UCSN for new calculations.

**T02 v0.1 · 8 December 2026 · RESEARCHING / theoretical alternatives, not ACCEPTED or INTEGRATED**  
[Hungarian primary version](README.md)

## 1. Scope

Targeted research into independent open-source network foundations alongside Kaspa Tech T01. Not an investment in existing tokens, not adoption of their currencies, not a final selection. The goal is full native M01–M10 integration, an independently mineable payment network, high activity, independent verification, rapid confirmations, multi-layer issuance and long-term sustainability. This is separate research; previous studies remain unchanged.

Internal sources: [T01 Kaspa Tech – KT00–KT16](../kaspa-tech/README.en.md), [M01–M10](../en/2026-12-07_mathematical_economic_concept.md), [philosophy](../../docs/en/01_PHILOSOPHY.md), [technology baseline](../../docs/en/05_TECHNOLOGICAL_CONCEPT.md), [K01–K12](../../docs/en/06_COMPATIBILITY_RESEARCH.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). T01's 17 packages are the functional reference; the AT/NC/AL/CF/EC packages adapt them to other foundations rather than repeating 17 redundant economic implementations.

## 2. Screening and comparison

| Network | Consensus and state | Code / license | Strength | Critical difference and status |
|---|---|---|---|---|
| Kaspa | PoW GHOSTDAG, UTXO, 10 BPS | Rust / ISC | Concurrent blocks, shared ordering | T01 reference; custom economic state |
| Nervos CKB | PoW NC-MAX, Cell/UTXO, variable block interval | Rust / MIT | Native multiple rewards, epoch budget, proposal/commit | Secondary inflation, capacity/rent, L1 capacity; primary alternative |
| Alephium | PoW/PoLW, BlockFlow, stateful UTXO; 16 chains | Scala / LGPL-3.0 | Partitioned state, cross-group token transfer | Global economic order/cut, burn, uncapped issuance, JVM; primary alternative |
| Conflux | GHAST Tree-Graph, account, PoW + PoS finality | Rust / GPL-3.0 | Consensus/deferred execution separation, implicit reward | Stake finality, EVM, inflation/burn, license; conditional alternative |
| eCash / Bitcoin ABC | SHA256 PoW + stake-proof Avalanche voting, UTXO | C++ / MIT | Pre-mining transaction coordination | Stake quorum and linear block production; conditional payments reference |
| BCHN | SHA256 PoW, linear UTXO, ABLA/ASERT | C++ / MIT | Simple known accounting, adaptive block size | Original K01/K03 research track retained as control |
| Nexa | PoW, Bitcoin Cash-derived UTXO | C++ / MIT | Native financial primitives, parallel validation | Nominal 2-minute block interval, unified chain; secondary reserve candidate |
| Kadena Chainweb | Multiple interconnected PoW chains | Separate license review | Cross-chain topology | Original organization ceased operations and original GitHub archived; independently verify community continuation. Algorithmic reference only for now |
| Taraxa and PoS-only Aptos/Solana/Sui | Not native PoW | Separate review | Parallelism and finality | Not full initial foundations while mining remains required; algorithmic references |

Kaspa, CKB and Alephium are proposed primary comparison tracks, not final rankings. Conflux and eCash are conditional because replacing/reinterpreting stake requires separate consensus research. BCHN and Nexa provide simpler linear UTXO controls. Original Bitcoin/Namecoin/AuxPoW track unchanged. Do not choose a second consensus just to make payment feedback appear faster.

### 2.1. Meaning of performance figures

Kaspa: official description reports a live 10 BPS network. Alephium Danube: 8 s/chain, 16 chains, 2 aggregate BPS; 20,000+ TPS is the project's capacity claim, not independently reproduced here. CKB: official mining page reports ~100–200 TPS; NC-MAX research compares different workloads. Conflux: original USENIX ATC 2020 research measured up to ~3480 TPS on a mixed workload, not current mainnet or UCSN capacity. Documented deferred execution is five epochs; present finalization separately depends on PoS. eCash: 2025-11-15 release activated pre-consensus, but rapid quorum coordination is not sustained on-chain TPS; nominal ten-minute block interval remains. None guarantees UCSN throughput. Measure unique successfully settled economic payments per second and actual node cost.

## 3. Shared implementation core and measurement infrastructure

Platform adapters provide accepted event order, ownership state, consensus time and rollback. Native UCSN engine validates economics, not a remote service. All existing T01 KT00–KT16 requirements apply with identical economic semantics. AT packages establish comparability.

```mermaid
flowchart TD
 K["Kaspa adapter"] --> E["Canonical economic event and time"]
 N["CKB adapter"] --> E
 A["Alephium adapter"] --> E
 C["Conflux adapter"] --> E
 X["eCash conditional adapter"] --> E
 E --> M["M01–M10 native deterministic engine"]
 M --> R["Delta, receipt, economic root"]
 R --> S["Platform consensus commitment and atomic storage"]
 R --> T["Shared oracle and benchmark"]
```

This is a logical interface, not one running multi-chain network; no bridge or central database.

### AT00 — Shared economic oracle and adapters

**Purpose and rationale:** To compare foundations, measure identical M01–M10 behavior.

**Reuse / development tasks:** Consensus-independent pure transition: previous state + canonically ordered accepted events + economic time + versioned rules → delta, receipt, state root. Rust reference, language-neutral canonical encoding and golden vectors for Scala/C++ branches. All nodes derive identical results from identical state; no network calls. Shared oracle is not an external service. Each platform adapter supplies actual consensus-valid event order and rollback; shared core alone cannot solve consensus. Cover KT01–KT09; same preselected atom, fee, rounding and eligibility timeline.

**Acceptance criteria:** M01–M10/SIM-013 event sequence tests; identical economic root for same logical order; architecture-specific native root separate.

**Dependencies:** KT01–KT09, KT16.

### AT01 — Normalized issuance/time model

**Purpose and rationale:** Raw BPS and per-block subsidy are misleading comparisons. Different epoch/cut/chain/finality models mean supply cannot simply scale with block count.

**Reuse / development tasks:** Shared research configuration: 180bn UCSN, 70/30, 0.1 UCSN, same nominal 126m-second halving, 1.33 and eight activity steps, 30/365 days; 80/20 and other M01–M10 parameters separate. SB/SA epoch budget and exact cumulative arithmetic; do not require 50 UCSN per block on other foundations. Separate M06 30-day J growth from long M08 epoch. Kaspa 10 BPS, Alephium 2 BPS and CKB variable BPS are starting network parameters only. Specify consensus time, block pauses and reward events per platform; equal economic time and budget do not imply equal block reward.

> [Updated unit for this example · 0.00000001 UCSN](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8)

**Acceptance criteria:** Same time-proportional cumulative budget and oracle; zero supply discrepancy; block-parameter change does not automatically change supply.

**Dependencies:** KT02, KT03, KT08.

### AT02 — Common state and invariants

**Purpose and rationale:** Ledger ownership and economic eligibility are distinct states but must be enforced together.

**Reuse / development tasks:** KT04–KT09: economic ID/owner events, exact 365-day rolling expiry, exclusion end, 30-day activity/payout, M04 exact median/filter/mean, J/renewable epochs, cumulative reward index. A/B/C payout oracle; changing N, N=0, prior remainders, exact atomic arithmetic and backed claims. KT11: native consensus commitment, reorg/undo/redo, pruning with verified snapshots, atomic DB updates. Root contains or provably determines reserves, eligibility and event boundaries. RocksDB/existing DB, SMT, event indexes are candidates; storage is not consensus.

**Acceptance criteria:** Million-ID payout; identical root across threads; fresh node/reorg/restart equality; zero atomic discrepancy and no double accounting.

**Dependencies:** KT04–KT11.

### AT03 — Comparative benchmark harness

**Purpose and rationale:** Published TPS figures use different conditions; decide only from reproducible full-UCSN workloads.

**Reuse / development tasks:** Same hardware (Windows/Linux devnet later), fixed CPU cores/RAM/SSD and WAN profiles, same seed/traffic mix, size/ID count, economic events; upstream baseline, native oracle, full economic engine, optimized executor. Offered load 100/1k/10k/50k TPS until saturation; 1,3,10 nodes and distinct multi-machine WAN; 10^3/10^5/10^6 IDs; waves, cross-group/hot-state, 30/365 boundaries, block pauses, reorg/restart/fresh node. Each candidate: accepted valid economic TPS, drops/backlog, p50/p95/p99 receive/order/execute/spendable/confirmation, bytes/payment, root/write/IO, RSS/CPU/SSD growth, sync and payout latency; confirmation under stated risk condition, not first block. Report hardware, tag, epoch, duration, seed, errors and conservation. Stake/hybrid and pure PoW finality have different security assumptions; compare under explicit separate conditions.

**Acceptance criteria:** Measurement CSV/JSON and reproduction guide, same workload profile; no preselected winner or promised TPS. Jointly define resource and latency ceilings after F0 baseline.

**Dependencies:** KT10–KT16.

### AT04 — Selection and exclusion gates

**Purpose and rationale:** A faster foundation still fails if native economics or principles cannot be preserved.

**Reuse / development tasks:** Mandatory G1: open standalone native network and independent full-node validation; G2: finite original supply, re-mineable J and exact M01–M10, no automatic burn/secondary inflation, stake privilege or storage confiscation; G3: defined canonical time/order, atomic state, reorg, authenticated sync; G4: actual resource and end-to-end capacity; G5: license, reproducible build, maintainability; G6: payment and mining finality security model. High TPS cannot compensate for failing G1–G3 or G5–G6. Set G4 thresholds after measurements. Classify reuse/adapt/custom/critical open; new consensus or significant license change needs separate decision.

**Acceptance criteria:** Research evaluation sheet and evidence; if a mandatory gate fails retain only as technology reference; final selection requires joint approval.

**Dependencies:** AT00–AT03, KT15–KT16.


## 4. Platform-specific development packages

Each package defines purpose/rationale, reusable foundation, development work, verifiable acceptance criteria and KT dependencies. Listed upstream directories derive from inspected root listings or official design documentation; exact tag-specific files and call graphs remain startup tasks.

### NC01 — Nervos / source and network

**Purpose and rationale:** PoW, NC-MAX and Cell are reusable candidates for an independent native network; Rust and MIT may simplify integration of the shared economic library.

**Reuse / development tasks:** Verified develop repository roots: spec, chain, verification, script, tx-pool, miner, network, sync, db, store, rpc, util, test. Exact stable release/tag and call graph are startup tasks. Pin commit/toolchain/Cargo.lock, license/SBOM and reproduce unmodified tests; own genesis and isolated network parameters. Retain CKB-VM initially only for necessary ownership validation; avoid general smart-contract dependency.

**Acceptance criteria:** Unmodified baseline and identical state on at least two isolated nodes; documented build and licenses.

**Dependencies:** KT00, KT01, KT16.

### NC02 — Nervos / three reserves and epochs

**Purpose and rationale:** CKB primary/secondary issuance and proposal/commit rewards already have distinct native structures. Its secondary issuance is inflation, not UCSN recycling.

**Reuse / development tasks:** Map the spec/chain/util and cellbase reward call graph. Reuse fixed epoch budget with variable block count; implement finite SB/SA, M07 halving, M08 1.33 steps, M09 deferral and M06 renewable 30-day reserve. Remove infinite secondary issuance, DAO/treasury payouts and inflation-based state rent. Proposal/commit fee shares must not become a second levy; retain such miner work allocation only within the selected miner share and with economic approval. Check target-block rewards, delay, maturity, uncles and epoch length against UCSN conservation. The four-hour CKB epoch is not automatically a 30-day UCSN cycle.

**Acceptance criteria:** M06–M10 vector equality, no new original issuance after exhaustion, exactly-once reward across epoch/uncle/reorg, zero atomic discrepancy.

**Dependencies:** KT02, KT03, KT05, KT08, KT15.

### NC03 — Nervos / Cell and denomination

**Purpose and rationale:** Cell capacity funds storage size as well as value; a 0.1 UCSN unit without minimum transaction amounts is not a simple decimal change.

**Reuse / development tasks:** Study immutable Cell lock/type/data/capacity. A: native modified Cell with separate value and byte/cycle resource quota; B: native amount plus economic metadata side state. Do not retain mandatory storage-capacity minimums and CKB DAO data unchanged. Preserve ownership lock and single consumption; map serialization/VM syscall/fee/occupied_capacity dependencies, addresses, RPC and economic ID. Use distinct ID state and consensus root rather than consuming one global economic Cell in every transfer. Fee-free protocol payouts, not user DAO locks.

**Acceptance criteria:** 0.1 UCSN payments, change/ID rotation, ownership validation, accounting and economic root match oracle; storage cost does not introduce an implicit new fee.

**Dependencies:** KT02, KT04–KT07, KT09, KT11, KT13.

### NC04 — Nervos / propose–commit payment pipeline

**Purpose and rationale:** NC-MAX separates short transaction-ID proposals from actual chain commit. This improves propagation, not consensus-level funds reservation.

**Reuse / development tasks:** Keep proposal window, tx-pool, compact block, commit and reorg as baseline. In first tests UCSN levy, turnover and activity arise only at valid commit. RPC statuses pending/proposed/committed/confirmation-threshold; real reservation optional with separate Cell lock/reservation expiry and settle/void events. Compare normal network pipeline with extra consensus reservation. Short tx ID is not a complete transaction or proof of finality.

**Acceptance criteria:** Proposal rollback, reproposal, commit order, expiry, payment counted once, p95/p99 propagation and commit latency; no instant finality promise.

**Dependencies:** KT05, KT10, KT12, KT13.

### NC05 — Nervos / performance and storage

**Purpose and rationale:** Cell validation can be parallelized, but a full node and common UCSN state may bottleneck. CKB is L2-oriented; measure suitability for our L1 goal.

**Reuse / development tasks:** Parallel independent lock/type validation and native economic conflict graph, ordered commit; resource limits for economic writes/expiry/commitments in addition to VM cycles. Extend store/db/freezer/sync with root, undo, 365-day window boundary and verified snapshots. Compare threads, block bytes/cycles, proposal window, epoch/DAA and WAN sensitivity. No block-parameter increase without measurements. Later L2 only if it preserves M01–M05 event requirements and M06 backing.

**Acceptance criteria:** Identical roots/payout across workers, fresh/synced node matches replay, actual accepted TPS, node CPU/RAM/disk/network and saturation.

**Dependencies:** KT06, KT09–KT11, KT15–KT16.

### AL01 — Alephium / BlockFlow baseline and network

**Purpose and rationale:** PoW BlockFlow links multiple directed chains and can partition payment state. Scala/JVM and native Ralph VM differ from Kaspa/Nervos Rust.

**Reuse / development tasks:** Verified repository roots: protocol/src, flow/src, conf, crypto, io, serde, wallet, rpc, benchmark, integration. Pin a post-Danube stable tag, JDK/SBT/build.sbt, LGPL-3.0 and dependency obligations. Reproduce unchanged build, isolated genesis/network ID, PoW parameters and addresses. Initial four groups/16 chains are baseline, not mandatory UCSN parameters. Production nodes use one broker; old multi-broker experiment is not a production distributed-node feature. VM need not execute every payment; prefer native rules.

**Acceptance criteria:** Build/tests and multi-node devnet validating all 16 chains; source map, JVM resource baseline and license inventory.

**Dependencies:** KT00, KT01, KT16.

### AL02 — Alephium / partitioned economic state

**Purpose and rationale:** UCSN eligible count N, levy J and reserve C are global. Alephium cross-group token atomicity does not provide general cross-group state atomicity.

**Reuse / development tasks:** A: deterministic shared economic order and single root over an accepted BlockFlow cut (full node/simple oracle). B: shard-local per-ID state, authenticated partial sums (J_g,N_g,reserve/event roots), deterministic shared economic checkpoint. Predefined dependency-closed cut and ordering key; no local clocks or central aggregator. Cross-group T, J and both ID events accounted once and atomically; prevent recipient duplication. Index before/after epochs and eligibility boundary order are critical; simple 30-day batching cannot silently change contemporaneous equal accrual. Select shard-local indexing only on oracle equivalence; measure root synchronization. Reject B if no independently verifiable cut can be defined.

**Acceptance criteria:** Same cut gives identical economic state on all nodes; no loss/double accounting across groups, reorgs and different arrival orders; A/B economically equivalent.

**Dependencies:** KT01, KT03–KT06, KT09–KT11.

### AL03 — Alephium / issuance, PoLW and fees

**Purpose and rationale:** Post-Danube ALPH issuance is uncapped and fees are burned; PoLW may incorporate burning. These conflict with capped supply and renewable levies.

**Reuse / development tasks:** Map exact protocol/flow coinbase, emission, reward lock, PoLW and fee paths. UCSN SB/SA/SR/SP, M06–M10 and 0.1 UCSN atom, all chain rewards from a shared predetermined epoch budget; unique reward event ID, no budget increase if chain count changes. Replace all original fee burn and tail emission; omit PoLW internal cost/burn in initial prototype, evaluate alternatives separately if needed. Removing conditional PoLW burn is a consensus modification requiring fresh validation and mining tests. Emission scaling, target, maturity and cross-chain dependencies are not freely tunable. Net miner/community rewards match M06 splits.

**Acceptance criteria:** Conservation across all 16 chains, paused chain, varying chain rate and epoch boundaries, deferred steps and exhaustion; no burn/new money from renewable pool.

**Dependencies:** KT02, KT03, KT05, KT08, KT15.

### AL04 — Alephium / parallel execution and community index

**Purpose and rationale:** BlockFlow improves UCSN capacity only if common economic rules do not serialize every payment.

**Reuse / development tasks:** Use existing optimistic BlockFlow execution baseline, independent local state deltas and read/write sets, deterministic commit; conflict graph/Block-STM pattern only after measurements. KT09 cumulative index at shared cuts, checkpoint before ID entry/exit, 365-day sparse expiry index; aggregate N_g/J_g only at correct ordered boundaries. M04 median: exact histogram/count/sum merge, not average of shard medians. Scala uses the same canonical event schema as Rust oracle; initially separate implementation with golden vectors rather than FFI; JVM GC cannot affect outcome.

**Acceptance criteria:** Workloads resembling 1/4/16 chains, 0/50/100% cross-group mix, single hot group, million IDs; roots/eligibility/payout match oracle; measure global aggregation cost separately.

**Dependencies:** KT06, KT07, KT09–KT11, KT16.

### AL05 — Alephium / sync, payments and wallet

**Purpose and rationale:** New nodes must verifiably obtain dependency-closed multi-chain state and economic checkpoints; payment confidence is not a single-chain block count.

**Reuse / development tasks:** Sync Protocol V2 baseline; new economic root/cut commitment, authenticated snapshot, undo/redo and multi-chain reorg, preserve rolling window. Wallet/RPC: group-ID binding, address migration rules, local and cross-group payment status, one-decimal and fee quote, reserved/spendable/claim. Simple token transfer baseline; separate reserve/settle only with unambiguous owner Cell/UTXO lock, dependency and expiry order. Auditable aid and optional VC 2.0 application layer, not a shard coordinator.

**Acceptance criteria:** Fresh and archive nodes agree after multi-chain changes; local/cross-group p95/p99, documented confirmation and finality criterion; no central settlement authority.

**Dependencies:** KT04, KT11–KT14, KT16.

### CF01 — Conflux / native network and license

**Purpose and rationale:** Tree-Graph/GHAST and Rust are meaningful concurrent-block alternatives; current Conflux uses stake-based finalization alongside PoW and two execution spaces.

**Reuse / development tasks:** Verified roots: crates, bins, internal_contract, integration_tests, tests, tools, Cargo.lock. Consensus design identifies ConsensusGraph, ConsensusExecutor, BlockDataManager; verify exact path/tag. Pin stable release, Cargo.lock/Rust toolchain, GPL-3.0 and dependencies (distributed derivatives require GPL compliance; no implicit license choice). Isolated genesis, network and native execution space. A: current hybrid baseline; B: experimental pure-PoW fork only if PoS finality, checkpoint, force-confirm and reward dependencies can be replaced under a new consensus spec. Removing PoS is not a trivial config change.

**Acceptance criteria:** Reproduced current baseline, complete hybrid dependency map, proof obligations and license gate; pure-PoW branch only after independently validating modified consensus assumptions.

**Dependencies:** KT00, KT01, KT15, KT16.

### CF02 — Conflux / ordering and deferred execution

**Purpose and rationale:** Pivot-chain/epoch ordering and asynchronous ExecutionTask already separate inclusion from economic execution. Inclusion does not guarantee a valid debit.

**Reuse / development tasks:** Investigate native M01–M10 adapter at documented ConsensusExecutor::enqueue_epoch, process_epoch_transactions and wait_for_result anchors. Only successfully executed economic events enter J/turnover/activity; invalid/no-op or repeated transactions and VM gas cannot create unspecified UCSN debits. Define pivot epoch, transaction index, event index; atomic UTXO/account and economic state, receipt and undo; execution lag is not the economic clock. Verify deferred state root and checkpoints. UI separates included/executed/confirmed/finalized (last only with validated finality mechanism).

**Acceptance criteria:** Identical receipts/roots from same pivot order; pivot changes during defer and after execution, restart/backlog; exactly-once economic effects, separate p95/p99 inclusion/execution/confirmation.

**Dependencies:** KT01, KT03, KT05, KT10–KT13.

### CF03 — Conflux / account state and native finance

**Purpose and rationale:** Accounts naturally associate balances with stable economic identifiers but differ from Kaspa UTXOs. EVM/Core/eSpace and storage/gas economics are not UCSN economics.

**Reuse / development tasks:** A: simple native account-transfer machine (nonce, owner signature, available/reserved, receipt), B: UTXO-like native value state beneath existing executor. Common golden vectors; one native coin, no dual-space transfers or external ERC-20. M01 sender-paid T+J(+U), one decimal, KT04 ID rotation, M02–M05 rolling/index, KT09 claims. Remove general EVM execution and storage collateral/burn only after dependency audit; no parallel monetary system. Measure hot-account conflicts; fee-free protocol payouts as restricted operation types.

**Acceptance criteria:** A/B same economic event semantics, no nonce replay, atomic conservation, identical eligibility and fee quote; only selected state type enters prototype.

**Dependencies:** KT02, KT04–KT07, KT09, KT11.

### CF04 — Conflux / implicit reward and finite supply

**Purpose and rationale:** Conflux implicit block rewards arise during execution; anticone weighting and delayed reward epochs are native rules.

**Reuse / development tasks:** Study documented get_reward_execution_info and get_reward_execution_info_from_index paths. M06–M10 SB/SA/SR/SP and canonical reward ID, upper bound per accepted reward epoch; explicitly handle anticone/penalty, partial invalid blocks and unallocated reward. Remove original PoS interest, uncapped PoW issuance, base-fee/storage burn and wealth-weighted DAO economics in experimental UCSN branch; retest dependent consensus correctness. Delayed reward time and eligible community cohort are not determined by RPC receipt.

**Acceptance criteria:** M06–M10 oracle, pivot reorg and reward epoch/era boundary, invalid block, exhaustion; no lost/duplicated atoms; explicit penalty remainder.

**Dependencies:** KT02, KT03, KT05, KT08, KT09, KT15.

### CF05 — Conflux / pipeline, throughput and payment finality

**Purpose and rationale:** Pipeline can overlap consensus and execution, but processing epochs one by one is not automatically parallel economic execution.

**Reuse / development tasks:** Native executor: sequential oracle plus Rayon/conflict graph or Block-STM read/write validation. Measure ordering queue, execution lag, state I/O, reward and eligibility boundaries; M04 exact median, KT09 global index. Compare separate reserve/settle with existing deferred pipeline; reserve only after valid state transition, not inclusion. Measure hybrid A finality separately; B PoW risk threshold only under specified model. Stake-based finality is not an automatically accepted UCSN privilege; new validator rules require separate approval. Wallet/RPC/aid proof and pruning/snapshot use new native root.

**Acceptance criteria:** Actual validated TPS and execution queue length, p50/95/99 stages, root agreement, reorg/fresh node, correct payment status when necessary quorum unavailable.

**Dependencies:** KT06, KT07, KT09–KT16.

### EC01 — eCash / PoW + Avalanche pre-consensus

**Purpose and rationale:** Bitcoin ABC activated transaction pre-consensus on 2025-11-15; coordination before mining is a useful fast-payment reference. Stake-proof voting is not directly compatible with equality.

**Reuse / development tasks:** C++/MIT Bitcoin ABC; documented src/rpc/mining.cpp and avalanche/processor.h trail, release 0.32.0 as activation reference; stable tag/build and full consensus/policy/miner/stake-proof call graph later. Isolated network/genesis. Working original pre/post-consensus baseline; explore Avalanche as reference only, pure-PoW economic engine and possible new community validator design. Changing stake proof is not a small adapter: quorum and voting guarantees require new consensus research. Separate development decision, not initial prototype prerequisite.

**Acceptance criteria:** Reproduce original pre/post-consensus, map stake/coinbase/PoW dependencies; not eligible as full UCSN base without independently specified replacement membership consensus.

**Dependencies:** KT00, KT01, KT12, KT15, KT16.

### EC02 — eCash / native economic engine and performance

**Purpose and rationale:** Bitcoin-like linear UTXO simplifies accounting order, but pre-consensus does not automatically increase sustained ledger TPS; average mining interval remains ten minutes.

**Reuse / development tasks:** C++ native state machine with language-neutral golden vectors; M01–M10, 0.1 UCSN, three reserves and economic_root, 30/365-day indexes, cumulative claims; replace original staking/other earmarked coinbase rewards with M06/M08, no implicit stake reward. Voting only pending/pre-agreed status; initial economic accounting at canonical mined commit. Mempool/mass/block limits, relay, parallel UTXO validation and batching; measure actual block admission and voting queue separately. Optional reserve/settle and merchant RPC; port only state/flow lessons to other foundations, not an unverified consensus module.

**Acceptance criteria:** Oracle equivalence, sustained validated TPS and separate pre-consensus latency, quorum-unavailable status, commit/reorg/snapshot tests; stays reference track until equality gate resolved.

**Dependencies:** KT02–KT16.


## 5. M01–M10 functional coverage

| Function | Shared | CKB | Alephium | Conflux | eCash |
|---|---|---|---|---|---|
| M01 – levy, native payment | AT00, AT02 | NC03, NC04 | AL02, AL03, AL05 | CF02, CF03 | EC02 |
| M02/M03/M05 – reference, exclusion, activity | AT00, AT02 | NC03, NC05 | AL02, AL04 | CF03, CF05 | EC02 |
| M04 – subsistence index | AT02 | NC03, NC05 | AL04 | CF03, CF05 | EC02 |
| M06 – renewable reserve | AT01, AT02 | NC02 | AL02, AL03, AL04 | CF04, CF05 | EC02 |
| M07–M09 – issuance/epochs | AT01 | NC02 | AL03 | CF04 | EC02 |
| M10 – sustainability | AT03, AT04 | NC02, NC05 | AL03, AL04, AL05 | CF01, CF04, CF05 | EC01, EC02 |
| Wallet, aid, sync, reorg, rapid payments | AT02–AT04, KT11–KT16 | NC01, NC03–NC05 | AL01, AL02, AL05 | CF01, CF02, CF05 | EC01, EC02 |

## 6. Development sequence

| Phase | Work | Exit condition |
|---|---|---|
| F0 | AT00, AT01 parameters and shared vectors; unmodified Kaspa/CKB/Alephium baseline; Conflux/eCash dependency review; BCHN control | Pinned commits/dependencies, reproducible builds, measured upstream capacity, licenses |
| F1 | Shared economic oracle, AT02, Kaspa/CKB/Alephium in-memory adapters; Conflux/eCash decision gates | M01–M10 oracle, atom, deterministic order/time, reorg; cross-language equality |
| F2 | Limited isolated devnet for candidates, native state commitments, three reserves and full economic engine | Fresh node equals replay, no extra inflation or burns; shared-state scaling measurements |
| F3 | AT03 equal workloads and optimization; payment pipeline and optional reserve/settle | Identical accounting, real L1 TPS, p95/p99, costs; measured benefit |
| F4 | AT04 gates; compare Kaspa/CKB/Alephium and conditional tracks; M10 results | Joint final selection; only then implementation spec, protocol and mainnet plan |

Do not begin with four simultaneous forks. F0 screens documentation, reference implementations and compatibility gates. A conditional track may contribute a single algorithm even if its whole foundation fails. Conflux executor pipeline and NC-MAX proposal/commit can be studied beside Kaspa, but are not proven-compatible plugins.

## 7. Reconciliation with first study

| Philosophical section | Classification | Consequence |
|---|---|---|
| I/1–2, V sovereignty, freedom, autonomy | Preserve | Independent native network, own keys, no central settlement authority |
| I/3–4 equality, verifiable trust | Preserve/reconcile | Stake-weighted votes/rewards not automatically acceptable; Conflux/eCash conditional |
| I/7 transparency/privacy | Extend | Economic commitments, evidence and privacy-aware ID; no PII on-chain |
| II/8–9 independent unit, finite supply | Preserve | Own M06–M10 reserves; no inherited CKB secondary inflation, ALPH tail emission or CFX interest |
| II/10 sustainability | Reconcile | M06 renewable reserve and U variant; community validation after PoW is separate |
| II/11 freedom to save | Preserve | No mandatory storage rent, inactivity confiscation or state privilege |
| II/12–13 levy/voluntary extra | Preserve | Unified native M01; no automatic gas/burn or extra rights |
| III/14–15 pool/activity | Reconcile | M06 shared reserve and 30-day periods still need integration approval |
| III/16–17 equal fee-free community share | Preserve | Reward accumulator/shard-local solution only on oracle equivalence |
| IV decentralized aid | Extend | KT14 voluntary credentials and traceable donations, not central dependency |

## 8. Open decisions and limitations

- Exact M01 levy vs 0.1 UCSN atom remainder, M04 edge case, M05 economic ID, N=0 and community remainders: T01 D1–D7 remain open.
- CKB: effort to separate Cell value/storage capacity, actual NC-MAX L1 capacity, epoch/cellbase reward rules. Proposal/commit is not a funds guarantee.
- Alephium: dependency-closed common cut and immediate equal accrual, consensus implications of removing PoLW/burn, Scala/JVM equivalence to Rust oracle. Sixteen chains are not sixteen independent complete economies.
- Conflux: PoS checkpoint/finality dependencies, account versus UTXO, GPL-3.0 licensing; no approved pure-PoW replacement. Deferred execution is not guaranteed prior financial authorization.
- eCash: rapid pre-consensus remains conditional without rethinking stake proof and quorum. No guaranteed seconds-level finality is claimed.
- Benchmark capacity, real mining/node cost and development effort are unknown. Economic abuse modeling is outside scope; accounting and consensus correctness still require engineering validation.

Alternatives, priorities, package IDs, phases and shared test configuration are proposals. Kaspa remains independent T01; T02 does not change canonical studies. This is source/protocol/architecture research: repository roots, official READMEs, consensus documentation and some documented functions inspected; several deeper directory requests failed. No full tag-specific source audit, dependency/license audit, build, benchmark, execution or integration performed. Documentation only at this stage.

## 9. Sources and evidence

Accessed 2026-12-08. S01–S34 reviewed at documentation/repository level; S35–S37 are T01 technology references, not newly integrated components. Upstream license labels are preliminary and subject to full pinned dependency review.

- S01 — [Kaspa network description](https://kaspa.org/lore)
- S02 — [Rusty Kaspa repository](https://github.com/kaspanet/rusty-kaspa)
- S03 — [CKB reference implementation and MIT license](https://github.com/nervosnetwork/ckb)
- S04 — [CKB consensus RFC 0020; epoch and proposal parameters](https://github.com/nervosnetwork/rfcs/blob/master/rfcs/0020-ckb-consensus-protocol/0020-ckb-consensus-protocol.md)
- S05 — [NC-Max peer-reviewed research, NDSS 2022](https://www.ndss-symposium.org/ndss-paper/auto-draft-255/)
- S06 — [CKB mining rewards and proposal/commit fees](https://docs.nervos.org/docs/mining/rewards)
- S07 — [CKB Cell model and parallel script validation](https://docs.nervos.org/docs/ckb-fundamentals/cell-model)
- S08 — [CKB capacity/lock/type/data fields](https://docs.nervos.org/docs/tech-explanation/cell)
- S09 — [CKB tokenomics and secondary issuance/state rent](https://docs.nervos.org/docs/assets-token-standards/economics)
- S10 — [CKB halving and epoch budget](https://docs.nervos.org/docs/mining/halving)
- S11 — [CKB proposal window](https://docs.nervos.org/docs/tech-explanation/proposals)
- S12 — [CKB project throughput description](https://www.nervos.org/en/mining)
- S13 — [Alephium reference implementation, build, single broker](https://github.com/alephium/alephium)
- S14 — [Alephium Danube upgrade](https://github.com/alephium/alephium/blob/master/docs/danube-upgrade.md)
- S15 — [Alephium overview, current emissions and stated capacity](https://docs.alephium.org/)
- S16 — [Alephium FAQ, group transactions, sharded state limits](https://docs.alephium.org/frequently-asked-questions/)
- S17 — [Conflux Rust repository, GPL-3.0](https://github.com/Conflux-Chain/conflux-rust)
- S18 — [Conflux Tree-Graph/GHAST](https://doc.confluxnetwork.org/docs/general/conflux-basics/consensus-mechanisms/proof-of-work/tree-graph/)
- S19 — [Conflux consensus implementation design, executor and rewards](https://doc.confluxnetwork.org/docs/general/build/node-development/consensus-design/)
- S20 — [Conflux transaction lifecycle and PoS finality](https://doc.confluxnetwork.org/docs/core/core-space-basics/transactions/lifecycle/)
- S21 — [Conflux economic model, interest and burns](https://doc.confluxnetwork.org/docs/general/conflux-basics/economics/)
- S22 — [Conflux historical benchmark, USENIX ATC 2020](https://www.usenix.org/conference/atc20/presentation/li-chenxing)
- S23 — [Bitcoin ABC source mirror, MIT](https://github.com/Bitcoin-ABC/bitcoin-abc)
- S24 — [Bitcoin ABC 0.32.0 activation release](https://www.bitcoinabc.org/doc/release-notes/release-notes-0.32.0.html)
- S25 — [eCash Avalanche pre/post-consensus and stake proof FAQ](https://e.cash/blog/avalanche-faq)
- S26 — [eCash mining requirements and ten-minute nominal interval](https://www.e.cash/mining)
- S27 — [Bitcoin ABC mining RPC source](https://github.com/Bitcoin-ABC/bitcoin-abc/blob/master/src/rpc/mining.cpp)
- S28 — [BCHN official documentation and MIT license](https://docs.bitcoincashnode.org/)
- S29 — [BCHN test networks and ABLA/ASERT](https://docs.bitcoincashnode.org/doc/test-networks/)
- S30 — [Nexa source and MIT license](https://gitlab.com/nexa/nexa)
- S31 — [Nexa protocol specifications](https://nexa.gitlab.io/specification/)
- S32 — [Kadena original archived organization status](https://github.com/kadena-io)
- S33 — [Taraxa layer-1 design](https://taraxa.gitbook.io/taraxa-network/faq/layer-1-tech)
- S34 — [Alephium repository license classification](https://github.com/alephium)
- S35 — [Block-STM deterministic execution paper](https://arxiv.org/abs/2203.06871)
- S36 — [TigerBeetle two-phase transfer semantics](https://docs.tigerbeetle.com/coding/two-phase-transfers/)
- S37 — [W3C VC 2.0](https://www.w3.org/TR/vc-data-model/)
