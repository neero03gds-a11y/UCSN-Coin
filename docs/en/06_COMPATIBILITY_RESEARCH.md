# Compatibility research

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Interfaces, dependencies, licenses and verification results.

[Hungarian version](../hu/06_KOMPATIBILITASI_KUTATAS.md)

## Research program – 4 December 2026

The following investigations are planned, not completed compatibility results.

| ID | Investigation |
|---|---|
| K01 | Namecoin/AuxPoW, ASERT, short block intervals and ABLA integration |
| K02 | Deterministic UTXO and native economic state processing |
| K03 | Decentralized adaptation of OpenCBDC/Calvin parallel processing and banking batch principles |
| K04 | Collective issuance curves, finite supply, rounding and milestone carryover |
| K05 | Parallel buffer aggregation and mass fee-free redistribution |
| K06 | Wallet privacy and proof of eligibility |
| K07 | Verified identity, Sybil resistance, trust review and rotation |
| K08 | BFT/VRF, collusion, censorship, safety and liveness |
| K09 | PoW-to-validator transition, ledger continuity and failed transition handling |
| K10 | Transaction fee coverage, load and cost model |
| K11 | State synchronization, pruning, capacity, licenses and dependencies |
| K12 | Invariants, reorgs, double spending, fuzzing and network simulation |

Measure actual node performance, consensus security and fee coverage. Artificial valid traffic is a stress scenario, not a target for exclusion. No source integration, benchmark or security proof has been completed.

Starting references: [Bitcoin Core](https://github.com/bitcoin/bitcoin), [Namecoin Core](https://github.com/namecoin/namecoin-core), [OpenCBDC](https://github.com/mit-dci/opencbdc-tx), [Calvin](https://www.cs.umd.edu/~abadi/papers/calvin-sigmod12.pdf), [CometBFT](https://github.com/cometbft/cometbft), [RFC 9381](https://www.rfc-editor.org/rfc/rfc9381).


## Currency and reconciliation notes — 2026-12-14

- The statement that no integration or benchmark exists describes December 4, not the current state. [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [T05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/README.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md) contain research implementations and measurements, not production security proofs.
- K02/K03/K12: replicated state, holds, certified transactions, transport and block storage – [Reuse register](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
- K04/K05/K10: [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md), [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md). Final compatibility for K01/K06–K09/K11 is unverified; wallet and external integration remain separate research. [POST-R001](../../research/en/2026-12-14_post_working_version_integrations.md).
