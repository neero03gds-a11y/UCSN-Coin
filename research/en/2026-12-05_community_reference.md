# ECO-R003 – Community subsistence reference

[Fee options](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · [Eligibility independent of wealth](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

Date: 2026-12-05 | Status: ACCEPTED – integration pending.
[Magyar](../hu/2026-12-05_kozossegi_referencia.md)

The minimum is one person's daily basic food cost, not a fixed coin quantity. Participants submit local costs directly in UCSN. Exchange prices inform users, not mandatory protocol dependencies.

## Accepted direction
Voluntary, fee-free, equally weighted wallet input, one value per participant per 30-day cycle. Compute median M, retain [0.5*M, 1.5*M], then compute arithmetic mean for next cycle. ±50% is an accepted research starting point. Publicly verifiable calculation; excluded values may be retained statistically.
Example: 5×5, 60×9, 8×10, 2×1, 3×2, 3×30, 1×300: 82 observations, total 1043, mean 12.7195; median 9; retained 73, total 645, mean 8.835616. Original example USD, actual protocol input UCSN.
Represents participants, not necessarily world population. Separate signed non-financial message is a candidate, not final implementation. Index can measure redistribution and aid purchasing power.

## Mandatory reconciliation with first study
[01_PHILOSOPHY.md](../../docs/en/01_PHILOSOPHY.md)
| Principle | Relationship | Integration |
|---|---|---|
| Autonomy, decentralization | Preserve and strengthen | No mandatory external FX feed. |
| 11 Economic freedom | Extend | Minimum affects eligibility, not ownership. |
| 15–16 Redistribution and equality | Extend | Subsistence reference and equal input weight. |
| 17 Fee-free redistribution | Preserve | Input is also fee-free, a separate function. |
| Aid purpose | Extend | Purchasing power and food days as outcome measures. |
| Community participation | New philosophical element | Participants shape the economic reference. |

Open: initial value, minimum sample, common food basket, missing cycle data, rounding, wallet identification and message type.
[Integration](../../decisions/en/2026-12-05_ECO-R002-R003.md).
