# Technological concept study – v0.1

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Primary technology candidates and alternatives based on the approved model.

[Hungarian version](../hu/05_TECHNOLOGIAI_KONCEPCIO.md)

## Technology research direction – 4 December 2026

The requirement is an independent, decentralized native economic protocol without external general-purpose smart contracts. Candidates are not proven compatible components.

| Area | Candidate / adaptation |
|---|---|
| Initial consensus | Bitcoin/Namecoin SHA-256d and AuxPoW; modification required |
| Capacity | BCH ASERT and ABLA, BIP152; adaptation and measurement |
| State | UTXO plus native economic state; custom development |
| Parallelism | OpenCBDC and Calvin deterministic processing principles; decentralized adaptation |
| Wallet | HD keys, Schnorr, address privacy; BIP32/340/352 research |
| Network | P2P, BIP324, pruning, Utreexo and state synchronization research |
| Collective issuance | Native consensus function, supply cap, milestones; custom development |
| Redistribution | Batched deterministic fee-free distribution; custom development |
| Validation | Verified identity, temporary trust status, rotation; custom development |
| Later consensus | BFT/VRF and hybrid transition research; no approved algorithm |

Visa/Mastercard processing principles (parallelism, batching, fault tolerance) and OpenCBDC's open research implementation are candidates for study. Central authorization must not be imported. OpenCBDC laboratory results are not decentralized UCSN performance measurements.

The economic engine separates issuance, transaction fees, community usage fees and buffer, eligibility and audit. Community trust does not replace independent protocol verification. Validator selection and consensus transition require separate security research.


## Currency and reconciliation notes — 2026-12-14

- The table is a 2026-12-04 candidate list, not the current finalized architecture. R2-P9 and DAG-2 comparative implementation: [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md); shared integration: [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md), [Reuse register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md).
- Native economic state: [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md); M06/M10 amend fee/buffer direction. Wallet cryptography and user statuses are not finalized.
- Experimental source holds, debit, receiver credit, authenticated messaging, durable replicas and block validation and their limits: [T05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/README.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
- DAG issuance scaling and divisibility: [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md); I7 simplification only after reproducible I6. Later communication/API: [POST-R001](../../research/en/2026-12-14_post_working_version_integrations.md).
