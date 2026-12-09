# UCSN block_geometry v0.15 — spatial and temporal triangle closure

2026-12-09 · EXPLORATORY / PROPOSED. Preserve v0.14 unrestricted logical-layer parent selection and two mandatory spatial FCC references. Add an optional causal rolling 30-second temporal connection or triangle. This is not a production protocol, a physical fourth dimension, or an approved consensus/economic decision.

## Magyar összefoglaló

A v0.14 többrétegű FCC-blokkgráfját kiegészítjük a létrejött időpont szerint is közeli, de térben nem szomszédos blokkok közötti hivatkozásokkal. Minden új blokk két ténylegesen hash-kapcsolattal összekötött, különböző koordinátájú közvetlen térbeli előddel szabályos FCC-háromszöget zár le. A geometriai helyek továbbra sem kizárólagosak, a szabad rétegközi választás megmarad. Az építés csak a lokálisan üresnek ismert koordinátákon indul; a rétegződés a párhuzamos építésből és eltérő helyi nézetből ered. Az új távoli hivatkozás nem írja át a már létrejött blokkot. Az időablak az eseményszimulátor valódi létrehozási idejét használja; az örökölt blokkhash nem köti kriptográfiailag az időbélyeget, a konszenzusszintű timestamp-validálás nem implementált.

### Modellváltozatok

- `3D_cross2`: változatlan v0.14, pontosan két geometriai előd.
- `3D_time1` (4D-A): a két térbeli előd mellett legfeljebb egy, már lokálisan ismert és függőségileg elfogadott, az elmúlt 30 másodpercben létrejött, nem közvetlen térbeli szomszéd blokk. A jelölt kiválasztása a legnagyobb FCC-rácstávolság, majd frissebb idő és hash szerint történik. Ezzel esetenként időbeli háromszög is kialakul, de az nem kötelező.
- `3D_time_triangle` (4D-B): a két térbeli előd mellett időbeli háromszög zárható, ha létezik megfelelő, már összekapcsolt elődpár. Minden résztvevő időpontja a gördülő 30 s-os ablakba esik; legalább egy új, távoli referencia szükséges. Először az egyik friss geometriai előddel már hash-kapcsolatban álló távoli jelöltet keressük (egy új hivatkozás); ha nincs, két egymással már hash-kapcsolatban álló távoli jelöltet választunk (két új hivatkozás). Determinisztikus távolság/idő/hash rangsor. Megfelelő jelölt hiányában az új blokk csak a térbeli két elődöt kapja. Az ismert, szintetikus bootstrap blokkok időbeli referenciaként kizártak. Minden új temporális referencia időben visszafelé mutat. A térbeli elődpár kiválasztásánál külön ellenőrizzük, hogy az egymás közti él is FCC-szomszédság, nehogy egy távoli időbeli él téves geometriai háromszögnek minősüljön. Nem kell kötelezően külön időbeli háromszöget kialakítani minden blokknál.
- `dag3`, `dag4`, `dag6`: szabad DAG, lokális tip-first, majd ismert mélység/hash sorrendben legfeljebb 3/4/6 új előd, az eredeti 80 közös, 6 elődös DAG bootstrapból indul. Az összehasonlító korlát az új blokkokra vonatkozik. Minden függőségileg érvényes blokk megmarad. Nem azonos biztonságú konszenzusok.

### Kísérleti feltételek

Az örökölt v0.14 motor változatlan 16 peer, FCC kommunikációs overlay, v0.7 nyolcjelöltes csillapított gyorskapcsolatok, v0.5 self, v0.12 pull azonosító-alapú blokklekérés (30 s kezdeti timeout), dedup, 4-es portfaktor, 40 tx/blokk. 250 B/tx, minden extra hash-hivatkozás becsült 32 B. Az időbeli élek a főkönyv hash-gráfjához tartoznak; nem adnak új fizikai P2P kapcsolatot. A hosszú kísérletben 3×24 s terhelés + 24 s regenerálódás + tényleges üzenetsor-kiürítés. A korábbi kiesési és visszatérési időpontokat kétszereztük, a terhelési ráták, sávszélesség és névleges Poisson blokkajánlati ráták változatlanok. Minden modell azonos bemenetet és erőforrást kap profilonként/magonként. Shift tx/s 100/420/220, stress 100/500/220. A részletes transport/szabályozási feltételek a v0.14-ben szerepelnek. Új magok 101–103, 2 profil × 6 modell × 3 mag = 36 fő futás. A négy rövid (12 s fázis, 81-es mag, shift) pilot és négy hosszú újrafuttatás külön marad. A két archív rövid kontroll 91, illetve 87 örökölt determinisztikus mezőben egyezik; mind a négy új hosszú reprodukció 107 mezőben egyezik (CPU-idő kizárva). 673 920 szintetikus érkezés, 654 415 elszámolt esemény, 40 771 létrehozott és megmaradt blokk összesítve, ismételt szimulált adatok. Minden fő futásban 16/16 peer azonos blokkhalmazt ismert a tényleges kiürítés után.

### Eredmények (három párosított mag átlaga)

| Modell | Shift tx/s | Stress tx/s | Shift legkorábbi blokk tx/s | Stress legkorábbi blokk tx/s | Stress teljesítés | Stress kB/tx |
|---|---:|---:|---:|---:|---:|---:|
| 3D_cross2 | 190.44 | 178.43 | 209.75 | 194.19 | 94.7% | 14.55 |
| 3D_time1 | 199.43 | 190.99 | 208.98 | 198.27 | 95.6% | 14.33 |
| 3D_time_triangle | 200.59 | 190.14 | 209.38 | 197.06 | 95.0% | 14.37 |
| dag3 | 200.96 | 189.33 | 210.00 | 195.05 | 95.0% | 14.49 |
| dag4 | 200.59 | 189.57 | 209.12 | 195.62 | 94.9% | 14.51 |
| dag6 | 200.75 | 192.46 | 210.15 | 197.71 | 95.6% | 14.39 |

A történetileg használt `tx_per_s` a mélység/hash szerint rendezett utólagos főkönyvben elsőként elszámolt tranzakciók blokk-létrehozási idejét veszi alapul. Az új hivatkozások megváltoztatják a mélységet és ezáltal a kiválasztott duplikátumpéldányt. A 4D-B történeti mutatója 5.3%/6.6%-kal nő a 3D_cross2-hez képest, mindhárom magban. Ez NEM azonos valódi feldolgozási gyorsulással. Az új `chronological_tx_per_s` ugyanazon megtartott blokkok között az első időrendi előfordulást használja, ezért kevésbé érzékeny a mélység/hash elszámolási sorrendre. Ebben a normál javulás nem igazolt (209.75→209.38); stresszben a 4D-B 194.19→197.06 (+1.5%), a 4D-A 198.27 (+2.1%). A DAG-6 197.71, tehát az eltérés csekély. A 4D-B a történeti mutatóban 99.92%/98.80%-át hozza a DAG-6 eredményének. A különbség nem bizonyít általános fölényt. Stressz legkorábbi blokk P95: 39.13 / 37.05 / 37.29 / 37.03 s (3D/A/B/DAG-6); teljesítési arány számításakor a ki nem dolgozott beérkezések is a nevezőben vannak. A szabad DAG-3 és DAG-4 új kapcsolati kerete az A/B modellekkel közel összevethető, de B átlagosan 3.38/3.43 elődöt használ, nem pontosan négyet.

### Blokkgráf szerkezete

| Stressz (3 mag) | Átlag új előd/blokk | Irányítatlan legrövidebb út | Irányított elérhető blokkpárok | Átlag korábbi új blokk-őshányad |
|---|---:|---:|---:|---:|
| 3D_cross2 | 2.00 | 10.385 | 1.4% | 1.9% |
| 3D_time1 | 3.00 | 4.435 | 10.8% | 13.6% |
| 3D_time_triangle | 3.43 | 4.459 | 8.5% | 7.6% |
| dag3 | 3.00 | 7.727 | 43.2% | 54.0% |
| dag4 | 4.00 | 6.958 | 42.8% | 54.3% |
| dag6 | 6.00 | 5.710 | 43.6% | 54.0% |

Futásonként 512 egyenletesen mintavételezett különböző új blokkpár, visszatevéssel a párok között; összesen 18 432 pár. Irányítatlan BFS mindkét irányban járhatja a hash-éleket, a kauzális BFS kizárólag az újabb blokktól az előd felé. A párminták népessége modellenként eltérhet. A korábbi új blokk-őshányadot pontos bitset-es összes elődhalmazból számoljuk, a bootstrap és az első új blokk kivételével; ez nem egyszerű pármintás hányad. A B modell rövidebb irányítatlan utakat hoz (stresszben -57.1% a v0.14, -21.9% a DAG-6 viszonylatában), de az irányított elérhetőség az A és különösen a szabad DAG alatt marad. A szabad DAG tip-first elődválasztása a régi ágak szélesebb integrálását teszi lehetővé. Az időbeli háromszög szándékosan már összekapcsolt elődöket használ, ezért az extra referencia részben redundáns lehet; a konkrét kiválasztási heurisztika mellett mért eredmény, nem általános matematikai ítélet. A B modell normál/stressz futásonként átlagosan 1051.67/1167.67 valódi új időbeli háromszöget záró blokkot hozott létre (97.6%/98.5% a létrehozott blokkokból); átlagos távoli rácstávolság 9.82/9.46. Egy blokkot legfeljebb egyszer számolunk itt akkor is, ha több háromszög létrejön. Az A 1077/1181.67 időbeli hivatkozásból 258.33/268.67 esetben mellékhatásként időbeli háromszöget is zár. 16 329 új időbeli referencia, 8 239 időbeli háromszöget záró blokk összesítve az A/B karokban. Nem jelent fizikai P2P gyorsulást. Stressz üzenetsor-kiürítés a 96 s horizonton túl átlagosan 223 s körüli mindegyik modellben; ez a jelentős kommunikációs korlát változatlan.

### Következtetés és korlátok

A tér-idő kapcsolódás az örökölt elszámolási mutatóban szűkíti a szabad DAG és a geometriai modell közti rést. A rövid irányítatlan utak egyértelmű szerkezeti eredmények. A B változat a geometriai elvet követi, de az A-nál több hivatkozással és kisebb irányított őseléréssel működik; a tényleges feldolgozási mutatók között nincs egyértelmű fölénye. Javasolt az A és B egyszerű kísérleti változatok megtartása, a temporal triangle véglegesítése nélkül. A jelen szimuláció nem tartalmaz valódi PoW-t, aláírásokat, függő UTXO tranzakciókat, gazdasági elszámolást, online konszenzust, időbélyegek konszenzusszabályát, nyílt tagságot, valós fizikai CPU/memória/energia-mérést. Rögzített 16 peer, három új mag, becsült wire méretek és örökölt portfoglalás. A hash-élek irányítatlan bejárása offline diagnosztika, nem kommunikációs útválasztás. A két kontroll között nem igazolt biztonságegyenértékűség. Az időbeli rangsor, opcionális kapcsolatkeret és 30 s ablak kísérleti döntések (a 30 s felhasználói felvetés). A régebbi források és gazdasági modell változatlanok.

## English summary

v0.15 adds optional nonlocal, causally known rolling 30-second references to the unrestricted multilayer FCC v0.14 graph. Two linked geometric parents are mandatory. Time1 permits one remote reference; time-triangle reuses a recent geometric parent if it links to a recent remote candidate, otherwise chooses two already linked remote candidates. A genuine temporal triangle contains the new block and two linked existing blocks within the 30-second window. Farthest FCC distance, then time/hash rank is experimental. The simulated timestamps are not cryptographically committed by the inherited hash format; no timestamp consensus is implemented. No physical overlay changes. Three fresh paired seeds, six arms, two workload profiles, 72 seconds of arrivals + 24 seconds recovery + real message drainage. All 36 main runs retain every new block and converge after drain. Four short pilots, four long reruns, two archive comparisons; all six deterministic comparisons pass. Time1/time-triangle reduce undirected hash-graph distances substantially; directed historical reach remains lower than free DAG-3/4/6. The triangle arm reaches 99.92%/98.80% of free DAG-6 historical settlement-ranked included throughput. Earliest chronological inclusion is much closer across models, as parent references change depth/hash ordering of duplicate transactions. No consistent throughput superiority or real finality/safety claim. See tables and exact CSVs above. Economic rules remain unchanged.

## Reproduction

Python 3, standard library. The preserved v0.14 `cross_sim.py` and six helper modules are provided unchanged. Generate `temporal_sim.py` and run:

```sh
python build_v015.py
python experiment.py --seeds 101 102 103 --phase-seconds 24 --workers 4 --out main_results.csv
python experiment.py --models 3D_cross2 3D_time1 3D_time_triangle dag6 --seeds 81 --phase-seconds 12 --profiles shift --out pilot.csv --workers 4
python experiment.py --models 3D_time1 3D_time_triangle --seeds 101 --phase-seconds 24 --profiles shift stress --out repeat_results.csv --workers 4
# If using the repository version, extract raw_results.zip for reference_short.csv.
python summarize.py
```

Compare rows by model/profile/seed (CPU runtime excluded). `raw_results.zip` contains main, pilot, reruns and archival reference rows; `summary.csv`, `paired_deltas.csv`, `verification.csv` are derived outputs. In the complete local ZIP the raw CSVs are also available directly. No external compute used.
