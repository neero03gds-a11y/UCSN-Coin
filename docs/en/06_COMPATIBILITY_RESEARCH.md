# Compatibility research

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
