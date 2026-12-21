# R2-P9 v3 — integrációs kapuk / integration gates

2026-12-18 — Owner authorized development.

Preserve prototype v2, v1 and DAG-2 as controls. No economic rule changes. Reuse SpaceTimeParents research, without neural inference or training, and deterministic network organizer. The existing SpaceTime selector uses producer coordinates and two parents, not R2 block coordinates; direct substitution is unsafe.

1. Define versioned deterministic parent policy and coordinate semantics for 2D, 3D, 3D+T and free modes; preserve distinct block hashes at shared coordinates. Specify canonical tie breaking and time windows; retain v2 replay compatibility.
2. Bind mode, coordinates and parent hashes to block identity and work templates. Integrate producer, independent validator, checkpoint replay, pool and recovery paths together. Reject unknown or invalid modes.
3. Test all modes, mixed growth, duplicate coordinates, delayed parents, invalid proofs, replay and restart; compare independent replicas.
4. Integrate cost-aware deterministic routing and link lifecycle under existing physical budgets; no neural inference. Preserve system communication and mining branches.
5. Run full financial, wallet, mining, pool, consensus and recovery regressions, then matched v1/v2/v3/DAG2 comparisons. No merge or release until verified.

Sources: `simulations/computational/block_geometry/T05_integrated_scheduling/spacetime_parents.py`, `DETERMINISTIC_NETWORK.md` in the same directory, `simulations/computational/system_lab/v2_proposal.py`, `I04_1_exact_P9/exact_rank.py` under block_geometry, and `h3_i3b3_local_blocks.py` under T05_integrated_scheduling.

2026-12-21 · S05 native profile: generate a fresh network with `python ucsn.py testnet config --free-build` and the ordinary voter and wallet arguments. Combine with `--shared-levy` for dual approval. A producer may set any FCC lattice point with signed 64-bit axes using `node serve --build-at X Y Z`, including a previously occupied position. Without an explicit position the producer selects a deterministic neighbor. Peers validate geometry at the proposed coordinate independently of their own placement setting. The existing cost selector ranks locally committed parent pairs in 2D, 3D, time-window or free mode. The test profile sets all delay samples to zero. The chosen mode, time, coordinates and parents are bound to the proposal and checked on independent replay before using v2 settlement. The free selector currently scans pairs in the committed history. Long-history cost and sustained load remain open.

Magyar: az új teszthálózat a `--free-build` kapcsolóval indítható. A csomópontok a lezárt előzményekből azonos építési módot és elődpárt választanak. A szabad építésű TCP-próba ugyanazokat az egyenlegeket várja, mint a v2 kontrollja, és az első szavazó újraindítása után is ellenőrzi az állapotot. A díjak és a kifizetések a közös v2 kódon mennek keresztül. A termelő a `node serve --build-at X Y Z` kapcsolóval az FCC-rács bármely, három előjeles 64 bites egésszel megadható pontját választhatja. A TCP-próba két különböző blokkot helyez ugyanarra a távoli pontra egymást követő magasságokon. Helymegadás nélkül a termelő determinisztikus szomszédot választ. A tesztprofilban a késleltetési érték nulla.

A termelő a `--build-mode 2d|3d|4d|free` kapcsolóval előírhatja az elődök kiválasztási módját. Alapértelmezésben a költségalapú választó dönt. Ha a kért helyen és időben nincs megfelelő elődpár, a javaslat elutasításra kerül.

Producers can request a specific parent mode with `--build-mode 2d|3d|4d|free`. The default is adaptive. A requested mode with no eligible pair at the proposed coordinate and time fails before settlement.
