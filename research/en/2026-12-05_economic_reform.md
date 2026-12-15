# ECO-R002 – Economic reform

[Fee options](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · [Eligibility independent of wealth](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

Date: 2026-12-05 | Status: ACCEPTED – integration pending.
[Magyar](../hu/2026-12-05_gazdasagi_reform.md)

## Evolution
Holding charges, penalty fees, wallet caps and fixed activity thresholds gave way to community income from turnover and time-proportional eligibility. Payment requests and minimum discounted amounts were dropped; discount consequences are proportional to the sender's turnover.

## Accepted principles
- Standard total fee 0.50% including maintenance; discounted community levy 0.25% plus maintenance. Exact maintenance fee remains open. Maintenance is not funded from the buffer.
- Verified legal entities (businesses, organizations, states) choose per transaction; only the discounted sender's eligibility is suspended. No payment request or minimum transfer amount.
- No holding charge, wallet cap or cross-border surcharge. Free ownership, entry and exit; lawful transaction intent is not judged.
- Equal, time-proportional, fee-free redistribution in 30-day cycles; relationship to previous buffer value threshold remains open.
- Exclusion in days T = K*N/F, K discounted transfer, N elapsed reference period (1–365 days), F incoming turnover or, absent incoming, outgoing turnover including current expenditure, in UCSN. Do not combine streams; incoming replaces fallback when available.
- New wallet reference starts at first credit, day one = 1. If neither stream remains in the trailing 365 days, first new transaction restarts reference. Exclusions accumulate, not reset; past distributions are not clawed back.
- Example: 1,000 UCSN incoming in 30 days, 500 discounted transfer: 15 days exclusion.
- Zero or minimal balance together with continuous inactivity for 30 days suspends eligibility. Renewed participation can restore it absent outstanding discount exclusion. Ownership remains intact. Automatic redistribution is not owner activity; precise balance treatment remains open.
- Minimum: [ECO-R003](2026-12-05_community_reference.md).

## Mandatory reconciliation with first study
Source: [01_PHILOSOPHY.md](../../docs/en/01_PHILOSOPHY.md), baseline commit 0cf265a5a46ff9fa7c0d9848358599163634bb45.
| Section | Relationship | Integration |
|---|---|---|
| 11 Economic freedom | Preserve and clarify | Ownership intact; eligibility suspension is not confiscation. |
| 12 Usage levy | Amend | Two fee options; distinguish standard total and discounted community levy. |
| 15 Redistribution | Reconcile | Clarify value threshold versus 30-day cycle. |
| 16 Equal share | Extend | Equal entitlement per eligible time unit; exclusion time. |
| 17 Fee-free redistribution | Preserve | Unchanged. |
| Owner control | Preserve | Sender chooses; no external control. |
| Collective issuance | Reconcile | Finite supply remains; allocation and curve open. |

## Open
Maintenance fee and coverage; buffer threshold; timing, rounding, turnover accounting; donor and aid mechanisms; supply and issuance curves. Earlier issuance alternatives are not final decisions.
[Integration](../../decisions/en/2026-12-05_ECO-R002-R003.md). This record does not yet supersede docs/.

## 2026-12-05 – G09 clarification
Previously open timing is accepted: individual 30-day due dates from wallet creation, proportional divisibility, remainder accumulation. See [consensus register](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md). Algorithm details open.
