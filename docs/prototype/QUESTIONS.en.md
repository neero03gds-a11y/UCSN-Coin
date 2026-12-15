# UCSN-Coin · Open questions and verification tasks

**Wallet update · 15 December 2026.** [W ↔ S ↔ Q](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [W03.7](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w03-7) · [W04.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-3) · [W04.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-4) · [W08.2](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w08-2) · [ECO-R004](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/en/2026-12-05_joint_levy.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-testnet-miner-cost)

15 December 2026 · [Magyar](QUESTIONS.md) · [Sprint plan](SPRINTS.en.md) · [Sources](SOURCES.md) · [Decision map](../en/09_CURRENT_SOURCES.md)

The 72 items identified so far include **37 decisions (D)** and **35 measurements or implementation checks (M)**. Decisions require a proposal and evidence. Developers close M items with tests. Q01–Q56 and Q61–Q72 belong to the ten sprints. Q57–Q60 cover pre-launch evaluation. Keep IDs stable. On closure append date, decision or result, link and separate implementation status. Assign new items new IDs.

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
| <a id="q01"></a>Q01 | M | [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-6) · 2026-12-15 · Irrevocability after certified hold and launch is agreed. Verify recipient evidence binding the order, transaction, address, amount and durable obligation. Keep storage ACK, guaranteed pending and final spendable credit distinct. [15 restart trials](../../experiments/hold_notice/COMMITMENT.md#english). |
| <a id="q02"></a>Q02 | M | [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-6) · 2026-12-15 · Timeout, missing ACK or either party going offline cannot release the committed amount. Verify continued execution after a long partition, interrupted writes, replica loss, duplicate proofs and racing repairs, with exactly one posting. [15 restart trials](../../experiments/hold_notice/COMMITMENT.md#english). |
| <a id="q03"></a>Q03 | M | Which timeout, retry count and message lifetime work? Compare 6, 16, 21 and adaptive ticks, the 44-tick second wait and offline recipients. [Preliminary comparison](../../experiments/hold_notice/PARALLEL.md) |
| <a id="q04"></a>Q04 | M | Which gateway and route survive a shared link, node or region failure? Measure route discovery, validation and maintenance. |
| <a id="q05"></a>Q05 | M | Who detects and requests missing evidence? Specify durable IDs, ACK, time data, retention and deduplication at the recipient and any relays. Measure competing repairs. [Integrated trials](../../experiments/hold_notice/INTEGRATED.md). Accepted: final credit retires an unacknowledged hold notice. Retention remains open. |
| <a id="q61"></a>Q61 | D | W04.2–3. Define identifiers, addressing, versions, signers, evidence and disclosable fields for requests, acceptance, rejection, holds, receipts, repair and profile replies. W03.12: signed data messages targeting the system address, message type, subject wallet, fee, routing, ordering/replay protection and unknown-type rejection; not a payment destination. [Lab implementation and measured scope](GENESIS_SYSTEM_ADDRESS.md). Production parameters remain open. |
| <a id="q64"></a>Q64 | D | W04.2. Define expiry, cancellation and ordering of competing acceptance and withdrawal. How do both approvals bind the same amount and terms with at most one payment? Cancellation applies only before commitment under W04.6. |

## [S02 · Continuous concurrent processing](SPRINTS.en.md#s02)

| ID | Type | Open item |
|---|---|---|
| <a id="q06"></a>Q06 | M | How can ingress, ordering, settlement and block building overlap? Include dependent, empty and all-rejected batches. [Overlapping admission](PAYMENT_OVERLAP.md) tested. [Local voting during dissemination](PUBLICATION_OVERLAP.md) tested for the next batch. [S02.1](S02_1.md#english) covered empty and fully rejected batches with and without a system message. [240 payment batches](SUSTAINED.md#english) demonstrated admission and voting overlapping work on the preceding batch. [Bounded admission](BOUNDED.md#english) preserved the overlap and the journal barrier. |
| <a id="q07"></a>Q07 | M | Which batch, queue, frame and fragment bounds work? Test incomplete-message expiry, backpressure and USER, SYSTEM and BLOCK shares. [Measured queue delays](PAYMENT_OVERLAP.md) for settlement messages. [S02.4](SUSTAINED.md#english) measured peak queues and drain time. [12 places per replica](BOUNDED.md#english) tested with automatic retry, a 32-tick fragment expiry and all three traffic classes. Independent client limits and optimal sizing remain open. |
| <a id="q08"></a>Q08 | M | How should competing reservations, overlapping transfers, late decisions and stale work resolve through final posting? Identify one valid outcome. [S02.4](SUSTAINED.md#english) resolved 120 pairs per run in certified order. [Replay after posting](BOUNDED.md#english) left the outcome unchanged. An older certificate and its relabelled copy could not rewrite the next order. Other timing combinations remain open. |
| <a id="q09"></a>Q09 | M | [Leaderless recovery](SPRINTS.en.md#s02) already passed in the tested scenarios. Under continuous load, if the fixed test notifier disappears after a certified hold, can surviving replicas deliver the same notice and converge after rejoin with concurrent retries, one debit and one credit? No leader election. In [S02.4](SUSTAINED.md#english) outage runs, the remaining peers delivered all 480 hold proofs. Every credit appeared once. The [bounded runs](BOUNDED.md#english) repeated this check with congestion and three separate isolations. |
| <a id="q10"></a>Q10 | M | What happens after interrupted writes, lost journals, partitions, reordering, duplicates and restart? Define safe pause and resume conditions. [Interrupted journal write](PUBLICATION_OVERLAP.md) tested with complete saved orders. [Process restart after one or two saved quorum certificates](PARTIAL_ORDER.md) tested, including interruption during repair. [Before certification](UNFINISHED_ORDER.md) tested with complete signed pending sets and delayed responses. [Partial admission](ADMISSION_RECOVERY.md) tested with split copies and explicit client retries. [Two connected replicas](PARTITION_RECOVERY.md) can order a complete fixed batch. Missing originals block voting until reconnection. [S02.3](PARTITION_SETTLEMENT.md#english) settled 15 batches at L2 before rejoin. All 27 final states matched. Multi-batch isolation and permanent loss remain open. In [S02.1](S02_1.md#english) all four boundary cases recovered on every variant following a stop in the first voting round. [S02.4](SUSTAINED.md#english) rotated the isolated member across three separate batches during sustained traffic with recovery between them. [Bounded trials](BOUNDED.md#english) added lost storage ACK and fragment expiry. Separate tests reopened the client queue and rolled back failed receipt processing. |
| <a id="q62"></a>Q62 | M | How do concurrent requests, profile reads and votes affect payments? W03.11: measure encoded size, transmission, verification, storage and offline lookup for publication/updates to determine publisher data costs. Measure offline catch-up, repeats, reordering and payment progress under overload. [Measured on three variants](READ_REPLICA_CATCHUP.md). [36 new trials](PAYMENT_OVERLAP.md) isolated the wait for all queues to empty. Sustained payment load remains open. [Publication and votes](PUBLICATION_OVERLAP.md) measured while profile replies were pending. The [durable system index](S02_2.md#english) required no historical block reads for system validation across 100 consecutive updates. |

## [S03 · Equal resource comparison](SPRINTS.en.md#s03)

| ID | Type | Open item |
|---|---|---|
| <a id="q11"></a>Q11 | M | Which topology wins under which load? Beyond aggregate slots, match latency, physical cost, faults and resource distribution. |
| <a id="q12"></a>Q12 | M | Which sizes, traffic patterns, durations, seeds and repetitions are representative? Measure saturation, steady throughput, queue growth and tail latency. |
| <a id="q13"></a>Q13 | M | What block size, parent candidate set, route count and redundancy level work? Check P9 rank equivalence and missing-parent recovery. |
| <a id="q14"></a>Q14 | D | Which performance, cost and reliability criteria select the default? Record weights and disqualifiers before selection and revisit in S09. |
| <a id="q63"></a>Q63 | M | What does each message type add under equal capacity? Separate serialized size, hop bytes, retries, recovery, latency and CPU per payment and per operation. |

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
| <a id="q20"></a>Q20 | D | Which runtime, language and portable formats should the node use? Specify network ID, genesis, configuration, versions and variant isolation. W03.12: genesis-bound reserved non-payment system address known to every unit on joining; format and join-time verification, genesis encoding or deterministic derivation, network/variant isolation and address-collision rejection remain open. [Lab implementation and measured scope](GENESIS_SYSTEM_ADDRESS.md). Production parameters remain open. In [S02.1](S02_1.md#english) lab payment signatures gained network and genesis binding. |
| <a id="q21"></a>Q21 | D | How is wallet creation proved? Define address mapping, signatures, backup, recovery, address privacy and key rotation. Retire shared fixture keys. The [rate and network binding tests](S02_1.md#english) used public fixture keys. |
| <a id="q22"></a>Q22 | D | What roles, membership rules and thresholds apply? Which open-network trust model replaces the lab assumption of two agreeing replicas out of three? |
| <a id="q23"></a>Q23 | M | How should discovery, reconnect, message authentication, versioning, clock sync and bootstrap work? Define endpoints and interfaces. |
| <a id="q24"></a>Q24 | M | What history must be retained for verified recovery? Test journals, snapshots, pruning, partial sync, storage migration and corruption. |
| <a id="q25"></a>Q25 | D | Which API/SDK version, commands, events, proofs and errors should all three variants expose? Separate available, held, pending, credited, earned and paid amounts. When does a network quote expire? |
| <a id="q65"></a>Q65 | M | W08.2. Can a pinned Cake Wallet release use the common API? Check licensing, dependencies, key format, addresses, signed sends, status and custom code. Measure fallback candidates where necessary. |
| <a id="q66"></a>Q66 | D | W03.1–12 accepted: Info request button; signed, retrievable public profile as a transaction-like message in certified graph state, with publisher bearing publication/update data costs. Retrievable from graph state even when the recipient is offline. W03.12: publication messages target the genesis-bound logical system address; subject wallet is a separate field. Open: fields/size, address/revision and community tally proof, direct/graph route ordering, storage, revocation, fee formula and costs for R2-P9/DAG2. [Lab implementation and measured scope](GENESIS_SYSTEM_ADDRESS.md). Production parameters remain open. |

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
| <a id="q67"></a>Q67 | M | M10/G12. Relative to empty blocks, what do an extra packet and a complete operation cost? Vary load and size, separating charged and free operations, message types, retries and recovery without counting shared costs twice. |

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
| <a id="q39"></a>Q39 | D | M10/G12, W04.4. Measurement and separate display are agreed. After both reserves end, any U studied to fill the measured gap goes entirely to mining operations, preserving 67%. Choose window, formula, bounds, updates, rounding and zero-volume treatment. Keep the short lab U = 0 control. |
| <a id="q40"></a>Q40 | D | M02. Classify post-season miner levies, mixed receipts and boundary days. The treatment of ordinary mining and operating income is already settled. |
| <a id="q41"></a>Q41 | M | M03/M05. Define clock precision and ties. Which owner actions reactivate eligibility? Check day 30 and cumulative fractional exclusions. In the [millisecond trial](S02_2.md#english), certified epoch and transaction order resolve ties. The production time rule remains open. |
| <a id="q42"></a>Q42 | D | M04. What if filtering leaves no values or no initial reference exists? How should the participant count be proved and published while preserving private data? |
| <a id="q43"></a>Q43 | M | M06/G09. Which method scales? Compare staggered payouts, direct per-block credit and cumulative deferred settlement for time-weighted fairness, cost and delay. The [cumulative trial](S02_2.md#english) matched direct allocation up to 10,000 wallets. Full-node scaling remains unmeasured. |
| <a id="q44"></a>Q44 | D | M06. Define partial payments, backlog, order, newcomers, fixed wallet lists, missed blocks and deadlines. The payout deadline is separate from the accepted 30-day collection and release periods. The [S02.2 control](S02_2.md#english) preserves rotating opening dust and separate funding sources. |
| <a id="q45"></a>Q45 | M | M10/G12, SIM-013. When do available revenues cover costs during the season, reward gaps and afterwards? Count the delayed 33% only on release. Calibrate wallet population, exchange rates, costs, historical and synthetic paths. Two P01 seeds did not establish convergence. |
| <a id="q68"></a>Q68 | D | ECO-R004. Should the network support a shared levy? Define gross or net basis, ratio, rate, residual atom, payer of any U and M02–M05 effects for both parties. |
| <a id="q69"></a>Q69 | M | ECO-R004. In an experiment, do both parties and the entire levy settle exactly once with both approvals? Test missing approval, expiry, insufficient funds, interruption and replay for partial postings. Preserve M01 controls. |

## [S09 · Simplification and optimization](SPRINTS.en.md#s09)

| ID | Type | Open item |
|---|---|---|
| <a id="q46"></a>Q46 | M | Which components can be removed separately and together versus T10? Measure validation, repair, scheduling and journaling against unchanged controls. |
| <a id="q47"></a>Q47 | D | Which variant should be the default and what roles should the other two play? Preserve all three for reproducible comparison. |
| <a id="q48"></a>Q48 | D | Which parameters belong to consensus versus local tuning? Define upgrades, rollback and separate evaluation of any optional priority lane. |

## [S10 · Public testnet preparation](SPRINTS.en.md#s10)

| ID | Type | Open item |
|---|---|---|
| <a id="q49"></a>Q49 | D | W08.2. Which of the five targets will be supported and in what order after testing? Define host requirements, installers, upgrades, diagnostics and tester package. The owner can handle Apple releases. Builds still need verification. |
| <a id="q50"></a>Q50 | D | Define testnet address space, valueless supply, genesis, bootstrap peers, reset and retention policy. |
| <a id="q51"></a>Q51 | D | [W03.16](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/90613061261e1bf812cdd100395954947bd17075/docs/en/01_IDEA_REGISTER.md#w03-16) accepted. A wallet can have at most one public status at a time, chosen from Individual, Entrepreneur/company, Aid organization or State. Publication changes the status and preserves card history. [W03.17](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/c38a820c8784cbf13e36d3a8b5c6766d7a47b3d3/docs/en/01_IDEA_REGISTER.md#w03-17) allows transfers without an individual profile. Individuals receive neither data verification nor a trust rating. Historical organizational votes remain separate. [W03.18](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/c38a820c8784cbf13e36d3a8b5c6766d7a47b3d3/docs/en/01_IDEA_REGISTER.md#w03-18) requires at least one verifiable public source for the three organizational statuses. A published source change restarts data verification. A link alone confers no verification. [W03.19](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/2904b54ba44fc4fcb2db0c25cfed3422e255074c/docs/en/01_IDEA_REGISTER.md#w03-19) requires businesses and aid organizations to publish each tax or registration number they hold. A source remains mandatory even with neither number. [W03.20](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/2904b54ba44fc4fcb2db0c25cfed3422e255074c/docs/en/01_IDEA_REGISTER.md#w03-20) requires a State card to name the country and acting institution separately, include any existing institutional identifier and link to an official page displaying the full matching UCSN address. Under [W03.21](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b5581760f1a0041571f10ee43675268fde861dc/docs/en/01_IDEA_REGISTER.md#w03-21) businesses and aid organizations are strongly encouraged to display their UCSN address on their own public channels. Its absence alone does not block publication or verification. Under [W03.22](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/ec06e4d21966bfbdb204e9af3b4119cdd6d6ae72/docs/en/01_IDEA_REGISTER.md#w03-22) an aid organization’s public official registry entry is sufficient as its only source. Address ownership cannot be inferred if the entry omits the address. Miner and Validator are excluded. The status has no automatic economic privilege. Specify storage, revision and withdrawal of links, company data, attachments and the separate verification badge. |
| <a id="q52"></a>Q52 | D | W03.3, W03.5–8. Independent percentage tallies and majority-based verification are agreed. W03.10: owners cannot overwrite their own community tallies, which derive from valid network votes. [W03.13](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/en/01_IDEA_REGISTER.md#w03-13) · [W03.14](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/en/01_IDEA_REGISTER.md#w03-14) · [W03.15](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/en/01_IDEA_REGISTER.md#w03-15). One replaceable vote per voter, target and type. Active wallets, including individuals, can verify a published organizational card. Under W03.17 neither type of vote may target individuals. After 30 days of owner inactivity, casting or changing a verification vote pauses until activity resumes. Existing votes remain valid for that version. Trust requires a completed transfer between the wallets and survives profile changes. Network evidence and version binding remain to be implemented. Minimum participation, ties, consent, dispute, withdrawal, rotation and privacy remain open. |
| <a id="q53"></a>Q53 | D | W04.3. Normal incoming transfers are automatic. Receive is reserved for shared-levy requests. What appears while ECO-R004 is inactive? Scope sending, QR, levy, fee preview, eligibility, redistribution, backup, automation and offline operation for the first test build. |
| <a id="q54"></a>Q54 | M | How can testers verify provenance, installer integrity, migration and rollback? Can an external machine reproduce the full workflow? |
| <a id="q55"></a>Q55 | D | Which public metrics, issue process, data boundaries and stop conditions govern the trial? Who reviews reports? |
| <a id="q56"></a>Q56 | D | Which acceptance criteria permit public testing? Which defects block it? Opening the network requires a separate decision. |
| <a id="q70"></a>Q70 | M | W08.2. On which targets have build, install, backup, recovery, addressing, payment and upgrade passed? Count new and changed files, custom code, dependencies and platform differences. |
| <a id="q71"></a>Q71 | D | W06.1 accepted: wallet address published on an external website, W03 address-based contact card and ordinary M01 transfer; no separate network-native aid directory or donation dataset. Open: W03 public profile data scope, publication consent and revocation, and fields supported in the first test release. |
| <a id="q72"></a>Q72 | M | W04/W07. When can an offline or background wallet receive notices or require resync? Test stale quotes, repeated notices and missing receipts. Test scheduled transfers only in a separately authorized trial. |

## Before mainnet

| ID | Type | Open item |
|---|---|---|
| <a id="q57"></a>Q57 | M | What has sustained public operation with heterogeneous participants demonstrated? Identify unresolved accounting, recovery, key or availability failures. |
| <a id="q58"></a>Q58 | D | Define live consensus, conditions for any validator transition and long-term incentives. Cover open membership, independent verification, upgrades and postponing a transition. |
| <a id="q59"></a>Q59 | M | What do independent protocol, code, economic and operational reviews establish? Scope a separate privacy, operating and legal review of wallet and aid services. |
| <a id="q60"></a>Q60 | D | Which source version, evidence, genesis supply, network ID and initial block are fit for release? Who records a launch or deferral decision and on what evidence? |
