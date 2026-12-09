# UCSN block_geometry v0.16 — mixed triangles and marginal causal coverage

2026-12-09 · EXPLORATORY / PROPOSED. User requested the v0.16 eight-model experiment and deferred the central tetrahedral time-connector idea. No economic or final consensus decisions. No modifications to earlier versions.

## Magyar összefoglaló

A v0.15 kontrollált kísérletének folytatása. Az eredeti FCC-rács, a koordináták többrétegű használata és a 30 s-os gördülő időablak megmarad. A geometriai hely nem kizárólagos; az új blokk csak helyileg üresnek ismert koordinátán épül. Az időbeli hivatkozás kizárólag már helyileg ismert, függőségileg elfogadott blokkra mutat. A 3D főkönyv és a fizikai P2P overlay külön gráf.

### Nyolc modell

- A (`3D_cross2`): a v0.14 két kapcsolt, közvetlen FCC-elődje, változatlan.
- B1 (`3D_mixed_distance`): pontosan két előd, az egyik közvetlen térbeli szomszéd, a másik nem szomszédos és eltérő koordinátájú. Mindketten a gördülő 30 s-os ablakban vannak, és egymás között már hash-él van (bármelyik kauzális irány). A jelölt kiválasztása a távoli előd FCC-távolsága, majd idő/hash szerint. A target frontier a hagyományos térbeli háromszögek és a lehetséges vegyes háromszögek helyileg üres célpozícióinak uniója. A kiválasztott pozíción előnyben részesíti a vegyes párt; ha nincs ilyen, tiszta geometriai háromszögre tér vissza. Ez a B1/B2 közös, kísérleti implementációs döntése.
- B2 (`3D_mixed_coverage`): ugyanez, de a két jelölt és őseik egyesített halmazának elemszámát maximalizálja, utána a B1 rangsor dönt. A meglévő közvetlen él miatt a két előd őshalmaza egymásba ágyazott: a közös háromszög nem egyesít két független történetet, a választás a nagyobb elődtörténet kiválasztását jelenti.
- C1 (`3D_time1`): v0.15 4D-A, két összekapcsolt térbeli előd és egy opcionális, távoli, 30 s-on belüli előd, a legnagyobb FCC-távolság szerint.
- C2 (`3D_time_coverage`): a C1 kötelező térbeli elődpárja változatlan. A távoli időbeli előd a `|H(C) \\ (H(A) ∪ H(B))|` értékét maximalizálja, ahol H a blokk és minden őse. Azonos nyereségnél a távolság, idő, hash dönt. Nulla többletnyereség vagy alkalmas jelölt hiányában nincs harmadik referencia. Az opcionális harmadik elődnek nem kell már összekapcsolódnia az első kettővel. A választás csak a helyileg elfogadott elődöket használja; az immutable őshalmazokat bitset cache számítja, a jelölt ősei már helyileg ismertek.
- Szabad `dag2`, `dag3`, `dag6`: tip-first, majd mélység/hash sorrendben legfeljebb 2/3/6 előd. A közös 80 DAG-bootstrap blokk a v0.15 6 elődös alapja; a korlát az új blokkokra vonatkozik. A szabad DAG egyszerűsített elfogadása nem bizonyítottan biztonságegyenértékű konszenzus.

### Mérési feltételek

Változatlan v0.15 hosszú feltételek: 16 peer, FCC P2P overlay, v0.7 nyolcjelöltes csillapított shortcut, v0.5 self vezérlés, v0.12 pull blokkterjesztés (30 s kezdeti timeout), dedup, közös portkorlát, 40 tx/blokk, 250 B/tx, extra hash 32 B. Azonos exogén forgalom, Poisson lehetőség, churn, kapacitás magonként és profilonként. Három 24 s-os fázis, 72 s beérkezés + 24 s regeneráció, majd a hálózati sorok tényleges kiürítése. Shift 100/420/220 tx/s, stressz 100/500/220. A részleteket az előző v0.15 README rögzíti.

48 összehasonlított feltétel (8 modell × 2 profil × 3 mag: 101–103). 24 új hosszú futás (B1/B2/C2/DAG-2) és 24 változatlan v0.15 kontrollsor. A négy shift/101 kontrollt (A/C1/DAG-3/DAG-6) újrafuttattuk: mind a 107 örökölt determinisztikus mező egyezett. A 48 sorból így 28 friss mérés, 20 archivált kontroll. Két további hosszú stress/101 reprodukció (B2, C2) mind a 112 determinisztikus mezőben egyezett, CPU-idő kivétel. Négy rövid (12 s fázis) pilot, két reprodukció nem része a 48-as összevetésnek. A fő összevetés 898 560 ismételt szintetikus érkezés, 873 693 egyedi/futás elszámolt esemény, 54 371 létrehozott és megmaradt új blokk. Minden sorban 16/16 peer azonos blokkhalmazt ismert az üzenetsorok kiürítése után. A `provenance` oszlop egyértelműen megjelöli az archivált vagy új mérés eredetét. Ez nem 48 teljesen új futás és nem független holdout; az azonos magok kifejezetten párosított összehasonlítást tesznek lehetővé.

### Eredmények (3 párosított mag átlaga)

| Modell | Shift tx/s | Stress tx/s | Shift legkorábbi tx/s | Stress legkorábbi tx/s | Stress teljesítés | Stress kB/tx |
|---|---:|---:|---:|---:|---:|---:|
| A | 190.44 | 178.43 | 209.75 | 194.19 | 94.74% | 14.55 |
| B1 | 187.79 | 177.13 | 209.88 | 195.30 | 95.25% | 14.41 |
| B2 | 188.36 | 178.30 | 209.83 | 195.43 | 95.21% | 14.42 |
| C1 | 199.43 | 190.99 | 208.98 | 198.27 | 95.61% | 14.33 |
| C2 | 200.71 | 192.44 | 209.13 | 198.29 | 95.56% | 14.32 |
| DAG-2 | 200.99 | 192.98 | 210.02 | 198.50 | 95.50% | 14.26 |
| DAG-3 | 200.96 | 189.33 | 210.00 | 195.05 | 95.01% | 14.49 |
| DAG-6 | 200.75 | 192.46 | 210.15 | 197.71 | 95.55% | 14.39 |

| Stressz | Átlag előd | Irányítatlan átlagos hop | Irányított elérés (512 pár/futás) | Átlag korábbi új blokk-őshányad |
|---|---:|---:|---:|---:|
| A | 2 | 10.385 | 1.43% | 1.86% |
| B1 | 2 | 9.822 | 1.69% | 2.56% |
| B2 | 2 | 11.576 | 1.95% | 2.91% |
| C1 | 3.00 | 4.435 | 10.81% | 13.65% |
| C2 | 2.98 | 4.360 | 36.13% | 43.82% |
| DAG-2 | 2 | 8.484 | 42.25% | 51.75% |
| DAG-3 | 3 | 7.727 | 43.23% | 54.02% |
| DAG-6 | 6 | 5.710 | 43.62% | 53.97% |

Az első mérőszám az örökölt depth/hash szerint rendezett utólagos elszámolás, nem online véglegességi TPS. A kronologikus tx/s ugyanazon megtartott blokkok között az első időrendi tranzakcióelőfordulást veszi alapul. C2 a DAG-6 örökölt tx/s-ának 99.98%/99.99%-át éri el (shift/stress); az időrendi mutatóban shiftben −1.02, stresszben +0.57 tx/s. C2 stresszben a C1-hez képest az időrendi tx/s csak +0.019, a mintavételezett kauzális elérés +25.33 százalékpont (mindhárom magban javul). A normál kauzális elérés C1 14.97%, C2 49.41%, DAG-2 57.68%, DAG-6 57.75%. Stresszben C2 23.64%-kal rövidebb irányítatlan utat mutat a DAG-6-nál, de kisebb kauzális elérést; DAG-2 teljesítménye és becsült bájt/tx-e ennél is kedvezőbb. A C2 stresszben átlagosan 59.89 új őst ad a kiválasztott időbeli előddel; a B2 vegyes pár távoli elődje csak 0.78 új őst ad az adott térbeli elődhöz viszonyítva. B1 és B2 átlagosan 551/558 vegyes blokkot hoz létre stresszben, a többi tiszta háromszög. Az új futások `exact_directed_reach` mezője az összes különböző új blokk párra pontos őselérési arányt is tartalmaz (C2 stressz 34.35%, DAG-2 40.31%; az archivált soroknál az új mező hiányzik). A teljes, mind a három magra kiterjedő összehasonlításban a korábbi 512 páros mintát használjuk. Az átlagos korábbi blokk-őshányad más nevezővel számolt mérőszám.

**Következtetés:** a C2 a legjobb geometriai jelölt az eddigi vizsgált változatok között, de nem igazolt fölény a szabad DAG-2/6 fölött. A vegyes, közvetlenül összekapcsolt kétszülős háromszög redundáns elődtörténete megmagyarázza a csekély kauzális többletet. A geometriai háromszög és a független, maximális többletelérésű időbeli előd együtt ígéretesebb. A különbségek rövid, hárommagos kísérletek, nem statisztikai vagy konszenzusbiztonsági bizonyítás. A C2 kiválasztásának futásideje és memóriaköltsége külön vizsgálandó, a bitset egy közvetlen szimulációs implementáció, nem skálázott node-protokoll. A 16 peeres háló, a portfoglalás, a szintetikus független tranzakciók, a becsült üzenetméretek és a szimulált időbélyegek a v0.15 korlátait öröklik. Nincs valódi PoW, aláírás, egymástól függő UTXO, időbélyeg-konszenzus, online véglegesség, nyílt tagság vagy fizikai energiahatékonysági mérés. A rövid hash-gráfút nem fizikai P2P gyorsulás.

### Külön későbbi hipotézis (nem vizsgáltuk)

A felhasználó felvetése: a tetraéder közepére helyezett időkapcsoló blokk, amely mindhárom megjelölt csúcshoz kapcsolódik. A pontos geometria (a tetraéder négy csúcsú; a három csúcs lehet egy lap) és a kapcsolódási szabály később tisztázandó. Nem része a v0.16 implementációjának, nem fogadott protokollszabály.

## English summary

v0.16 isolates parent selection using the same v0.15 long workload. A and C1 are unchanged, B1/B2 replace two spatial references with one spatial plus one remote recent reference if a linked pair exists; their frontier is the union of eligible spatial and mixed vacant-as-known coordinates. C2 retains the mandatory spatial triangle and selects one optional remote recent parent maximizing new ancestors (skip zero gain). B2 maximizes the union of ancestors of an already-linked pair; its nested ancestry explains the structural redundancy. Free DAG-2/3/6 are tip-first controls. All candidate selection uses only locally accepted blocks and immutable ancestor bitsets. 24 new long cases plus 24 matched v0.15 controls, four of which were rerun with 107 identical deterministic fields; two fresh repeats match 112 fields. 48 comparable conditions, 898,560 synthetic arrivals, all blocks retained and all peers converge after actual drain. C2 reaches almost the same historical throughput as DAG-6 with ~3 references, and a 4.36 vs 5.71 undirected mean hop count under stress; directed reach 36.13% vs 43.62%. DAG-2 is also competitive and slightly faster in the mean; chronological inclusion is essentially equal across C1/C2/free DAG-2/6. No general superiority or real finality claim. The user-proposed central tetrahedral time connector is deliberately deferred. See Hungarian details and raw files for precise assumptions and metrics.

## Reproduction

Python 3, standard library. The nine inherited source files are byte-preserved from v0.15. Generate both derived engines:

```sh
python build_v015.py
python build_v016.py
python experiment.py --seeds 101 102 103 --models 3D_mixed_distance 3D_mixed_coverage 3D_time_coverage dag2 --phase-seconds 24 --workers 4 --out reproduced_new.csv
python experiment.py --seeds 101 --models 3D_cross2 3D_time1 dag3 dag6 --profiles shift --phase-seconds 24 --workers 4 --out reproduced_controls.csv
python experiment.py --seeds 101 --models 3D_mixed_coverage 3D_time_coverage --profiles stress --phase-seconds 24 --workers 2 --out reproduced_repeats.csv
```

`raw_results.zip`: extract `archive_controls.csv`, `executed_long.csv`, `repeat_v016.csv`, `pilot_v016.csv`, `main_results.csv`. `python summarize_v016.py` regenerates provenance-aware main results, summaries, deltas and verification. Reproduced CSV ordering and `cpu_s` naturally differ. To reproduce all 48 without archived controls use `python experiment.py --seeds 101 102 103 --phase-seconds 24 --workers 4 --out full_reproduced.csv`. Compare by model/profile/seed. All computation performed within ChatGPT local research runtime; no user machine or external compute used.
