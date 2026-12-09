# R2 — kiválasztási döntés / research baseline selection

2026-12-09 · **Elfogadott kutatási kiindulópont / Selected research baseline**.
Nem végleges hálózati protokoll, konszenzus- vagy gazdasági döntés.
A DAG-2 kötelező összehasonlító kontroll marad.

## Magyar

### Döntés és előzmények

A v0.16 C2 a két térbeli előd és egy független, maximális többletőselérhetőségű időbeli előd kombinációja. A v0.17 középponti időblokkjai nem javították érdemben a teljesítményt. A v0.18 rugalmas változatai közül az R2 (`3D_relax2`) a kiválasztott geometriai kutatási alap; a v0.19 a választás korlátait is megmutatta. A további térbeli munkaszervezési kutatás ehhez és a szabad DAG-2 kontrollhoz kapcsolódik.

### R2 működési szabályai (jelenlegi szimulációs implementáció)

- Többrétegű FCC rács; lokálisan üresnek ismert célkoordináta, legalább két különböző foglalt közvetlen szomszédkoordinátával. Párhuzamos építésnél a koordináták nem kizárólagosak.
- Két, különböző koordinátájú, helyileg elfogadott térbeli előd 1–2 rácslépésnyire. Nem szükséges közöttük korábbi közvetlen hash-él.
- A két térbeli előd mohó kiválasztása az újonnan elérhető őshalmaz nagysága szerint. Az előd maga is része az őshalmaznak.
- Opcionális harmadik, távoli előd: gördülő 30 másodperces ablakból, már helyileg elfogadott blokkok közül, pozitív többletőselérhetőség esetén. Nem azonos koordinátájú vagy közvetlen szomszéd. Nem ír vissza régi blokkot.
- A hash-elődhivatkozás kauzális; a szabad rétegközi választás megmarad. A mohó keresés nem igazolt globális optimum. A rádiusz, időablak és rangsor kutatási paraméterek.

### Kiválasztási indok

Az R1 rövidebb utat és kis elszámolási TPS-előnyt adott, de alacsonyabb irányított eléréssel. Az R3 irányított elérése magasabb, de útjai hosszabbak, és a természetes háromszögzárások aránya 2,06%-ra esik. Az R2 megőrzi a lokális, geometriai szervezettséget, miközben lazítja a redundáns háromszögkényszert. Pontos összes-páros irányított elérése a C2-höz képest 34,35%-ról 39,55%-ra nő (+5,20 százalékpont, +15,1% relatív), mindhárom stresszmagban javul. Az irányítatlan úthossz lényegében változatlan (4,36 → 4,37). A választás nem TPS-fölényen alapul.

### v0.18 – stressz, három párosított mag átlaga

| Modell | Utólag elszámolt tx/s | Első időrendi blokk tx/s | Mintás irányított elérés | Pontos irányított elérés | Irányítatlan út | Előd/blokk |
|---|---:|---:|---:|---:|---:|---:|
| C2 | 192,44 | 198,29 | 36,13% | 34,35% | 4,36 | 2,98 |
| R1 | 193,05 | 198,23 | 37,50% | 37,00% | 4,29 | 2,99 |
| R2 | 192,63 | 197,84 | 40,89% | 39,55% | 4,37 | 2,97 |
| R3 | 190,92 | 196,82 | 43,75% | 41,28% | 5,14 | 2,34 |
| DAG-2 | 192,98 | 198,50 | 42,25% | 40,31% | 8,48 | 2,00 |
| DAG-3 Opt. | 191,52 | 197,05 | 43,55% | 41,73% | 8,74 | 2,34 |

R2 változó terhelésben 200,03 utólag elszámolt tx/s, stresszben 95,49% teljesítés a 96 s-os blokképítési határig, 14,35 kB/egyedi tx. 48 fő összehasonlítás (24 új + 24 archivált), 3 sikeres reprodukciós ellenőrzés.

### v0.19 – kapacitásvizsgálat

| Átlag offered tx/s | R2 időrendi tx/s | DAG-2 időrendi tx/s | R2 teljesítés | DAG-2 teljesítés |
|---:|---:|---:|---:|---:|
| 68,33 | 67,20 | 67,20 | 100,00% | 100,00% |
| 136,67 | 130,27 | 130,58 | 99,98% | 99,99% |
| 205,00 | 173,12 | 174,55 | 97,72% | 98,00% |
| 273,33 | 197,84 | 198,50 | 95,49% | 95,50% |
| 410,00 | 258,98 | 254,19 | 78,85% | 78,04% |
| 546,67 | 325,06 | 324,80 | 69,49% | 69,36% |

410 tx/s átlagterhelés mellett: R2 4,4089 vs DAG-2 9,4525 átlagos irányítatlan lépés (−53,4%); pontos irányított elérés 34,46% vs 35,00%; 2,96 vs 2 előd/blokk; jelenlegi Python előd-/pozíciókeresési CPU 2,4942 vs 0,1405 ms/blokk (17,75×), becsült hálózati forgalom 15,5361 vs 15,6335 kB/egyedi tx, P95 első blokkba kerülés 48,30 vs 48,61 s. A 36 futás mindegyikében a 16 peer blokkhalmaza megegyezett kiürítés után. A 18 helyreállított sor és hat v0.18 kontroll ellenőrzése a v0.19-ben dokumentált.

**Korlátok:** nincs igazolt általános kapacitás- vagy biztonsági fölény. A mérés 16 peer, három seed, rövid változó terhelés, 40 tx/blokk, közös fizikai overlay, szintetikus független tranzakciók, utólagos determinisztikus elszámolás. Az időrendi TPS nem véglegességi TPS; a feltételes P95 nem számol a kimaradt tranzakciókkal. A kiválasztási CPU-költség nincs visszacsatolva a virtuális kapacitásba. A hash-gráf irányítatlan útja nem fizikai P2P út. Nincs valódi PoW, aláírás, függő egyenleg/UTXO, online konszenzus-véglegesség, konszenzusszintű timestamp-szabály, éles energia- vagy memória-benchmark. Az R2 nem végleges protokoll.

### Következő fejlesztési feltétel

A térszerkezet hasznát kommunikációs többútvonalas továbbítással, regionális munkamegosztással, hitelesített állapotkezeléssel és távoli szinkronizációval kell ténylegesen kihasználni. Egyenlő összkapacitás, kapcsolati költség, terhelés és azonos feldolgozási/elszámolási mechanizmus mellett kell mérni az R2-t és a szabad DAG-ot; a geometria nélküli regionális kontroll szükséges. Ha nincs nettó szerkezeti előny, egyszerűsíteni vagy újraválasztani kell. A gazdasági M01–M02 és egyéb elfogadott szabályok változatlanok.

## English

R2 (3D_relax2) is the selected **research baseline**, not a production consensus decision. It preserves the multilayer FCC frontier and two locally accepted spatial parents at distinct coordinates within 1–2 lattice hops, without mandatory triangle closure, and an optional causal rolling-30-second remote parent with positive marginal ancestor coverage. Greedy coverage is not a globally optimal algorithm.

The selection is a structural compromise: exact directed coverage improves from 34.35% (C2) to 39.55% (+5.20 pp / +15.1% relative), retaining approximately the same undirected path length (4.36–4.37). R1 has slightly shorter paths but lower coverage; R3 has higher coverage but looser geometry and longer paths. Tables above report matched v0.18/v0.19 measurements. At 1.5× stress, R2 achieves 258.98 chronological included tx/s vs DAG-2 254.19 (+1.89%), but no consistent overall capacity advantage; its undirected graph distance is 4.4089 vs 9.4525 and exact directed coverage 34.46% vs 35.00%. Current Python parent/position selection costs ~17.75× more, not charged to modeled capacity. Both use the same physical overlay. These are exploratory measurements, not finalized TPS, measured physical network speed, proven consensus/security, or a steady-state maximum.

Keep free DAG-2 as the primary control. Evaluate multipath transport, regional work and state partitioning, reservation, atomic cross-region settlement and state-proof/synchronization under matched resource budgets. No economic rule changes.

## Reproducible sources / Források

- [v0.16 — C2](./v0.16/README.md), commit `40a50b8`.
- [v0.17 — center blocks](./v0.17/README.md), commit `24534ed`.
- [v0.18 — relaxed geometry](./v0.18/README.md), commit `8a1814b`; [summary](./v0.18/summary.csv).
- [v0.19 — capacity sweep](./v0.19/README.md), commit `eb779c2`; [summary](./v0.19/summary.csv).
