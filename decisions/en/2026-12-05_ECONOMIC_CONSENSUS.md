# Economic consensus register – 2026-12-05

[Magyar](../hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8)

[8 decimal places](#ucsn-8) · [180 billion DAG reference](#dag-reference) · [Levies, activity issuance and season boundary](#m06-m08-20261215)

[Fee options](#m01-fee) · [Reference turnover](#m02-reference) · [Proportional exclusion](#m03-exclusion) · [Cost-of-living index](#m04-index) · [Eligibility independent of wealth](#m05-eligibility) · [Halving and activity multiplier](#m07-m08) · [Sustainability study](#m10-coverage) · [Test-network cost measurement](#m10-testnet-miner-cost)

<a id="ucsn-8"></a>

## 2026-12-15 · UCSN precision (ACCEPTED)

**1 UCSN = 100,000,000 atoms.** The smallest transferable amount is **0.00000001 UCSN**. This supersedes the one-decimal assumption in the Kaspa, alternative technology, Bitcoin and DAG studies. Earlier simulations keep their original units for reproducibility. Increasing precision leaves amounts in UCSN and the rules for fees and issuance unchanged.

<a id="dag-reference"></a>

### Supply and timing used in comparisons

| Parameter | Historical BTC baseline | DAG research reference |
|---|---:|---:|
| Total UCSN | 30,000,000 | 180,000,000,000 |
| Normal / activity UCSN | 21,000,000 / 9,000,000 | 126,000,000,000 / 54,000,000,000 |
| Reward-bearing block rate | 1 every 600 s | 10 per second |
| Blocks per halving period | 210,000 | 1,260,000,000 |

Both models start at 50 UCSN per reward-bearing block. The [DAG study](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md#dag-en) explains the 6,000× scaling. Supply and block rate remain research parameters. The 30-day levy cycle stays separate.

The DAG reference has 18,000,000,000,000,000,000 atoms. Use exact integers throughout. Signed 64-bit storage cannot hold this amount. Multiplication may need more than 64 bits. Fee fractions and the final halving remainder still require explicit handling.

**Precision check in the prototype.** With 180 billion UCSN, a 70/30 split, 1,260,000,000 blocks per period and rewards starting at height zero, the current calculation preserves the 126 billion normal cap. When the remaining amount is distributed in period 34, the average rises from 1 to 11 atoms per block. The test checks the cap. A monotone final reward schedule is still unresolved. With per-transfer rounding down, the first whole atom of levy appears at 200 atoms sent at 0.50% or 400 at 0.25%. These are rounding thresholds, not minimum transfer amounts.

[Calculation](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/daily_simulator/economy.py) · [Tests](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/test_precision.py)

<a id="m06-m08-20261215"></a>

## 2026-12-15 – Levies, activity issuance and the end of the mining season (ACCEPTED)

The owner's clarification supersedes inconsistent M06, M08, M09 and G11/G12 descriptions, including the earlier joint activation rule dated December 15.

| Source | Mining share | User share | Condition |
|---|---:|---:|---|
| M06 levies during the season | 0% | 100% | Individual eligibility from the first period |
| M06 levies after both reserves run out | 33% | 67% | Individual eligibility, no growth test |
| M08 opening activity stage | 33% | 67% | All existing wallets even at zero activity |
| M08 later activated stages | 33% | 67% | At least 10% levy growth and ordinary individual eligibility |

**M06.** Levies consist of previously issued UCSN. The network collects them over 30 days and releases them through new blocks over the next 30 days. Block production alone confers no user entitlement. Miners can qualify as users on the same terms as anyone else. Re-mining preserves supply. Amounts without eligible recipients remain reserved.

**M08.** The opening stage starts immediately and the first block-count period provides the reference. The second period is the first evaluation for a new stage in the following period. Compare total levies against the immediately preceding period of the same length, initially 210,000 blocks. Growth of at least 10% activates one stage. A miss defers the remaining sequence without catch-up.

**M09.** The season ends when both normal and activity reserves reach zero. Pending payments have already been issued. Block production continues.

**Simulation conventions.** Entitlement follows collection time. Transfers in the last issuing block still belong to the season. In a mixed 30-day period only subsequent collections contribute to the 33% miner share. The prototype keeps deferring missed activity stages after normal depletion, without consuming an unconditional extra stage. After a zero reference only positive levies qualify. Miner shares round down to whole atoms. User remainders stay reserved separately.

<a id="m10-testnet-miner-cost"></a>

## 2026-12-15 – M10/G12: test-network data-packet and transaction costs, conditional operating fee (ACCEPTED research task)

Project owner's requirement: measure the actual network costs of processing and propagating transactions/data packets on the test network. If, following depletion of both issuance reserves, the 33% M06 miner levy share fails to cover necessary mining/network operating costs, investigate a supplemental operating fee on top of the community levy covering the shortfall. The supplemental fee goes entirely to mining/network maintenance and is not allocated again under the 33/67 community levy split. If coverage is sufficient, no separate fee is needed for this reason. The 67% community share is not reduced. The in-season M06 0/100 allocation and M08 issuance split remain unchanged; assess in-season sustainability and any reward-free intervals separately with other direct mining revenue.

**Measurement requirement:** record serialized transaction size in bytes, actual network traffic (propagation, messages, retries and recovery), CPU, memory, disk and energy use of validation/state updates, baseline idle-network/empty-block production costs, incremental cost per transaction, throughput, latency, and hardware/network operating costs of maintaining nodes. Measure ordinary, more complex and differently sized transactions separately, as well as workload from wallet profile, voting and payment request messages if implemented. Use idle and multiple load levels, repeated measurements and equal network capacity; distinguish fee-bearing and fee-free protocol operations. Convert physical resource cost to monetary cost, then to UCSN using separate price scenarios; nominal test coins have no market price.

**Illustrative coverage model (PROPOSED):** for a common accounting period let C be necessary operating cost and R be actually available direct mining revenue (after the season, the released 33% M06 levy share, respecting settlement delay), in the same currency. Shortfall H=max(0,C−R). H is an initial estimate of the aggregate supplemental fee needed. Per-transaction allocation (data size, actual resource requirements, load), minimum/maximum, time window, rounding, incentive/security buffer, zero transaction volume treatment, and verifiable fee parameters remain open. This is not a validated cost or automatically enforced protocol rule. Under M01, the final approved operating fee U, if any, must be shown separately from the community levy in the user's total debit.

Measurement has not yet been performed; physical test-network measurement and economic evaluation are future tasks. The 33/67 allocation is unchanged; no new fee algorithm accepted and no integration.

## Earlier entries

Status: accepted principles pending integration. This register records newer agreements without automatically amending docs/.
Sources: available December 3–5 project conversation extracts, especially explicit December 5 approval; [ECO-R002](../../research/en/2026-12-05_economic_reform.md), [ECO-R003](../../research/en/2026-12-05_community_reference.md).

| ID | Status | Recorded principle |
|---|---|---|
| G01 | ACCEPTED | Free ownership and exclusive owner control; no holding fee, wallet cap or cross-border surcharge. |
| G02 | SUPERSEDED | Standard total fee 0.50%, including maintenance. [Update](#m01-fee) |
| G03 | SUPERSEDED | Verified legal entity discount: 0.25% community levy plus technical fee; sender chooses per transaction, no payment request or minimum amount. [Update](#m01-fee) |
| G04 | ACCEPTED | Discounted sender exclusion T=K*N/F days; outstanding exclusions accumulate; no clawback. [Update](#m03-exclusion) |
| G05 | ACCEPTED | Actual 1–365 days from first credit, then trailing 365 days; incoming turnover primary, outgoing including current spending as fallback; when both expire a new transaction restarts reference. [Update](#m02-reference) |
| G06 | SUPERSEDED | Zero or below-minimum balance and owner inactivity together continuously for 30 days suspend eligibility; ownership intact; reactivation possible. [Current eligibility rule](#m05-eligibility) |
| G07 | ACCEPTED | Daily basic food in UCSN, voluntary equally weighted wallet input; 30-day median ±50% filtering and retained mean as accepted research baseline; no mandatory external FX feed. [Update](#m04-index) |
| G08 | ACCEPTED | Equal, time-proportional, fee-free redistribution; buffer does not fund maintenance. [Update](#m06-m08-20261215) |
| G09 | ACCEPTED | Each wallet's own 30-day due dates start at creation, staggered to reduce load. Payment requires available value to be proportionally distributable among users eligible at that time. No separate arbitrary or food-value payout threshold. Supersedes earlier first-of-month timing. Undistributable remainder accumulates. [Update](#m06-m08-20261215) |
| G10 | PARTIAL | Finite supply and normal halving accepted; earlier accepted historical 30m = 21m + 4.5m + 4.5m model; later 21m+9m, 42m, 70/30 and 80/20 variants mean current exact cap and split are not closed. [Update](#dag-reference) |
| G11 | PARTIAL | Activity issuance increases inversely to normal issuance within finite cap; first cycle sets baseline; next cycle must exceed preceding levy total; failure shifts entire activity schedule, no double activation. Precise curve, cycle and ratio open. [Update](#m06-m08-20261215) |
| G12 | PARTIAL | Separate maintenance fee, sustainability after mining; validator transition a research direction, only if safety demonstrated. Exact fee and coverage open. [Update](#m10-coverage) |
| G13–15 | REVIEW | Earlier donation, aid and state participation principles to be retrieved and reconciled with reform; absence of earlier consensus not asserted, no guessed approvals. |

## G09 implementation boundary
30-day due dates and proportional divisibility accepted. Separate accrual and settlement is a candidate, not final algorithm. Minimum denomination, remainder accounting, eligibility timing, simultaneous maturities and exact buffer allocation need research. Equal eligibility must not yield unequal shares merely because due dates differ.

## Reconciliation with first study
[01_PHILOSOPHY.md](../../docs/en/01_PHILOSOPHY.md)
| Principle | Action |
|---|---|
| 11 economic freedom | Preserve; eligibility suspension is not confiscation. |
| 12 levy | Amend: two fee options. |
| 14 buffer | Preserve separation and remainder. |
| 15 redistribution | Amend: individual 30-day due dates and natural divisibility. |
| 16 equal shares | Extend time weighting and equality with staggered payments. |
| 17 fee-free | Preserve. |
| Collective issuance | Preserve and extend; inverse curve, cycle trigger and delay. |
| Sustainability and autonomy | Preserve; separate fee coverage and community reference. |

Integration: HU and EN documents 01–08 and related SIM-001/SIM-004 records. This supersedes prior G09 open status but does not finalize implementation.
Sources are not a complete raw archive; uncertain historical decisions are not marked ACCEPTED. 70/30 and 80/20, technical fee and issuance curve are not new approvals.

## 2026-12-05 – G11: continuous activity issuance (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
Owner-approved: meeting the economic condition in the completed cycle (exceeding the preceding cycle's community levy total) activates the next 210,000-block cycle's activity allocation. The allocation is issued proportionally per block alongside normal mining rewards. Normal rewards belong to the miner; extra activity issuance is a shared reward for all eligible economic participants and miners, not exclusive income of the block producer. If the condition fails, the activity stage is deferred without combining stages. The first cycle sets the reference. Issuance and distribution are distinct processes; alignment with G09 timing and precise accounting remain to be specified.
Mathematics: for stage allocation A_k, activity issuance per block in the activated cycle is A_k/210000, otherwise zero. Rounding remainder, exact beneficiary shares and block maintenance after normal subsidy ends remain open. The 70/30 ratio and 1.3 multiplier are preferred research directions; eight stages and four-year duration are simulation assumptions, not part of this decision.
First study reconciliation: preserve and extend collective issuance with continuous scheduling; preserve redistribution and equality principles (sections 15–17), reconcile accounting of distinct sources; extend sustainability with smoother rewards over time. Status: ACCEPTED, not INTEGRATED.

## 2026-12-05 – G11/G12: mining after normal block subsidy exhaustion (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
The end of the normal block subsidy does not mean the end of mining or block production. Miners continue producing blocks and validating transactions, allowing any remaining activity allocation to be issued per block when economic conditions are met. Miner revenue then comes from the separate network-maintenance transaction fee and, when eligible, their share of collective activity rewards. Continuous block production remains necessary during unsuccessful activity cycles and after the entire supply is exhausted; its economic funding is a G12 research question, not demonstrated self-sustainability. Any future change to validation technology is outside this decision.
First study reconciliation: preserve finite issuance, collective rewards and autonomous sustainability; extend with continuity of block production after normal issuance ends. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G12: dynamic market-based maintenance fee (ACCEPTED DIRECTION)
Dynamic technical fee determination shall account for both the economic requirements of secure network maintenance and supply and demand (load and available capacity). The goal is sustainability, not revenue maximization. Exact algorithm, metrics, fee bounds and rates depend on the chosen technology and remain open. The community levy is a separate economic component; together with the technical fee it constitutes the user's cost. Further operational research must assess combined affordability (standard and discounted transactions, differing load and turnover) and maintenance funding during and after issuance. The relationship of the previously agreed 0.50% standard total fee and 0.25% discounted community levy to the dynamic technical component must be reconciled; this decision does not automatically amend earlier fee consensus. First study: preserve sustainability and community redistribution; extend with dynamic fee regulation and assess combined fee burden. Accepted research direction, not a finalized fee model, not INTEGRATED.

## 2026-12-05 – G13: donations and collective responsibility (ACCEPTED)
A donation is a standard economic transaction. Both the technical fee and standard community levy apply; no special discount or extra reward is granted for donating. Donors participate in community redistribution and collective activity issuance under the general eligibility rules. Donations are voluntary assistance, whereas the levy is a distinct mechanism of collective responsibility. G12 clarification: the dynamic technical fee applies under uniform rules to all transaction types, including donations. Exact fee rates remain open. First study reconciliation: preserve voluntary assistance and collective responsibility; omit special donor economic privileges and reinforce equal eligibility rules. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G14: freedom of choice for aid organizations (ACCEPTED)
Verified aid organizations may choose between standard and discounted transactions, subject to the general time-proportional exclusion consequences. The technical fee applies under uniform rules. Organizations themselves decide between immediate aid and longer-term community contributions; no special aid-organization privilege. First study reconciliation: preserve and extend voluntariness, free disposition, equality and collective responsibility. ACCEPTED, not INTEGRATED.
Related G03/G04 research question (PROPOSED): extend the discount and identical consequences to all ordinary users, with voluntary additional levy available to everyone; universal extension has not yet been finalized. G13's absence of special donation discounts remains unchanged.

<a id="m01-fee"></a>

## 2026-12-05 – G02/G03/G04/G12/G14: universal fee choice and separate fees (ACCEPTED)
Every economic participant (individual, business, aid organization and other user) may choose per transaction on equal terms: standard 0.50% community levy + dynamic operating fee; discounted 0.25% community levy + dynamic operating fee; voluntarily increased community levy above the standard rate + dynamic operating fee. The accepted G04 time-proportional eligibility exclusion remains applicable to discounts; extra contributions confer no special eligibility or reward. The earlier legal-entity restriction and the standard 0.50% total fee inclusive of maintenance are SUPERSEDED by this decision. The separate operating fee varies with supply and demand and maintenance needs; its exact technology-dependent algorithm remains open. Under G13, donating itself grants no special discount; the general freedom of choice applies equally to everyone. Combined affordability of both fees remains subject to research. First study reconciliation: sections 11 free disposition, 12 community levy, 14–17 redistribution and equality; reinforce universal choice, amend fee model, preserve sustainability. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G15: equal economic participation of states (ACCEPTED)
A state is an economic participant on the same terms as every other user. Participation is voluntary and sovereignty is retained. General fee choices (0.50% standard, 0.25% discounted with time-proportional exclusion, voluntarily increased levy; each plus a separate dynamic operating fee), eligibility and redistribution rules apply unchanged. No special economic or governance privileges or mandatory GDP-proportional contribution; the earlier such contribution proposal is superseded. Verified state status serves identification and transparency, not privilege. First study reconciliation: preserve and extend equality, voluntariness, sovereignty, decentralization and collective responsibility; omit special state economic rules. ACCEPTED, not INTEGRATED.

## 2026-12-05 – Voluntary identity disclosure and community trust (INTEGRATED)
With owner approval, new section 36 in Part VI of the [philosophical study](../../docs/en/01_PHILOSOPHY.md): verifiable public aid-seeker identity, voluntary example of companies and states, free individual identity disclosure and moving beyond money as a taboo as a civilizational possibility. Preserves equality, trust, freedom and privacy principles in sections 3, 4, 6, 7, 20–22 and 35. No general identification requirement or privilege introduced. Only this philosophical addition is integrated; other decisions retain their statuses.

## 2026-12-05 – G11/G12: dual role of the remaining activity allocation (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
After normal block subsidy exhaustion, the next unused activity stage may be used as an exclusive mining reward without the economic activation condition. If the collective economic condition is also met, the next available stage may be activated as a community reward shared by all eligible participants, including miners. Example: if stages 6, 7 and 8 remain, stage 6 funds mining rewards and stage 7 funds collective rewards only if the economic condition is met. Both components are issued proportionally over 210,000 blocks from the same finite activity allocation, without double counting. If no further unallocated stage exists, further collective issuance is unavailable. This special post-subsidy rule supplements the prior G11/G12 decision; levy-funded community redistribution remains unchanged. Exact state transitions across successive cycles and distribution mathematics remain to be specified. First study reconciliation: sections 9 finite supply, 10 network maintenance, 23 collective performance; preserve and extend by separating the unconditional maintenance component from conditional collective issuance. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G11/G12: priority rule for the final activity stage (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
After normal block subsidy exhaustion, if only one unused activity stage remains and the economic activation condition is met, miners issue that stage for all eligible participants, including their own community share. If the condition is not met, the final stage is issued exclusively as a mining reward. Proportional issuance over 210,000 blocks, the separate operating fee and the finite supply cap remain unchanged. This supersedes exclusive mining priority under the preceding G11/G12 decision in the single-stage boundary case; the earlier dual-use rule remains applicable when multiple stages remain. First study reconciliation: sections 9 finite supply, 10 network maintenance, 23 collective performance; preserve and extend with conditional priority for the community purpose of the final stage. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M01–M10 mathematical research order and M01 fee accounting (ACCEPTED)
Accepted order: M01 transaction fees and community levy; M02 rolling reference turnover; M03 time-proportional exclusion; M04 community subsistence index; M05 dynamic minimum balance and eligibility; M06 buffer and time-proportional redistribution; M07 normal mining issuance; M08 collective activity issuance; M09 issuance cycle transitions; M10 economic self-sustainability.
M01: T is the amount intended for the recipient, r the selected levy rate (standard 0.005; discounted 0.0025; voluntarily increased >0.005), U the dynamic operating fee in UCSN. J=T*r; D=J+U; total sender debit T+D=T*(1+r)+U; recipient credit T. Fees are paid by the sender on top of the intended amount, not deducted from it. The community levy goes to the buffer and U funds network maintenance. The accepted fee-free protocol redistribution is an exception, not an ordinary user transaction. Rounding and the exact U algorithm remain open. First study reconciliation: sections 11 free disposition, 12 levy, 14–17 community value and fee-free redistribution, 25–26 owner control: preserve and specify mathematically. ACCEPTED, not INTEGRATED.

<a id="m02-reference"></a>

## 2026-12-05 – M02: excluding community redistribution from reference turnover (ACCEPTED)
Community levy-funded redistribution is excluded from incoming reference turnover. G05 rolling reference principles remain unchanged: up to 365 days, incoming turnover as primary reference, outgoing turnover as fallback, actual reference duration for new wallets. Redistribution credits increase wallet balance but do not themselves increase incoming reference turnover. Treatment of collective activity issuance and other special credits is outside this decision. First study reconciliation: sections 15–16 community redistribution and equal shares preserved; separation of economic reference turnover from redistribution is a mathematical extension. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M02: excluding collective activity rewards from reference turnover (ACCEPTED)
Community rewards from collective activity issuance, like levy-funded redistribution, are excluded from incoming reference turnover. Both credits increase wallet balance but not incoming reference value. Treatment of ordinary mining rewards and other maintenance income is not determined by this decision. Previous G05 and M02 rules remain unchanged. First study reconciliation: sections 15–16 community redistribution and equal shares, 23 collective performance; preserve and mathematically separate community income from reference turnover. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M02: mining and operating fee income (ACCEPTED)
Ordinary mining rewards and network-maintainer income from operating fees count toward incoming reference turnover, as economic compensation for work or network maintenance services. Levy-funded community redistribution and collective activity rewards remain excluded. G05 rolling reference rules remain unchanged. First study reconciliation: sections 10 compensation for network maintenance, 15–16 community redistribution, 23 collective performance; preserve and mathematically distinguish earned work income from community income. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M02: outgoing reference turnover basis (ACCEPTED)
Only the amount T transferred to the recipient counts toward outgoing reference turnover. The community levy (J) and dynamic operating fee (U) are excluded. Outgoing reference turnover is the sum of T amounts of owner-initiated transfers completed within the applicable rolling period, including the current transfer when the outgoing reference applies. The M01 total debit T+J+U remains unchanged. G05 incoming-reference priority and preceding M02 credit rules remain unchanged. First study reconciliation: sections 11 free disposition, 12 levy, 14–16 community value; preserve and mathematically distinguish economic value transfers from fees. ACCEPTED, not INTEGRATED.

<a id="m03-exclusion"></a>

## 2026-12-05 – M03: precise time-proportional eligibility exclusion (ACCEPTED)
The exclusion duration is D=K/F*N days, where K is the discounted transfer amount, F is reference turnover as defined in M02, and N is the number of days in the reference period (at most 365). Fractional days are accounted for proportionally without rounding to whole days. Each new discounted transaction adds its exclusion duration to the remaining exclusion time. Elapsed exclusion time is not charged again. Exact protocol-level time resolution and deterministic timekeeping remain for technological specification. First study reconciliation: sections 3 equality, 11 free disposition, 12 levy, 15–16 redistribution; preserve and mathematically specify proportional consequences. ACCEPTED, not INTEGRATED.

<a id="m04-index"></a>

## 2026-12-05 – M04: continuity of the community reference (ACCEPTED)
If no new subsistence data arrives during a 30-day cycle, the last valid community reference remains in force unchanged until a new reference can be established. Filtering within ±50% of the median and arithmetic averaging of retained values remain unchanged. The initial reference and minimum sample size remain separate open questions. First study reconciliation: sections 16 equal shares and 29 autonomous, predictable operation; preserve and extend mathematically with continuity of the community reference. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M04/M05: startup without a community reference (ACCEPTED)
Until the first valid community subsistence reference is established, the eligibility condition tied to the dynamic minimum balance does not apply. No artificial initial reference value is set. Other accepted eligibility rules remain unchanged; minimum sample size for the first valid reference and the exact timing of the M05 activation transition remain open. First study reconciliation: sections 11 free disposition, 16 equal shares, 29 autonomous operation; preserve and specify startup state. ACCEPTED, not INTEGRATED.

## 2026-12-05 – M04: sample size and public participation count (ACCEPTED)
No mandatory minimum sample size greater than one: a community reference may be established from a single valid submission. With one submission, the median and filtered arithmetic mean equal the submitted value. The number of valid contributors in the relevant cycle must be displayed publicly alongside the reference; this contextualizes representativeness and is not an eligibility or validity threshold. With no submissions, the last valid reference remains in force; if none exists, the M04/M05 startup rule applies. The 30-day cycle, equal weighting and filtering within ±50% of the median remain unchanged. First study reconciliation: sections 4 trust, 7 transparency, 16 equality, 29 autonomous operation; preserve and extend participation transparency. ACCEPTED, not INTEGRATED.

<a id="m05-eligibility"></a>

## 2026-12-05 – M05/G06: activity eligibility independent of wealth (ACCEPTED)
Activity-based eligibility for community distributions depends solely on economic activity, not wallet balance. Eligibility is suspended after 30 continuous days of economic inactivity and restored when owner-initiated economic activity resumes, subject to any outstanding M03 time-proportional exclusion. Automatic community credits alone do not constitute owner activity. The former G06 combined minimum-balance and inactivity condition and the M04/M05 startup balance condition are SUPERSEDED. The M04 community subsistence index remains an independent economic and purchasing-power indicator, not an eligibility threshold. The precise qualifying activity event definition and timekeeping may be specified separately. First study reconciliation: sections 3 equality, 11 freedom of ownership, 15–16 redistribution; preserve and reinforce eligibility independent of wealth. Suspension is not confiscation. ACCEPTED, not INTEGRATED.

## 2026-12-06 – M06: renewable mineable levy reserve (accepted model direction)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
The levy on economic circulation returns previously issued UCSN to a mineable reserve without increasing the total supply cap. This renewable reserve is not subject to halving. Removing the separate operating transaction fee is part of the model direction: a single levy would fund network maintenance and community participation. If community eligibility conditions are satisfied in a given cycle, 50% of the re-mined levy belongs to miners and 50% to eligible users. Otherwise, 100% of that cycle's re-mined levy belongs to miners; no user share is carried forward. Cycle length, exact collective activation condition, individual eligibility and intra-group allocation mathematics, and per-block release remain open. Sustainability requires simulation. Final supersession of the earlier M01/G12 separate-fee and M06 direct-buffer models may occur upon detailed closure of the new model. First study reconciliation: sections 9 finite supply, 10 network maintenance, 12–16 levy and redistribution, 23 collective performance; preserve and amend mechanism. Accepted model direction, not INTEGRATED.

## 2026-12-06 – M06: collective activation of community share (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
The community share of the renewable mineable levy reserve uses the same strict growth condition as activity issuance: J_n > J_(n-1), where J_n is the total levy collected in the relevant completed cycle. If satisfied, 50% belongs to miners and 50% to individually eligible users; if equal or lower, 100% belongs to miners. No user share carries forward. Cycle duration, allocation in the first cycle without a reference, and release timing after cycle closure remain to be defined. First study reconciliation: sections 10 network maintenance, 12–16 levy and redistribution, 23 collective performance; extend the collective growth principle. ACCEPTED, not INTEGRATED.

## 2026-12-06 – M06: uniform 30-day economic cycle (ACCEPTED)
The collective activation condition of the renewable mineable levy reserve is evaluated using total levies in successive completed, uniform 30-day network-wide economic cycles. This cycle is independent of normal mining halving cycles and does not change the original activity reserve issuance cycle. Staggered individual wallet payout dates are handled separately. Allocation in the initial cycle without a comparison baseline, technical anchoring of cycle boundaries and release scheduling remain open. First study reconciliation: sections 14–16 buffer and redistribution, 23 collective performance, 29 autonomous operation; specify timing of accepted principles. ACCEPTED, not INTEGRATED.

## 2026-12-07 – M06: initial economic cycle (ACCEPTED)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
The entire levy (100%) of the first 30-day economic cycle belongs to miners because no preceding cycle comparison baseline exists. The first completed cycle's total levy J_1 becomes the reference for the second cycle. From the second cycle onward the accepted J_n > J_(n-1) condition applies; no user share carries forward from the initial cycle. Release timing and per-block scheduling remain open. First study reconciliation: sections 10 network maintenance, 14–16 redistribution, 23 collective performance; specify startup state. ACCEPTED, not INTEGRATED.

## 2026-12-07 – M06: uniform re-mining during the following cycle (ACCEPTED)
The entire levy collected during economic cycle n (30 days) becomes available for re-mining evenly during the following 30-day cycle n+1, after cycle n closes. The allocation ratio is fixed at the close of cycle n under the accepted growth condition (initial cycle: 100% miners; subsequent growth: 50/50; otherwise: 100% miners). New levies collected during cycle n+1 accumulate separately and become available only in the subsequent cycle. There is no new monetary issuance or halving in the renewable reserve. The nominal per-block amount, handling of variable block counts and rounding to the smallest monetary unit remain open. First study reconciliation: sections 9 finite supply, 10 network maintenance, 14–16 redistribution, 29 autonomous operation; specify the timing mechanism. ACCEPTED, not INTEGRATED.

## 2026-12-07 – M06: time-proportional release (ACCEPTED)
The release schedule of the renewable mineable levy reserve is governed by elapsed time rather than the number of blocks produced. During the following 30-day cycle, the theoretical cumulative amount available for release is F(t)=J_n*t/D, where D=30 days and 0<=t<=D. This is a ceiling on available funds, not an automatic payout: actual release requires block production. Consensus time, rounding to atomic monetary units, and treatment of accrued amounts during block production gaps remain open. First study reconciliation: sections 9 finite supply, 10 network maintenance, 14–16 redistribution, 29 autonomous operation; specify the time-proportional mechanism. ACCEPTED, not INTEGRATED.

## 2026-12-07 – M06: comparative simulation of allocation ratios (ACCEPTED research task)

> Later rules take precedence for allocation and activation. [Levies, activity issuance and season boundary](#m06-m08-20261215)
When the collective growth condition is met, compare two variants: A: 50% miners, 50% eligible users; B: 33% miners, 67% eligible users. In both variants, miners receive 100% when the condition is not met or during the initial cycle. Simulations shall compare mining revenue, community redistribution and network sustainability under identical economic circulation paths, especially after depletion of the normal mining reserve. The final ratio will be decided only after simulation and evaluation. The 50/50 ratio remains the accepted baseline, not a final choice. The 33/67 ratio is a research alternative, not an integrated rule. First study reconciliation: sections 10 network maintenance, 15–16 redistribution, 23 collective performance; comparative research, principles unchanged.

## 2026-12-07 – M06: accrued levy release after a block production gap (ACCEPTED)
The full amount of levy that has become available for re-mining on a time-proportional basis but has not yet been mined during a slowdown or interruption of block production is available upon mining the next valid block. Accrued amounts persist across cycle boundaries, retaining the allocation ratios assigned to their original cycles. No new money is created, and amounts not yet available under the time-proportional schedule cannot be claimed in advance. Consensus time and rounding to atomic monetary units remain open technical details. First study reconciliation: sections 9 finite supply, 10 network maintenance, 14–16 redistribution, 29 autonomous operation; specify resumption after interruption. ACCEPTED, not INTEGRATED.

## 2026-12-07 – M06: technological alternatives for community credits (ACCEPTED research task)
Economic objective: the community reward associated with a block accrues simultaneously to all eligible users, in alignment with the mining reward. Compare in technological research: A) staggered wallet-specific 30-day payouts, with community buffer and time-proportional eligibility accounting; B) direct simultaneous per-block credits to all eligible users, with a divisibility buffer; C) simultaneous per-block entitlement accrual through a shared cumulative accounting index and batched, deferred or on-use wallet settlement without separate per-wallet transactions for each block. Assess network load, storage, computational cost, scalability, eligibility changes, actual spendability, rounding and remainder handling; accounting must be verifiable at consensus level. Economic entitlement accrual and actual settlement are distinct concepts. Select the efficient solution based on technological research. The original staggered payout model is not superseded meanwhile, and the precise divisibility buffer rule remains open. The M06 30-day network-wide economic cycle and previously accepted allocation conditions remain unchanged. First study reconciliation: sections 14–17 buffer, equal redistribution and fee exemption; 28–29 simplicity and autonomous operation; preserve and investigate technological alternatives. ACCEPTED research task, not INTEGRATED.

## 2026-12-07 – M07: retain normal mining halvings (ACCEPTED)
The halving mechanism is retained for issuance from the finite original normal mining reserve. Halving does not apply to the renewable mineable levy reserve, whose purpose is economic circulation and continuous network maintenance. The exact unit and length of the halving cycle are not newly finalized by this decision; the previous block-count-based baseline remains unchanged. First study reconciliation: sections 9 finite supply, 10 network maintenance, 29 autonomous operation; preserve the distinct reserve functions. ACCEPTED, not INTEGRATED.

<a id="m07-m08"></a>

## 2026-12-07 – M07/M08: halving interval and activity multiplier (ACCEPTED baseline)

> [Cycle length by block rate](#dag-reference). The 210,000-block example uses the historical BTC clock.
Normal mining retains the 210,000-block halving interval for now. Successive issuance stages of the conditional additional activity reserve increase by a factor of 1.33 (A_(k+1)=1.33*A_k), in the opposite direction to the declining normal mining reward. This supersedes the earlier 1.3 simulation baseline. Growth applies to successive activity stages, not the number of unsuccessful cycles; previously accepted deferral and activation rules remain unchanged. Normalization to the finite activity reserve and the number of stages remain to be determined; the renewable levy reserve is a separate mechanism without halving. First study reconciliation: sections 9 finite supply, 10 network maintenance, 23 collective performance; specify issuance parameters. ACCEPTED baseline, not INTEGRATED.

<a id="m10-coverage"></a>

## 2026-12-07 – M10: fixed and dynamic levy rates (ACCEPTED research task)

> [Current M06 allocation](#m06-m08-20261215). Earlier split comparisons are historical.
Final levy rate determination remains open. Sustainability simulations shall compare the fixed baseline of 0.50% standard and 0.25% discounted rates with a dynamic levy rate adapting to economic conditions. The dynamic formula, inputs, bounds and relationship to the discounted rate are not yet agreed. Evaluate both variants under identical circulation scenarios and both M06 allocation ratios, especially after depletion of the entire original reserve. Examine the proposed removal of the separate operating fee together with coverage of network costs. Final selection follows simulation. First study reconciliation: sections 10 network maintenance, 12–13 levy, 29 autonomous operation; preserve principles, leave parameter selection open. ACCEPTED research task, not INTEGRATED.

## 2026-12-09 – M06: continuous liability-based community settlement (PROPOSED refinement)
New direction proposed by the project owner: based on recorded transaction levies, the registry of participating wallets and accepted individual eligibility conditions, the system determines community shares during re-mining. Earned but unpaid shares are recorded as fully backed claims (system liabilities); payouts may be progressively settled in subsequent blocks without simultaneously crediting every wallet. Illustrative equation: D_i(new)=D_i(old)+R_i-K_i, where R_i is newly earned entitlement and K_i actual settlement, with 0<=K_i<=D_i(old)+R_i. Earned claims survive subsequent suspension of eligibility. The backing community reserve must be accounted for separately, without double counting supply. This combines the earlier M06 C (cumulative accounting) with load-distributed payouts as a research possibility, not a final protocol rule. Investigate unique eligible wallets rather than transaction counts; cumulative accounting without scanning all wallets each block; a deterministic payout order that eventually settles all claims; block capacity, backlog and rounding. Entitlement accrual and actual settlement may occur at different times. Earlier M06 technological alternatives, cycles and allocation ratio research remain unchanged. First study reconciliation: sections 14–17 community value and equal, fee-free redistribution; 28–29 simplicity and autonomy; preserve and extend technological options. PROPOSED, not INTEGRATED.

## 2026-12-09 – M06: partial payments and continuous settlement of liabilities (PROPOSED refinement)
The project owner clarifies that the system settles individual community claims in sequence up to the community amount payable in the current block. If a claim exceeds the remaining payable amount, a partial payment is made and the outstanding claim survives for continued settlement in the next block. Example: Béla is owed 5, Józsi 3 and Juli 8 UCSN, with 13 UCSN payable in the block. Béla receives 5, Józsi 3 and Juli 5 UCSN; Juli's outstanding 3 UCSN is settled in the following block(s). Illustrative mathematics: K_i=min(D_i,L_b), D_i'=D_i-K_i, L_b'=L_b-K_i, where D_i is the individual outstanding claim, L_b the remaining payable community budget, and K_i the payment. Newly earned shares are added separately to claims. Settlement resumes where it stopped; loss of eligibility does not erase earned claims. Full backing and the amount actually payable in a block must be tracked separately: backing cannot be double-counted, and unreleased levies cannot be spent in advance. The example illustrates settlement of existing community claims, not additional monetary issuance. Deterministic payout ordering, rounding, new claims and block capacity are technological research topics; no new decision changes M06 ratios or cycles. First study reconciliation: sections 14–17 community value and equal, fee-free redistribution; 28–29 simplicity and autonomy; preserve and extend technological options. PROPOSED, not INTEGRATED.

## 2026-12-09 – M06: continuous settlement ordered by wallet creation (PROPOSED refinement)
The project owner proposes ordering community claim settlement by wallet creation order. Suggested technological implementation: a persistent circular traversal, with newly created wallets appended to the end, a settlement cursor preserved across blocks, and partial claims resumed in the following block. At the end of the sequence, processing returns to the beginning; ordering does not affect the amount of earned entitlement, and suspension of individual eligibility does not erase previously earned claims. Wallets with no outstanding claim may be skipped. Research must specify the consensus-verifiable wallet creation event, deterministic ordering of simultaneous creations, separate accounting for new claims arising during an ongoing partial settlement, and scheduling that reaches all claimants within a reasonable time. New accruals of earlier wallets must not indefinitely prevent payment to later wallets. The circular mechanism and its details are research proposals, not new accepted protocol rules. First study reconciliation: sections 15–17 activity-based, equal and fee-free redistribution; 28–29 simplicity and autonomy; preserve and extend technological options. PROPOSED, not INTEGRATED.

## 2026-12-09 – M06: time-bounded settlement rounds with a frozen wallet list (PROPOSED refinement)
New requirement from the project owner: continuous settlement must have a defined completion window so growth in wallet numbers cannot indefinitely delay restarting the traversal. Proposed implementation: snapshot the wallet list in creation order and the claims to settle at the start of each round; new wallets and newly earned shares are settled in the following round while entitlement accrues continuously according to eligibility. The round is time-bounded and a new round may start if settlement finishes earlier. Claims unpaid at the deadline survive; priority settlement of overdue claims should be investigated without indefinitely starving other claims. The window length is not yet agreed; 30 days is a proposed baseline for comparison, distinct from the existing 30-day economic cycle and staggered wallet payout dates. Deadline feasibility depends on backing funds, releasable reserves, block production, block payout capacity and eligible population. Technological research shall measure payout latency, round duration, backlog, processing capacity and increasing load. The window does not authorize monetary issuance, cancellation of earned claims or spending unreleased reserves in advance. First study reconciliation: sections 15–17 equal, time-proportional, fee-free redistribution; 28–29 simplicity and autonomy; preserve and investigate time-bounded settlement. PROPOSED, not INTEGRATED.

<a id="eco-r004-recipient-deduction"></a>
## 2026-12-17 – ECO-R004/Q68: recipient-share deduction (ACCEPTED, partial)

Project owner decision: the shared levy may be deducted from the transfer. Under a jointly funded community levy, the recipient's voluntarily accepted share may be deducted from the incoming transfer; no separate prior recipient balance is required for that share. Incoming amount and net credited amount differ by the approved recipient share. Both parties' prior approvals remain required. Other [ECO-R004](../../research/en/2026-12-05_joint_levy.md) choices remain open: precise offer gross/net semantics, split and rate, residual atom, U payer, M02–M05, expiry, cancellation and distributed atomic settlement. Standard M01 sender-paid fees and production integration status remain unchanged. ACCEPTED for funding the recipient contribution; PARTIAL ECO-R004, not INTEGRATED.

<a id="eco-r004-fixed-half"></a>
## 2026-12-17 – ECO-R004/Q68: fixed 50/50 levy split (ACCEPTED, partial)

Project owner decision: fixed 50/50. In joint community-levy payments, the sender and recipient each accept a 50% share; the split is not configurable. Both parties must approve beforehand. The recipient contribution may be deducted from the incoming amount. Handling an odd indivisible atom requires a separate decision. Levy rate, operating fee U payer, gross/net offer semantics, M02–M05, expiry, cancellation and distributed atomic settlement remain open. Standard M01 sender-paid fees remain unchanged. ACCEPTED for the split; PARTIAL ECO-R004, not INTEGRATED.

<a id="eco-r004-settlement"></a>

## 2026-12-21 – ECO-R004/Q68: shared payment settlement (ACCEPTED)

T is the gross requested amount. The community levy rate is 0.5%, shared equally. From the levy J in whole atoms the sender pays the rounded-down half and the recipient pays the balance including any odd atom. The recipient's portion may be deducted from the incoming transfer. The sender pays the separate operating fee U. Outgoing reference flow records T and incoming reference flow records the actual net credit. For a request of 1000 UCSN the sender pays 1002.50 + U, the recipient receives 997.50, the community receives 5, and reference flows are 1000 and 997.50 UCSN. Both owners approve the request.
