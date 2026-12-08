# SIM-013 – Szimulációs kutatási program / Simulation research programme

Dátum / Date: 2026-12-08 · v0.2 · Szakaszos végrehajtás elfogadva; részletes paraméterek PROPOSED / Segmented execution approved; detailed parameters PROPOSED.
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
2026-12-08 ellenőrzés / check: tunnel ready, client ready, control plane connected, stale=false, non-admin. 12 logical CPUs, ~17.07 GB RAM, RTX 3050 6 GiB. HDD ~499.78 GB free; SSD ~259.54 GB free; total ~759.32 GB free. SIM-013 reference raw chain ~788.22 GB (2026-12-06), full research estimate 1.2–2.3 TB excluding backup and additional temporary space; 4 TB recommended. A teljes egyidejű archívum nem fér el; a v0.2 szakaszos feldolgozási terv az alábbi kiegészítésben elsőbbséget élvez. / Full simultaneous archive does not fit; the v0.2 segmented plan below takes precedence.

MCP roots: project/, workspace/, raw/ (read-only), derived/, results/, status/, ssd/. MCP scoped file access only, no execution. A nyersadatok helyi gyűjtővel kerülnek a raw területre. / Local collector writes raw data. Local project mirror: D:\UCSN\project.

## Munkamegosztás / Responsibilities (proposed)
Gábor: kutatási irány, gazdasági döntések / research direction and economic approval.
Cseti: adatgyűjtő és matematikai motor tervezése/kódja, elemzés és GitHub dokumentáció / collector and engine design/code, analysis and GitHub documentation.
Codi: helyi futtatás és környezet / local execution and environment.

Indulási ellenőrzések / Startup checks: Python and virtual environment; Parquet/DuckDB/UTXO dependencies; local Git sync without overwriting local changes; resumable collector; first pilot; job status and results in MCP-visible folders.

## Gazdasági vizsgálatok / Economic experiments
M01–M10 aktuális v0.1 szerint / per current v0.1: 70/30 and 80/20 supply ratios, 1.33 activity multiplier and step counts, 0.25% and 0.5% fees and explicitly parameterised dynamic alternatives, 50/50 and 33/67 renewable levy allocation, separate operating fee versus U=0. Distinguish 30-day renewable levy cycles from 210,000-block issuance cycles. Track conservation, velocity, distribution, miner revenue, community income, activation delays, maintenance coverage and unfulfilled transactions. BTC addresses are not people; donations, identity and behaviour require labelled assumptions. Post-depletion is extrapolation, not historical observation.

## Állapot / Status
Windows tunnel and directory access verified; repository documentation exists; runnable simulation and validated results not yet established. No collection or simulation launched by this documentation change. Storage and execution limitations remain. All implementation choices above are proposals unless already accepted in canonical sources. See v0.2 below for the approved segmented direction and updated startup plan.

## SIM-013 v0.2 – Szakaszos, állapotfolytonos végrehajtás / Segmented, state-continuous execution

**2026-12-08 — felhasználó által jóváhagyott kutatási irány / user-approved research direction.** A teljes BTC-történelem lefedettsége változatlan. Az egyidejű, teljes helyi nyersarchívum követelménye helyett egymást követő, tárhelyhez méretezett szakaszokat töltünk le, dolgozunk fel, validálunk és szimulálunk. Sikeres mentés, visszaállítási teszt és konkrét törlési jóváhagyás után az újra beszerezhető nyersadatok helye újrafelhasználható. Ez a végrehajtási mód felülírja a 2026-12-07-i SIM-013 archívum-megőrzési javaslatát; a gazdasági szabályokat és S01–S08 céljait nem módosítja. / Full BTC historical coverage remains unchanged. Replace the simultaneous full local raw archive with consecutive storage-bounded segments; acquire, process, validate and simulate each, then reuse storage of reacquirable raw data only after verified preservation, recovery test and specific deletion approval. Supersedes the archive-retention proposal in SIM-013 dated 2026-12-07; economic rules and S01–S08 objectives remain unchanged.

### A. Kapacitás és megállási határok / Capacity and stop thresholds

Friss MCP mérés / Fresh MCP measurement: 2026-12-08 10:40:38 UTC (11:40:38 CET); stale=false; tunnel ready; non-admin; 12 logical CPUs; RAM total 17.07 GB, available ~6.55 GB at measurement; RTX 3050 6 GiB. Free: HDD 499.776 GB, SSD 255.546 GB, combined 755.322 GB (decimal GB). Raw/derived/results/SSD listings contain smoke-test artifacts, not a historical archive.

| Tároló / Volume | Felhasználás / Use | Induló keret / Initial budget (GB) |
|---|---|---:|
| HDD | Aktuális nyersadatok / Active raw data | 240 |
| HDD | Tömörített eseménysor, tartós feldolgozott adat / Durable compressed event data | 100 |
| HDD | Eredmények, checkpointok és mentések / Results, checkpoints and backups | 100 |
| HDD | Szabad tartalék a mérés alapján / Remaining free reserve at measurement | 59.78 |
| SSD | Aktív UTXO, adatbázisok, modellállapotok / Active state and databases | 100 |
| SSD | Feldolgozási ideiglenes fájlok, tranzakciós naplók / Scratch and journals | 80 |
| SSD | Szabad tartalék a mérés alapján / Remaining free reserve at measurement | 75.55 |

Kezdeti működési korlát: egyszerre csak egy szakasz, a normál gyűjtési cél kezdetben legfeljebb 100 GB nyersadat, a 240 GB csak felső tervezési keret. Minimum szabad kapacitás: HDD 50 GB, SSD 75 GB, minden írás előtt és futás közben; számolni kell forrásoldali indexekkel, láncállapottal, átmeneti másolatokkal, WAL-lal, tömörítéssel, checkpoint duplikációval és egyéb lemezhasználattal. A keretek nem lemezpartíciók; a 100/80/240 GB nem garantált rendelkezésre álló kapacitás. A mért növekedés alapján csökkenthető vagy módosítható. / Initially one segment at a time; ordinary target at most 100 GB raw, 240 GB is a planning ceiling only. Keep at least 50 GB HDD and 75 GB SSD free before and during writes. Account for source indexes, chainstate, temporary copies, WAL, compression, checkpoint duplication and competing disk usage. Budgets are not partitions or guarantees; adjust based on measured growth.

Minden szakasz előtt a következő feltételeknek kell teljesülniük:
- HDD: becsült új nyers + új tartós adat + új checkpoint/mentés + HDD ideiglenes állomány <= aktuális HDD szabad - 50 GB.
- SSD: becsült új aktív állapot + SSD ideiglenes állomány + további helyi költség <= aktuális SSD szabad - 75 GB.
- A tényleges írást blokkonként ellenőrizzük; ha a következő írás túllépné a tartalékot, lezárjuk a szakaszt vagy biztonságosan szüneteltetjük. Nem szabad automatikusan törölni a helyhiány miatt.
- Before each segment, projected incremental HDD writes must fit current HDD free minus 50 GB, and projected incremental SSD writes must fit current SSD free minus 75 GB. Include all coexisting data and overhead; monitor actual writes. Close the segment or safely pause before crossing the threshold. No automatic deletion due to low space.

### B. Indulási ütemterv / Startup schedule (milestone-based, no unmeasured runtime estimates)

| Mérföldkő / Milestone | Blokkmagasság / Heights (inclusive) | Kezdeti nyersadatkeret / Initial raw limit per batch | Eredmény és kapu / Output and gate |
|---|---|---:|---|
| P00 | N/A | 0 GB | S01–S08 részletes adatigény és törlési kapuk; séma, forrás, licence, záróblokk és hash, Python/függőségek, mérőnapló, checkpoint és folytatás tesztje / Detailed downstream data contract and deletion gates; schema, source, licence, terminal block/hash, Python/dependencies, resource logging, checkpoint/resume test |
| T01 | 0–999 | 1 GB | Genezis, folytonos blokksorrend, hash, validálható nyers minta, manifest / Genesis, contiguous order, hashes, verifiable raw sample, manifest |
| T02 | 1 000–9 999 | 2 GB | T01 állapotából folytatás, tranzakció/UTXO/díj, megszakítás és helyreállítás / Continue from T01 state, tx/UTXO/fees, interrupt and recover |
| T03 | 10 000–99 999 | 10 GB | T01–T03 kumulatív kontroll, memória/CPU/I/O és bájt/tranzakció mérés / Cumulative control, RAM/CPU/I/O and bytes per transaction |
| T03-M | A forrásból kiválasztott későbbi, nagy terhelésű kis minták / Selected later high-load samples | 5 GB | Csak formátum és terhelésbenchmark; teljes gazdasági kontroll csak igazolt nyitó UTXO-val vagy folytonos előzménnyel / Format and load benchmark only; full economic control requires verified opening UTXO or contiguous history |
| T04 | 100 000–209 999 | 25 GB | Első teljes 210 000 blokkos ciklus, BTC kontroll, M01–M10 tesztek, UCSN pilot és újrafuttathatóság / First full issuance cycle, BTC control, M01–M10 tests, UCSN pilot and replayability |
| T05-A | 210 000-től folytonosan / From 210,000 onward | 20 GB | Első éles szakaszok, visszaállítási és törlési kapu igazolása / First production segments, verify restore and deletion gates |
| T05-B | Következő magasságoktól / Subsequent heights | 50 GB, then 100 GB if measured safe | Fokozatos méretnövelés csak mért adatnövekedés és szabad hely alapján / Scale only from measured retention growth and free space |
| T05-C | Rögzített záróblokkig / Through fixed terminal block | Dynamic; <=240 GB only if justified | Teljes történeti lefedettség, záróvalidáció és összehasonlító értékelés / Full historical coverage, final validation and comparative evaluation |

A T01–T04 magasságok kumulatívan megfelelnek a v0.1 teszttervnek, de az előző állományokat nem töltjük le ismét. A keretek nyersadat-felső korlátok, nem tényleges adatméret-becslések. Ha valamelyik határ hamarabb elérhető, al-szakaszokra bontunk, a blokkok sorrendjét megőrizve. T01–T04 és a modern benchmark eredményeiből mérjük az átviteli/feldolgozási sebességet, csúcsmemóriát, lemez csúcsfoglalását, tömörítési arányt, UTXO és megtartott eseménysor növekedését, futási időt; csak ezek után számítható naptári ütemezés. / T01–T04 preserve cumulative v0.1 coverage without redownloading prior batches. Limits are caps, not forecasts of actual size. Subdivide on reaching a cap and maintain order. Measure transfer/processing throughput, peak RAM/disk, compression, state and retained-event growth, elapsed time; calendar scheduling follows measured pilot performance.

### C. Szakaszfeldolgozás és megőrzés / Segment processing and preservation

1. Rögzített chain ID, cél záróblokk és hash, szakasz kezdő/záró magasság/hash; forrás, licenc, formátum- és kódverzió, checksum. / Pin chain, end block/hash, segment bounds/hashes, source, licence, schema/code version and checksums.
2. Letöltés, teljességi ellenőrzés, blokksorrend; szakaszos normalizálás; idempotens újraindítás; a következő szakasz csak az előző lezárt állapotából. / Download, integrity and order checks, normalize, idempotent restart, continue only from committed predecessor state.
3. BTC kontroll: eredeti outpoint, input-output, fee, actual coinbase, subsidy, spendability, UTXO and supply reconciliation; független referencia; eltérés megállítja a továbblépést. / Independently reconcile these BTC invariants; discrepancies stop progress.
4. UCSN: a validált BTC pilot után a szükséges M01–M10 motor és S05 futtató elkészítése és tesztelése, majd szakaszonként a rögzített S06 forgatókönyvek futtatása. Fix forgalom és fedezetkorlátos replay külön. / Build and test the required engine and runner after validated BTC pilot, then execute defined scenarios per segment; distinguish fixed-flow and balance-constrained runs.
5. Tartós mentés: tömörített, eseményszintű, verziózott adat, script/azonosító és outpoint leképezések, gazdasági forgalom becslései és forrásai; BTC UTXO; minden UCSN forgatókönyv egyenlege, 365 napos időablakhoz szükséges események, jogosultság/kizárás, függő kifizetések, 30 napos és 210 000 blokkos ciklusállapot, külön készletek, maradványok és elszámolási időpontok; konfiguráció, commit, seed, napló, eredmények, ellenőrzőösszegek. / Persist versioned event-level records, scripts/identifier/outpoint mappings, estimates and provenance, BTC UTXO, all UCSN scenario balances, rolling 365-day event history, eligibility/exclusions, pending payouts, both cycle clocks, separate pools, rounding residue and settlement schedules; configs, commits, seeds, logs, metrics and hashes.
6. Visszaállítási próba: checkpoint + eseménysor alapján determinisztikus visszajátszás, teljes/particionált futás állapothash-egyezése, megszakítási teszt. Megőrzendő az aktuális és legalább az előző validált checkpoint; régebbi nagy snapshotok rotációja csak igazolt helyreállítási út esetén. Nem újra előállítható adatok és manifestek legalább két független tárolón vagy ellenőrzött külső mentésben; külön meghajtó nem véd minden gépszintű veszteségtől. / Restore/replay test, monolithic vs segmented state-hash equality and interruption test. Keep current and at least previous validated checkpoint; rotate older snapshots only with verified recovery path. Preserve irreplaceable data/manifests on independent storage or verified external backup.
7. Törlési kapu: az adott szakasz BTC kontrollja, előírt UCSN szimulációi és újrafuttathatósága sikeres; manifest, nyersfájl checksum, tartós adat és visszaállítás ellenőrzött; nyersadat-forrásból a szakasz újra beszerezhető. Jóváhagyott konkrét fájllista és méret; Codi helyi operátorként törölhet, felhasználói jóváhagyás után; naplózott felszabadított bájtok. MCP nem törölhet. Nyersadat nem törölhető, ha bármelyik feltétel hiányzik. / Deletion gate: all required BTC/UCSN runs, replayability, manifest/checksums, retained data and restore pass; raw data demonstrably reacquirable; specific approved file list and sizes; Codi deletes locally only with explicit user approval; log reclaimed bytes. MCP cannot delete. Fail closed.
8. Következő szakasz a következő blokkmagasságtól, a lezárt előző állapotból. Nincs ciklus- vagy referenciaablak-reset, nincs dupla elszámolás. / Next segment starts at the next height from previous committed state; no clock/window resets or double accounting.

### D. Kutatási sorrend és nyersadatforrás / Research order and raw source

S01–S03 pilot validáció a gazdasági motor előtt; a teljes S03 történeti ellenőrzést és S06 összehasonlítást azonban a szakaszok egymásutánjában végezzük, és a záróblokk után összesítjük. S04–S05 tesztek és minden előre meghatározott adatigény lezárása az első törlés előtt kötelező. S07–S08 végső értékelés csak a teljes kontroll és a teljes futások után. / Validate the S01–S03 pilot before the economic engine, then complete historical S03 and S06 across segments and aggregate at the terminal block. Complete S04–S05 tests and downstream data contract before first deletion. Final S07–S08 only after full control and runs.

Forrásalternatívák: ellenőrizhető teljes archív node távoli hozzáféréssel, szeletelt blokkforrás vagy felügyelt helyi Bitcoin Core pruning. A forrás még nincs kiválasztva. Bitcoin Core pruning nem történeti tartományletöltő: helyi blokkfájlokat és undo-adatokat távolít el, a láncállapot és indexek külön helyet igényelnek. Automatikus pruning exportálás előtt adatvesztést okozhat; először biztosítani kell az export/validáció és jóváhagyás kapuját. Nem törlünk kézzel Bitcoin Core aktív blk/rev fájlokat; csak támogatott eljárás vagy saját, lezárt importállományok törlése. A késői benchmark nem teljes replay. / Source options: remote archival node, verifiable segmented block source or supervised local Bitcoin Core pruning. Source not yet selected. Core pruning is not a historical range downloader; chainstate/indexes need separate space. Prevent automatic pruning ahead of approved export/validation. Never manually remove active Core blk/rev files; supported pruning or deletion of independent committed import files only. Later benchmark is not a full replay.
Reference: [Bitcoin Core 30.0 RPC pruning](https://bitcoincore.org/en/doc/30.0.0/rpc/blockchain/pruneblockchain/).

### E. Döntések és korlátozások / Decisions and limitations

Elfogadott: szakaszos feldolgozás és ellenőrzött nyersadat-felszabadítás. Javasolt, még méréssel igazolandó: fenti bájtkeretek, pilot-bontás, tárolási formátum, retention és forrásválasztás. A teljes kutatás nem garantált a jelenlegi lemezeken: a tartós eseményadatok, UTXO-k és modellállapotok halmozódása akkor is elérheti a keretet, ha minden nyersadat törlődik. A mért növekedés alapján újratömörítés, külső archívum, kapacitásbővítés vagy a dokumentált újraletöltési stratégia mérlegelendő, nem a kutatási lefedettség csendes csökkentése. A futások időtartama ismeretlen. / Approved: segmented processing and gated raw-space reclamation. Proposed, pending measurement: budgets, pilot split, formats, retention and source. Full research on current disks is not guaranteed: durable event/state growth may exhaust storage even after raw deletion. Consider recompression, external archive, added capacity or documented reacquisition rather than silently reducing coverage. Runtime unknown.

Következő konkrét feladat P00, majd T01; Cseti specifikáció/kód és eredményellenőrzés, Codi helyi futtatás. A jelen módosítás nem indít letöltést, futtatást vagy törlést. / Next concrete task P00 then T01; Cseti specification/code and result checks, Codi local execution. This change starts no downloads, jobs or deletion.
