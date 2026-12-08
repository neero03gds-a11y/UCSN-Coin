# SIM-013 – Szimulációs kutatási program / Simulation research programme

Dátum / Date: 2026-12-08 · v0.1 · PROPOSED — tervezési kiegészítés / planning supplement.
Alap / Basis: [SIM-013 HU](2026-12-07_SIM-013_torteneti_visszajatszas.md), [SIM-013 EN](2026-12-07_SIM-013_historical_replay.md), M01–M10 v0.1. Nem módosítja az elfogadott gazdasági szabályokat. / Does not amend accepted economic rules.

## Kutatási cél / Research objective
A BTC genezistől rögzített záróblokkig rekonstruált története legyen a validált kontroll; az UCSN mechanizmusait azonos bemeneteken, majd külön viselkedési forgatókönyveken vizsgáljuk. Nem árfolyam-előrejelzés; rendeltetésszerű gazdasági működés. / Reconstruct BTC history from genesis to a fixed terminal block as the validated control; examine UCSN mechanisms on identical inputs and subsequently separate behavioural scenarios. Not a price forecast; focus on intended economic operation.

## Roadmap — nyolc sprint / eight sprints
| ID | Feladat / Scope | Lezárási kapu / Exit gate |
|---|---|---|
| S01 | Adatgyűjtés és infrastruktúra / Acquisition and infrastructure | Verziózott források, séma, blokkmagasság/hash, ellenőrzőösszeg, lefedettség, folytatható gyűjtés / Versioned sources, schema, height/hash, checksums, coverage, resumability |
| S02 | Feldolgozás és rekonstrukció / Processing and reconstruction | Blokk-, tranzakció-, UTXO-, díj- és időrend-egyezés; becslések és hiányok jelölve / Reconciled block, transaction, UTXO, fee and event order; labelled estimates and gaps |
| S03 | BTC kontroll / BTC control | Kibocsátás, coinbase, díjak, UTXO és készlet független validációja / Independent validation of issuance, coinbase, fees, UTXO and supply |
| S04 | M01–M10 motor / Engine | S03 validáció után; moduláris szabályok, egységtesztek, készletmegmaradás, ciklusok, jogosultság és kerekítés / After S03 validation; modular rules, unit tests, conservation, cycles, eligibility and rounding |
| S05 | Közös szimulációs keret / Shared simulation framework | Adatverzió, konfiguráció, commit, seed, napló; kényszerített forgalmi és egyenlegalapú futások külön / Data version, configuration, commit, seed, logs; separate fixed-flow and balance-constrained runs |
| S06 | Gazdasági összehasonlítás / Economic comparison | Paramétersöprés, érzékenység, normál és teljes kifutás, mérőszámok és bizonytalanság / Parameter sweeps, sensitivity, normal and full depletion, metrics and uncertainty |
| S07 | Filozófiai értékelés és korrekció / Philosophical evaluation and correction | Eltérések, korrekciós javaslatok; új konszenzus csak külön elfogadással / Discrepancies, proposed corrections; new consensus only by separate approval |
| S08 | Technológiai követelmények és kiválasztás / Technology requirements and selection | Összehasonlított alternatívák, kompatibilitás; prototípus külön szakasz / Compared alternatives, compatibility; prototype in separate phase |

## Sprint-specifikáció / Sprint specification
Minden sprint részletes kidolgozása az adatgyűjtés előtt javasolt, hogy a későbbi adatigények már S01-ben szerepeljenek. / Detail all eight sprints before acquisition so downstream data requirements are captured in S01.

Kötelező tartalom / Required content: cél/objective; feladatbontás és sorrend/task breakdown and order; infrastruktúra/infrastructure; bemenet és kimenet/inputs and outputs; felelősök és jogosultságok/owners and permissions; függőségek/dependencies; tesztelés és validáció/testing and validation; hibakezelés és helyreállítás/error handling and recovery; dokumentáció és naplózás/documentation and logging; mérhető elfogadási kritériumok/measurable acceptance criteria; lezárási és továbblépési feltételek/exit and transition gates.

Javasolt sprintenkénti fájlstruktúra / Proposed per-sprint files: SPRINT.md, TASKS.md, REQUIREMENTS.md, VALIDATION.md, STATUS.md, RESULTS.md. A jelen roadmap nem teljes lefedettségű sprint-specifikáció. / This roadmap is not a complete sprint specification.

## S01 – Indulási terv / Startup plan
- Windows: HDD raw, SSD aktív feldolgozás; GitHub: kód, sémák, konfigurációk, dokumentáció és kis összesítések; nagy állományok Git-en kívül. / HDD raw, SSD active processing; GitHub code, schemas, configs, docs and small summaries; large data outside Git.
- Javasolt formátumok / Proposed formats: Bitcoin Core BIN, partitioned compressed Parquet, DuckDB, persistent key-value UTXO store, JSON manifests/configs, Markdown. Egész számú satoshi elszámolás / Integer satoshi accounting.
- Elsődleges adatforrás-javaslat: nem prunolt Bitcoin Core; pilot forrását, licencét és ellenőrzését külön rögzíteni kell. / Primary proposed source: unpruned Bitcoin Core; document pilot source, licence and verification separately.
- A gyűjtés megszakítás után folytatható legyen; rögzített záróblokk, hash, ellenőrzőösszegek és napló. / Resumable acquisition with fixed end block, hash, checksums and logs.

| Teszt / Test | Blokkmagasság / Height | Cél / Goal |
|---|---|---|
| T01 | 0–999 | Adatgyűjtő / Collector |
| T02 | 0–9 999 | Adatszerkezet / Schema |
| T03 | 0–99 999 | Teljesítmény, RAM, tárhely / Performance, RAM, storage |
| T04 | 0–209 999 | Első teljes felezési ciklus / First full halving cycle |
| T05 | 0–fixed end | Teljes történeti vizsgálat / Full historical study |

A korai blokkok nem reprezentálják a modern tranzakciós terhelést: a teljes kapacitásbecsléshez későbbi, nagy terhelésű minták is szükségesek. / Early blocks do not represent modern transaction loads: later high-load samples are also required for capacity estimates.

## Munkakörnyezet / Environment
2026-12-08 ellenőrzés / check: tunnel ready, client ready, control plane connected, stale=false, non-admin. 12 logical CPUs, ~17.07 GB RAM, RTX 3050 6 GiB. HDD ~499.78 GB free; SSD ~259.54 GB free; total ~759.32 GB free. SIM-013 reference raw chain ~788.22 GB (2026-12-06), full research estimate 1.2–2.3 TB excluding backup and additional temporary space; 4 TB recommended. A teljes archívum jelenleg nem fér el; pilot lehetséges. / Full archive does not currently fit; pilot is possible.

MCP roots: project/, workspace/, raw/ (read-only), derived/, results/, status/, ssd/. MCP scoped file access only, no execution. A nyersadatok helyi gyűjtővel kerülnek a raw területre. / Local collector writes raw data. Local project mirror: D:\UCSN\project.

## Munkamegosztás / Responsibilities (proposed)
Gábor: kutatási irány, gazdasági döntések / research direction and economic approval.
Cseti: adatgyűjtő és matematikai motor tervezése/kódja, elemzés és GitHub dokumentáció / collector and engine design/code, analysis and GitHub documentation.
Codi: helyi futtatás és környezet / local execution and environment.

Indulási ellenőrzések / Startup checks: Python and virtual environment; Parquet/DuckDB/UTXO dependencies; local Git sync without overwriting local changes; resumable collector; first pilot; job status and results in MCP-visible folders.

## Gazdasági vizsgálatok / Economic experiments
M01–M10 aktuális v0.1 szerint / per current v0.1: 70/30 and 80/20 supply ratios, 1.33 activity multiplier and step counts, 0.25% and 0.5% fees and explicitly parameterised dynamic alternatives, 50/50 and 33/67 renewable levy allocation, separate operating fee versus U=0. Distinguish 30-day renewable levy cycles from 210,000-block issuance cycles. Track conservation, velocity, distribution, miner revenue, community income, activation delays, maintenance coverage and unfulfilled transactions. BTC addresses are not people; donations, identity and behaviour require labelled assumptions. Post-depletion is extrapolation, not historical observation.

## Állapot / Status
Windows tunnel and directory access verified; repository documentation exists; runnable simulation and validated results not yet established. No collection or simulation launched by this documentation change. Storage and execution limitations remain. All implementation choices above are proposals unless already accepted in canonical sources. Next: detailed S01–S08 sprint specifications and S01 pilot after approval.
