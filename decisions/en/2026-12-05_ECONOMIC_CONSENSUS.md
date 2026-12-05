# Economic consensus register – 2026-12-05
Status: accepted principles pending integration. This register records newer agreements without automatically amending docs/.
Sources: available December 3–5 project conversation extracts, especially explicit December 5 approval; [ECO-R002](../../research/en/2026-12-05_economic_reform.md), [ECO-R003](../../research/en/2026-12-05_community_reference.md).

| ID | Status | Recorded principle |
|---|---|---|
| G01 | ACCEPTED | Free ownership and exclusive owner control; no holding fee, wallet cap or cross-border surcharge. |
| G02 | ACCEPTED | Standard total fee 0.50%, including maintenance. |
| G03 | ACCEPTED | Verified legal entity discount: 0.25% community levy plus technical fee; sender chooses per transaction, no payment request or minimum amount. |
| G04 | ACCEPTED | Discounted sender exclusion T=K*N/F days; outstanding exclusions accumulate; no clawback. |
| G05 | ACCEPTED | Actual 1–365 days from first credit, then trailing 365 days; incoming turnover primary, outgoing including current spending as fallback; when both expire a new transaction restarts reference. |
| G06 | ACCEPTED | Zero or below-minimum balance and owner inactivity together continuously for 30 days suspend eligibility; ownership intact; reactivation possible. |
| G07 | ACCEPTED | Daily basic food in UCSN, voluntary equally weighted wallet input; 30-day median ±50% filtering and retained mean as accepted research baseline; no mandatory external FX feed. |
| G08 | ACCEPTED | Equal, time-proportional, fee-free redistribution; buffer does not fund maintenance. |
| G09 | ACCEPTED | Each wallet's own 30-day due dates start at creation, staggered to reduce load. Payment requires available value to be proportionally distributable among users eligible at that time. No separate arbitrary or food-value payout threshold. Supersedes earlier first-of-month timing. Undistributable remainder accumulates. |
| G10 | PARTIAL | Finite supply and normal halving accepted; earlier accepted historical 30m = 21m + 4.5m + 4.5m model; later 21m+9m, 42m, 70/30 and 80/20 variants mean current exact cap and split are not closed. |
| G11 | PARTIAL | Activity issuance increases inversely to normal issuance within finite cap; first cycle sets baseline; next cycle must exceed preceding levy total; failure shifts entire activity schedule, no double activation. Precise curve, cycle and ratio open. |
| G12 | PARTIAL | Separate maintenance fee, sustainability after mining; validator transition a research direction, only if safety demonstrated. Exact fee and coverage open. |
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
Owner-approved: meeting the economic condition in the completed cycle (exceeding the preceding cycle's community levy total) activates the next 210,000-block cycle's activity allocation. The allocation is issued proportionally per block alongside normal mining rewards. Normal rewards belong to the miner; extra activity issuance is a shared reward for all eligible economic participants and miners, not exclusive income of the block producer. If the condition fails, the activity stage is deferred without combining stages. The first cycle sets the reference. Issuance and distribution are distinct processes; alignment with G09 timing and precise accounting remain to be specified.
Mathematics: for stage allocation A_k, activity issuance per block in the activated cycle is A_k/210000, otherwise zero. Rounding remainder, exact beneficiary shares and block maintenance after normal subsidy ends remain open. The 70/30 ratio and 1.3 multiplier are preferred research directions; eight stages and four-year duration are simulation assumptions, not part of this decision.
First study reconciliation: preserve and extend collective issuance with continuous scheduling; preserve redistribution and equality principles (sections 15–17), reconcile accounting of distinct sources; extend sustainability with smoother rewards over time. Status: ACCEPTED, not INTEGRATED.

## 2026-12-05 – G11/G12: mining after normal block subsidy exhaustion (ACCEPTED)
The end of the normal block subsidy does not mean the end of mining or block production. Miners continue producing blocks and validating transactions, allowing any remaining activity allocation to be issued per block when economic conditions are met. Miner revenue then comes from the separate network-maintenance transaction fee and, when eligible, their share of collective activity rewards. Continuous block production remains necessary during unsuccessful activity cycles and after the entire supply is exhausted; its economic funding is a G12 research question, not demonstrated self-sustainability. Any future change to validation technology is outside this decision.
First study reconciliation: preserve finite issuance, collective rewards and autonomous sustainability; extend with continuity of block production after normal issuance ends. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G12: dynamic market-based maintenance fee (ACCEPTED DIRECTION)
Dynamic technical fee determination shall account for both the economic requirements of secure network maintenance and supply and demand (load and available capacity). The goal is sustainability, not revenue maximization. Exact algorithm, metrics, fee bounds and rates depend on the chosen technology and remain open. The community levy is a separate economic component; together with the technical fee it constitutes the user's cost. Further operational research must assess combined affordability (standard and discounted transactions, differing load and turnover) and maintenance funding during and after issuance. The relationship of the previously agreed 0.50% standard total fee and 0.25% discounted community levy to the dynamic technical component must be reconciled; this decision does not automatically amend earlier fee consensus. First study: preserve sustainability and community redistribution; extend with dynamic fee regulation and assess combined fee burden. Accepted research direction, not a finalized fee model, not INTEGRATED.

## 2026-12-05 – G13: donations and collective responsibility (ACCEPTED)
A donation is a standard economic transaction. Both the technical fee and standard community levy apply; no special discount or extra reward is granted for donating. Donors participate in community redistribution and collective activity issuance under the general eligibility rules. Donations are voluntary assistance, whereas the levy is a distinct mechanism of collective responsibility. G12 clarification: the dynamic technical fee applies under uniform rules to all transaction types, including donations. Exact fee rates remain open. First study reconciliation: preserve voluntary assistance and collective responsibility; omit special donor economic privileges and reinforce equal eligibility rules. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G14: freedom of choice for aid organizations (ACCEPTED)
Verified aid organizations may choose between standard and discounted transactions, subject to the general time-proportional exclusion consequences. The technical fee applies under uniform rules. Organizations themselves decide between immediate aid and longer-term community contributions; no special aid-organization privilege. First study reconciliation: preserve and extend voluntariness, free disposition, equality and collective responsibility. ACCEPTED, not INTEGRATED.
Related G03/G04 research question (PROPOSED): extend the discount and identical consequences to all ordinary users, with voluntary additional levy available to everyone; universal extension has not yet been finalized. G13's absence of special donation discounts remains unchanged.

## 2026-12-05 – G02/G03/G04/G12/G14: universal fee choice and separate fees (ACCEPTED)
Every economic participant (individual, business, aid organization and other user) may choose per transaction on equal terms: standard 0.50% community levy + dynamic operating fee; discounted 0.25% community levy + dynamic operating fee; voluntarily increased community levy above the standard rate + dynamic operating fee. The accepted G04 time-proportional eligibility exclusion remains applicable to discounts; extra contributions confer no special eligibility or reward. The earlier legal-entity restriction and the standard 0.50% total fee inclusive of maintenance are SUPERSEDED by this decision. The separate operating fee varies with supply and demand and maintenance needs; its exact technology-dependent algorithm remains open. Under G13, donating itself grants no special discount; the general freedom of choice applies equally to everyone. Combined affordability of both fees remains subject to research. First study reconciliation: sections 11 free disposition, 12 community levy, 14–17 redistribution and equality; reinforce universal choice, amend fee model, preserve sustainability. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G15: equal economic participation of states (ACCEPTED)
A state is an economic participant on the same terms as every other user. Participation is voluntary and sovereignty is retained. General fee choices (0.50% standard, 0.25% discounted with time-proportional exclusion, voluntarily increased levy; each plus a separate dynamic operating fee), eligibility and redistribution rules apply unchanged. No special economic or governance privileges or mandatory GDP-proportional contribution; the earlier such contribution proposal is superseded. Verified state status serves identification and transparency, not privilege. First study reconciliation: preserve and extend equality, voluntariness, sovereignty, decentralization and collective responsibility; omit special state economic rules. ACCEPTED, not INTEGRATED.

## 2026-12-05 – Voluntary identity disclosure and community trust (INTEGRATED)
With owner approval, new section 36 in Part VI of the [philosophical study](../../docs/en/01_PHILOSOPHY.md): verifiable public aid-seeker identity, voluntary example of companies and states, free individual identity disclosure and moving beyond money as a taboo as a civilizational possibility. Preserves equality, trust, freedom and privacy principles in sections 3, 4, 6, 7, 20–22 and 35. No general identification requirement or privilege introduced. Only this philosophical addition is integrated; other decisions retain their statuses.

## 2026-12-05 – G11/G12: dual role of the remaining activity allocation (ACCEPTED)
After normal block subsidy exhaustion, the next unused activity stage may be used as an exclusive mining reward without the economic activation condition. If the collective economic condition is also met, the next available stage may be activated as a community reward shared by all eligible participants, including miners. Example: if stages 6, 7 and 8 remain, stage 6 funds mining rewards and stage 7 funds collective rewards only if the economic condition is met. Both components are issued proportionally over 210,000 blocks from the same finite activity allocation, without double counting. If no further unallocated stage exists, further collective issuance is unavailable. This special post-subsidy rule supplements the prior G11/G12 decision; levy-funded community redistribution remains unchanged. Exact state transitions across successive cycles and distribution mathematics remain to be specified. First study reconciliation: sections 9 finite supply, 10 network maintenance, 23 collective performance; preserve and extend by separating the unconditional maintenance component from conditional collective issuance. ACCEPTED, not INTEGRATED.

## 2026-12-05 – G11/G12: priority rule for the final activity stage (ACCEPTED)
After normal block subsidy exhaustion, if only one unused activity stage remains and the economic activation condition is met, miners issue that stage for all eligible participants, including their own community share. If the condition is not met, the final stage is issued exclusively as a mining reward. Proportional issuance over 210,000 blocks, the separate operating fee and the finite supply cap remain unchanged. This supersedes exclusive mining priority under the preceding G11/G12 decision in the single-stage boundary case; the earlier dual-use rule remains applicable when multiple stages remain. First study reconciliation: sections 9 finite supply, 10 network maintenance, 23 collective performance; preserve and extend with conditional priority for the community purpose of the final stage. ACCEPTED, not INTEGRATED.
