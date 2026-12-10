# UCSN I05.1 — Teljes topológiai CPU-vizsgálat és blokk-összevonás / Full topology CPU-budget and batching study

2026-12-10 · KÍSÉRLETI KUTATÁS / EXPLORATORY. Az I05 FCC-részjelentésének folytatása, a T05 előtt. Az R2-P9 matematikai kiválasztási és főkönyvi szabályai, valamint a gazdasági modell változatlanok. Nem véglegességi vagy éles hálózati benchmark.

## Magyar összefoglaló

Forrás: [I05](../I05_cpu_budget/README.md), [I04.1 P9](../I04_1_exact_P9/README.md), [I01](../I01_R2_DAG2_integrated/README.md), [összehasonlítási döntés](../I01_R2_DAG2_integrated/COMPARISON_DECISION.md). Az I05 közzétett FCC-referenciája a `2a685fd3758eae8d37e00c40ed71b9668af4d27d` commitban található. A régebbi verziók nem módosulnak.

### Azonos feltételek és kísérleti tényezők

64 csomópont, 8 régió, 268 kezdeti kétirányú kapcsolat, 1024 szintetikus tárca, 2400 kérés/s, 10 ms tick, 180 tick beérkezés + tényleges kiürítés, 1000 B fix csomag, névleges 8 CPU-egység/csomópont/tick. T03.2 torlódásvezérelt adaptív útvonalak és T04.1 `multi` foglalás lejárat nélkül. Az I05 P9 és DAG-2 elődválasztás változatlan; mindkét modell ugyanazt a forgalmat és erőforráskeretet kapja. 40 tx/blokk, alapértelmezett 400 ms flush. A blokkok az orákulum által sikeresnek minősített tranzakciókat rögzítik, teljes tartalmuk minden csomópontnak továbbítódik. Az elődválasztás az aktuális, helyileg elfogadott blokkokból történik. A CPU-költség és flush megváltoztatása az időzítésen keresztül eltérő blokkhalmazt eredményezhet, nem változtatja meg az elődválasztás szabályát.

- **Topológia:** 3 mag (401–403) × 3 topológia (FCC, regional_free, free) × 3 profil (local75, hotspot, corridor) × 2 blokkgráf × 2 CPU-díj (x0, x1) = 108 eset, ebből 36 az eredeti I05 FCC, 72 új. Az x0 futás process CPU ms/blokk átlagából számított, konfigurációnként fix x1 díj kerül a közös csomóponti CPU-sorba. Egy egység 1000 milli-egység; névlegesen 1,25 modell-ms/egység; díj = max(1, round(ms * 8 * 1000 / 10)). A P9 indexszinkron benne van a mért időben, az egzakt audit nincs. Az x0 kalibráció függ a futtatási környezettől.
- **Teljes CPU-kapacitás érzékenysége:** FCC hotspot, 3 mag, mindkét blokkgráf, a teljes helyi CPU-keret 4 vagy 16 egység/tick az eredeti 8 helyett, minden feladat változatlan munkaigényével. 12 új eset, azonos korábbi x1 díjjal. A CPU 50%/200% itt az egész csomópont kapacitását jelenti, nem csak az elődválasztási díj szorzóját.
- **Blokk-összevonás:** FCC, mindhárom profil, 3 mag, 2 blokkgráf, 800 vagy 1600 ms helyi flush a 400 ms helyett, változatlan 40 tx/blokk, változatlan teljes replikáció, névleges CPU és eredeti x1 díj. 36 új eset. Nem régióközi összevonás, nem kompakt blokk, nem részleges tárolás; kizárólag helyi időablak. A szimulátor a munkaterhelés végén a maradékot kiüríti, így a rövid 1,8 s ablak és a hosszú flush egymáshoz viszonyított mérete befolyásolja a mérést.

### Topológia — sikeres elszámolás/s az 1,8 s ablakban, három mag átlaga

| Overlay | Profil | R2-P9 x1 | DAG-2 x1 | R2 / DAG-2 pontos irányított elérés | R2 / DAG-2 irányítatlan gráfút |
|---|---|---:|---:|---|---|
| FCC | local75 | 709,07 | 711,11 | 57,31% / 32,74% | 4,35 / 13,05 |
| FCC | hotspot | 454,26 | 451,67 | 80,59% / 45,36% | 4,62 / 18,15 |
| FCC | corridor | 391,48 | 392,04 | 82,86% / 52,64% | 4,65 / 21,18 |
| Regional free | local75 | 703,15 | 700,37 | 53,0% / 34,3% | 4,40 / 12,16 |
| Regional free | hotspot | 460,00 | 463,52 | 62,9% / 39,3% | 4,36 / 11,95 |
| Regional free | corridor | 380,93 | 382,22 | 69,8% / 48,0% | 4,49 / 15,54 |
| Free | local75 | 575,74 | 579,26 | 62,3% / 37,1% | 4,48 / 13,13 |
| Free | hotspot | 437,78 | 436,30 | 76,3% / 47,3% | 4,53 / 16,19 |
| Free | corridor | 424,07 | 421,67 | 76,6% / 54,2% | 4,58 / 15,06 |

Mind a 27 x1 párban az R2 pontos irányított elérése nagyobb és irányítatlan útja rövidebb. Az egyedi sikeres/s relatív különbség −2,07% és +2,39% között. Az átlagos beszámított kiválasztási díj 0,709/0,279 ms/blokk (R2/DAG-2); ez nem a teljes csomópont CPU-költsége. Nincs bizonyított általános kapacitásfölény. Az irányítatlan út nem fizikai P2P út.

### CPU-kapacitás — FCC hotspot

| Keret | R2 sikeres/s | DAG-2 sikeres/s | R2 / DAG-2 CPU-kihasználás az ablakban | R2 / DAG-2 összes peer befogadási P95 (ms) |
|---|---:|---:|---|---|
| 50% | 391,48 | 392,22 | 89,30% / 89,16% | 7400 / 7287 |
| 100% | 454,26 | 451,67 | 48,36% / 48,26% | 7327 / 7207 |
| 200% | 489,63 | 490,37 | 25,13% / 25,12% | 7267 / 7373 |

A névleges CPU megduplázása R2-nél +7,8% sikeres elszámolás/s. Az 50%-os CPU már jelentős korlát, de ezen a terhelésen is hasonló a két gráf teljesítménye. Nem igazolt maximális fenntartható kapacitás, csak a megadott rövid profilon végzett érzékenységi vizsgálat.

### Helyi blokk-összevonás — FCC, R2

| Profil | Flush ms | Sikeres/s | Összes peer befogadott tx/s az ablakban | Hop kB/kérés | Tx/blokk | Kéréstől összes peerig P95 ms |
|---|---:|---:|---:|---:|---:|---:|
| local75 | 400 | 709,07 | 10,56 | 29,81 | 4,60 | 8573 |
| local75 | 800 | 1037,78 | 0,00 | 26,33 | 8,01 | 7380 |
| local75 | 1600 | 1314,26 | 0,00 | 24,02 | 14,54 | 7217 |
| hotspot | 400 | 454,26 | 74,07 | 28,03 | 5,17 | 7327 |
| hotspot | 800 | 579,07 | 5,74 | 25,42 | 8,74 | 6647 |
| hotspot | 1600 | 693,70 | 7,41 | 23,70 | 15,17 | 6300 |
| corridor | 400 | 391,48 | 41,67 | 30,83 | 5,04 | 8080 |
| corridor | 800 | 444,07 | 8,15 | 28,10 | 8,56 | 7180 |
| corridor | 1600 | 675,37 | 0,00 | 26,48 | 14,82 | 7157 |

DAG-2 1600 ms sikeres/s: local75 1314,26, hotspot 693,70, corridor 675,00. A 1600 ms R2 a 400 ms-hoz képest 85,35%/52,71%/72,52% sikeres/s növekedést ad, és 19,41%/15,47%/14,10% hop-kB/kérés csökkenést. A P95 összes-peer befogadás is csökken az összes végül befogadott tranzakcióra számolva. Az 1,8 s-on belüli all-peer befogadási mutató viszont romlik. Ez lényeges kompromisszum: nem választható végleges flush csak az orákulumos sikeres/s alapján. A továbbítás minden csomópontot elérő teljes replikáció marad. A 64 × 4 × 1000 B / 0,01 s = 25,6 MB/s összes névleges kimenő portkeret (ideális összeg). 2000 tx/s × 250 B × 63 további példány = 31,5 MB/s puszta tranzakcióadat, még fejlécek, további hopok és állapotüzenetek nélkül is. A teljes replikáció ezen a modellkapacitáson önmagában korlát. A kompakt fejléc/célzott pull, redundancia, adat-elérhetőségi bizonyítás és hosszabb állandó terhelés külön vizsgálandó, itt nem implementált.

### Ellenőrzések és döntés

156 egyedi konfiguráció, ebből 120 új és 36 megőrzött I05 FCC-eset; 673920 ismételt szintetikus kérelem, 555188 sikeres orákulumos elszámolás, 101589 létrehozott és megmaradt blokk, 30399 egzakt P9/I02 lokális választási audit, 5238 egyező archivált nem-időzítési mező (54 x0 × 97), 363 sikeres ellenőrző sor. Minden futásban az összes kérelem eldől, minden foglalás feloldódik, a pénzmegmaradás és a független referenciaállapot egyezik, minden blokk minden peerhez eljut kiürítés után. A `summarize_extension.py` újraellenőrzi a nyers állományt, a CPU-díjat és a referenciaegyezést. Nem futott új független determinisztikus ismétlési sorozat; a korábbi FCC eseteket nem futtattuk újra. Az R2-P9 marad a geometriai kutatási alap, DAG-2 az egyenlő erőforrású kontroll. A 400 ms marad reprodukciós referencia; 800/1600 ms opcionális kísérleti kontroll, nem végleges szabály. T05 következik: elosztott atomi commit/abort, hitelesített foglalás, idempotens nyugták, késői/duplikált üzenetek, kiesés/újracsatlakozás, régióközi helyreállítás; a konszenzusszabályok és kommunikációs/CPU-költségek tisztázása. A T05 nincs ebben a kísérletben implementálva.

### Korlátok

Rögzített 64 peer, három seed, rövid 1,8 s beérkezés, változó szintetikus forgalom, azonos feltételezett redundancia. A 50/200% CPU és 800/1600 ms flush kísérleti döntések. A CPU-idő fix, process CPU-kalibráció az adott x0 futásból, nem fizikai csomóponti benchmark. A batch az alap x1 kalibrációját örökli; nem számolja újra a megváltozott blokkhalmazra a díjat. Nincs valós aláírás, PoW, teljes hitelesítési/telemetria/I/O/memória költség, hálózatkiesés, decentralizált foglalás, konszenzus és véglegesség. Az állapotelszámolás az orákulumon történik, majd a blokk rögzíti. A teljes végső befogadás nem formális liveness. Nincs elfogadott gazdasági szabály vagy R2 geometriai szabály módosítva.

## English

I05.1 completes the matched 108-case three-overlay CPU-budget grid (72 new cases, 36 unchanged FCC reference cases), then adds 12 FCC hotspot full-CPU-budget sensitivity cases (0.5x and 2x node capacity) and 36 FCC flush-window cases (800/1600 ms, 40 tx cap, full replication). Both ledgers use identical resources, the same T04.1 account oracle, and unchanged R2-P9/DAG-2 selection rules. The charged selection work uses a fixed per-configuration x0 process-CPU calibration; sensitivity and batch arms reuse the original x1 charge. See HU tables. All 27 charged topology pairs have higher exact causal reach and shorter undirected paths for R2, with settlement rates within approximately 2.4% of DAG-2. At 2x CPU, R2 hotspot settlement rate rises only 7.8% from nominal; half CPU becomes a bottleneck. A 1600 ms flush reduces R2 hop traffic by 14.1–19.4% and increases oracle settlement during the short arrival window by 52.7–85.3%, but reduces all-peer inclusion within that window. Both ledgers benefit; full replication and short-window limitations remain. No production throughput, finality, steady-state or unique geometric advantage inferred. 156 total configurations, 673920 requests, 30399 exact local selector audits, 5238 archived deterministic field checks and 363 verification rows. All financial and final block reception assertions pass. No fresh independent repeats or fault tests. Keep R2-P9 and DAG-2 as matched research arms, 400 ms as reproducibility reference, longer flushes as experimental controls. Next T05 distributed atomic settlement; not implemented here.

## Reproduction

Extract `research_package.zip` into a working directory. Python 3, NetworkX 3.6.1. The engine is the I05 patched source, unchanged. Existing JSON cases cause the runners to resume; for fresh reruns move the old `cases` and `extra_cases` directories aside, retaining `reference`. CPU timing/calibration varies across machines; charged runs are deterministic for a fixed charge, capacity, seed and flush.

```sh
python run_budget.py --models fcc regional_free free --factors 0 1 --workers 4
python extend_experiment.py --kind cpu --profiles hotspot --workers 4
python extend_experiment.py --kind batch --profiles local75 hotspot corridor --workers 4
python summarize_extension.py
```

The archived JSON case records preserve the actual calibration, charge, digests and raw counters. `summary_extension.csv` gives means and sample SD; `paired_extension.csv` gives individual matched differences; `verification_extension.csv` lists checks. No external compute used. All filenames and commands are repository-relative.
