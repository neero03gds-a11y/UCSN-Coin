# UCSN-Coin · Open questions and verification tasks

15 December 2026 · [Magyar](QUESTIONS.md) · [Sprint plan](SPRINTS.en.md) · [Sources](SOURCES.md) · [Decision map](../en/09_CURRENT_SOURCES.md)

The 60 items identified so far include **34 decisions (D)** and **26 measurements or implementation checks (M)**. Decisions require a proposal and evidence. Developers close M items with tests. Q01–Q56 belong to the ten sprints. Q57–Q60 cover pre-launch evaluation. Keep IDs stable. On closure append date, decision or result, link and separate implementation status. Assign new items new IDs.

## Current baseline

Use the [decision record](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md) and [wallet W03.1](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md). Later clarifications supersede older entries retained for history. Verify implementation separately.

- [Eight decimals](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8), 1 UCSN = 100,000,000 atoms. The [DAG reference profile](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) tests 180 billion UCSN, split into 126 billion ordinary and 54 billion activity units. Preserve these values in that profile. Q32–Q35 cover live parameters.
- [M01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) delivers T to the receiver and charges T + J + U to the sender. Current rates are 0.50% standard or 0.25% discounted with voluntary increases possible. The operating fee is separate. [M10](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-coverage) evaluates sustainability.
- [M02](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m02-reference) uses a rolling 365-day reference including ordinary mining and operating income, excluding community redistribution and collective activity rewards. [M03](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m03-exclusion) exclusions accumulate proportionally over time.
- [M04](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m04-index) averages reports within ±50% of the 30-day median. One valid report suffices. Carry the last reference forward when there are no new reports. Publish the contributor count.
- [M05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility) has no minimum balance. Eligibility pauses after 30 continuous days without owner economic activity. Automated payments alone do not count. Outstanding exclusions survive reactivation. The first activity step is a separate exception.
- [M06](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) collects levies from issued coins for 30 days and releases them into new blocks proportionally over the next 30 days without a growth test. Eligible users receive the full amount from cycle one. Only **after both reserves are exhausted** do miners receive 33% and eligible users 67%. Miners can separately qualify as users. G09 specifies staggered 30-day due dates from wallet creation and proportional divisibility. Q43–Q44 cover implementation.
- [M07 and M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m07-m08) ordinary halvings and a 1.33 activity step multiplier. [Current M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) allocates 33% to miners and 67% to the community for every released step. The first starts immediately and includes existing wallets even at zero activity. Starting at the end of cycle two, test for at least 10% levy growth over the immediately preceding equal-block cycle. Success activates one step in the following cycle. Otherwise postpone the remaining series without double catch-up.
- One wallet with optional public status, linked information or company details and separate community verification. No wallet capacity cap or automatic financial privilege from a badge.
- Preserve all three architectures. Keep hold notices and storage receipts distinct from final credit. General messaging and external financial integration remain later work under [POST-R001](../../research/en/2026-12-14_post_working_version_integrations.md).

## Technical and economic sources

[Integration](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) · [Tuning](../../simulations/computational/block_geometry/T05_integrated_scheduling/TUNING_REGISTER.md) · [Reuse](../../simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) · [Mathematical concept](../../research/en/2026-12-07_mathematical_economic_concept.md) · [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md) · [P01](../../simulations/computational/daily_simulator/P01_WARMUP_REPORT.md) · [Measurement](../../experiments/equal_capacity/README.md)

## [S01 · Integrated payment notices](SPRINTS.en.md#s01)

| ID | Type | Open item |
|---|---|---|
| <a id="q01"></a>Q01 | D | When can a persisted hold become a payment guarantee and when are funds spendable? Define distinct storage, ACK, debit, credit and finality states. |
| <a id="q02"></a>Q02 | D | What evidence permits release or abort if a party disappears? Exclude races between cancellation and late settlement. |
| <a id="q03"></a>Q03 | M | Which timeout, retry count and message lifetime work? Compare 6, 16 and adaptive ticks, the 44-tick second wait and offline recipients. |
| <a id="q04"></a>Q04 | M | Which gateway and route survive a shared link, node or region failure? Measure route discovery, validation and maintenance. |
| <a id="q05"></a>Q05 | M | Who detects and requests missing evidence? Specify durable IDs, ACK, time data, retention and deduplication at the recipient and any relays. Measure competing repairs. |

## [S02 · Continuous concurrent processing](SPRINTS.en.md#s02)

| ID | Type | Open item |
|---|---|---|
| <a id="q06"></a>Q06 | M | How can ingress, ordering, settlement and block building overlap? Include dependent, empty and all-rejected batches. |
| <a id="q07"></a>Q07 | M | Which batch, queue, frame and fragment bounds work? Test incomplete-message expiry, backpressure and USER, SYSTEM and BLOCK shares. |
| <a id="q08"></a>Q08 | M | How should competing reservations, overlapping transfers, late decisions and stale work resolve through final posting? Identify one valid outcome. |
| <a id="q09"></a>Q09 | M | How does a replacement coordinator take over and the former one return? Test election and client, active and standby replica queues together. |
| <a id="q10"></a>Q10 | M | What happens after interrupted writes, lost journals, partitions, reordering, duplicates and restart? Define safe pause and resume conditions. |

## [S03 · Equal resource comparison](SPRINTS.en.md#s03)

| ID | Type | Open item |
|---|---|---|
| <a id="q11"></a>Q11 | M | Which topology wins under which load? Beyond aggregate slots, match latency, physical cost, faults and resource distribution. |
| <a id="q12"></a>Q12 | M | Which sizes, traffic patterns, durations, seeds and repetitions are representative? Measure saturation, steady throughput, queue growth and tail latency. |
| <a id="q13"></a>Q13 | M | What block size, parent candidate set, route count and redundancy level work? Check P9 rank equivalence and missing-parent recovery. |
| <a id="q14"></a>Q14 | D | Which performance, cost and reliability criteria select the default? Record weights and disqualifiers before selection and revisit in S09. |

## [S04 · Mining and block eligibility](SPRINTS.en.md#s04)

| ID | Type | Open item |
|---|---|---|
| <a id="q15"></a>Q15 | D | Which proof of work, inputs and verification rules should be used? Assess earlier SHA-256d and AuxPoW ideas with test vectors. |
| <a id="q16"></a>Q16 | M | CPU, GPU or combined execution? Partition work without overlap, measure stale work and preserve node resources. Validate on hardware in S07. |
| <a id="q17"></a>Q17 | D | What block interval, retarget window, limits and restart rules apply? Test abrupt capacity changes and long pauses. |
| <a id="q18"></a>Q18 | D | Which concurrent or competing blocks earn rewards? Resolve final order, reorganisations and orphan blocks without double issuance or fees. |
| <a id="q19"></a>Q19 | D | How should solo and pool mining, work distribution, shares and payouts operate? Decide the initial test scope. |

## [S05 · Standalone node](SPRINTS.en.md#s05)

| ID | Type | Open item |
|---|---|---|
| <a id="q20"></a>Q20 | D | Which runtime, language and portable formats should the node use? Specify network ID, genesis, configuration, versions and variant isolation. |
| <a id="q21"></a>Q21 | D | How is wallet creation proved? Define address mapping, signatures, backup, recovery, address privacy and key rotation. Retire shared fixture keys. |
| <a id="q22"></a>Q22 | D | What roles, membership rules and thresholds apply? Which open-network trust model replaces the lab assumption of two agreeing replicas out of three? |
| <a id="q23"></a>Q23 | M | How should discovery, reconnect, message authentication, versioning, clock sync and bootstrap work? Define endpoints and interfaces. |
| <a id="q24"></a>Q24 | M | What history must be retained for verified recovery? Test journals, snapshots, pruning, partial sync, storage migration and corruption. |
| <a id="q25"></a>Q25 | D | Which CLI, wallet API, SDK, events, data and errors are required? Distinguish available, reserved, pending and credited funds consistently. |

## [S06 · Private physical testnet](SPRINTS.en.md#s06)

| ID | Type | Open item |
|---|---|---|
| <a id="q26"></a>Q26 | M | What configuration, isolated addressing and ports work on Windows, Lubuntu and MacBook? Rotate miner, full node and client roles. |
| <a id="q27"></a>Q27 | M | What happens under link, host, regional and power loss or clock skew? Measure catch-up time and verify final state. |
| <a id="q28"></a>Q28 | M | What soak duration, node count and geographic spread are needed next? Where do actual network bottlenecks appear? |

## [S07 · Hardware and operating cost](SPRINTS.en.md#s07)

| ID | Type | Open item |
|---|---|---|
| <a id="q29"></a>Q29 | M | What is idle and loaded power by role? Which machine and CPU/GPU settings sustain the most accepted work per Wh under thermal limits? |
| <a id="q30"></a>Q30 | M | How much disk I/O, storage growth, RAM and billable traffic are required per node? Keep network-wide hop bytes separate. |
| <a id="q31"></a>Q31 | D | Which energy, data, storage and equipment assumptions apply? Allocate shared costs and uncertainty per transfer, block and period. |

## [S08 · M01–M10 and economic sustainability](SPRINTS.en.md#s08)

| ID | Type | Open item |
|---|---|---|
| <a id="q32"></a>Q32 | D | M07–M09. Which cap, reserves, opening balances and initial subsidy fit the measured block rate? 180 billion, the 126/54 billion split and 50 UCSN are references. |
| <a id="q33"></a>Q33 | D | M07. Which blocks count towards issuance, and how long is a cycle? Reconcile S04 with the DAG assumptions of 10 eligible blocks/s and 1,260,000,000 blocks per cycle. |
| <a id="q34"></a>Q34 | D | M07. How should the final remainder preserve the cap without a reward jump? The current cycle 34 average rises from 1 to 11 atoms. |
| <a id="q35"></a>Q35 | D | M08. How many activity stages, at which starting amount and normalization? Eight is a lab setting. Fit the accepted 1.33 progression to the finite reserve exactly. |
| <a id="q36"></a>Q36 | D | M08–M09. Resolve zero baselines, repeated misses after normal exhaustion and final-stage accounting. The lab requires a positive value after zero and continues deferral. |
| <a id="q37"></a>Q37 | D | M06/M09. For a mixed cycle, confirm collection-time classification and inclusion of the last issuing block in the season. Define deterministic rounding and carry. |
| <a id="q38"></a>Q38 | D | M01/M10. Retain the 0.50% and 0.25% baseline or adopt a measured variable rate? Define sub-atom levies, voluntary increases and overflow handling. |
| <a id="q39"></a>Q39 | D | M01/M10. What inputs, limits, update interval and split determine the separate operating fee U? Compare the U = 0 fixture with load and maintenance based pricing. |
| <a id="q40"></a>Q40 | D | M02. Classify post-season miner levies, mixed receipts and boundary days. The treatment of ordinary mining and operating income is already settled. |
| <a id="q41"></a>Q41 | M | M03/M05. Define clock precision and ties. Which owner actions reactivate eligibility? Check day 30 and cumulative fractional exclusions. |
| <a id="q42"></a>Q42 | D | M04. What if filtering leaves no values or no initial reference exists? How should the participant count be proved and published while preserving private data? |
| <a id="q43"></a>Q43 | M | M06/G09. Which method scales? Compare staggered payouts, direct per-block credit and cumulative deferred settlement for time-weighted fairness, cost and delay. |
| <a id="q44"></a>Q44 | D | M06. Define partial payments, backlog, order, newcomers, fixed wallet lists, missed blocks and deadlines. The payout deadline is separate from the accepted 30-day collection and release periods. |
| <a id="q45"></a>Q45 | M | M10 and SIM-013. At which volume are measured costs covered in and after the season? Calibrate wallet populations, prices, costs and historical and synthetic paths. Two P01 seeds did not establish convergence. |

## [S09 · Simplification and optimization](SPRINTS.en.md#s09)

| ID | Type | Open item |
|---|---|---|
| <a id="q46"></a>Q46 | M | Which components can be removed separately and together versus T10? Measure validation, repair, scheduling and journaling against unchanged controls. |
| <a id="q47"></a>Q47 | D | Which variant should be the default and what roles should the other two play? Preserve all three for reproducible comparison. |
| <a id="q48"></a>Q48 | D | Which parameters belong to consensus versus local tuning? Define upgrades, rollback and separate evaluation of any optional priority lane. |

## [S10 · Public testnet preparation](SPRINTS.en.md#s10)

| ID | Type | Open item |
|---|---|---|
| <a id="q49"></a>Q49 | D | Which platforms, installation and upgrade methods, minimum specs and diagnostics are supported? What does an external tester receive? |
| <a id="q50"></a>Q50 | D | Define testnet address space, valueless supply, genesis, bootstrap peers, reset and retention policy. |
| <a id="q51"></a>Q51 | D | Which public statuses can coexist in the unified wallet? Specify storage, revision and withdrawal of links, company data, attachments and the separate verification badge. |
| <a id="q52"></a>Q52 | D | Who handles voluntary community verification and what evidence counts? Define consent, challenge, revocation, rotation and privacy, especially for aid recipients. |
| <a id="q53"></a>Q53 | D | Which wallet functions ship first? Scope transfers, QR, fee preview, eligibility, distributions, backup, owner automation and offline behaviour. |
| <a id="q54"></a>Q54 | M | How can testers verify provenance, installer integrity, migration and rollback? Can an external machine reproduce the full workflow? |
| <a id="q55"></a>Q55 | D | Which public metrics, issue process, data boundaries and stop conditions govern the trial? Who reviews reports? |
| <a id="q56"></a>Q56 | D | Which acceptance criteria permit public testing? Which defects block it? Opening the network requires a separate decision. |

## Before mainnet

| ID | Type | Open item |
|---|---|---|
| <a id="q57"></a>Q57 | M | What has sustained public operation with heterogeneous participants demonstrated? Identify unresolved accounting, recovery, key or availability failures. |
| <a id="q58"></a>Q58 | D | Define live consensus, conditions for any validator transition and long-term incentives. Cover open membership, independent verification, upgrades and postponing a transition. |
| <a id="q59"></a>Q59 | M | What do independent protocol, code, economic and operational reviews establish? Scope a separate privacy, operating and legal review of wallet and aid services. |
| <a id="q60"></a>Q60 | D | Which source version, evidence, genesis supply, network ID and initial block are fit for release? Who records a launch or deferral decision and on what evidence? |
