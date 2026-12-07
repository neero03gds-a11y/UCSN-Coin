# UCSN Coin – Historical-data economic simulation research roadmap

**ID:** SIM-013 · **Version:** 0.1 · **Date:** 2026-12-07  
**Status:** PROPOSED – documented research sequence; not an executed simulation, not INTEGRATED.  
[Magyar](2026-12-07_SIM-013_torteneti_visszajatszas.md) · [M01–M10 v0.1](../research/en/2026-12-07_mathematical_economic_concept.md) · [Philosophical study](../docs/hu/01_FILOZOFIA.md) (Hungarian original)

## 1. Problem and method

Before synthetic economic trajectories, use actual Bitcoin historical data from its genesis block on 3 January 2009 to a fixed, verifiable terminal block as the control. First reconstruct, validate and reproduce actual BTC operation; only then apply the UCSN M01–M10 economic engine. The data archive, BTC control and UCSN engine remain separate. Selection of the technological protocol is not a prerequisite. Research focuses on intended economic operation.

```mermaid
flowchart TD
    A["S01 – BTC historical data acquisition"] --> B["S02 – Processing and event reconstruction"]
    B --> C["S03 – BTC control and validation"]
    B --> D["S04 – UCSN M01–M10 economic engine"]
    C --> E["S05 – Reproducible simulation environment"]
    D --> E
    C -. "Mandatory validation gate" .-> D
    E --> F["S06 – Comparative research and post-exhaustion scenarios"]
    F --> G["S07 – Philosophical evaluation and mathematical correction"]
    G --> H["S08 – Technology requirements and selection"]
```

## 2. Research stages and acceptance gates

| ID | Task | Deliverable and gate |
|---|---|---|
| S01 | Sources, schema, capacity; archive BTC from genesis to terminal block | Source version, chain identifier, terminal height/hash, checksums, coverage and resumable ingestion |
| S02 | Process blocks, transactions, UTXOs, fees and ordering; separate external market and cost data | Reproducible event sequence, data reconciliation, missing-data markers and documented address/entity estimates |
| S03 | Replay BTC control | Validate issuance, actual coinbase, fees, UTXOs and supply state against independent references; resolve discrepancies |
| S04 | Versioned modular M01–M10 UCSN engine | Unit tests, conservation, cycle boundaries, eligibility, divisibility, reserve separation; parameterize open rules |
| S05 | BTC/UCSN runs on common inputs | Configuration, dataset version, code commit, seed if needed, logs; distinguish imposed-turnover and balance-constrained runs |
| S06 | Comparative analysis, parameter sweeps, normal and total supply exhaustion | Metrics, tables, figures, alternative paths, sensitivity and uncertainties |
| S07 | Philosophical and mathematical evaluation | Findings, discrepancies and proposed corrections; new consensus requires separate approval |
| S08 | Technology research derived from economic requirements | Compare technological alternatives; compatibility and prototype in subsequent stages |

## 3. Data sources and storage

Primary proposal: unpruned Bitcoin Core archive with block-level and transaction-level data. Keep the raw chain unchanged; store normalized events and model results separately. BTC consensus block and transaction ordering is primary; timestamps are recorded in UTC and cycle boundary rules specified explicitly. Verify snapshots against the terminal block in case of reorganization.

| Data | Requirement |
|---|---|
| Blocks | Height, hash, previous hash, time, difficulty, transaction order |
| Transactions | Txid, input outpoint, output index, script/address if derivable, satoshi value, coinbase flag, fee |
| Chain state | UTXOs, address/script balances and turnover, issuance, actual coinbase reward |
| Economic estimates | Distinguish change, internal transfers and entity clusters; multiple turnover estimates |
| External data | Price, hashrate, energy cost and subsistence reference; sources, coverage and missing observations |

The large archive must remain outside Git. GitHub stores documentation, code, schemas, configurations, checksums, manifests, small test fixtures and aggregated results. Raw chain data, processed events, checkpoints and large run outputs belong in separate local or object storage. Proposed, not selected: original Bitcoin Core block files + compressed partitioned Parquet + DuckDB queries; a separate persistent key-value store for replay UTXO/entity state. A backup and recovery plan must protect at least non-reproducible data and metadata.

Reference on 2026-12-06: 788.22 GB of blockchain data excluding indexes. Planning estimates: indexes and chain state 50–200 GB; processed events 200–600 GB; control checkpoints 50–150 GB; UCSN runs 100–500 GB. Total approximately 1.2–2.3 TB, excluding backup and additional temporary workspace. Recommended 4 TB usable SSD storage; 2 TB only for limited/optimized initial runs. Finalize capacity after sample processing and inventory of free space. Existing Lubuntu host and MacBook development environment are options, not deployment decisions; do not consume resources of the trading system without assessing load.

Sources: [Bitcoin chain size](https://www.blockchain.com/explorer/charts/blocks-size), [2026-12-06 observation](https://ycharts.com/indicators/bitcoin_blockchain_size), [Bitcoin Core storage and pruning](https://bitcoin.org/en/full-node), [GitHub repository limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) (checked 2026-12-07).

## 4. Mathematical basis and verification example

The recorded M01–M10 v0.1 study is the reference for initial runs; accepted principles do not change automatically. M01: J=Tr, K=T(1+r)+U (U=0 is a separate research direction). M06: J_n=ΣT_i r_i; community share activates only when J_n>J_(n−1), from the reserve released proportionally over the following 30-day cycle. M08: W_j>W_(j−1) every 210,000 blocks; success activates the next activity tranche in the following cycle; first cycle is the reference, earliest issuance is the third cycle. These time bases are distinct. M10: B·P_UCSN≥C_H is necessary but insufficient. The original supply is conserved at all times across the distinct supply states in M01–M10 section 12; re-mining is not new issuance.

Simple test (not a historical finding): 30-day turnover of 1,000,000 units, r=0.5%, previous levy 4,000, new levy 5,000; with complete re-mining, next-cycle miner/community units are 2,500/2,500 in model A and 1,650/3,350 in model B. If the preceding levy was at least 5,000, miners receive all 5,000. This tests the delay and strict growth condition.

## 5. Alternatives, metrics and limitations

BTC control is not a forecast of UCSN price or user behavior. First measure the mechanical effects of the three economic engines (M06–M10 and M01) using unchanged exogenous aggregate turnover. Balance-level replay requires explicit address/entity mapping, change handling, turnover normalization and a rule for insufficient balances; negative balances and hidden money creation are not allowed. Fee choice, behavioral responses to UCSN, community subsistence reports and donation purposes cannot be directly observed on the BTC chain; they require labeled scenarios or external sources. A BTC address is not a person or wallet; compare multiple estimates and a raw turnover upper bound. BTC prices and mining costs are references/scenarios, not forecasts of UCSN prices or costs. The post-exhaustion period is explicitly extrapolated, not historical data.

Variants: 70–30 and 80–20 supply split; 1.33 activity multiplier and tranche count; 0.25%/0.5% and dynamic rates (formula open); 50–50 and 33–67 renewable distribution; separate operating fee and U=0; varying eligibility and discounted turnover shares. Metrics: normalized turnover, velocity, issuance and supply states, 30-day and block-cycle activation, mining revenue and coverage, individual and total community income, address/estimated entity concentration, purchasing-power scenarios and failed replay transactions. Synthetic agent-based economies are a second research direction after the BTC-based control.

## 6. Reconciliation with the first philosophical study

| Sections | Action | Investigation |
|---|---|---|
| 1–3, 11, 25–27 | Preserve | Sovereignty and ownership freedom; no forced spending or confiscation |
| 4–7, 24, 28–30 | Extend | Public sources and verifiable, reproducible research; economic results alone do not prove decentralization |
| 8–10, 12–14, 18 | Extend | Supply conservation, levy circulation and maintenance coverage |
| 13, 15–17, 23, 32, 34 | Extend | Voluntary fee choice, equal eligible shares, collective activation, individual/community interests |
| 19–22, 31, 33, 35–36 | Reconcile | Direct aid and verification in separately labeled scenarios; BTC does not establish participant identity or donation purpose |

## 7. Decisions and open questions

Documented sequence: historical data acquisition → processing → validated BTC control → UCSN engine → common execution environment → comparison → philosophical/mathematical evaluation → technology. Separation of archive and repository is a planning baseline; host, storage, format and cost are not finalized. Open: terminal block, data sources and licenses, storage and resources, timestamp rules, identifying economic transactions, normalization, insufficient balances, missing prices and costs, and open M01–M10 parameters. Next task: detailed S01 acquisition plan and capacity assessment. No acquisition, deployment, code execution or simulation findings yet; this document does not modify canonical philosophical or mathematical rules.
