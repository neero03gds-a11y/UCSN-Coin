# Private transfers and household settlements

**ECO-R005 · 24 December 2026 · Synthetic experiment** · [Magyar](README.md) · [Coin S08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/266fc2d9cba542213c01c5152f2f97104295b445/docs/prototype/SPRINTS.en.md#eco-r005-pairs) · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/aa396d26b1ab822b89e339df90f4907658d402f4/docs/en/05_SPRINTS.md#eco-r005-pairs)

Timing, direction and amount similarity together improved on frequency alone in this generator. **Identical ledger records cannot establish different motives.** Each of 1,000 legitimate expense-sharing histories had an identical test counterpart labelled artificial. Every rule returned the same answer for each pair.

Each observation is one synthetic 360-day history. There were no real accounts, network trials, payouts, eligibility changes or approved alert thresholds. Endpoint classes and finality are simulated inputs. No person, intent or economic gain is identified.

## Held-out results

The first two objectives maximise detection subject to a 1% or 5% false alert cap in each legitimate validation group. The third maximises the mean of sensitivity and specificity. The caps are experimental and may be exceeded on new data.

| Flagged out of 1,000 per scenario | 1% target | 5% target | Balanced |
|---|---:|---:|---:|
| Family support | 0 | 0 | 0 |
| Household bills | 0 | 1 | 160 |
| Expense sharing | 17 | 55 | 322 |
| Reimbursing advances | 0 | 19 | 329 |
| Three relatives settling expenses | 4 | 21 | 179 |
| **False alerts / 5,000** | **21** | **96** | **990** |
| Artificial two-way transfers | 224 | 397 | 775 |
| Three-wallet cycle | 437 | 545 | 807 |
| Delayed transfers | 0 | 179 | 731 |
| Artificial twin of expense sharing | 17 | 55 | 322 |
| **Detected / 4,000** | **678** | **1,176** | **2,635** |
| **Missed / 4,000** | **3,322** | **2,824** | **1,365** |

Held-out balanced accuracy was 49.97% for the validation-selected frequency rule, 63.61% for the 24-hour timing rule and 73.04% for the selected forest. With timing and amount distributions shifted closer together, the last result fell to 62.62%. The strict setting flagged 1.7% of legitimate expense-sharing histories. Its overall false positive rate was 0.42% and sensitivity 16.95%. At a hypothetical 1% prevalence with unchanged rates, only about 29% of its alerts would be true positives. We have no measured prevalence.

## Additional household challenge

All three frozen settings flagged 0/1,000 pooled households and 0/1,000 alternating reimbursements after 1–7 days. All flagged 1,000/1,000 deliberately extreme legitimate histories with two separate equal-value obligations paid in opposite directions within 5–180 minutes three times per month. Each household includes pocket money and grandparent support. Adding salary, utility and retail transactions involving organisations left the private features unchanged.

## Procedure

- The initial seven scenarios used 1,000 histories each with 96 settlements, 96 million atoms and 24 matched background transfers per history. Only background payments were private in the shop control. Extra test records include retries and non-final events. Count each settlement ID once and reject inconsistent final receipts. The six-hour, twelve-repeat pair rule found 953 artificial two-way histories and flagged 760 legitimate expense-sharing histories. It missed every triangle. Adding the three-party check found 446 triangles. [Grid](data/grid.csv) · [Example ledgers and directional counts](data/examples.json)
- New groups of nine histories produced 9,000 training, 7,200 validation, 9,000 test and 4,500 stress cases. Shared background events and identical twins stay within the same split. Speed and amount similarity ranges in optimize.py are assumptions. A delayed history has fewer fast transfers. Legitimate histories also include fast, closely matched transactions.
- For two- and three-edge cycles, take the earliest strictly later next edge. Try durations up to 1, 6, 24, 96 and 168 hours and amount spreads up to 5%, 20% and 100% of the maximum. Count disjoint paths greedily in completion order within each address group and setting. Overlapping paths can be missed. The 30 maxima plus the highest directional count form 31 predictors. Names, scenario labels and seeds are excluded.
- Frequency, five timing rules, two decision trees and an 80-tree random forest competed on validation data. Each objective selected the forest with a different threshold before test evaluation. Scores are not calibrated fraud probabilities. The experiment supports review only. Existing voting rules remain unchanged. [Selected settings](data/selection.json) · [All results](data/evaluation.csv) · [Household challenge](data/household.csv)

## Reproduction

Two runs matched byte for byte with CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and scikit-learn 1.8.0. Run in this directory. The first command also generates scores.csv locally.

```sh
python -B simulate.py replay
python -B optimize.py replay
python -B household.py replay
for f in data/*; do cmp "$f" "replay/$(basename "$f")" || exit 1; done
```
