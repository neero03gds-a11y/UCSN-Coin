# Current source map and documentation policy

[Coin ↔ Wallet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [Wallet register](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md) · [Sprints](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.en.md) · [Open items](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/QUESTIONS.en.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-testnet-miner-cost)

[Prototype development plan](../prototype/SPRINTS.en.md) · [Open questions and verification tasks](../prototype/QUESTIONS.en.md)

[Fee options](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m01-fee) · [Reference turnover](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m02-reference) · [Proportional exclusion](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m03-exclusion) · [Cost-of-living index](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m04-index) · [Eligibility independent of wealth](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m05-eligibility)

[Halving and activity multiplier](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m07-m08) · [Sustainability study](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-coverage)

**2026-12-15 · [Separate levies from activity issuance](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)**

All levies belong to eligible users until both the normal and activity reserves are exhausted. Thereafter miners receive 33% and eligible users 67%. Activity issuance uses 33/67 starting with its first stage. Only activity stages use the 10% growth condition and deferral.

2026-12-14 · Owner direction, not a new protocol rule.

Preserve historical studies. Approved economic decisions are normative; research documents are interpreted by their own status; implemented code and its documentation establish implementation state, while tests establish only the measured scope. Flag discrepancies, link the relevant evidence and reconcile them; code must not silently override an approved decision. PROPOSED ≠ ACCEPTED ≠ IMPLEMENTED ≠ VERIFIED. Read earlier ACCEPTED records together with later explicit supersessions.

| Topic | Governing source and status |
|---|---|
| Precision (accepted) and supply (research) | [8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [DAG scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md#dag-en) |
| Ownership, wallet capacity, activity, fee choice, reference | [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md) (G01, G14, M02–M05); [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md) |
| Renewable commission, distinct cycles, issuance and sustainability | [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md), [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md) (M06–M10); M06 0/100 in season then 33/67, M08 33/67, rate and supply parameters open |
| Community settlement | G09 baseline; M06 A/B/C and 2026-12-09 debt-based, partial, ordered and time-windowed PROPOSED variant: [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md), [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md) |
| Simulation | [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md); [historical simulator](../../simulations/computational/README.md); [separate development branch](https://github.com/neero03gds-a11y/UCSN-Coin/tree/sim-013/daily-simulator-v0) |
| Prototype capabilities | [Design, rationale and limits](../prototype/README.en.md) · [Source branches and change log](../prototype/SOURCES.md) |
| R2-P9 v1 · R2-P9 v2 · DAG-2 | [Comparison requirements](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/README.en.md#three-systems) · [24 short trials](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/evidence/comparison.md) · [Metrics](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/evidence/comparison.json) |
| Block architecture and network | [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Reuse register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) |
| Wallet state, transaction consensus, proof, transport, recovery | [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md); [wallet replica research code](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/h3_wallet_replica.py); [focused tests](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/test_h3_wallet_replica.py) |
| I7 and later integrations | [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [POST-R001](../../research/en/2026-12-14_post_working_version_integrations.md); not started before the full T10 baseline |

## Review snapshot

Reviewed main starting point: [e0c8906b8768](https://github.com/neero03gds-a11y/UCSN-Coin/commit/e0c8906b87682e6596570e25903be34db62aa9b8). Reviewed integration branch snapshot: [c0c3b04e7003](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c0c3b04e7003fcc40f0c240f4f3b1ab0d7e20fce/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). The checkpoint verified the targeted I4b2b3c2-FCC-A transport control and records FCC-B full run without a verified result yet; I4–I6 are not closed. Live state: [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). This is not an independent code or test audit.

Read the local notes in studies 01–08 together with this map. Maintain both languages and associated links when changes are made.

[Magyar](../hu/09_AKTUALIS_FORRASOK.md)
