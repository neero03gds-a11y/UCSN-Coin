# UCSN block_geometry v0.17 — tetrahedral center / temporal sibling blocks

2026-12-09 · EXPLORATORY / PROPOSED. A C2 mellett két középponti változat; no economic or consensus decision. No previous versions modified.

## Magyar összefoglaló

A felhasználó felvetése: a tetraéder középpontjába helyezett időblokk három térbeli csúcshoz és egy másik térbeli cella időtestvéréhez kapcsolódik. A v0.16 C2 modellje és szabad DAG-2/6 a kontroll. A hálózati transport, erőforrások, tranzakciók, időablak és szabályozás változatlan.

### Pontos geometria és szabályok

- A középpont a négy különböző, páronként egységnyi FCC-éltávolságú geometriai csúcs koordinátájának átlaga. A három kiválasztott csúcs között mindhárom tényleges hash-él már létezik. A negyedik csúcs lokálisan ismert, de nem kötelező közvetlen előd; ez a kísérletben eltárolt geometriai bizonyíték, nem a blokkhash-ben külön hitelesített adat. Például (0,0,0), (1,1,0), (1,0,1), (0,1,1) középpontja (0.5,0.5,0.5).
- A normál blokképítés csak az eredeti FCC egész koordinátás pontokat használja; a középpontok fél-egész koordinátáit nem tekintjük rendes FCC szomszédoknak. Szabad logikai rétegek: a helyileg üresnek ismert középpont választható, párhuzamos építésből létrejövő azonos koordinátás blokkok mind megmaradnak.
- Az örökölt, tranzakciót tartalmazó blokképítési lehetőségek 20%-ára önálló determinisztikus hash-szerepválasztás (nonce-ból); ha nincs megfelelő, lokálisan üres középpont, normál blokképítés. A 20% kísérleti választás, nem minden cellára kötelező teljes lefedés; nincs külön bányászati kapacitás, jutalom vagy ingyenes segédblokk. A célpont-választás örökölt kapacitásfüggő preferencia/fallback. Egy adott középpontnál a lehetséges hash-kapcsolt háromcsúcsos lapok között a maximális őshalmaz, majd mélység/hash determinisztikus rangsor dönt. A megvalósítás nem használ ismeretlen, jövőbeli blokkokat.
- A középponti blokk három helyi elődje mellett legfeljebb egy másik középponti blokkhoz kapcsolódik (más koordináta, már ismert és függőségileg elfogadott, 0 < időeltérés <= 30 s). C2-szerű maximális többlet-őshalmaz, nulla haszonnál nincs időél; egyezéskor folytonos FCC-távolság-proxy, idő, hash. A proxy max(max(|delta|), sum(|delta|)/2), fél-egész középpontnál nem egzakt gráftávolság. Időtestvér hiányában a három térbeli hivatkozás elegendő.
- **C2-T1** (`3D_center_t1`): a normál FCC blokkok továbbra is C2 szerint épülnek, két geometriai előd és opcionális, maximális többletelérésű időelőd. Az időelőd középpont is lehet. A középponti blokk külön három geometriai + opcionális időtestvér elődöt kap. Normál–középponti időélek tehát megengedettek.
- **C2-T2** (`3D_center_t2`): kizárólag középpont–középpont időélek. A normál blokkok csak két rendes FCC-előddel épülnek, ezért középponti blokkok nem lehetnek normál blokk ősei. Ez tudatos szigorú izoláció, nem a középponti elképzelés minden lehetséges megvalósítása; a helyi visszacsatolás külön jövőbeli hipotézis.
- **C2**, **DAG-2**, **DAG-6**: eredeti v0.16 azonos bemenetű archivált kontroll. C2 két hash-kapcsolt FCC-előd + opcionális független időelőd a maximális többlet-őshalmaz alapján; DAG tip-first. A középponti változatok kiterjesztik az eredeti háromszögzárást, minden középponti blokk három már összekapcsolt csúcshoz hivatkozik. A hash-hivatkozás sosem mutat előre.

### Azonos körülmények

16 ismert virtuális peer, 80 bootstrap blokk, 40 tx/blokk, 250 B/tx, 3×24 s terhelés + 24 s regeneráció + tényleges message drain. Shift 100/420/220 tx/s, stressz 100/500/220 tx/s; azonos Poisson blokképítési lehetőségek, változó kapacitás és churn, közös portkorlát. FCC P2P overlay mindegyik modellnek, v0.7 nyolcjelöltes csillapított gyorskapcsolatok, v0.5 self, v0.12 pull 30 s kezdeti timeout és dedup. 30 s gördülő időablak. A középpont koordinátája ugyanabban a becsült 3-koordinátás méretmodellben szerepel; minden további hash-hivatkozás 32 B. Az időbélyeg és a negyedik csúcs bizonyítékának valódi kriptográfiai formátuma nincs implementálva.

30 összehasonlított eset: 12 új hosszú futás (T1/T2 × shift/stress × 101–103 mag), 18 archivált v0.16 kontroll. Két rövid pilot (shift/101, 12 s fázis) és négy sikeresen rögzített hosszú reprodukció (stress/101, C2/T1/T2/DAG-2) nem része a 30-nak. Az első ismétlés logja megmaradt, CSV-je üres lett; a négy ellenőrzést ezért újrafuttattuk és a `checked_repeat.csv` fájlban rögzítettük. A két archív kontroll 112 determinisztikus közös mezőben, a két új modell 122 mezőben pontosan egyezett (CPU-idő kizárva). Összesen 561 600 szintetikus érkezés, 546 263 egyedi elszámolás futásonként összegezve, 33 930 előállított és megtartott új blokk; minden eset 16/16 peer egyezés tényleges kiürítés után. A 12 új futás 224 640 érkezést, 218 360 elszámolást, 13 569 új blokkot tartalmaz. Ebből 2781 középpont, 2731 középponti időtestvér-hivatkozás. Nincs külön erőforrás.

### Eredmények (3 párosított mag átlaga)

| Modell | Shift tx/s | Stress tx/s | Shift legkorábbi tx/s | Stress legkorábbi tx/s | Stress teljesítés | Stress kB/tx |
|---|---:|---:|---:|---:|---:|---:|
| C2 | 200.71 | 192.44 | 209.13 | 198.29 | 95.56% | 14.32 |
| T1 | 198.18 | 188.49 | 209.53 | 197.26 | 95.34% | 14.35 |
| T2 | 189.86 | 178.93 | 209.70 | 197.10 | 95.03% | 14.41 |
| DAG-2 | 200.99 | 192.98 | 210.02 | 198.50 | 95.50% | 14.26 |
| DAG-6 | 200.75 | 192.46 | 210.15 | 197.71 | 95.55% | 14.39 |

| Stressz | Átlag előd | Irányítatlan hop | Irányított elérés (512 pár/futás) | Átlag korábbi új blokk-őshányad | Legkorábbi inclusion P95 (s) |
|---|---:|---:|---:|---:|---:|
| C2 | 2.98 | 4.360 | 36.13% | 43.82% | 37.05 |
| T1 | 3.20 | 4.375 | 29.30% | 37.80% | 37.58 |
| T2 | 2.40 | 6.479 | 2.08% | 3.75% | 37.17 |
| DAG-2 | 2 | 8.484 | 42.25% | 51.75% | 36.38 |
| DAG-6 | 6 | 5.710 | 43.62% | 53.97% | 37.03 |

Stressz T1/T2 átlag 242.67/239.33 center blokk, 240/237.33 időtestvér-hivatkozás. A T1-ben 46 normál időél mutat középponti blokkra; átlag 929.67 normál blokknak középpont az egyik őse. T2-ben egyik normál blokknak sincs középponti őse (a megadott szabály ezt kizárja). A középponti időelőd átlagosan 129.39/102.92 korábbi blokkot ad hozzá a három térbeli előd uniójához. Az időtestvér kapcsolata tehát működik, de a T2 elődtörténete nem terjed vissza a külső blokképítésbe. T1 stresszben a C2-höz képest -2.05% örökölt tx/s, -0.52% legkorábbi tx/s, -6.84 százalékpont irányított elérés. T2 -7.02% örökölt tx/s, -0.60% legkorábbi tx/s, -34.05 százalékpont elérés. Az új szereparány a későbbi paraméterkutatás tárgya; e futásokban 20–21% center arány jött létre, fallback nélkül. Nincs bizonyított előny. C2 a jelenlegi saját geometriai alap, DAG-2 erős kontroll.

### Korlátok

A `tx_per_s` a mélység/hash sorrendben utólag elszámolt tranzakciók blokkidejéből számolt mutató, nem véglegességi TPS. A kronologikus mutató az első időrendi előfordulásra vonatkozik. A blokkgráf úthossza irányítatlan offline diagnosztika, nem fizikai P2P útvonal. Különböző mélységi sorrend miatt a két TPS eltérhet. A három mag és az egyetlen 20%-os szereparány nem bizonyít statisztikai vagy általános fölényt. Nincs valódi PoW, aláírt/függő UTXO, időbélyeg-konszenzus, energia-, CPU- vagy memóriaigény mérés, nyílt tagság vagy biztonságegyenértékű konszenzus. A portfoglalás és a blokkterjesztés a v0.16 költségmodelljét örökli. T2-ben a normál blokkok nem hivatkozhatnak középpontokra; lokális középponti előd és időtestvér-gyakoriság külön kísérlet lehet, nem igazolt megoldás. A szabályozás, gazdaság és korábbi verziók nem módosultak. Külső számítási erőforrás nem kellett.

## English summary

v0.17 compares the existing C2 and free DAG-2/6 with two actual tetrahedral center-block variants under identical v0.16 workloads, communication, block proposal budget, and 30 s rolling temporal window. A center lies at the centroid of four known regular FCC tetrahedral vertices; it references three vertices forming a real linked face and optionally one known recent remote center maximizing additional causal ancestors. The fourth vertex is recorded as geometry evidence, not cryptographically committed separately in this toy model. A deterministic 20% role draw uses ordinary proposal capacity (no additional mining). T1 retains ordinary C2 time links including possible center targets; T2 allows only center-to-center time links and ordinary spatial-only two-parent triangles, so ordinary blocks have no center ancestors. All parallel layers remain allowed. 12 new long runs + 18 matched archival controls, four exact checked reruns, two excluded short pilots. All 30 runs retain every block and converge after actual drain. C2 retains the best overall geometric result. T1 is close but has more references and lower directed reach; T2 loses directed reach because ordinary growth does not inherit the centers' histories. Chronological inclusion throughput remains close across all five. No finality, physical network, energy or safety superiority claim. No protocol or economic decision. See Hungarian details and CSVs.

## Reproduction

Python 3, stdlib only. Run from this directory. The inherited sources match the v0.16 archive byte-for-byte, and generated engines can be rebuilt.

```sh
python build_v015.py
python build_v016.py
python build_v017.py
python experiment.py --seeds 101 102 103 --models 3D_center_t1 3D_center_t2 --phase-seconds 24 --workers 4 --out reproduced_new.csv
python experiment.py --seeds 101 --models 3D_time_coverage dag2 3D_center_t1 3D_center_t2 --profiles stress --phase-seconds 24 --workers 4 --out reproduced_checks.csv
# Optional all 30 fresh runs:
python experiment.py --seeds 101 102 103 --phase-seconds 24 --workers 4 --out reproduced_all.csv
# Extract raw_results.zip for the archived input and measured CSVs, then:
python summarize_v017.py
```

Compare by model/profile/seed (CPU runtime excluded). `raw_results.zip`: results_new.csv, archive_controls.csv, checked_repeat.csv, pilot.csv, main_results.csv. `summary.csv`, `paired_deltas.csv`, `verification.csv` are derived. Full local ZIP includes all raw CSVs and generated engines. No user machine or external compute used.
