# UCSN block_geometry v0.12 — requested block propagation and rejection diagnosis

2026-12-09 · EXPLORATORY / PROPOSED. Direct continuation of v0.11. No consensus or economic changes; no production decision. Original philosophical reconciliation remains pending.

## Magyar összefoglaló

Kutatási cél: a v0.11 teljesblokk-terjesztését közös azonosító-alapú lekérési protokollal kiváltani, majd elkülöníteni a 3D FCC blokkgráf hátrányának kommunikációs és blokkelfogadási összetevőit. A 3D és DAG-6 egyaránt ugyanazt a 16-peer FCC P2P alaphálót, közös fizikai ki-/bemenő portokat, v0.5 csillapított önszabályozást és azonos exogén bemeneteket kapja. A `base` és `adaptive8` karok külön mérve; az utóbbi a v0.7 nyolcjelöltes kicsinyített shortcut modellje. A v0.10 equal-load nem aktív, mivel v0.11-ben elenyésző hatása volt. Nincs új kapcsolat- vagy konszenzusalakzat, memória, aktív pruning.

A v0.11 paraméterei változatlanok: 80 bootstrap blokk, 40 tx/blokk, 250 B/tx, 16 ismert peer, 36 s beérkezés + 12 s blokképítés és retry + hálózati drain. Shift 100/420/220 tx/s, névleges 18/18/13 ajánlat/s, 8/4/8 Mbit/s peer-port/irány; stress 100/500/220 tx/s, 18/12/20 ajánlat/s, 4/1,4/4 Mbit/s. A v0.5 churn szerint 2 késői csatlakozás, 4 kiesés, majd 2 kiesés és visszatérés. 48 FCC alapél, 7 shortcut-kezdeményező, max. 4 extra él/peer, 10 s minimális aktív idő, 75% váltási előnyküszöb. A v0.11 portfoglalás, telemetria, teljes időszakos leltár, hash-kapcsolatok, blokképítés és utólagos elszámolás megmarad. Az egy kapcsolati generációban folyamatban lévő azonos teljesblokk-küldés deduplikációja mindkét transport módban aktív.

### Új transport

A teljes blokk fogadása után csak 40 B azonosító-bejelentés megy a többi szomszédnak (a közvetlen küldőnek nem). 32 B hash + 8 B becsült keret; a szimulátor belső egész azonosítót használ, nem valódi wire format. A fogadó csak a ténylegesen nem ismert blokkhoz kezdeményez 40 B-os kérést valamely közvetlen, online bejelentőtől. A kérést csak a blokkot ismerő peer szolgálja ki. Egyszerre egy logikai függő kérés/peer/blokk; a timeout utáni újrakérés nem szünteti meg a korábbi úton levő választ, tehát fizikai másolatok továbbra is lehetségesek. A meglévő teljes leltárak a hiányzó blokkok jelzésére szolgálnak, nem váltanak ki kérés nélküli teljesblokk-küldést. Timeout esetén, ha elérhető, másik bejelentő kerül kiválasztásra; helyi közvetlen linkállapot idealizáltan ismert. Új blokk csak teljes adat beérkezése után kerül a peer látókörébe, ugyanazzal a v0.11 elfogadással. Nincs központi tudás az idegen főkönyvállapotról. A 8 s és 30 s kezdeti timeoutot az egyetlen 80-as pilot magon hasonlítottuk össze (4+4 futás). A 30 s jelentősen kevesebb timeoutot és blokkforgalmat adott, ezért ezt használtuk a fő mérésekben; exponenciális backoff legfeljebb 64 s. A fő kísérlet előtt rögzített, nem optimális vagy éles protokollérték. A timeouthoz kapcsolódó már szükségtelenné vált időzítő-eseményeket a `network_drain_s` nem számolja bele: az utolsó packet eseményt méri a 48 s cutoffhoz képest. Ez nem finality. A `receipt_p95_s` a blokk létrejöttétől az egyes távoli peereknél az első teljes fogadásig eltelt idő feltételes percentilise. A korábbi `drain_s` örökölt mező az üresen lejáró timeoutok miatt hosszabb lehet.

### Mérések

24 új pull futás (2 főkönyv × 2 profil × 2 kar × 3, 81–83 mag). 12 újramért adaptive8 push kontroll az archív v0.11-gyel egyező bemenettel, továbbá 12 eredeti base push kontrollsor a v0.11 CSV-ből (utóbbihoz nincs új offline diagnosztika). Két pull újrafuttatás. 8 pilot + 24 fő új pull + 12 push reprodukció + 2 pull reprodukció = 46 tényleges új futás. A 24 fő pull futás 224 640 szintetikus független beérkezést tartalmaz, ismételt szcenáriókat. Mind a 36 fő, ebben a csomagban újrafuttatott sorban 16/16 peer azonos blokkhalmazt ismer a hálózati drain után, nulla hiányzó blokkmásolattal. Nincs mesterséges szinkronizálás. A 12 push kontroll mind a 69 determinisztikus mezőben egyezett az eredeti archív sorokkal, a 2 pull újrafutás mind a 84 determinisztikus mezőben egyezett. A CPU-idő kivétel. A fő mérések párosítottak azonos magokon, nem független holdout validáció.

| Profil | Főkönyv | Kar | v0.11 push tx/s | v0.12 pull tx/s | Push teljesítés | Pull teljesítés | Push blokk MB | Pull blokk MB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| shift | 3D | adaptive8 | 133.58 | 157.54 | 66.67% | 83.91% | 317.53 | 63.02 |
| shift | DAG-6 | adaptive8 | 191.40 | 189.41 | 92.84% | 99.33% | 293.60 | 61.19 |
| stress | 3D | adaptive8 | 106.79 | 126.74 | 48.05% | 60.69% | 329.89 | 78.19 |
| stress | DAG-6 | adaptive8 | 217.98 | 185.74 | 95.40% | 96.96% | 296.20 | 74.31 |
| shift | 3D | base | 134.37 | 151.81 | 66.58% | 85.86% | 271.82 | 61.56 |
| shift | DAG-6 | base | 191.69 | 187.78 | 92.91% | 98.66% | 257.49 | 59.35 |
| stress | 3D | base | 101.17 | 129.36 | 48.68% | 63.26% | 300.90 | 71.30 |
| stress | DAG-6 | base | 215.44 | 191.62 | 95.06% | 97.71% | 260.40 | 67.59 |

Az adaptive8 pull 3D-nél 80,15%/76,30% blokkforgalom-csökkenés, 17,93%/18,69% tx/s emelkedés shift/stress. DAG-6-nál 79,16%/74,91% blokkforgalom-csökkenés, −1,04%/−14,79% tx/s eltérés, de nagyobb 48 s-os teljesítés. Az új transport csökkenti a forgalmat, nem minden esetben javítja az időablakon belüli tx/s-ot. Az extra announce→request→response kör késleltethet; a komponens okozati hozzájárulását külön nem izoláltuk. A teljes kB/egyedi tx adaptive8 esetén 3D 58,01→12,88 (shift), 74,84→18,37 (stress); DAG-6 38,60→10,56 és 33,96→11,06. Hálózati drain shift 137,0→26,9 s (3D), 125,0→25,6 s (DAG); stress 308,6→79,8 és 279,4→75,4 s. Továbbra is jelentős. A stresszben átlagosan 1734/1475 pull timeout, 1546/1309 redundant full receipts (3D/DAG adaptive8), tehát a pull nem szüntet meg minden duplikációt. A 30 s kezdeti timeout nem végleges döntés.

### Miért vezet a szabad DAG?

Adaptive8/pull stress: 3D 592,67 blokk készült, 300,33 elfogadott, 148,33 koordinátaütközés és 144,0 függőségi elutasítás. DAG-6 590,0 készült és 590,0 megmaradt. Átlagos blokk-tx-szám 28,26 vs 27,48, átlagos szülőszám 3,74 vs 6. A 3D nem készít kevesebb blokkot, és nem kisebb a telítettsége. Egy koordinátához csak egy elfogadott blokk tartozhat; a `settle()` depth/hash szerint rendez, és az elutasított elődre hivatkozó blokkot is elutasítja. A DAG kontroll minden függőségileg érvényes blokkot megtart, nincs koordináta-exkluzivitás. Ez az adott szabályok közötti különbség, nem általános lehetetlenségi eredmény.

| Stressz / 9840 beérkezés / futás | 3D | DAG-6 |
|---|---:|---:|
| Bármely előállított blokkban szereplő egyedi tx | 9419.67 (95.73%) | 9540.67 (96.96%) |
| Elfogadott blokkokban szereplő egyedi tx | 5972.00 (60.69%) | 9540.67 (96.96%) |
| Kizárólag elutasított blokkokban szereplő tx | 3447.67 (35.04%) | 0 |
| Egyetlen előállított blokkban sem szerepelt | 420.33 (4.27%) | 299.33 (3.04%) |

A végső teljesítési különbség 3568,67 tranzakció; ebből 3447,67 (96,6%) a 3D kizárólag elutasított blokkjaiban található. Az első 36 s-ra számolt összes elkészült egyedi tx/s (elfogadástól függetlenül) 173,38 vs 185,74, az elszámolt 126,74 vs 185,74. Ez az offline replay azonos előállított blokkok halmazán történik, nem alternatív működő konszenzus és nem becslés arra, hogy egy megváltoztatott elfogadási szabály milyen eredményt adna. A 3D-ben 194,34 érvényes szabad pozíció volt átlagosan a helyi blokképítéskor, mégis ütközött. A szabad pozíciók mennyisége nem garantálja az eltérő lokális nézetek koordinációját.

A base (shortcut nélküli) pull stresszben mindkét modellnél valamivel jobb tx/s és teljesítés, valamint kisebb bájt/tx (3D 15,99 kB; DAG 9,91 kB) az adaptive8-hoz képest. Shiftben a shortcut tx/s kis javulást ad, de eltérő teljesítési arányt és többletköltséget. Nem igazolt általános shortcut előny az integrált modellben. További bonyolítás helyett különválasztandó a főkönyv geometriai kényszere és a kommunikáció geometriai topológiája. A szabad DAG jelenlegi kísérleti kontrollja vezet; a döntéshez azonos biztonsági és véglegességi követelmények szerinti konszenzus szükséges. Nincs elfogadott architektúra-váltás.

### Korlátok

Független, aláírás nélküli szintetikus tranzakciók, nem valódi PoW, UTXO vagy véglegesség; a DAG egyszerűsített, nem biztonság-egyenértékű konszenzuskontroll. A blokk-pull csak szomszédonkénti bejelentés és lekérés; teljes leltár és közös portfoglalás megmaradt. A jelentések/felfedezés teljes költsége nincs megvalósítva; a portfoglalás túlbecsülheti a torlódást. Fix ismert tagság, három párosított mag, rövid ablak, nincs energia- vagy valós hardveres benchmark. A TX/s utólag megtartott egyedi tx az első 36 s alatt létrejött blokkokban; a teljesítési arány a 48 s-ig létrejött és utólag megtartott blokkokra vonatkozik. A packet drain idő és a blokkba kerülés nem finality. Az összes megfigyelt peer állapota a drain után egyezik. A mért throughput és költség nem éles hálózati bizonyíték. A 40 B keret és a 30 s timeout kísérleti döntések. A gazdasági modell és az eredeti v0.11 fájlok érintetlenek.

## English summary

v0.12 replaces repeated full-block flooding with 40-byte block-ID announcements and 40-byte explicit requests for missing blocks, using local per-block pending requests, retry/backoff and the original full inventories as advertisements. Same 16-peer FCC communication overlay for both constrained FCC and free DAG-6 ledgers, same v0.11 controller, shared ports, exogenous workload/churn, optional v0.7 eight-candidate shortcuts, no new ledger rule. The 8/30 s timeout pilot (seed 80) motivated 30 s initial timeout (max backoff 64 s) before paired main measurements. Pending timeout cannot cancel an in-flight reply. 24 new pull runs, 12 exact adaptive8 push reproductions (69 fields), two exact pull reruns (84 fields), eight pilot runs. The 12 archived base push rows lack new offline diagnostics. All newly rerun main rows converge after actual message drain. The pull protocol cuts block bytes ~75–80%, improves 3D included throughput, reduces DAG-6 included throughput in stress while improving cutoff completion. Under pull/adaptive8 stress 3D creates 592.67 blocks versus DAG 590; 300.33 versus 590 retained. Coordinate exclusivity and rejected-parent cascades account for ~half the produced 3D blocks. Offline union of all produced transactions reaches 95.73% vs 96.96% of arrivals, accepted union reaches 60.69% vs 96.96%. Rejected-only transactions explain 96.6% of the final coverage gap; this diagnostic is not an implemented relaxation of consensus. A free DAG retaining all dependency-valid blocks is not a security-equivalent production protocol. Base without shortcuts performs slightly better under stress; no additional complexity justified. Keep ledger and P2P topology separate; final architecture remains open. See Hungarian details for assumptions and metrics.

## Reproduction

Python 3, standard library only. Source `integrated_sim.py` is the unchanged v0.11 source. `build_pull.py` verifies its Git blob hash and generates `pull_sim.py`. From this directory:

```sh
python build_pull.py
python experiment.py --seeds 80 --arms adaptive8 --timeout 8 --out pilot.csv
python experiment.py --seeds 80 --arms adaptive8 --timeout 30 --out pilot30.csv
python experiment.py --profiles shift --timeout 30 --out shift_pull.csv
python experiment.py --profiles stress --timeout 30 --out stress_pull.csv
python experiment.py --arms adaptive8 --propagation push --timeout 30 --out push_diagnostics.csv
python experiment.py --seeds 81 --models 3D --arms adaptive8 --timeout 30 --out repeated_pull.csv
python summarize.py
```

The repository's raw_results.zip contains all recorded runs and v011_reference.csv; extract it here before comparison. CSV row order can differ; compare by profile/model/seed/arm. The default CLI timeout remains 8 s for the pilot, specify 30 s for all main reproductions. Summary includes mean and sample SD; offline diagnostic fields are blank for archived base push rows. Generated pull_sim.py is included in the downloadable complete package, not needed in version control. No external compute used.
