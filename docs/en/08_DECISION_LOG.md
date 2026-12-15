# Decision log

[8 decimal places](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference)

**2026-12-15 · [Separate levies from activity issuance](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)**

All levies belong to eligible users until both the normal and activity reserves are exhausted. Thereafter miners receive 33% and eligible users 67%. Activity issuance uses 33/67 starting with its first stage. Only activity stages use the 10% growth condition and deferral.

> **Documentation currency — 2026-12-14.** The original text below is a historical concept; later approved decisions and verified implementations cannot be inferred from it alone. See [Current source map](09_CURRENT_SOURCES.md). Reconciliation notes do not establish new economic or technical rules.

Status: updated concept; research questions and final parameters distinguished.

Identifier, date, decision, rationale, source and status.

[Hungarian version](../hu/08_DONTESI_NAPLO.md)

## Approved documentation decisions

| ID | Date | Decision | Source |
|---|---|---|---|
| DOC-001 | 2026-12-04 | Public UCSN-Coin repository; Hungarian primary documentation with an English version. | Project discussion |
| DOC-002 | 2026-12-04 | Documentation only at present; the prototype follows compatibility research. | Project discussion |
| DOC-003 | 2026-12-04 | New operational and economic rules require joint approval. | Project discussion |
| DOC-004 | 2026-12-04 | Taxation is outside the current technological concept. | Project discussion |

## 2026-12-04 – approved directions

| ID | Decision | Status |
|---|---|---|
| ECO-001 | Finite supply; collective performance may enable issuance within the cap without a separate pre-issued reserve. | Direction approved; parameters open |
| ECO-002 | Transaction fees and system usage fees are separate; full, equal, fee-free buffer redistribution remains unchanged. | Approved |
| ECO-003 | Intent behind valid traffic is not judged; artificial traffic also generates usage fees. | Approved principle |
| NET-001 | Develop the possibility of community-trust validation after issuance. | Direction; security to be demonstrated |
| NET-002 | Verified, temporary, challengeable and revocable service authorization; no control over assets. | Direction |
| NET-003 | Maintenance fee revenue may pass from miners to validators; community buffer remains intact. | Direction; coverage to be assessed |
| DOC-005 | Update philosophy and related Hungarian/English documentation. | Approved |

Source: project discussion and approval to update documentation, 4 December 2026. Exact supply allocations, consensus algorithm and fee rate are not finalized.

## 2026-12-10 — Open source

| ID | Decision | Status |
|---|---|---|
| DOC-006 | UCSN-Coin and all three research directions are open source and freely usable. The development assistant selected the permissive MIT license to implement the owner's explicit direction; it applies to project-owned code and associated documentation. Third-party licenses remain intact. | Recorded in root LICENSE |


## Currency and reconciliation notes — 2026-12-14

- DOC-002 documentation-only is historical; research code and measurements now exist. [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Development checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md).
- ECO-002 and NET-003 fee/buffer statements were amended by later M06/M10 research directions; no final model. Detailed decisions: [Economic consensus](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md); mathematical breakdown: [M01–M10](../../research/en/2026-12-07_mathematical_economic_concept.md).
- NET-001–002 are directions, not an automatic transition or verified complete protocol.
- 2026-12-14 owner documentation direction: decisions, research, actual code and supporting evidence govern within their respective status; flag differences and link sources. [Current source map](09_CURRENT_SOURCES.md).
