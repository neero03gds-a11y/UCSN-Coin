# UCSN I04.1 — Egzakt, bitmaszkos R2-optimalizálás / Exact R2 optimization

2026-12-10 · EXPERIMENTAL / KUTATÁSI EREDMÉNY. Az I02/R2 struktúrája és az elfogadott gazdasági szabályok változatlanok. Nem új konszenzusprotokoll.

## Magyar összefoglaló

### Cél és módszer

A felhasználó által meghatározott szerkezetmegőrzési feltétel miatt a heurisztikus P2/P3/P5/P6 változatokat nem futtatjuk tovább. Az I04 pilotból a P1 (tip-index, egzakt értékelési sorrend), P4 (őshalmaz-méreten alapuló egzakt felső korlát) és P14 kombináció marad. P0 az azonos rangsort használó közös refaktor kontrollja. Új egzakt jelöltek: P7, P8, P9. Az I02 csoportosított inkrementális index a referencia. Az I01/I02 eredeti implementációja és mérési állománya változatlan; minden új állomány elkülönített.

Az I01 azonos 27 konfigurációját futtattuk újra: három párosított seed (401–403), három kommunikációs topológia (FCC, regionális szabad, teljesen szabad), három profil (local75, hotspot, corridor). 64 csomópont, 8 régió, 268 kapcsolat, 1024 szintetikus tárca, 2400 kérés/s, 1,8 s beérkezés + kiürítés, 40 tx/blokk, 400 ms-os helyi blokkflush, T04.1 multi és T03.2 torlódásvezérlés. A pénzügyi döntés továbbra is orákulumos, teljes blokkterjesztés, 1000 B-os csomagok; a CPU-költség nem csökkenti a virtuális kapacitást. M01, 30 s-os időablak és minden blokkérvényességi feltétel változatlan.

Minden konfigurációban egy teljes I02 hálózati futás közben rögzítjük a valóban elfogadott helyi blokkok halmazát, a választás időpontját és az eredeti választási tuple-t. A 8 algoritmus ugyanazon kauzális választási állapotokon fut, egyenként háromszor, külön lokális indexekkel és újraindított RNG-kkel. A blokkok és maszkok a teljes alapszimuláció immutable adatai; a jelöltválasztás kizárólag az adott pillanatban elfogadott blokkokból történhet. Minden választás koordinátája, rendezett elődhivatkozásai, térbeli/időbeli szerepe és RNG-állapota egyezik az I02-vel. A választási digest a teljes I02 archívummal is egyezik. Az azonos választásból, determinisztikus hash-konstruktorból, változatlan tranzakcióból és nonce-ból következik az azonos blokkhash; a replay nem egy külön alternatív hálózati futás, nem önálló hash-/állapotkonszenzus-bizonyítás.

CPU: process CPU-idő a választási hívásokon, az index létrehozásával és szinkronizálásával együtt. Trace mentése, ellenőrzések, állapotfrissítések a hálózati motorban, gráfmetrikák és a teszteszköz munkája nem tartoznak a mért időbe. Minden ismétlés saját kiürített geometriai cache-t kap; a sorrendet konfigurációnként és ismétlésenként váltjuk. GC a mért replay alatt kikapcsolva, az ismétlések között gyűjtés. Az eredmény a három CPU-idő mediánja konfigurációnként, a táblázat a 27 medián számtani átlaga. Nem teljes alkalmazás-CPU, nem energia- vagy éles hálózati mérés. A konténermemória a megmaradt lokális index objektumai, szótárai, listái, halmazai és a külön ismertblokk-bitmaszk mérete; nem teljes RSS, nem globális cache, nem az összes hivatkozott int/koordináta/Block/őshalmaz mérete. Az előzetes egyismétléses próbák elkülönítve szerepelnek; nem vegyítjük őket a végleges méréssel.

### Az új egzakt szabályok

- P7: immutable őshalmazméretek lokális cache-e; az első térbeli előd méret szerinti rangsora, második elődnél felső korlát, időbeli jelöltek méret szerint rendezve. Ha a következő jelölt teljes őshalmaza kisebb az elért nyereségnél, a hátralévő keresés leállhat. Egyenlőséget nem zárunk ki.
- P8: lokális ismertblokk-bitmaszk, koordinátánkénti egzakt első rangsorbeli maximum és méretcache. Már lefedett időbeli jelöltek kizárása, a többi eredeti rangsor szerint.
- P9: P8 alapelve, de nincs külön koordinátamaximum-cache, őshalmazméret-cache, tip-index vagy rendezett jelöltlista. Az I02 mellé egyetlen inkrementális ismertblokk-bitmaszk kerül peerenként. A kétlépésnyi térbeli jelöltek távolsága a közvetlen szomszédság alapján 1 vagy 2, az eredeti egzakt rangsor szerint; a két különböző koordinátájú térbeli előd továbbra is kötelező, nulla második marginális nyereség esetén is. A harmadik hivatkozás továbbra is opcionális pozitív nyereséggel, 30 s-os időablakkal és minden korábbi geometriai feltétellel.

**Bizonyítási alap.** H(i) az i blokk önmagát is tartalmazó, tranzitívan zárt őshalmaza. U = H(a) ∪ H(b) a kiválasztott térbeli elődök uniója. Ha i ∈ U, akkor H(i) ⊆ U, mert U is őszárt. Következésképpen |H(i) \ U| = 0, így az ilyen jelölt soha nem lehet a pozitív nyereségű harmadik előd. Csak az (ismert lokális blokkok \ U) halmaz jelöltjeit kell az eredeti idő- és térszűrőkkel, eredeti nyereség/távolság/idő/hash rangsorral értékelni. Ez nem heurisztikus jelöltkorlát. A kötelező második térbeli elődnél nem alkalmazzuk a nulla-nyereség kizárását. A rangsor egzakt egyezése az I01 egyedi blokkhash azonosítóit és monoton, őszárt lokális elfogadási halmazait feltételezi; hash-ütközéses/azonos rangú külön azonosítók és rollback nem részei a modellnek. Általános, nem monoton helyi nézethez indexérvénytelenítés kell.

### Végleges eredmények

27 teljes I01 újrafuttatás, 20 380 új blokk, 216 algoritmus–konfiguráció eredménysor és 648 CPU-replay, ebből 427 980 egzakt alternatív választási ellenőrzés (7 alternatíva × 3 ismétlés × 20 380). Minden konfiguráció 97 archivált nem-időzítési mezője egyezik (2619 összes). Minden választás és RNG-állapot egyezik az I02-vel. Mindhárom célzott egységteszt sikeres (kötelező nulla nyereségű második előd és lefedett távoli jelölt, 30 s-os határ és helyi láthatóság, több azonos koordinátájú blokk és 30 s-nál hosszabb szintetikus folyamat). A két megszakadt köteg hiányzó konfigurációit külön újrafuttattuk; nincs imputáció. A 27 konfiguráció nem 648 független hálózati eset.

| Modell | CPU ms/blokk | Megtakarítás I02-höz | Gyorsabb eset | Indexkonténer-többlet |
|---|---:|---:|---:|---:|
| I02 | 0,66260 | — | — | — |
| P0 | 0,69631 | −5,09% | 7/27 | +0,15% |
| P1 | 0,66601 | −0,51% | 9/27 | +2,22% |
| P4 | 0,71025 | −7,19% | 2/27 | +14,19% |
| P14 | 0,71975 | −8,63% | 3/27 | +16,27% |
| P7 | 0,66681 | −0,64% | 6/27 | +33,12% |
| P8 | 0,57315 | +13,50% | 25/27 | +26,19% |
| P9 | 0,53001 | +20,01% | 27/27 | +0,0635% |

P9 párosított megtakarítás konfigurációnként 13,05–27,89%, a százalékos párok egyszerű átlaga 19,73%. A 20,01% a táblázatbeli átlagok aránya. P9 indexkonténer átlag 13 950 926 B vs I02 13 942 067 B a 64 virtuális peerre együtt. P8/P9 4 703 819 már lefedett ismert nem-bootstrap blokkot zár ki, 1 708 120 lefedetlen jelöltet vizsgálhat tovább: 73,36% kizárás az idő- és távolságszűrés ELŐTTI teljes ismert nem-bootstrap jelöltpopulációból, nem a végül alkalmas jelöltek 73,36%-a. A P9 nem változtat a tranzakciók, blokkok vagy hivatkozások számán.

| Topológia | I02 ms/blokk | P8 | P9 |
|---|---:|---:|---:|
| FCC | 0,8126 | 0,6384 | 0,6446 |
| Regionális szabad | 0,5611 | 0,5358 | 0,4536 |
| Teljesen szabad | 0,6141 | 0,5452 | 0,4918 |

Az I01 archivált DAG-2 átlaga 0,29904 ms/blokk; a P9 azzal szemben kb. 1,77×, de nem frissen párosított CPU-mérés, ezért csak tájékoztató. Az I02 és I03 korábbi más futtatási időméréseivel sem keverendő. A P8 FCC-átlaga kissé jobb a P9-nél, de a teljes mátrixban a P9 stabilabb és kisebb memóriaigényű. A P1/P4/P14 előzetes javulása nem igazolódott teljes mátrixon. **P9 a további szerkezetmegőrző kutatás javasolt alapja, I02 egzakt referencia, P8 alternatív kontroll.** A további érdemi kérdés a CPU-költség visszacsatolása és hosszú távú méretezése; nem szükséges újabb geometriai szabályt bevezetni.

### Korlátok és adatvédelem

A hosszú távú bitmaszk- és indexméretezés, a tényleges node RSS, a CPU-keret visszacsatolása, a rollback, decentralizált foglalás/állapotkonszenzus, aláírások, hálózatkiesések és a stabil folyamatos üzemi kapacitás még nem igazolt. A replay mérési elrendezést, három ismétlést, P7–P9 implementációkat és választási módszert kísérleti célból határoztuk meg. Nem változtatunk a főkönyv geometriáján vagy a gazdasági modellen. A csomag csak technikai forrásokat, szintetikus adatokat és relatív csomagútvonalakat tartalmaz; nem kerültek bele nyers futtatási tracebackek, környezeti változók vagy hitelesítési adatok. A csomag nyilvános közzététele jóváhagyott; a szerzői metaadatok ellenőrzése nem része a fájltartalmi adatvédelmi feltételnek.

## English summary

I04.1 continues exact-only optimization: I02, P0, P1, P4, P14, P7, P8 and P9. P2/P3/P5/P6 are excluded from this measurement; no policy changes. 27 full I01 baseline reruns, identical archived 97 deterministic fields and I02 selection digests; replay eight algorithms independently on the same recorded local accepted sets, three cold-cache process CPU measurements per case, median per case. All choices (coordinates, ordered parents, geometric/temporal roles and RNG state) match. 20,380 unique new blocks, 216 case/variant rows, 648 replays, 427,980 alternative choice checks, 2,619 matched archive fields. Three targeted unit tests pass. No independent alternate network traffic or finality claim. Equal inputs and deterministic hashes imply equal resulting hashes.

P9 exploits ancestor closure: if a candidate is already in the union of the two spatial parents' ancestor masks, its marginal coverage is zero. Keep a single local accepted bitset; evaluate only uncovered non-bootstrap blocks using the unchanged temporal eligibility and exact tie rules. Mandatory two spatial references remain even if the second contributes zero new ancestors. P9 preserves the same geometry, parent choices and financial outcomes, under monotone local views and unique block hashes. It saves 20.01% of mean median selection CPU (0.66260→0.53001 ms/block), wins 27/27 paired cases, adds ~0.0635% measured index-container memory, and excludes 73.36% of the pre-time/geometry-filter non-bootstrap candidate population. P8 saves 13.50% but adds 26.19% index-container memory. P1/P4/P14/P7 do not provide a reliable full-matrix improvement. P9 is the proposed exact research baseline, I02 the reference. Archived DAG-2 CPU is not a freshly paired measurement. See the HU tables and raw CSV/JSON for details. Timings include index creation and sync, not full node execution; memory is partial container size, not RSS. No CPU feedback into virtual budget, rollback, consensus, liveness or production claims. Public release of the package is authorized; commit identity metadata is outside the file-content privacy check.

## Reproduction

Python 3 and NetworkX 3.6.1; all engine modules copied unchanged from I01, fast_selection.py from I02. Relative directories only. From the package root:

```sh
PYTHONPATH=engine:. python -m unittest -v test_exact
PYTHONPATH=engine:. python benchmark_exact.py --workers 2 --out reproduced_cases
python summarize_exact.py --cases reproduced_cases --out reproduced_summary
```

Run per seed/profile if a batch reaches an execution time limit. The runner persists complete case JSONs atomically and resumes existing ones; use a new output directory for an independent repetition. CPU timings vary. `final_cases/` contains the 27 final raw case records; `reference_i01/` and `reference_i02/` the synthetic archived references. `results.csv`, `summary.csv`, `paired_deltas.csv`, `verification.csv` are derived. `preliminary/` preserves separate earlier single-replay measurements. No economic change.
