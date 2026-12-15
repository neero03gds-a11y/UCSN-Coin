# UCSN Coin – T03: Bitcoin-derived technology foundations and development requirements

> **Current rules** · [8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)
>
> The one-decimal examples below reproduce the original study. Use 100,000,000 atoms per UCSN for new calculations.

**T03 · v0.1 · 8 December 2026 · RESEARCHING / theoretical alternatives, not ACCEPTED or INTEGRATED**  
[Hungarian primary version](README.md)

## 1. Purpose and scope

Alongside T01 Kaspa and T02 alternatives, study whether a faster, mineable, native UCSN network can be built from Bitcoin-derived source. Examine Bitcoin Core, Bitcoin Cash Node, Nexa (including Tailstorm), Namecoin, DigiByte, Litecoin, eCash/Bitcoin ABC and license-restricted BSV/Teranode. Kaspa is not a Bitcoin fork; it is an independent comparison.

Not splitting BTC history or inheriting BTC/BCH/NEXA ownership, but a new-genesis source fork or independent algorithm adaptation. Shared source does not guarantee native BTC/UCSN value interoperability. Fiat, bridges and currency-exchange thought experiments are out of scope. Economic abuse modeling is excluded; technical accounting, consensus and ownership correctness are essential.

Internal sources: [philosophy](../../docs/en/01_PHILOSOPHY.md), [original technology](../../docs/en/05_TECHNOLOGICAL_CONCEPT.md), [K01–K12](../../docs/en/06_COMPATIBILITY_RESEARCH.md), [M01–M10](../en/2026-12-07_mathematical_economic_concept.md), [T01 Kaspa](../kaspa-tech/README.en.md), [T02 alternatives](../alternative-tech/README.en.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). All T01 KT00–KT16 and T02 AT00–AT04 functional requirements remain; T03 adds platform-specific adaptation and comparison. Previous studies are unchanged.

## 2. Findings: technology map

| Candidate | Consensus / nominal interval | Language / license | Strength | Critical condition / status |
|---|---|---|---|---|
| Bitcoin Core | SHA256d, linear UTXO, 600s | C++ / MIT | Reference validation, wallet, P2P, undo | Limited baseline; adapter and scaling |
| BCHN | SHA256d, linear UTXO, 600s | C++ / MIT | Active ABLA/ASERT, Scalenet | Re-test shorter block parameters; primary fork candidate |
| Current Nexa | NexaPOW, linear UTXO, 120s | C++ / MIT | Adaptive size, CTOR, native primitives | Own PoW; active baseline |
| Nexa HF2 Tailstorm | Multi-parent grove, summary chain, ~1s preview / 120s summary | C++ / MIT | Parallel PoW, separate early inclusion and settlement | HF2 activation unverified; primary experimental candidate |
| Namecoin | SHA256d AuxPoW, 600s | C++ / MIT | BTC parent work, Bitcoin Core ancestry | Actual pool participation; remove name registry; AuxPoW not a bridge |
| DigiByte | Five PoW algorithms, linear UTXO, 15s | C++ / MIT | Hardware diversity and rapid linear chain | Difficulty/chainwork, stales and costs; control/component candidate |
| Litecoin | Scrypt, linear UTXO, 150s + MWEB | C++ / MIT | Faster linear baseline, extension accounting | MWEB data/economic accounting; reserve candidate |
| eCash / ABC | SHA256d + stake-proof Avalanche, 600s | C++ / MIT | Active fast pre-consensus | Stake-weighted quorum/reward; conditional reference |
| BSV/Teranode | Linear PoW, distributed processing | C++ / Go; chain-restricted licenses | High-volume architecture concepts | Current code base excluded without permission |
| Kaspa (T01) | PoW BlockDAG, 10 BPS | Rust / ISC | Fast live DAG and shared order | Not a BTC fork; custom economic state |

Main finding: Nexa HF2 combines proof-backed preliminary inclusion with linear summary settlement in a Bitcoin-derived architecture. This is the most interesting new study track, **not a proven mainnet solution**. Nexa's release on 2026-11-23 (2.2.0.1) and November newsletter explicitly do not activate HF2; no later confirmed activation was found in the sources reviewed up to 2026-12-08. Present-tense post-activation specs are conditional, not mainnet status reports.

### 2.1. Material difference between Tailstorm and Kaspa

- Kaspa: continuous BlockDAG, GHOSTDAG acceptance order; economic state attaches to defined canonical acceptance events.
- Tailstorm: transient multi-parent grove provides early probabilistic inclusion indications; **subblocks do not change durable ledger state**. Summary chain owns the ledger. Conflicting subblock transactions can coexist within a grove; summary's selected transaction set determines settlement.
- Original Tailstorm paper (2023) analyzes a distinct incentive design; Nexa differs (multi-parent DAG, PoW summary, uncle inclusion, no original reward discounting). Published results do not automatically prove Nexa or UCSN.
- Separate preview from actually spendable/settled state. A subblock is not guaranteed authorization or reservation.
- Summary-level economics may be simpler, but preserving simultaneous time-proportional M06/M08 entitlement is a separate decision gate.

```mermaid
flowchart LR
 M["Mempool / P2P"] --> G["Transient subblock grove, PoW preview"]
 G --> S["Canonical summary block"]
 S --> E["Native UCSN economic transition"]
 E --> R["UTXO + economic root + undo"]
 G --> P["Preliminary payment status"]
 R --> F["Accepted settlement / confirmations"]
```

Proposed B2 experiment, not an implementation.

## 3. Work packages

P0 = foundation/source map, P1 = economic engine, P2 = integration/benchmark, P3 = conditional/future. BF packages extend, not replace, KT and AT requirements. Master/dev source inspection is not a complete tagged audit. Concrete observed symbols are distinguished from exact integration points still requiring source mapping.

### BF00 — Source and license baseline (P0)

**Purpose and rationale:** BTC code ancestry does not imply binary, consensus or transaction compatibility. Select implementations using specific tags and builds.

**Verified anchors / candidate technology:** Bitcoin Core, BCHN, Namecoin, Nexa, DigiByte-Core, Litecoin Core, Bitcoin ABC; S01–S26. MIT candidates require dependency review. Nexa 2.2.0.1 (2026-11-23) is the release reference; HF2 mainnet activation is not verified. Old digibyte/digibyte repository archived; DigiByte-Core/digibyte is authoritative.

**Development tasks:** Pin full commit/tag, CMake/Autotools and compiler, test dependencies, SBOM, COPYING and file headers. Build/test unmodified node on regtest; map network, headers, PoW, DAA, ConnectBlock, DisconnectBlock, tx/mempool, reward/template, chainstate, wallet and sync. Assess obsolete dependencies and upstream fixes. New UCSN genesis, network magic, addresses, ports, chain ID, signature domain/replay separation, seeds; no inherited BTC/BCH/NEXA balances or mainnet connection. One starting branch per candidate, not concatenated repositories.

**Acceptance criteria:** Reproducible upstream build, identical tests in two independent environments, reusable-source inventory and isolated devnet. No integration if baseline or license fails.

**Dependencies:** KT00, KT16; AT00, AT04.

### BF01 — Bitcoin Core chainstate and economic engine (P0)

**Purpose and rationale:** A linear accepted order is a simpler starting point than a full DAG economic order. BTC UTXOs handle ownership, not M02–M05 wallet history.

**Verified anchors / candidate technology:** Bitcoin Core src/validation.h and .cpp: Chainstate::ConnectBlock/DisconnectBlock, MemPoolAccept, CheckInputScripts, CCoinsViewCache, GetBlockSubsidy declaration. cs_main locking illustrates that full state commit is not automatically parallel (S01–S03).

**Development tasks:** Language-neutral AT00 oracle: apply(previous, accepted_events, clock, rules) -> delta, receipts, root, undo. Native C++ or a narrow Rust-core FFI; first compare independent C++ and Rust golden vectors, then FFI (no consensus RPC). Adapt block-accepted transactions, coinbase and protocol events. Validate/commit economic root, UTXO delta and receipts jointly; fJustCheck must not persist state. MemPoolAccept is simulation/policy, not entitlement accrual. DisconnectBlock, DisconnectTip, ActivateBestChain and replay restore full economic state. Native signed T/r/max debit, ID and event type; change is not income; reroute original input-output fee. Bind new economic protocol via header/coinbase commitment or other consensus mechanism; scripts initially for ownership checks.

**Acceptance criteria:** Full M01–M10 golden-vector equality; atoms, root, receipts and undo; invalid block/fJustCheck leave durable state unchanged; reorg/restart equal clean replay.

**Dependencies:** KT01–KT09, KT11; AT00–AT02.

### BF02 — Clock, denomination and three reserves (P0)

**Purpose and rationale:** Speed must not be conflated with supply. Bitcoin's simple halving and coinbase checks do not support renewable levies and conditional steps.

**Verified anchors / candidate technology:** T01 KT02–KT03, KT08 and T02 AT01; Bitcoin Core GetBlockSubsidy, CAmount, consensus halving parameters. New economic clock and reserve state.

**Development tasks:** Parameterized SB=normal, SA=activity, SR=renewable, SP=community backing, SF=owned/free or reserved. Invariant Smax=SB+SA+SR+SP+SF; claims and their backing not double-counted. T01 comparison: 180bn, 70/30 (80/20 alternative), 1 UCSN=10 atoms, nominal 126m-second halving, 1.33 activity multiplier and eight steps as research configuration. Fixed epoch budgets; cumulative differences, checked int64/128 or exact arithmetic, no floats. Fractional atomic levies at 0.25%/0.5% require approved rounding/remainder backing. Normal exhaustion, M08 deferral, M09 last step, M06 30-day collection/re-mining, pauses and historical split preservation. MTP or other consensus time, monotone on canonical branch, 30/365-day boundaries and event order. Signed 32-bit height reaches its upper limit in about 6.8 years at 10 BPS; if such full-block rates are selected audit height/index/serialization/locktime/RPC/DAA/mining types for 64-bit/appropriate ranges. Tailstorm subblock counter is separate from block height.

> [Updated unit for this example · 0.00000001 UCSN](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8)

**Acceptance criteria:** Boundary/long-time/epoch/pause tests; zero supply discrepancy; exact first/last atom; same nominal issuance curve across block rates under selected rules.

**Dependencies:** KT02, KT03, KT05, KT08–KT09, KT15; AT01.

### BF03 — Eligibility and community settlement (P1)

**Purpose and rationale:** Equal community payout through mass per-block credits can overload linear chains too; C++ validation has the same UCSN requirements as Kaspa.

**Verified anchors / candidate technology:** Full KT04–KT09 functional basis, AT02; sparse expiry index, cumulative per-eligible reward index, exact median histogram; separate UTXO ownership and persistent EconomicId.

**Development tasks:** Exact 365-day incoming/outgoing turnover, M03 exclusion, M05 30-day activity without minimum balance, M04 voluntary subsistence index. Checkpoint before activation/deactivation/expiry; exact global N and J; distinct community/miner credit categories. Direct payout oracle vs staggered 30-day vs cumulative index; N=0, old cohort residues, sub-atomic claims. Align ledger order and economic event order: notably CTOR hash sorting does not necessarily follow parent/child ownership dependencies. Define deterministic consensus-accepted linearization; fee/eligibility effects at one economic time cannot depend on arrival or worker count. Keyed state, not one globally consumed UTXO.

**Acceptance criteria:** M01–M06/M08 oracle equality for one/million IDs, in-block parent-child, multiple senders/hash ordering, mass boundary and reorg; no double payout or confiscation.

**Dependencies:** BF01–BF02; KT04–KT09.

### BF04 — Parallel execution and capacity control (P2)

**Purpose and rationale:** Shorter blocks and larger blocks are distinct mechanisms. DB, consensus ordering, economic indexes, signatures and WAN propagation constrain end-to-end capacity.

**Verified anchors / candidate technology:** BTC CheckInputScripts/checkqueue and cached checks; BCHN script parallelism (-par limit removal in 26.1), ASERT/ABLA; Nexa adaptive size, CTOR. Calvin/Block-STM principles, C++ worker pool or Rust reference (S02,S07–S12,S17).

**Development tasks:** Measure upstream script/prevout parallel baseline first. Separate validation/execution/commit: verified read/write sets, conflict graph, ordered state commit, atomic rollback. Aggregate shared N/J/epoch/median/accumulator only in associative segments; per-ID conflicts and boundaries may remain serial. Measure cs_main and DB flush locks. Alongside adaptive byte caps, consensus resources: inputs/outputs, scripts, economic state writes, expiry queue, commitment hashes, receipts/payouts and sync. Local policy does not replace consensus limits. Short blocks require new DAA/target, stale rate and propagation analysis; do not blindly copy ten-minute ABLA/ASERT parameters. No Block-STM unless simple parallel checks plus serial commit are inadequate.

**Acceptance criteria:** 1/2/4/8/16/32 workers and 0–100% hot-state conflicts; oracle root equality, validated economic TPS, CPU/RAM/disk/WAN/stales/backlog; deterministic cap rise/fall.

**Dependencies:** BF01–BF03; KT10, KT16, AT03.

### BF05 — Relay, authenticated state, wallet and sync (P1/P2)

**Purpose and rationale:** With fast blocks, relay time and historical verifiability matter; a UTXO snapshot alone omits economic state.

**Verified anchors / candidate technology:** BIP152 compact relay, BIP324 encrypted P2P, BTC AssumeUTXO/LevelDB and chainstate, BCHN Scalenet, Nexa compact/Xthin relay. KT11/KT13/KT14, S04–S05,S09,S13.

**Development tasks:** Canonical encoding of consensus-bound economic_root/state for SB/SA/SR/SP/SF, ID, reference, schedules, claims and expiry index. Joint chainstate DB commit or journal/undo, crash recovery; UTXO and economic snapshot at same block, authenticated root, verified chunks; preserve 365-day boundary and rollback. BTC AssumeUTXO uses known snapshot hash and background validation, not automatic on-chain UTXO root or trustless arbitrary snapshots; extend for UCSN. Compact relay, mempool sync, wire version/peer negotiation; BIP324 not automatically compatible with every fork. RPC received/accepted/executed/confirmations and separate quorum/preview; available/reserved/immature/claim, fee quote and 0.1 UCSN/JS atom string; fee-free protocol payouts and voluntary aid credentials per KT14. No central index as settlement authority.

**Acceptance criteria:** Fresh/pruned/archive nodes equal clean replay, restart/reorg at boundaries, reject bad snapshots, compact relay WAN latency, wallet payment/donation/payout statuses.

**Dependencies:** BF01–BF04; KT11–KT14.

### BF06 — Nexa – current linear baseline (P0/P2)

**Purpose and rationale:** Bitcoin Cash-derived native C++/UTXO payment foundation with 120-second target, adaptive block size, CTOR and own PoW. A non-Tailstorm baseline is required to measure its benefits.

**Verified anchors / candidate technology:** Nexa official spec (S13–S17): NexaPOW elliptic-curve operation plus SHA256; adaptive median-window blocksize, hash-sorted CTOR, group tokenization and tx/script primitives, release 2.2.0.1. Full GitLab source tree was not retrievable.

**Development tasks:** Pin Nexa UTXO/identifiers, coinbase/amount/max money/fee, adaptive size and DAA call graph. BF01–BF05 M01–M10 adapter, native UCSN coin, not a group token and no Ralph/EVM/other VM requirement. Assess PoW/pool compatibility separately; NexaPOW is not BTC SHA256d, so direct Namecoin AuxPoW reuse is invalid. Tokenization/script templates not prerequisites; only ownership/reservation features when benefits established. Existing 120-second blocks, adaptive cap and measured TPS form the control.

**Acceptance criteria:** Reproduce unchanged release with Tailstorm inactive, native economic oracle, throughput and resource profile; comparable protocol state for BF07.

**Dependencies:** BF00–BF05; AT00–AT04.

### BF07 — Nexa Tailstorm – two-stage PoW ledger (P2)

**Purpose and rationale:** Multi-parent subblock DAG (grove) provides preliminary proof-of-work-backed inclusion indications; linear summary chain remains durable ledger. Combines rapid payment status with simpler canonical economic state.

**Verified anchors / candidate technology:** S18–S22: k=120, ~1s subblock, 120s summary, final subblock contributes own PoW plus k−1 referenced proofs, uncles, transient memory-only grove, two-level reorg, minerData v1/v2, get_dag and k*100kB minimum summary cap (k=120 -> 12MB). Release on 2026-11-23 and November newsletter say HF2 gated; live operation unverified. Nexa omits original 2023 Tailstorm paper's tree-based reward discounting; its results do not transfer automatically.

**Development tasks:** A: summary-only economic commitment. Subblock validation provides preview receipts, not final T/J/N/claims or guaranteed funds. Only actually accepted summary transactions count once in M01–M05; discarded/conflicting subblock txs do not. Specify summary canonical order/time and 30/365-day events. If subblock-level economic accrual is needed, B: cryptographically committed, reproducible accepted event time/order and reward proof/receipt in summary; cannot rely on discarded in-memory grove data. If A does not preserve accepted M06/M08 timing, use B or obtain new economic approval. One SB/SA/SR epoch budget; summary and subblock proof rewards share that budget, not k+1 full rewards. Define uncles/discarded work, maturity and split using actual implementation; unique consensus reward event ID. Reservation only after authenticated state transition (optional native reserve/settle); subblock confirmation is probabilistic. Map fork choice and DAG regeneration, preview invalidation and canonical rollback after reorg/restart; compare multiple k, summary cadence and size against baseline, without preselecting replacements for 120/120s. Other HF2 script/sigcheck changes are not automatic UCSN acceptance; add economic resource limits.

**Acceptance criteria:** HF2 regtest/stormtest build; A/B oracle equality, 0/1/120 subblocks, competing grove and summary reorg, uncles/duplicate proof, parent-child, discarded tx, epoch boundary, fresh-node summary-history replay; separate p95/p99 preview, summary settlement and risk threshold; RSS/stales/propagation/accepted TPS. No guaranteed one-second finality.

**Dependencies:** BF06, BF02–BF05; KT08–KT12; AT01–AT04.

### BF08 — Bitcoin Cash Node – ABLA and ASERT (P0/P2)

**Purpose and rationale:** Active adaptive size control and responsive DAA offer simpler Bitcoin-derived capacity improvements without a DAG.

**Verified anchors / candidate technology:** S06–S10: BCHN 27.0.0, ABLA activated 2024-05-15; commit 286ca4e… in release notes; src/chainparams.cpp ASERT anchor and abla::Config; 32MB default, Scalenet 256MB, 600s target; ASERT aserti3-2d integer approximation, 172800s mainnet half-life. Scalenet configuration is not a throughput benchmark.

**Development tasks:** BCHN as direct fork candidate: pin stable tag, BF01–BF05 native adapter; retain ABLA state with economic byte/cost caps and undo. New ASERT params/genesis anchor; test 600/150/60/30/15s targets separately with retarget half-life and propagation/stale/reorg metrics. Cost of additional state operations must not depend solely on tx bytes. CashTokens/advanced Script are not prerequisites; do not substitute for native supply. Porting ABLA/ASERT to Namecoin/Bitcoin Core is separate patch/test; common C++ ancestry does not imply compatible APIs. BIP152 and alternate relay paths, Scalenet-like stress; distinguish fee/levy. Language-neutral golden vectors independent of upstream activation heights.

**Acceptance criteria:** ASERT known vectors and hash-rate steps/pauses, ABLA fill/empty/reorg; accepted economic TPS across 32/64/128/256MB offered block-size tests and separate cadences, not pre-approved caps. Node resource and decentralization cost profile.

**Dependencies:** BF00–BF05.

### BF09 — Namecoin – AuxPoW merged mining (P0/P2)

**Purpose and rationale:** Existing BTC SHA256d miners may secure a child chain while UCSN retains independent state and currency. Not automatic BTC hash rate and not a Bitcoin asset bridge.

**Verified anchors / candidate technology:** S23–S24 Namecoin Core (MIT), src/auxpow.cpp CAuxPow::check: chain ID, parent coinbase Merkle proof, child chain branch. Namecoin FAQ: merge-mined sidechain; aux proof demonstrates parent work meeting the child's target, not that every parent share is a BTC mainnet block.

**Development tasks:** A: direct Namecoin fork, dependency review for removing name-registry consensus, BF01–BF05 UCSN engine. B: BCHN/Bitcoin Core plus AuxPoW patch; unique chain ID, native/aux header and target validation, chainwork/reorg, Merkle commitment, getauxblock/createauxblock/submitauxblock (verify at tag), mining template/pool/Stratum adapter and vectors. C: native SHA256d baseline without aux. Model shorter child cadence and BTC job refresh/parent share arrivals, stales/races, pool overhead and miner participation; pool must update child commitments more often, BTC block interval does not impose child minimum. No multiple issuance per algorithm or parent share. Namecoin name registry is not an economic wallet ID or personal attestation; no mandatory name registration.

**Acceptance criteria:** Known AuxPoW proofs; reject wrong chain ID/commitment/target; native vs aux chainwork/reorg; 600/60/15s child target and actual pool protocol lab, participating hash-rate scenarios. No automatic BTC security inheritance.

**Dependencies:** BF00–BF05, BF08 opcionálisan / optionally; KT15, AT04.

### BF10 — DigiByte – multi-algorithm PoW (P2/P3)

**Purpose and rationale:** Five algorithms accommodate varied hardware and separate difficulty on one linear chain. The 15s target is a faster linear control, not five parallel ledgers.

**Verified anchors / candidate technology:** S25–S26: DigiByte-Core/digibyte (MIT; old repo archived). SHA256d, Scrypt, Skein, Qubit, Odocrypt, ~20% target share per algo, 15s overall (75s/algo), MultiShield/DigiShield, distinct reward reduction. Current repo README labels 8.26.2 release and 9.26.0 development.

**Development tasks:** Pin stable tag, map chainparams, pow, algo header encoding, difficulty, normalized chainwork, mining and subsidy; master pow.cpp retrieval failed, tagged audit required. A: 15s single-PoW BCHN/Core control; B: original DGB multi-algo baseline; C: UCSN multi-algo with three reserves and epochs, miner J share not multiplied by five, reward per accepted block. Normalize target/work across algos, share imbalance, outage of one algorithm, new hardware/pools, reorg. Do not combine with AuxPoW initially; SHA256d branch aux compatibility is a separate consensus project. Replace DGB monthly 1% reduction with UCSN halving. Mining diversity/energy/hash costs are M10 inputs, not guarantees of decentralization.

**Acceptance criteria:** Single-vs-five-algo control, per-algo target/chainwork equality, outage/recovery, epoch reserves, 15s WAN TPS/stales and costs; full base or module only on proven benefit.

**Dependencies:** BF00–BF05; KT15–KT16, AT04.

### BF11 — Litecoin – Scrypt and extension blocks (P3)

**Purpose and rationale:** 150s linear blocks, Scrypt and Bitcoin-derived ownership infrastructure are useful controls, but MWEB confidential amounts and extension state add M02–M05 complexity.

**Verified anchors / candidate technology:** S27–S29: Litecoin Core src/chainparams.cpp 2.5*60 target, 3.5-day retarget window, Taproot/MWEB activation params; src/mweb/mweb_node.cpp HogEx pegin/pegout/fee/supply accounting and undo, documented 0.21.5.5 consensus hardening. MIT upstream.

**Development tasks:** 150s single-PoW control, Scrypt mining and wallet/relay. MWEB is unnecessary by default; omit in UCSN devnet only under explicit new genesis rules after dependency audit. Confidential amounts/history and cut-through do not automatically provide individual M01/M02/M05 accounting. Learn from HogEx atomic base/extension verification, fee/supply reconciliation and rollback but use own economic-state commitment. Any future extension layer must preserve individually verifiable economic events and reconcile fees/eligibility/backing; no inherited MWEB protocol. Scrypt is not directly compatible with SHA256d AuxPoW.

**Acceptance criteria:** 150s baseline versus equivalent Core/BCHN, MWEB dependency map, no bypassable economic state; establish fork advantage or retain reference only.

**Dependencies:** BF00–BF05; KT11, KT15.

### BF12 — eCash – pre-consensus and payment status (P3)

**Purpose and rationale:** Avalanche pre-consensus coordinates transactions before mining for rapid merchant feedback. Stake-proof voting and staking rewards cannot be copied unchanged.

**Verified anchors / candidate technology:** S30–S33: Bitcoin ABC MIT, 0.32.0 release, 2025-11-15 activation, Avalanche roadmap/FAQ: 100m XEC stake proof, 2016-block maturity, stake-weighted voting/reward. ~3s finalization is project-reported; 600s PoW cadence not automatically faster. FAQ distinguishes PoW production and stake-weighted finalization.

**Development tasks:** Reproduce original stake/quorum pre/post-consensus control in isolation; tag-specific processor/proof/voting/mining-policy/reward call graph is a BF00 task because retrieval failed. UCSN A: PoW only with BF01–BF05; B: proof-backed subblock or native reserve/settle; C: new pre-consensus membership/quorum only after separate philosophical and consensus research (not a 1:1 stake-proof swap). Learn from mempool priorities, feedback and messaging. Community levy/activity only at approved canonical economic events, never each vote. No mandatory stake or implicit stake reward. Degrade status when trust/quorum absent; no guaranteed finality. Fiat/bridges outside this study.

**Acceptance criteria:** Benchmark original voting and mined commit separately, status/quorum dependency, A/B/C oracle equality and resources; C cannot advance without membership and security specification.

**Dependencies:** BF00–BF05; KT12, KT15; AT04.

### BF13 — BSV and Teranode – license (KIZÁRÁSI KAPU / EXCLUSION GATE)

**Purpose and rationale:** Current BSV and Teranode licenses restrict code and derivatives to the BSV blockchain. Throughput cannot override licensing for independent UCSN.

**Verified anchors / candidate technology:** S34–S35 Open BSV License Version 5 and Teranode licensing conditions. Independent implementation of public architecture ideas is a separate legal/source-provenance question.

**Development tasks:** No current code in UCSN repo, build or derivative. Study generic parallel pipeline, UTXO shard/cache, queues and microservice/DB separation from independently licensed sources (KT10/AT03), not Teranode code. Any historic MIT source requires exact version and provenance review, not presumed permission. Vendor throughput is not a UCSN benchmark.

**Acceptance criteria:** License inventory confirms no restricted derivative; BSV/Teranode excluded as complete base for now. Separate permission or legally verified alternate source needs a new decision.

**Dependencies:** BF00, AT04.

### BF14 — Normalized benchmark and sustainability (P2/P3)

**Purpose and rationale:** Block interval, subblock inclusion, accepted settlement, finality risk and actual TPS are separate metrics. 10 BPS is not 10 TPS; reported maxima are not UCSN measurements.

**Verified anchors / candidate technology:** T01 KT16, T02 AT03/AT04, native regtest, devnet, loadgen; identical M01–M10 oracle and SIM-013 event sequences.

**Development tasks:** Same hardware, cores, RAM/SSD, flags, WAN latency/loss/bandwidth; 1,3,10 nodes and separate multi-machine WAN; offered 100/1k/10k/50k economic TPS until saturation, 10^3/10^5/10^6 active IDs, hot-wallet, multi-output and levy types, 30/365 boundaries, rewards and pauses. For each candidate: upstream, sequential native, full engine, optimized executor; measure submitted/accepted/settled TPS, p50/95/99 receive/preview/order/execute/spendability/risk threshold, bytes/tx, CPU/RSS/disk amplification, sync, reorg/stales and payout backlog. Raw cost illustration: 250B × 10k TPS × 86400 = 216GB/day, not actual chain size. 32MB/600s/250B≈213 TPS; 32MB/15s≈8533 TPS; byte ceilings without overhead, not configurations. Divide Tailstorm summary cap by summary time; do not allocate full summary max to every 1s subblock. M10: renewable J, miner share 50/50 or 33/67, 100% miner without growth; actual node/miner costs, participation, empty cycles and separate U variant. No economic abuse modeling; technical consensus/accounting correctness mandatory.

**Acceptance criteria:** Reproducible CSV/JSON, commit/seed/hardware/duration, same workload and state root, explicit security/finality assumptions; no preapproved TPS/cost threshold. M10 condition necessary, not sufficient.

**Dependencies:** BF00–BF13; KT16, AT03–AT04.

### BF15 — Compatibility and selection gate (P3)

**Purpose and rationale:** Shared Bitcoin ancestry does not make consensus modules interchangeable. Select only a demonstrably suitable independent UCSN foundation.

**Verified anchors / candidate technology:** AT04 mandatory gates, KT01–KT16 and BF00–BF14; shared native economic engine, modular adapter, documented interface.

**Development tasks:** Proposed priority: B1 stable Nexa, B2 HF2 Tailstorm experiment, B3 BCHN plus native engine, B4 Namecoin or BCHN+AuxPoW/ASERT/ABLA (only after B3/B4 compatibility tests). Bitcoin Core reference and DigiByte 15s multi-algo control. Litecoin/eCash conditional technology references; BSV license exclusion gate. Compare T01 Kaspa and T02 Nervos/Alephium/Conflux with same harness. G1 independent validation/native value, G2 M01–M10 invariants/philosophy, G3 consensus clock/commit/reorg, G4 actual throughput/cost, G5 license/build/maintenance, G6 independent finality/PoW/aux/quorum model. No preweighted total score; high TPS cannot compensate failed mandatory gate. Protocol spec and production development require separate approval.

**Acceptance criteria:** Shared assessment record with evidence or BLOCKED status at each gate; no final selection of Kaspa, Nexa or BTC fork.

**Dependencies:** BF00–BF14; T01/T02.

## 4. Economic coverage and decision gates

| M requirement | Shared development | Platform-specific |
|---|---|---|
| M01 – levy/payment | BF01–BF03 | BF06–BF12 fee/coinbase/event order |
| M02/M03/M05 – rolling reference, exclusion, activity | BF03, BF05 | BF07 summary timing, BF08 CTOR, BF11 MWEB |
| M04 – subsistence index | BF03 | BF04 executor, BF07 summary boundary |
| M06 – renewable mineable reserve | BF02–BF03 | BF07–BF12 reward adapters |
| M07–M09 – two original reserves and transitions | BF02 | BF07–BF12 epochs/rewards/PoW |
| M10 – sustainability | BF14 | BF09 pool participation, BF10 algorithms, BF12 quorum |
| All M, state/replay | BF01–BF05 | BF06–BF12 adapters |

Use common 180bn / 0.1 UCSN / 70–30% research reference for comparisons. Supply is not final; do not impose same nominal per-block reward. A nominal 126m-second halving interval corresponds to BTC/BCHN/Namecoin/eCash at 600s: 210,000 blocks; Litecoin at 150s: 840,000; Nexa summaries at 120s: 1,050,000; DigiByte at 15s: 8,400,000; Kaspa at 10 BPS: 1,260,000,000 theoretical blocks. Tailstorm ~1s subblock count is not halving block count. These are nominal normalizations, not chosen consensus parameters. Keep long normal/activity epochs separate from 30-day renewable epochs.

Open: T01 D1–D7 unchanged (economic ID, exact levy/atom, U, clock, payout, consensus root, aid and payment status); Tailstorm economic meaning of subblocks, summary economic time and proof rewards; ABLA/ASERT shorter targets and economic mass; real pool cost of AuxPoW/fast child blocks; C++/Rust oracle equivalence; need for 64-bit height at high BPS. Renewable mining revenue does not guarantee sufficient mining.

## 5. Proposed implementation sequence and comparison

| Phase | Work | Exit condition |
|---|---|---|
| F0 | BF00: source maps BTC, BCHN, Namecoin, stable Nexa and HF2 regtest; DGB/LTC/ABC documentation controls; license screening | Pinned reproducible builds, MIT/dependency and original tests; refresh HF2 status |
| F1 | BF01–BF03 native C++ economic core and independent oracle, shared event schema | M01–M10 invariants, atoms, clock, rollback and golden-vector equality |
| F2 | B1 Nexa baseline and B3 BCHN, BF05 state/wallet/sync; separate B2 Tailstorm adapter | Valid native state, fresh nodes, summary/grove statuses and no double rewards |
| F3 | BF04/BF14 parallelism/adaptive capacity, B4 AuxPoW and DGB control | Measured accepted TPS, p95/p99, resources and consensus assumptions; oracle equivalence |
| F4 | Shared KT/AT/BF gates across T01, T02, T03 benchmarks | Approved technology choice; then final protocol specification |

B1/B2/B3/B4 are four experimental tracks, not four simultaneous implementation obligations. Begin with unmodified Nexa/BCHN baselines, HF2 test reproduction and AuxPoW compatibility/source gates; extend after simplest working M01–M10 reference. Shared economic engine and oracle remain useful regardless of selection. Do not combine Tailstorm + AuxPoW + MultiAlgo + Avalanche consensus at once.

## 6. Reconciliation with original philosophical study

| Section | Classification | Relationship |
|---|---|---|
| I/1–2, V sovereignty and freedom | Preserve | Independent new genesis, self-custody, no central bank/authorizer or inherited balances |
| I/3–4 equality and verifiable trust | Preserve/reconcile | Independent full nodes, no automatic stake privilege; eCash conditional |
| I/7 transparency/privacy | Extend/reconcile | Authenticated economic ID, proof and root; MWEB/confidential state separate |
| II/8–9 independent finite value unit | Preserve | Native UCSN coin, three reserves, no inherited token, no k full rewards |
| II/10 sustainability/later validators | Reconcile | AuxPoW/multi-algo/PoW and M06 renewable reserve candidates; separate U and validator route open |
| II/11 freedom to save | Preserve | No minimum balance or inactivity confiscation |
| II/12–13 levy and voluntary extra | Preserve | Native sender-paid M01, no extra community privilege |
| III/14–15 pool/activity | Reconcile | M06 miner/community reserve and 30-day periods research directions, no automatic amendment |
| III/16–17 equal fee-free share | Preserve | Summary/cumulative settlement only with oracle equivalence |
| IV decentralized aid | Extend | Verifiable donations, voluntary credentials, personal-data protection |

## 7. Evidence level and limitations

Primary sources include observed Bitcoin Core, Namecoin, BCHN chainparams, Litecoin chainparams/MWEB excerpts, official documentation, release notes, protocol specs, project FAQs and the original Tailstorm publication abstract. Nexa GitLab license metadata and project page accessible; release file body and full source tree unavailable. Retrieval of several BCHN, Namecoin, DGB and ABC files also failed. Therefore some proposed adapters and exact integration points require BF00 verification. No source was cloned, built, simulated, integrated or benchmarked. Published capacity and nominal timing are not UCSN measurements. Evidence as reviewed on 2026-12-08; recheck later releases/licenses. BF IDs, priorities, variants and time/load settings are planning proposals. No original studies modified and no final technology selection.

## 8. Sources

Reviewed 2026-12-08 at documentation/source/abstract level; S14 only license metadata. Full pinned source, license and dependency review is BF00.

- S01 — [Bitcoin Core MIT license](https://github.com/bitcoin/bitcoin/blob/master/COPYING)
- S02 — [Bitcoin Core validation source](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
- S03 — [Bitcoin Core validation declarations](https://github.com/bitcoin/bitcoin/blob/master/src/validation.h)
- S04 — [Bitcoin Core AssumeUTXO design](https://github.com/bitcoin/bitcoin/blob/master/doc/design/assumeutxo.md)
- S05 — [Final Bitcoin BIPs including 152 and 324](https://bips.dev/status/final/)
- S06 — [Bitcoin Cash Node official docs and license](https://docs.bitcoincashnode.org/)
- S07 — [BCHN 27.0.0 ABLA implementation](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-27.0.0/)
- S08 — [BCHN chain parameters and ABLA config](https://github.com/bitcoin-cash-node/bitcoin-cash-node/blob/master/src/chainparams.cpp)
- S09 — [BCHN test networks including Scalenet](https://docs.bitcoincashnode.org/doc/test-networks/)
- S10 — [BCH ASERT protocol specification](https://documentation.cash/protocol/blockchain/proof-of-work/difficulty-adjustment-algorithm.html)
- S11 — [BCHN 26.1.0 parallel verification notes](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-26.1.0/)
- S12 — [BCHN 27.1.0 ABLA activation and implementation notes](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-27.1.0/)
- S13 — [Nexa official source repository](https://gitlab.com/nexa/nexa)
- S14 — [Nexa COPYING (license metadata, file body unavailable)](https://gitlab.com/nexa/nexa/-/blob/dev/COPYING)
- S15 — [Nexa proof of work / two-minute cadence](https://nexa.gitlab.io/specification/mining/proof-of-work/)
- S16 — [Nexa adaptive block size](https://nexa.gitlab.io/specification/blocks/adaptive-blocksize/)
- S17 — [Nexa canonical transaction ordering](https://spec.nexa.org/blocks/transaction-ordering/)
- S18 — [Nexa Tailstorm full protocol specification](https://spec.nexa.org/blocks/tailstorm/)
- S19 — [Nexa HF2 protocol changes](https://spec.nexa.org/upgrades/hard-fork-2/)
- S20 — [Nexa 2.2.0.1 release, 2026-11-23 (HF2 not activated)](https://forum.nexa.org/t/nexa-full-node-2-2-0-1-network-layer-reinforced/1788)
- S21 — [Nexa November 2026 newsletter, HF2 gated](https://forum.nexa.org/t/nexa-monthly-newsletter-november-2026-the-full-stack/1795)
- S22 — [Tailstorm original paper abstract, Keller et al. 2023](https://arxiv.org/abs/2306.12206)
- S23 — [Namecoin Core source and MIT license](https://github.com/namecoin/namecoin-core)
- S24 — [Namecoin CAuxPow::check source](https://github.com/namecoin/namecoin-core/blob/master/src/auxpow.cpp)
- S25 — [Current DigiByte Core repository and parameters](https://github.com/DigiByte-Core/digibyte)
- S26 — [Archived DigiByte repository and migration notice](https://github.com/digibyte/digibyte)
- S27 — [Litecoin Core source repository](https://github.com/litecoin-project/litecoin)
- S28 — [Litecoin chain parameters](https://github.com/litecoin-project/litecoin/blob/master/src/chainparams.cpp)
- S29 — [Litecoin MWEB node validation and accounting](https://github.com/litecoin-project/litecoin/blob/master/src/mweb/mweb_node.cpp)
- S30 — [Bitcoin ABC release source mirror and MIT license](https://github.com/Bitcoin-ABC/bitcoin-abc)
- S31 — [Bitcoin ABC 0.32.0 activation release](https://www.bitcoinabc.org/doc/release-notes/release-notes-0.32.0.html)
- S32 — [eCash Avalanche roadmap](https://avalanche.cash/)
- S33 — [eCash Avalanche FAQ, stake-proof quorum and reward](https://e.cash/blog/avalanche-faq)
- S34 — [Open BSV license version 5](https://github.com/bitcoin-sv/bitcoin-sv/blob/master/LICENSE)
- S35 — [Teranode BSV-only licensing](https://bsv-blockchain.github.io/teranode/references/licenseInformation/)
- S36 — [Namecoin FAQ, merge-mined vs pegged sidechain](https://www.namecoin.org/docs/faq/)
- S37 — [Litecoin 0.21.5.5 MWEB consensus hardening](https://github.com/litecoin-project/litecoin/blob/master/doc/litecoin-release-notes/release-notes-0.21.5.5.md)
- S38 — [Nexa Tailstorm hardening progress, 2026-10-13](https://forum.nexa.org/t/tailstorm-hardening-the-protocol/1763)
- S39 — [eCash activation announcement, 2025-11-15](https://e.cash/blog/recap-nov-2025)
