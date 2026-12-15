# Infrastructure

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Network participation, consensus and mining.

[Hungarian version](../hu/04_INFRASTRUKTURA.md)

## Life-cycle infrastructure – 4 December 2026

Initially, miners, full verifying nodes, P2P communication, wallets and ledger storage are required. SHA-256d PoW and AuxPoW are research candidates, not final choices. Merged mining does not automatically guarantee the parent network's security.

For the later validation era, investigate digitally signed consensus based on community authorization instead of computational competition. Continuity of the existing ledger, balances and ownership rights is required. Independent full nodes continue to verify the protocol.

Validators require secure key management, network availability, verifiable service status and fault tolerance. Verifiable identity does not imply publishing sensitive documents on the ledger. Actual hardware, bandwidth, storage and maintenance costs must be measured.

Transaction fees fund maintenance; the community buffer remains separate. Transition is conditional on demonstrated security and operational viability.


## Currency and reconciliation notes — 2026-12-14

- Separate maintenance fee is historical/comparative; M06 renewable commission and M10 sustainability research. [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md).
- Mining may continue after normal supply exhaustion; alternative validation transition is not automatic. [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md).
- Implemented research network mechanisms: [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Reuse register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md), [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). Modeled CPU/port/edge budgets and latency are not hardware measurements.
- I7 physical/logical transport separation is research only after I6/T10. [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
