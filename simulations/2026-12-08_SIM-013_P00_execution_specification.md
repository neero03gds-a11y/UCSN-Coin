# SIM-013 / P00 – Teljes kutatási és végrehajtási specifikáció / Research and execution specification

**Version:** 0.1 · **Date:** 2026-12-08 · **Status:** DRAFT / PROPOSED — részletes végrehajtási alap, nem lezárt sprint / detailed execution baseline, not a closed sprint.
**References:** [SIM-013 v0.2 roadmap](2026-12-08_SIM-013_sprint_roadmap.md), [M01–M10 v0.1 HU](../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) (blob 76daa1e90f391a1ba5600d9721142c5533555465), [EN](../research/en/2026-12-07_mathematical_economic_concept.md), [T01 task](computational/2026-12-08_T01_acquisition_task.md), [collector](computational/t01_collect.py), SIM-001–012 theoretical models. Current roadmap blob: 2333f4f4a18bb712a483a47e19a6084ed2eb99ac.

## 0. Cél, hatókör, jogosultság / Objective, scope, authority

HU: A BTC genezistől egy előre rögzített záróblokkig rekonstruált története a kontroll, nem UCSN-árfolyam-előrejelzés. Azonos történelmi bemenettel külön gazdasági motorok futnak; ezután a viselkedési és a készletkifutási forgatókönyvek külön vizsgálhatók. A rendeltetésszerű gazdasági működés a kutatás tárgya. A filozófiai, gazdasági és matematikai konszenzusok változatlanok; nyitott szabályok explicit paraméterek vagy blokkolók, nem hallgatólagos új szabályok. Az elfogadott szakaszos gyűjtés és validáció melletti tárhely-újrafelhasználás érvényes. P00 és T01 nyers gyűjtése párhuzamos; első nyersadattörlés előtt kötelező a P00 adatszerződés, S01–S03 pilot, S04–S05 tesztek, az adott szakasz előírt S06 futásai és a visszaállítási kapu.

EN: Reconstruct BTC genesis through a pinned terminal block as the control, not a UCSN price prediction. Separate economic engines consume identical historical inputs; behavioural and depletion scenarios follow separately. Research intended economic operation. Accepted philosophical/economic/mathematical rules remain unchanged; open rules are explicit parameters or blockers, not implicit new rules. Segmented acquisition with gated reclamation remains approved. P00 and T01 raw acquisition run in parallel; first raw deletion requires P00 data contract, S01–S03 pilot, S04–S05 tests, required S06 runs for that segment and successful restoration.

Roles / Felelősök: Gábor — scope, economic consensus, approvals including each deletion; Cseti — specification, source code, tests, result review, repository and Windows documentation; Codi — local operator, environment, approved execution, raw acquisition, backup and specifically approved deletion. MCP is scoped file access only; no execution, raw writes/deletes or permission expansion from cloud. No automatic job dispatch by this document.

## 1. P00 – Research contract / Kutatási szerződés

P00.01: Pin canonical input documents, repository commits/blob hashes and versioned assumptions. Record decisions as ACCEPTED / PROPOSED / OPEN / REJECTED. Use latest canonical M01–M10 over older theoretical alternatives (e.g. minimum balance is rejected by M05). / Forrásverziók és döntésállapotok rögzítése; régi elméletek nem írhatják felül a v0.1 szabályokat.
P00.02: Freeze the first historical data contract (section 3) and determine retention before deletion. Record the full research terminal height/hash and source/access conditions before production T05; T01 has its own pinned height 999. / Adatszerződés, megőrzés, teljes záróblokk és adatforrás.
P00.03: Define common replay modes, parameters, metric definitions, failure states and synthetic boundary fixtures (sections 4–6). / Futási módok, paraméterek, mérőszámok, hibák, határesetek.
P00.04: Establish storage/memory budgets, run IDs, configuration, canonical state hashing, restore/replay tests, job/result status interface and operator handoff. / Erőforráskeretek, futásazonosítók, állapothash, helyreállítás.
P00.05: Review all open decisions (section 9) and assign explicit test variants or blocking rules before the dependent run. Prepare sprint status and acceptance evidence. / Nyitott döntések és elfogadási bizonyítékok.

P00 gate: reviewed data contract, initial parameter registry, dependency/task map and accepted execution constraints; unresolved economic alternatives may remain as labelled scenarios but must not be silently selected. A draft document alone does not close P00. / Jóváhagyott adatszerződés és végrehajtási keret; a dokumentum önmagában nem zárja le a sprintet.

## 2. S01–S08 sprint execution register / Sprintfeladatok

Every sprint records SPRINT (scope), TASKS (IDs and dependencies), REQUIREMENTS (inputs/outputs/resources), VALIDATION (test evidence), STATUS (owner, state, blockers), RESULTS (artifacts, metrics, hashes). Initially these six sections are represented in this unified specification; separate status/result files are created as execution produces evidence. / A hat dokumentációs elem itt egységes specifikációban szerepel, a tényleges státusz- és eredményfájlok a futások során készülnek.
States: NOT_STARTED, READY, RUNNING, PAUSED, FAILED, VALIDATED, CLOSED. VALIDATED requires evidence; CLOSED requires review and applicable approvals. Never infer completion from file existence.

### S01 – Adatgyűjtés és infrastruktúra / Acquisition and infrastructure
Owner: Cseti design, Codi local execution. Dependencies: T01 can run now; production acquisition requires P00 data/source review. Inputs: Bitcoin mainnet raw source, segment range, pinned hash, approved disk budgets.
- S01.01 Verify current host, paths, Python and dependencies, raw read-only MCP, approved local network and job execution; measure free disk on both drives. / Környezet és jogosultság ellenőrzése.
- S01.02 T01: 0–999 complete raw binary blocks, per-block manifests, genesis and pinned end hash, bounded retries, atomic publication, resume. T02: 1000–9999; T03: 10000–99999; T04: 100000–209999; T03-M small modern benchmark only; T05 adaptive contiguous segments. / Szakaszok, letöltési és folytatási szabályok.
- S01.03 Compare source options (archival node, verifiable segmented source, supervised pruning). Record licences/terms, rate limits, source version, terminal chain anchor and independent reference. No assumption that public pilot API permits bulk historical retrieval. / Forráskiválasztás és független referencia.
- S01.04 Benchmark transfer, per-file overhead, peak disk, RAM, block/transaction counts, compression and time; adjust segment cap without skipping heights. / Teljesítménymérés és szakaszméretezés.
Outputs: raw/Txx, segment manifest, checksums, acquisition status, resource report, source registry. Test/gate: 100% contiguous expected heights, no duplicate/missing block, hashes match, restart after interruption, budget and reserve maintained; no production raw deletion. Recovery: retain completed immutable files; pause on source conflict, disk pressure or repeated failure; no destructive repair. / Teljesség, folytonosság, hash, folytathatóság és tartalék igazolása.

### S02 – Feldolgozás és eseményrekonstrukció / Processing and event reconstruction
Owner: Cseti code/tests, Codi run. Dependencies: S01 verified segment, P00 schema draft. Inputs: raw binaries + manifests, preceding validated checkpoint.
- S02.01 Implement streaming Bitcoin binary parser: header, CompactSize, transactions, inputs/outputs, scripts, locktime, SegWit marker/flag/witness, txid/wtxid; reject truncated or trailing bytes. / Bináris parser, határesetek.
- S02.02 Verify raw file SHA, header hash, previous hash, tx Merkle root; preserve raw timestamp, version, bits, nonce, block/tx order. For modern blocks test witness commitment separately; full consensus is S03 scope distinction. / Adat- és tranzakcióintegritás.
- S02.03 Reconstruct UTXO spends in block/tx order; record coinbase, prevout, amounts in satoshis, actual fees and outputs, provably unspendable and genesis handling. / UTXO és forgalmi alap.
- S02.04 Normalize tables per section 3, schema/version and deterministic event order; transactional segment commit, dedup and resume; partition by height range, compressed columnar format after measured pilot. / Normalizált táblák, determinisztikus mentés.
- S02.05 Derive multiple economic transfer estimates: raw output volume, change/self-transfer adjusted variants, explicit actor mapping; record confidence/coverage, unknown categories. Keep exact ledger separate from estimates. / Gazdasági forgalom becslése és korlátai.
- S02.06 Benchmark old and modern data; retain all downstream-needed fields, evaluate compression and index growth. / Tárolási mérés.
Outputs: derived/<segment>/ tables, schema manifest, UTXO state, quality report, separate estimated transfers. Test/gate: exact tx/input/output counts, exact sums, no unresolved prevout for contiguous valid history, Merkle checks, repeated imports do not duplicate, partitioned/monolithic synthetic equality. Later sample without verified opening UTXO is parser benchmark only. Recovery: rollback unpublished state, preserve raw, replay from last committed checkpoint. / Egyezés, hiánymentesség, idempotencia és helyreállítás.

### S03 – BTC kontroll és validáció / BTC control and validation
Owner: Cseti model/validation, Codi execution. Dependencies: S02 normalized data and previous valid control state. Inputs: canonical ledger, block height/time, independent reference.
- S03.01 Compute theoretical subsidy at height h (integer right-shift of 50 BTC in satoshis by floor(h/210000), zero after exhaustion), actual coinbase sum, fee and net issuance accounting; distinguish theoretical, actually claimed, unspendable and UTXO balances. / Elméleti és tényleges kibocsátás, díjak, készletek.
- S03.02 Track mature/immature coinbase UTXOs, spends, duplicate-txid historical consensus exceptions, genesis unspendable subsidy and historical rules; no blanket assumption that all outputs are spendable. / BTC történeti kivételek.
- S03.03 Cross-check sampled block and cumulative metrics against independent Bitcoin Core or other independently sourced verified reference. Report exact scope: ledger replay is not full script/PoW/consensus verification unless executed by a consensus-validating node. / Független referencia, pontos validációs hatókör.
- S03.04 Produce daily, 30-day, height-cycle and segment metrics with versioned time mapping. Track height, tip hash and state digest; compare state on resumed vs uninterrupted run. / Kontroll-idősor és állapotfolytonosság.
Outputs: BTC checkpoint, control metrics, validation report with reference coverage and discrepancy ledger. Gate: no unexplained discrepancy in exact accounting, all required references passed or documented blocking gap; test boundary 209999/210000, genesis and coinbase maturity; pilot gate before S04 historical runs; full control gate at final terminal block. Recovery: stop on mismatch; investigate without silently changing reference or dropping data.

### S04 – UCSN M01–M10 engine / Gazdasági motor
Owner: Cseti implement, Gábor approves economic decisions, Codi run. Dependencies: canonical M01–M10; S03 pilot before historical engine run. Synthetic module tests may be developed earlier. Inputs: canonical rule version, scenario, normalized actor/transfer events, block and logical time, explicit exogenous data.
- S04.01 M01 transaction ledger and fee choice; atom-exact accounting; optional U separate; no protocol distribution fee. / Tranzakciós elszámolás.
- S04.02 M02 rolling 365-day inflow/outflow; M03 fractional additive exclusion; M05 activity and eligibility, no minimum balance or confiscation. / Referencia, kizárás, aktivitás.
- S04.03 M04 optional food index with contribution counts, filtering and missing-data policy; not eligibility threshold. / Létfenntartási index.
- S04.04 M06 renewable fee pools, strict 30-day growth, next-cycle time-based release, mining-triggered remint, cumulative unclaimed amounts, payout A/B/C alternatives, equal eligibility shares and remainder accounting. / Megújuló jutalék.
- S04.05 M07 normal subsidy; M08 normalized increasing finite activity steps, strict 210000-block-cycle growth, first possible release cycle 3; M09 delayed steps, normal/full exhaustion and remaining-step allocation. / Kibocsátási ciklusok.
- S04.06 M10 maintenance coverage in explicit price/cost scenarios, no endogenous price claim. / Fenntarthatóság.
- S04.07 Exact five-pool stock invariant, transaction funding, deterministic event order, fractional time and rounding, checkpoint serialization, audit ledger. / Készletmegmaradás és állapot.
Outputs: independent versioned modules, configuration/assumption registry, exact ledger, scenario states, unit and integration test reports. Tests: section 5 matrix, no negative balance in funded mode, exact conservation at every committed event, first cycle and equal-growth boundaries, no double claim, no reset on segment split. Gate: all required tests pass and open rules resolved as explicitly named variants or blocked; no historical claim for synthetic cases. Recovery: fail closed on invariant breach; preserve prior checkpoint and failing fixture; new parameter/code version for correction.

### S05 – Reprodukálható futtatási keret / Reproducible simulation framework
Owner: Cseti design/code, Codi execution. Dependencies: S02 schema, S03 pilot, S04 tested modules. Inputs: segment, BTC and UCSN state/config versions.
- S05.01 Implement immutable run specification, scenario ID, seed (if stochastic), dataset manifest hash, Git commit, dependency lock, host measurements and prior checkpoint digest. / Reprodukálhatósági azonosítók.
- S05.02 Implement exact BTC control and separate aggregate fixed-flow / funded actor replay runners, no accidental state sharing. / Elkülönített futási módok.
- S05.03 Persist transactional checkpoints and append-only metrics, restore, restart, duplicate-run handling, canonical digest independent of storage format. / Mentés, újraindítás, állapothash.
- S05.04 Test fixed segment versus partitioned and restarted runs with same ordered events; identical exact state and metrics within defined rational/rounding policy. / Szakaszfüggetlenség.
- S05.05 Run resource stress tests (RSS, disk peak, I/O, runtime), stop at reserves; compare payout alternatives including optimized cumulative implementation vs simple reference. / Erőforrás- és skálázási teszt.
Outputs: runner, configs, checkpoints, logs, status and comparison reports. Gate: reproducibility, restore and interrupted-run tests pass; no hidden mint or transfer, no discarded event; all required scenario outputs preserved before raw deletion. Recovery: pause/abort safely and resume last committed event; never restart economic clocks at segment boundaries.

### S06 – Összehasonlító gazdasági kutatás / Economic comparison
Owner: Cseti research, Gábor reviews questions, Codi runs. Dependencies: S05 gate and validated segment. Inputs: historical replay, parameter matrix and independent synthetic/exogenous scenarios.
- S06.01 BTC vs UCSN same-input mechanical effects (aggregate mode); compare normalizations and raw/change-adjusted flow. / Azonos bemenetű mechanikai hatás.
- S06.02 Funded actor replay; compare mapping, fee-choice and funding policies; report skipped/reduced demand, not silently impute trades. / Fedezett tranzakciók és gazdasági különbségek.
- S06.03 Sweep section 6 parameters, initially one-variable sensitivity then selected factorial interactions. Keep scenario IDs and seeds. / Érzékenység és kombinációk.
- S06.04 Evaluate initial phase, slow/fast growth, flat/decline and recovery, block pauses, normal subsidy exhaustion with remaining activity steps, full original supply exhaustion and renewable-only operation. Beyond historical tip explicitly synthetic. / Gazdasági pályák és kifutás.
- S06.05 Measure common metrics, scenario-specific metrics and uncertainty; compare fixed-input effect with optional later behavioural agent simulation, without claiming history proves behaviour. / Mérőszámok és bizonytalanság.
- S06.06 At each completed segment, persist required results, checkpoint and replayable events; final aggregate only after pinned terminal block. / Szakaszonkénti eredmény, végső összesítés.
Outputs: per-scenario metrics, distributions, charts, sensitivity tables, coverage and limitations, reproducibility manifest. Gate: required variants and metrics complete, exact invariants pass, failed/unavailable scenarios explicitly listed, all retained outputs verified. Recovery: rerun failed scenario from its checkpoint; no cherry-picking or incomplete-run comparisons as final findings.

### S07 – Filozófiai értékelés és matematikai korrekció / Philosophical evaluation and correction
Owner: Gábor decision, Cseti analysis. Dependencies: full S03/S06 coverage for final findings; preliminary analyses clearly labelled. Inputs: verified results, M01–M10, first philosophical study and decision log.
- S07.01 Map measured findings to goals: sovereignty, ownership, voluntary participation, equal eligibility, value circulation, finite supply, maintenance and community benefit. / Filozófiai célokhoz kötött mérés.
- S07.02 Identify trade-offs and limits, including affordability/coverage and payout availability; distinguish evidence from extrapolation. / Eltérések és korlátok.
- S07.03 Propose changes with exact formula, rationale, alternative, affected modules and rerun scope; update only after explicit consensus. / Matematikai korrekció és döntési napló.
- S07.04 Re-run affected cases under new version, preserve prior results and comparison; prepare unified study HU/EN. / Verziózott újrafuttatás.
Outputs: evidence matrix, proposed decisions, revised study only after approval. Gate: each claim linked to measured evidence or marked assumption; no silent change of rules. Recovery: reject unsupported changes; repeat dependent sprints as necessary.

### S08 – Technológiai követelmények és kiválasztás / Technology requirements and selection
Owner: Cseti comparative research, Gábor choice, Codi benchmark. Dependencies: S07 accepted economic baseline. Inputs: final model requirements and measured state/computation.
- S08.01 Derive throughput, finality/time semantics, consensus, state storage, network and payout scaling requirements from model and benchmarks. / Mért technológiai követelmények.
- S08.02 Compare BTC-derived, other decentralized ledger and independent architecture options against deterministic accounting, autonomy, open verification, simplicity, scalability, maintenance and compatibility. / Technológiai alternatívák.
- S08.03 Compare direct vs deferred/cumulative payouts for economic equivalence, liquidity timing and implementation burden; distinguish simulation algorithm from consensus protocol. / Elszámolás technológiai vizsgálata.
- S08.04 Document trade-offs, evidence, selection recommendation and separate prototype acceptance tests. / Kiválasztás, prototípus külön szakasz.
Outputs: requirements traceability, comparison matrix, decision proposal, prototype scope. Gate: selected technology satisfies mandatory measured economic requirements or documents gaps; no automatic production deployment. Recovery: return to requirements or evaluate other candidates.

## 3. Adatszerződés v0.1 / Data contract v0.1 (proposed)

HU: Nyers bináris adat, pontos BTC főkönyv és becsült gazdasági esemény három külön réteg. A mezők nullértéke is információ: hiányzó adatot nem helyettesítünk nullával, kivéve ahol a szabály ténylegesen zérót ad. A nyersforrás elvesztése nem pótolható puszta összesítésekkel.
EN: Separate raw bytes, exact BTC ledger and estimated economic events. Missing values are null with a reason, not numerical zero unless rule implies zero. Aggregates alone cannot replace raw evidence.

Notation: hash32 = 32-byte identifier, canonical displayed hex when exported; integer satoshi = int64 where bounded, checked wider integer for accumulated flows/products. UCSN atoms: provisional 10^8 per unit for first tests, integer/rational exact calculations; precision and rounding are open protocol parameters. UTC epoch seconds; raw header time retained. Exact rational or scaled integer durations; explicit UTC logical-time policy. Schema version in every dataset. Binary IDs and scripts not replaced with truncated hashes. Dictionary compression may be used losslessly. Store transaction/block position to distinguish historically repeated txids. Input references remain consensus outpoints, with resolved creation identity additionally recorded.

| Dataset / Adatkészlet | Key / Kulcs | Required fields / Kötelező mezők |
|---|---|---|
| segment_manifest | segment_id | chain, first/last height and hashes, previous terminal hash, source URI/version/terms, retrieval UTC, file list/hash/bytes, code/schema versions, coverage, validation state |
| blocks | height | block_hash, prev_hash, version, merkle_root, timestamp_raw, median_time_past (derived with preceding 11 header times), bits, nonce, size, weight where derivable, transaction count, raw_ref, sha256 |
| transactions | height, tx_index | txid, wtxid, version, locktime, coinbase, segwit, size, weight, input_count, output_count, sums, fee nullable for coinbase |
| inputs | height, tx_index, vin | prev_txid, prev_vout, coinbase payload if applicable, sequence, scriptSig bytes, witness stack bytes, resolved creation height/tx index/value/script ID nullable for coinbase |
| outputs | height, tx_index, vout | txid, value_sat, scriptPubKey bytes or reversible dictionary ID, script type/address nullable, spendability category, creation time, coinbase flag |
| spend_events | spending height, tx_index, vin | resolved creation ID, prevout, amount, script ID, spend height/time |
| utxo_state | txid, vout (active) | creation identity, amount, script ID, coinbase/maturity flag or height, relevant time, checkpoint |
| btc_accounting | height | subsidy_limit_sat, actual_coinbase_sat, fee_sat, net_delta_sat, excluded/unspendable categories, UTXO_count/value, accumulated issuance fields, reference match |
| actor_mapping | mapping_version, script_id, effective interval | pseudonymous actor ID, method, confidence, evidence, time availability, unknown marker; never assert identity/person |
| estimated_transfers | estimation_version, event_id | source block/tx/output IDs, logical_time, sender/receiver IDs or unknown, value_sat, classification, confidence, change/internal estimate, allocation policy |
| exogenous_series | source/version, timestamp/interval, variable, region/unit | numeric value or null, observation vs estimate vs synthetic, coverage, conversion, provenance and publication availability time |
| ucsn_events | run_id, event_id | input IDs, type, logical_time, actor IDs, requested/executed atoms, fee rate/fee/U, reason, before/after state delta and pool IDs |
| checkpoints | run_id, segment_id, event cursor | block/tx cursor, tip hash, logical clock, prior digest, schema/config/code/data hashes, state object hashes, counts, inventory, restore report |
| metrics | run_id, period_type, period_id, metric_id | value, unit, numerator/denominator where applicable, coverage and scenario flags |
| validation | run_id, test_id, scope | expected/actual, pass/fail/unavailable, evidence paths, reference source, error and timestamp |

Exact ledger must retain original script/witness bytes or a verifiable reacquisition route for later consensus tests. No raw deletion if planned analyses require unavailable bytes. BTC data does not expose a person's wallet identity, donation intent, fee preference or food price. Use labelled scenarios; no fabricated historical inputs. / A cím nem személy; a nem megfigyelhető UCSN-jellemzők feltételezések.

### 3.1 Economic clock and event order / Gazdasági idő és eseménysorrend
Primary canonical BTC order: (height, tx_index, vin/vout index); never sort spending history by timestamp. Proposed simulation logical clock t(h)=max(t(h-1), raw header timestamp(h)); compare with monotonic median-time-past-derived clock as sensitivity. Anchor 30-day cycles at genesis logical time; durations 30*86400 and 365*86400 seconds, half-open intervals. Block-count cycle index floor(h/210000), independent of 30-day periods. Checkpoints retain clock history and partial cycles. Proposed ordering at boundary: close all elapsed time cycles before processing new block; snapshot pre-block eligibility for released reward variant, normal issuance/renewable/active allocations and transaction effects in explicit order; test alternate post-transaction snapshot if needed. No within-block fabricated timestamps. Do not spend newly earned coinbase-like reward until configured maturity rule; preserve BTC's actual maturity separately. These are replay assumptions, not UCSN protocol consensus. / Kanonikus blokksorrend, monoton kísérleti óra, külön idő- és blokkszámciklusok; határponti sorrend és jogosultsági pillanat külön tesztváltozat.

### 3.2 Persistence / Megőrzés
Suggested formats: raw .bin plus JSON manifests; pilot SQLite or equivalent transactional store; partitioned compressed Parquet and DuckDB for large event/metric queries; persistent indexed key-value or relational state store chosen after benchmark. Logical schema independent of physical backend. Keep live plus previous validated checkpoint, versioned event history for all planned reruns, complete references and config. Store state: BTC UTXOs; UCSN balances per actor and pending claims, 365-day reference event queues, first credit/time-window origin, last owner activity, exclusion deadline, food observations and last index, J_n and W_j including partial cycles, renewable tranche release/claim/split, activity step queue, miner/community pending amounts, rounding residues, payout schedule/index, maturity if used, five pools, last processed event and seed state. / Minden függő állapot megőrzése; szakaszhatár nem reset.

## 4. Replay modes and accounting / Futtatási módok

R0 BTC EXACT: real ledger, integer satoshis, independent control verification.
R1 UCSN FIXED-FLOW: observed/estimated economic volume exogenous; calculate fees, aggregate issuance, release and community/miner allocation; not a feasible actor ledger and not a proof of supply/balance invariants across individual trades. Do not invent balances to fund fixed demand. Report aggregate quantities and explicitly label availability limits.
R2 UCSN FUNDED: versioned actor mapping, explicit initial conditions (genesis/no pre-funded hidden units), coinbase beneficiary mapping and explicit amount normalization. Apply actual UCSN funding; if insufficient, default pilot variant skips whole transfer and records unmet requested amount; alternatives proportional resizing or deferred demand separately, with actual executed flows driving fees/activation. Never permit negative balances or hidden issuance. Multi-input/multi-output allocation requires explicit mapping rule; ambiguous actor ownership remains unresolved or separate labelled variant.
R3 SYNTHETIC/BEHAVIOURAL: exogenous growth or agent behaviour, future time after pinned tip, costs/prices/food/donation assumptions. Separate scenario namespace, no claim of historical fact.
HU: Az R1 mechanikai összehasonlítás, R2 tényleges fedezettség, R3 feltételezett gazdasági pálya. A BTC és UCSN közötti értékarány nem adottság. Vizsgálandó azonos névleges egység és relatív készletarányra normalizált forgalom; BTC ár csak referencia, UCSN ár külön feltételezés. Az átlagolt vagy százalékos mutatók csak azonos definíció és lefedettség mellett hasonlíthatók.

UCSN exact invariant in R2/R3 funded modes: S_max = S_B + S_A + S_F + S_R + S_P, all disjoint and nonnegative. Community claims are liabilities backed by S_P, not additional supply. Internal allocations transfer existing atoms; M06 recycling never increments original issuance. Any separate U accounting must identify destination and remain conserved. At event commit assert sum and every nonnegative amount; integer allocations conserve all residues. R1 tests exact aggregate allocation identities, but does not claim full funded ledger conservation.

## 5. M01–M10 module and acceptance test matrix / Modulok és tesztek

| Module | Required baseline / Kiinduló szabály | Required fixtures / Kötelező tesztesetek |
|---|---|---|
| M01 | J=T*r; K=T(1+r)+U; recipient gets T; fee choice unrestricted; U=0 alternative, protocol payout free | 10000 at 0.25% and 0.5%; raised fee no bonus; insufficient funds; multi-output; exact rounding; U destination |
| M02 | 1–365 day reference; incoming economic receipts first, else outgoing including current; exclude community credits and fees | first outgoing gives F=T,N=1; window expiry; incoming resumes priority; distinct mining/remint/community income classes |
| M03 | D=(T_k/F)*N days, fractional, add remaining exclusion | 10% of annual reference=36.5 days; first outgoing=1 day; repeated discount accumulates remaining only; no retroactive revocation |
| M04 | one voluntary equal-weight report/cycle, median ±50% filter, average, next-cycle reference; previous valid reference if no new reports | duplicates count separately; 645/73 example; empty/all-filtered edge; no initial fabricated index; count exposed |
| M05 | owner activity age <30 days AND exclusion=0; no minimum balance or confiscation | boundary exactly 30 days, reactivation, zero balance not exclusion, automatic community credit not owner activity |
| M06 | collect J_n; strict growth vs previous; first/equal/decline all miners; next-cycle time-based availability, block-triggered actual remint | previous 4000/current 5000 → next 2500/2500 or 1650/3350; equal 5000 all miners; no block pause accrues; catch-up preserves original split; no eligible users; payout A/B/C, residue |
| M07 | normal half each 210000 blocks; 21M/9M or 24M/6M within 30M initial | 50 then 25 baseline; 24M normal initial 24M/420000; exact height boundaries, integer rounding and final residue |
| M08 | finite normalized increasing activity steps ratio 1.33, m variable; strict W_j>W_(j-1), first possible release cycle 3 | normalized sum=activity pool; first/second no issuance; success/equal/decline; growing fee not necessarily growing volume; exact per-step total |
| M09 | failed activation shifts entire queue, no double activation during normal phase; after normal depletion distinct miner/community steps | delayed A1,A2; two failed cycles; after normal depletion with 0/1/2+ remaining steps; last successful step community priority; no double issue |
| M10 | B*P>=C_H necessary not sufficient, V_min=C_H/(r_eff*p_eff*P) under full remint and positive inputs | zero volume/price/fee handling; partial remint; success 50/33% vs failure 100%; external costs and purchase-power assumptions |

Cross-module tests / Keresztmodul: exact conservation after every funded event; stock continuity across checkpoints; eligibility changes inside payout period; 30-day and 210000-block boundaries coincide/differ; long block gap across multiple time cycles; no future information in time-dependent mapping; simultaneous transfers; no eligible participant; zero transaction volume; normal/full depletion; one-run vs segmented/resumed equality. Expected outcomes recorded before execution; report failures rather than adjust accepted rules to fit data.

## 6. Scenario plan and measurements / Forgatókönyvek és mérőszámok

Minimum baseline candidate (not final consensus): total 30M UCSN, 21M/9M, normal halving every 210000, activity q=1.33 and m=8, constant 0.5%, U=0 research variant, renewable split 50/50 on growth, 100/0 otherwise; 30-day payout offset A as initial availability model. Fee choice and eligibility assumptions explicit; compare 0.25%/mixed/raised and independent U variants.

| Dimension | Required test values / Vizsgálati értékek |
|---|---|
| Original stock | 30M: 21M/9M and 24M/6M |
| Activity steps | q=1.33; m=4,8,12 candidate sweep, optional q=1.30 and 2.00 sensitivity clearly noncanonical |
| Fees | 0.25%, 0.5%, raised rate (e.g. 1% test), mixed shares 0/25/50/75/100% discounted by volume; dynamic rule TBD |
| Maintenance fee | U=0 vs explicitly parameterized U, preserve destination |
| Renewable split | 50/50, 33/67; failure/first always 100/0 |
| Settlement | A offset 30 days, B per-block, C cumulative claim; same entitlement vs actual available balance |
| Actor/volume | raw outputs upper-bound comparison, change-adjusted and alternative clustering; nominal and stock-normalized amounts |
| Funding | whole skip primary proposed, resized/deferred sensitivity; unmet value tracked |
| Time | clamped header vs monotonic MTP; eligibility order variants if unresolved |
| External | missing/observed reference/synthetic price, cost, food and participation; never present estimates as history |
| Economy | historical segments, 10-year views where covered; growth, flat, decline, recovery, normal depletion, renewable-only future, block pauses |

Stage A: R0 plus R1 pilot, exact common input audit. Stage B: one-variable sensitivity around baseline, then R2 baseline and paired alternatives. Stage C: selected combinations of stock × split × fee mode × settlement and sensitivity across actor/volume normalization. Full factorial only if measured resource feasible; publish coverage manifest and unrun combinations. Stage D: long horizon R3 and agent-based work after historical control. No cherry-picking. T01 is infrastructure/parser pilot, not economic evidence: early blocks have little transfer activity; later representative segments needed.

Metric definitions / Mérőszámok:
- Stock: each of five UCSN pools, total originally issued, circulating/available separately, BTC theoretical/actual/UTXO values; original issuance excludes recycling.
- Flow: sum of recipient economic amounts over period (not gross change-inclusive ledger unless labelled); requested vs executed, tx count, effective fee rate=sum(J)/sum(T); absent/zero denominators null; recycling volume separately.
- Velocity: period executed economic transfer value / time-weighted average circulating stock; report period length, alternate denominator sensitivity. Compare same units and periods only.
- Participation: active/eligible mapped actors, exclusions and duration, pending vs paid claims, coverage of mapping; count addresses/scripts separately; no inference of human population.
- Distribution: miner vs community earnings (origin separated), per-eligible income and quantiles, median/mean, top 1/10% share and Gini among explicit population (nonnegative balances; zero/empty denominator null); compare multiple actor definitions.
- Activity: J_n, W_j, growth flags, next-step ID, missed cycles, actual vs theoretical issuance and dates/heights of depletion; partial cycles marked incomplete.
- Maintenance: actual miner revenue by source, assumed price/cost, B*P/C_H and V_min where defined, fraction of periods meeting necessary condition; cannot prove network security or future price.
- Purchasing power: M04 index, contribution count and source; community benefit in food-equivalent units only when index exists; distinguish assumed from observed.
- Performance: raw/derived/retained/checkpoint bytes, filesystem and SSD/HDD peak usage, I/O, blocks and tx/s, runtime and peak RSS, restart and payout cost. Record hardware and dependency versions.

## 7. Checkpoint, resource and deletion protocol / Állapotmentés és tárhely

Use SIM-013 v0.2 resource limits: minimum HDD 50 GB, SSD 75 GB free; initial ordinary raw segment target up to 100 GB, planning ceiling 240 GB only measured safe; T01 cap 1 GB. Actual per-segment cap derived from current free space minus reserve minus projected incremental persistent/temporary/checkpoint/index overhead on each drive; if <=0, PAUSE. Account for file-system allocation overhead (many small files), WAL and temporary copies. No guaranteed completion on existing disks. CPU/I/O first, GPU not required for deterministic ledger; memory cap chosen after actual RSS pilot, stream/partition rather than load entire history. Keep competing workloads untouched.

Commit protocol: stage candidate state and data; verify counts/checksums and atomic completion marker; publish new checkpoint only after invariants pass. Preserve previous valid state. Canonical state digest must serialize sorted keys and exact types, normalized timestamps and rational values; exclude nondeterministic wall-clock/log fields. Version digest algorithm. A file checksum alone is not state equivalence. Cross-check uninterrupted vs split/restored same-input run. Back up irreplaceable data and manifests independently; verify restore before reclamation. / Determinisztikus állapothash és tranzakciós mentés, előző állapot megőrzése.

Deletion gate D01–D08:
D01 source and raw manifest verified; D02 S02 exact data contract and retention verified; D03 S03 control valid for segment; D04 required S04/S05 tests and S06 runs passed; D05 all scenario checkpoints and metrics present; D06 restore/replay from retained data passed; D07 raw reacquisition and backup evidence recorded; D08 specific file list, sizes, user approval and local Codi deletion log. All mandatory, fail closed. No auto-delete, no hand deletion of active Bitcoin Core files. T01 raw stays untouched during P00 and pilot development.

## 8. Execution and status contract / Futtatási és állapotfelület

Proposed local paths: project/simulations/ (versioned code/docs); raw/<segment> (locally written, MCP read-only); derived/<schema>/<segment> (durable tables); SSD active state/scratch below approved root; results/<run_id>/ (manifest, status, metrics, validation, checkpoint references); status/ host/jobs read only. Never commit large data or local credentials/paths containing secrets. GitHub stores source, schemas, configs, test fixtures small enough, manifests and aggregate results; Windows mirror same version.

Run manifest: run_id, sprint/task, scenario_id, mode, segment bounds, previous checkpoint, source/data hash, schema version, code commit, dependency versions, parameter values and status of each assumption, seed, start/end UTC, output hashes, coverage. Status: stage, state, processed/expected records, last committed cursor/hash, retries, peak disk/RSS, elapsed, error code/message. Logs append or immutable; publish final validated result only after tests. Operator commands reviewed per sprint; no MCP runtime authority change. / Verziózott futásleírás, mérhető állapot és eredmény.

## 9. Open decisions / Nyitott döntések

| ID | Decision / Kérdés | Status / Resolution |
|---|---|---|
| O01 | Full historical terminal height/hash, production raw source, terms, independent reference | OPEN before production T05; pilot source selected only for T01 |
| O02 | Physical storage backend, compression/partition size, backup destination and retained growth | BENCHMARK after T01/T03-M; no deletion until restore and capacity evidence |
| O03 | Actor mapping, change handling, event allocation, normalization, causality | PROPOSED variants before R2 |
| O04 | UCSN atomic units/rounding, time resolution, same-event order, reward maturity | PROPOSED test policies; protocol decision later |
| O05 | M01 dynamic rate and U routing; fee-choice distribution | Dynamic formula OPEN; constant variants executable; do not silently select |
| O06 | M02 reminted mining income classification, M05 owner event and initial eligibility | OPEN; explicit variants |
| O07 | M04 empty-filter case, missing external data | Last valid index candidate; null until first valid; not final consensus |
| O08 | M06 no eligible actor, backlog eligibility timing, remainder ownership and A/B/C implementation | OPEN; explicit pool retention variant, no forced allocation; benchmark |
| O09 | M07 normal rounding/exhaustion, M08 step count, M09 exact cycle alignment | OPEN; deterministic parameter variants and exact residual conservation |
| O10 | M10 cost/price assumptions, donation roles and behaviour, external references | Separate labelled scenarios; no historical identity claim |
| O11 | Required final scenario combinations and measured calendar schedule | Review after benchmarks; publish tested/unrun matrix |

## 10. Current state and next actionable work / Jelenlegi állapot és következő feladat

Observed T01 status 2026-12-08 11:06:42 UTC: RUNNING, 137/1000 verified headers, last height 136, no error/retry, 29559 raw bytes, 116974 directory bytes (logical), terminal hash 0000000008e647742775a230787d66fdf92c46a48c896bfbc85cdc8acc67e87d. This is acquisition-only evidence, not consensus validation or a guarantee of current progress.

Next implementation order: S02.01–S02.03 streaming T01 parser and UTXO/fee test fixtures; schema definitions and pilot status/results. Develop against immutable sample fixtures and completed manifest pairs, not partially written data. Run complete T01 parser only when collector marks complete; then independent S03 pilot validation. S04 synthetic tests can be designed concurrently. T02 acquisition may start only under approved task, with T01 source and coverage reviewed; no deletion. P00 review remains required before production and raw reclamation. S01–S06 execute per segment, S07–S08 final after full coverage.

HU: A specifikáció mind a nyolc sprint feladatait, függőségeit, felelőseit, bemeneteit/kimeneteit, tesztjeit, lezárását és hibakezelését meghatározza. A konkrét sémakódok, futtatók, független referenciák és teszteredmények még nem készültek el; a nyitott döntések külön vizsgálhatók. Ez nem igazolt szimulációs eredmény és nem új gazdasági konszenzus.
EN: Specifies tasks, dependencies, owners, inputs/outputs, tests, gates and recovery for all eight sprints. Concrete schemas, runners, independent references and test evidence remain implementation work; open decisions remain explicit. This is not a validated simulation result or new economic consensus.
