# UCSN block_geometry v0.14 — unrestricted logical-layer parent candidates

2026-12-09 · EXPLORATORY / PROPOSED. User decision: remove the representative-only parent restriction. Retain the FCC triangle rule, exactly two geometric parents and v0.12–v0.13 transport. No economic rules or final consensus changed. Time-based connections are a separate proposed experiment, not implemented in v0.14.

## Magyar összefoglaló

A v0.13-ban minden helyileg ismert geometriai pozíció egyetlen reprezentáns blokkja lehetett előd. A v0.14 `3D_cross2` modellben a kiválasztott üresnek ismert koordináta minden helyileg elfogadott közvetlen szomszédblokkja jelölt, függetlenül a rétegtől. A két előd különböző koordinátájú, valóban hash-kapcsolattal összekötött és az új blokkal szabályos FCC-háromszöget zár le. Az elődpár választása változatlanul a v0.13 determinisztikus mélység/hash sorrendjét követi. A koordinátareprezentáns csak a foglaltság nyilvántartására és a mérésre marad meg, nem szűri az elődöket. A rétegződés továbbra is a párhuzamos építésből és eltérő helyi nézetből ered; ismerten foglalt koordinátán nem kezdeményezünk új blokkot. Nincs külön globális rétegindex.

A `build_v014.py` a változatlan v0.13 `geometry_variants.py` fájlból generálja a `cross_sim.py`-t. Az új kód minden új geometriai blokkban ellenőrzi a két különböző koordinátájú elődöt és a háromszögzárást; a két többrétegű kontrollban ellenőrzi a teljes blokkmegtartást. Minden korábbi bemenet és erőforrás változatlan: 16 peer, 80 bootstrap blokk, 40 tx/blokk, 36 s terhelés + 12 s blokképítés/retry, utólagos kiürítés, azonos churn, v0.5 self, v0.7 adaptive8, v0.12 pull 30 s kezdeti timeout, dedup, 4-es portfaktor, eredeti útvonalválasztás. A shift/stress fázisprofilok a v0.13-ból öröklöttek.

### Eredmények

12 új fő futás: 2 profil × 6 párosított mag (81–83, 91–93). A 24 archivált v0.13 összehasonlító sor (`3D_multi2`, `dag6`) változatlan bemenetekből származik. Négy kontrollfutás (81-es mag, mindkét profil és mindkét kontroll) újrafuttatva: 87 determinisztikus mező mind egyezett. A kontrollok újrafuttatását nem számítjuk új fő mintának. Az új fő futásokban 112 320 szintetikus független beérkezés, 110 150 utólag elfogadott egyedi tranzakció, 6626 új blokk; minden blokk megmaradt, minden peer azonos blokkhalmazt ismert a tényleges kiürítés után.

| Mérőszám (6 mag átlag) | v0.13 3D_multi2 | v0.14 3D_cross2 | szabad DAG-6 |
|---|---:|---:|---:|
| Shift tx/s | 190.21 | 190.03 | 193.70 |
| Stress tx/s | 182.79 | 182.90 | 189.56 |
| Shift teljesítés | 99.32% | 99.32% | 99.49% |
| Stress teljesítés | 96.94% | 96.94% | 96.84% |
| Shift P95 inclusion (s) | 16.23 | 16.15 | 14.88 |
| Stress P95 inclusion (s) | 24.07 | 24.03 | 22.52 |
| Stress bájt/egyedi tx | 10937.26 | 10937.26 | 11128.04 |
| Megtartott blokkok | 100% | 100% | 100% |

A v0.14 normál/stressz futásonként átlagosan 33.33/17.67 új blokkban használ legalább egy olyan elődöt, amely az építés pillanatában nem az adott hely reprezentánsa. Összesen 326 ilyen elődhivatkozás (a két elődhivatkozás közül számolva); 2.75/2.73 átlagos érvényes elődpár a kiválasztott helyen. Ez nem bizonyít elkülönített, globálisan számozott rétegeket. A feloldás ténylegesen bővíti a választási lehetőséget; a mért teljesítmény közel változatlan. A v0.14 a szabad DAG-6 terhelési ablakban mért áteresztőképességének kb. 98.10% / 96.49%-át éri el. Nincs igazolt általános fölény. A determinisztikus páros rangsor megválasztása örökölt feltételezés, nem optimalizálás. A CPU-költség a szimulátor ideje, nem valódi hálózati költség.

### Időbeli kapcsolódás — külön hipotézis, NINCS implementálva

A felvetett (x,y,z,t) címzésnél t a blokkok időbeli kapcsolódási lehetőségét jelöli, nem a logikai réteg egyedi azonosítóját. A hash továbbra is egyedi blokkazonosító. Javasolt külön v0.15 kontroll: a két kötelező geometriai előd megtartása mellett opcionálisan legfeljebb egy, már ismert, azonos 60 másodperces időablakban létrejött, távoli blokkra hivatkozni. Külön mérendő a geometria nélküli DAG-3 és az extra geometriai előd kontrollja is, azonos referencia-kerettel. Az egyidejű blokkok közötti utólagos összekapcsolás csak későbbi blokk segítségével lehetséges; a korábbi hash-ek nem módosíthatók. Közös időablak szabálya, időbélyeg érvényessége, óraeltérés és esetleges gördülő ablak még tervezendő. Az összes lehetséges időbeli él beépítése négyzetes költségű lehet; ezért korlátozott új él a javaslat. A korábbi 36+12 s teszt nem megfelelő 60 s-os ablakok önálló értékeléséhez, hosszabb futás szükséges. Mérni kell a függőségi útvonalakat, elérhetőséget, blokkterjesztést, egyedi elszámolást és erőforrásköltséget, külön kezelve a fizikai P2P gráfot. Ez nem döntés a végleges protokollról.

Korlátok: utólagos determinisztikus elszámolás független szintetikus tranzakcióazonosítókkal, nincs tényleges konszenzus-véglegesség, valós PoW, aláírás, általános UTXO vagy energiafogyasztás. A P95 feltételes inclusion, a tx/s nem finalized TPS; a bájtértékek modellezettek. A 6 mag rövid futása nem általánosítási bizonyíték. Gazdasági integráció és az első tanulmánnyal való összefésülés továbbra is hátravan.

## English summary

v0.14 removes the representative-only parent filter. All locally accepted blocks at neighboring coordinates can be considered, including nonrepresentatives; the target site remains locally unoccupied. Exactly two actually linked parents from distinct neighboring FCC sites form a triangle. Parent-pair ranking, transport, block acceptance, workloads, resources and controller are inherited unchanged. Twelve new matched runs (six seeds, two profiles); 24 archived v0.13 rows are the comparison reference, with four re-executed controls matching all 87 deterministic fields. All 6626 new blocks survive and all runs converge after actual message drain. The extension selects 326 nonrepresentative parent references and reaches about 98.10%/96.49% of free DAG-6 shift/stress included throughput, essentially matching the restricted v0.13 variant. No demonstrated general superiority, online finality or security equivalence. The proposed time-based extra reference is separate future research, not implemented. A later known block may reference an earlier known block within an agreed time window regardless of spatial distance; no cyclic references or retrospective modification. Retain the two geometric parents and control the extra reference budget. A longer simulation and timestamp-validation rules are needed.

## Reproduction

Python 3, standard library. Run from this directory:

```sh
python build_v014.py
python experiment.py --models 3D_cross2 --workers 4 --out reproduced.csv
python experiment.py --models 3D_multi2 dag6 --seeds 81 --workers 4 --out reproduced_controls.csv
python summarize.py
```

`cross_results.csv`: 12 new main rows. `reference_v013.csv`: 24 archived paired controls. `control_results.csv`: four control reruns. `verification.csv`: equality checks. `summary.csv`: grouped means. Compare by model/profile/seed/arm, not order. CPU runtime excluded from verification. No external compute used.
