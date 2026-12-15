# Economic model

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference)

**2026-12-15 · [Separate levies from activity issuance](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)**

All levies belong to eligible users until both the normal and activity reserves are exhausted. Thereafter miners receive 33% and eligible users 67%. Activity issuance uses 33/67 starting with its first stage. Only activity stages use the 10% growth condition and deferral.

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Issuance, usage commission, buffering, redistribution and milestones.

[Hungarian version](../hu/02_GAZDASAGI_MODELL.md)

## Approved principles – 4 December 2026

Supply is finite. Collective economic and community performance may authorize controlled additional issuance without increasing the supply cap. Miners and eligible network participants may collectively share the additional issuance. No pre-issued locked reserve wallet is required.

Normal issuance declines through halvings. A separately regulated collective issuance curve encourages sustained use; the exact allocation, curve and end state remain open.

## Two independent fees

- Transaction fee: compensation for block production and network maintenance, funding miners during mining and validator service after a possible consensus transition.
- System usage fee: funds the community buffer. The buffer is redistributed in full, equally under uniform eligibility conditions and free of fees. The accumulated value threshold triggers distribution, not a calendar date. No maintenance deduction is made from the buffer.

The protocol does not judge intentions behind valid traffic. Artificial traffic also generates fees; its impact is examined through economic and load scenarios. Invalid transactions are rejected independently of this principle.

## Mathematical research model (not final)

J = r × F, where F is fee-bearing volume and r is the usage fee rate; 0.25% is a research value. Cumulative usage fees may be measured independently of the buffer balance. Normal and collective issuance combined must not exceed the supply. Study a unified 30 million supply with up to 9 million accelerated issuance, as well as separately normalized 70/30 and 80/20 curves. The 42 million example is a thought experiment, not a decision. Cumulative milestone progress may carry forward; unused issuance authorization and the closure of both curves remain open.

Maintenance revenue = transaction count × average transaction fee. Actual coverage must be compared with validator infrastructure costs, Coin value and security requirements. Coverage has not been demonstrated.


## Currency and reconciliation notes — 2026-12-14

- The December 15 clarification governs M06 entitlement after re-mining.
- G09 amended the pure value threshold; M06 has three settlement modes and the December 9 debt-based partial time-windowed distribution is PROPOSED. [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md).
- M08 starts with 210,000 blocks and a 1.33 factor. M06 has its own 30-day period.
- M05: no cap or minimum balance; 30 days inactivity. M02/M03 rolling reference and proportional exclusion. [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md).
