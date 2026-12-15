# SIM-009 – Rolling reference turnover

> **Applicable decisions** · [Reference turnover](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m02-reference)

Date: 2026-12-05
Research status: THEORETICAL – no executed simulation.
Concept status: ACCEPTED.
Related research: ECO-R002.
[Magyar](../hu/SIM-009_referenciaforgalom.md)

## Purpose, assumptions, formula and examples
N=1–365, elapsed days from first credit, then trailing 365 days. F=incoming if positive, otherwise outgoing including current spend. If both streams expire, new transaction starts period; new income immediately restores incoming reference. First discounted spend K=F_out, N=1 yields one day. Full exit example: 100000 UCSN, 0.25% community and illustrative 0.05% technical fee: 99700 net, 250+50 fees if deducted from gross. Fee basis details open.

## Reconciliation with first study
[01_PHILOSOPHY.md](../../../docs/en/01_PHILOSOPHY.md): 11 free exit and ownership; 16 extend time-proportional equality.

## Limitations and source
Available project conversation extracts, 2026-12-05; theoretical examples, not empirical results. Complete original transcripts and execution logs unavailable. Does not amend canonical documentation.
