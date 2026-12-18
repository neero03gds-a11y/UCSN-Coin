# R2-P9 v3 — integrációs kapuk / integration gates

2026-12-18 — Owner authorized development; NOT implemented or validated.

Preserve prototype v2, v1 and DAG-2 as controls. No economic rule changes. Reuse SpaceTimeParents research, without neural inference or training, and deterministic network organizer. The existing SpaceTime selector uses producer coordinates and two parents, not R2 block coordinates; direct substitution is unsafe.

1. Define versioned deterministic parent policy and coordinate semantics for 2D, 3D, 3D+T and free modes; preserve distinct block hashes at shared coordinates. Specify canonical tie breaking and time windows; retain v2 replay compatibility.
2. Bind mode, coordinates and parent hashes to block identity and work templates. Integrate producer, independent validator, checkpoint replay, pool and recovery paths together. Reject unknown or invalid modes.
3. Test all modes, mixed growth, duplicate coordinates, delayed parents, invalid proofs, replay and restart; compare independent replicas.
4. Integrate cost-aware deterministic routing and link lifecycle under existing physical budgets; no neural inference. Preserve system communication and mining branches.
5. Run full financial, wallet, mining, pool, consensus and recovery regressions, then matched v1/v2/v3/DAG2 comparisons. No merge or release until verified.

Sources: `simulations/computational/block_geometry/T05_integrated_scheduling/spacetime_parents.py`, `DETERMINISTIC_NETWORK.md` in the same directory, `simulations/computational/system_lab/v2_proposal.py`, `I04_1_exact_P9/exact_rank.py` under block_geometry, and `h3_i3b3_local_blocks.py` under T05_integrated_scheduling.

Status: branch and plan only. No runtime changes or tests yet. Exact v3 consensus parameters remain to be specified and validated.
