# Operational model

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Wallets, transactions, cycles and community verification.

[Hungarian version](../hu/03_MUKODESI_MODELL.md)

## Operating principles – 4 December 2026

Only the wallet owner controls its assets. The system verifies transaction validity, not participants' intentions. Owner-initiated automation is permitted; external control is excluded.

Usage fees enter the community buffer; the actual value threshold triggers equal, fee-free redistribution. Transaction fees separately fund maintenance.

## Network life cycle

1. Mining era: block production, normal and conditional collective issuance.
2. Preparatory hybrid era: testing community validation alongside mining (research direction).
3. Post-issuance era: subject to a demonstrably secure transition, temporary community validators operate consensus without issuing new Coins.

## Validator service

Voluntary application, verifiable identity and community authorization; temporary, challengeable and revocable appointment. Duties are protocol-based block validation, not control over users. Service compensation comes from transaction fees. Loss of the role does not affect assets or ordinary economic rights. Independent verification remains in place. General user identification is not required.

Selection, review, rotation, term length and fee allocation algorithms are not finalized.


## Currency and reconciliation notes — 2026-12-14

- Threshold-based redistribution is historical. G09 baseline, M06 A/B/C and December 9 debt-based settlement PROPOSED. [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md), [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md).
- Wallet: M05 30-day activity, no balance floor/cap; M02 rolling reference, M03 exclusion. [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md).
- Normal issuance exhaustion does not stop mining; validator transition is a separate research direction. [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md).
- Experimental replicated wallet state, holds, certified debit/credit, messaging and recovery are tracked in [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md) and [Reuse register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md); full M01–M10 is not verified.
