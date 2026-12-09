# UCSN block_geometry v0.13 — multilayer FCC block-DAG

2026-12-09 · EXPLORATORY / PROPOSED. User-selected continuation: permit multiple independently produced blocks at a geometric site, retain triangle closure, compare with the free DAG-6. No new economic rules, production consensus or final topology decision. The original v0.12 pull transport and v0.7 eight-candidate shortcut policy are retained.

## Magyar összefoglaló

A v0.12 mérésben a 3D főkönyv legnagyobb vesztesége az egy-pozíció-egy-blokk érvényességi szabályból származott. A v0.13 megszünteti a kizárólagos helyfoglalást, de megtartja az FCC szomszédságot és az eredeti háromszögzárást. Egy blokk azonosítója továbbra is saját hash, a koordináta nem egyedi blokkazonosító. Az egy helyen létrejövő blokkok nem hivatkoznak visszamenőleg egymásra, és nem kell őket egyetlen győztes blokkba összeolvasztani. Az egyedi előre finanszírozott szintetikus tranzakcióazonosítók egyszer számolhatók el, függetlenül a blokkismétlődéstől. Valós egymástól függő UTXO-k, aláírások, díjak, kibocsátás, PoW és online véglegesség nincsenek integrálva.

### Négy fő modell

- `3D`: változatlan v0.12, egy elfogadott blokk/koordináta; a vesztes és elutasított elődtől függő blokkok kiesnek.
- `3D_multi`: az összes ismert, szülőfüggősége szerint érvényes blokk megmarad, több azonos koordinátán is. Minden koordinátát a helyileg ismert legalacsonyabb (depth,hash) rangú blokk képviseli az építési front számításánál. Minden új blokk az üresnek ismert koordinátán, az összekapcsolt elődpárral rendelkező összes reprezentáns közvetlen rácsszomszédra hivatkozik.
- `3D_multi2`: azonos többrétegű elfogadás, de a reprezentáns szomszédok közül pontosan egy létező hash-éllel összekötött párt választ (deterministikus mélység/hash sorrend). Az új blokk legalább egy valódi szabályos geometriai háromszöget zár le, két különböző koordinátájú, már létező előddel.
- `dag6`: változatlan v0.12, legfeljebb hat ismert elődre hivatkozó szabad DAG; minden függőségileg érvényes blokk megmarad.

A két többrétegű modellben az új blokkok továbbra is lokálisan üresnek ismert helyre épülnek. A rétegződés az eltérő helyi nézetekből eredő párhuzamos építés következménye, nem szándékos, korlátlan újraépítés ugyanabban a pontban. A rétegek száma nincs mesterségesen korlátozva; nincs külön, globálisan kiosztott k koordináta vagy negyedik geometriai távolság. A helyi reprezentáns választása csak a további építéshez használt nézet, NEM elutasítás. A nem reprezentáns blokkok és tranzakcióik az elfogadott blokkhalmazban maradnak; jelen kísérletben nem minden logikai réteg szolgálhat közvetlen elődként. Ez egyszerűbb első implementáció, nem a teljes többrétegű szomszédság bejárása. A pontosan két előd egy további, elkülönített kísérleti változó. Egy előkészítő pilotban a `3D_strict` kizárólagos, fix koordináta-hash szerinti bányászkiosztás is szerepel, de nem része a 42 fő futásnak és nincs kiválasztva továbbfejlesztésre.

### Azonos körülmények

Minden fő futás: 16 ismert peer, 80 bootstrap blokk, 40 tx/blokk, 36 s beérkezés + 12 s blokképítés és retry + hálózati sorok kiürítése. FCC kommunikációs overlay, azonos v0.7 nyolcjelöltes csillapított gyorskapcsolatok (`adaptive8`), v0.5 self vezérlés, v0.12 azonosító-alapú pull és 30 s kezdeti lekérési timeout, azonos v0.11 transport dedup, eredeti v0.12 útvonalválasztás. Eredeti változó kapacitás, churn és közös portkorlát. A shift terhelés 100/420/220 tx/s, stressz 100/500/220 tx/s három 12 s fázisban. A névleges ajánlati lehetőségek azonosak magonként és profilonként. Egy új kapcsolat nem ad új fizikai sávszélességet. A teljes modell a v0.12-ből örökölt; a `build_v013.py` reprodukálható módosításokkal generálja a `geometry_variants.py` fájlt a változatlan `pull_sim.py`-ból.

24 párosított fő futás: 4 modell × 2 profil × 3 eredeti mag (81–83). 18 további ellenőrző futás: a két többrétegű modell és DAG-6 × 2 profil × 3 új mag (91–93). A pilot és 2 reprodukció kizárva a fő átlagból. Összesen 42 fő futás, 393 120 ismételt szintetikus beérkezés, 370 720 utólag elszámolt egyedi esemény futásonként összegezve. Minden fő futásban az üzenetsorok kiürülése után mind a 16 peer azonos blokkhalmazt ismert, hiányzó blokk nélkül. Mind a 12 eredeti kontrollfutás 84 determinisztikus mezője egyezett az archivált v0.12 adattal. Két új futás 87-87 determinisztikus mezője egyezett az újrafuttatással (CPU-idő kivétel).

### Párosított eredmények (81–83, 3 mag)

| Modell | Shift tx/s | Stress tx/s | Shift teljesítés | Stress teljesítés | Stress megtartott blokk |
|---|---:|---:|---:|---:|---:|---:|
| 3D | 157.54 | 126.74 | 83.91% | 60.69% | 50.67% |
| 3D_multi | 186.14 | 176.99 | 99.07% | 96.73% | 100% |
| 3D_multi2 | 187.33 | 178.69 | 99.04% | 96.71% | 100% |
| dag6 | 189.41 | 185.74 | 99.33% | 96.96% | 100% |

A `3D_multi2` stresszben a v0.12 kizárólagos 3D-hez képest 41.0%-kal több tx/s-ot ad. A két új modellben nincs koordinátaütközéses vagy abból eredő függőségi elutasítás. Az eredeti 3D stresszben átlagosan 592.7 létrejött új blokkból 300.3 maradt meg. A `3D_multi2` 588.7 új blokkjából mind megmarad; 236.7 blokk az egy helyen egy blokk szabályhoz viszonyított többlet a teljes elfogadott gráfban, 80 bootstrap blokkot is számítva. Ezeket a meglévő blokkhalmaz alapján számoljuk, nem globális térbeli rétegindexként.

### Új magok (91–93) és összevont összehasonlítás

| Modell | Új shift tx/s | Új stress tx/s | 6 mag shift tx/s | 6 mag stress tx/s |
|---|---:|---:|---:|---:|
| 3D_multi | 193.06 | 184.58 | 189.60 | 180.79 |
| 3D_multi2 | 193.08 | 186.90 | 190.21 | 182.79 |
| dag6 | 198.00 | 193.37 | 193.70 | 189.56 |

| 6 mag átlag | 3D_multi | 3D_multi2 | dag6 |
|---|---:|---:|---:|
| Shift teljesítés 48 s-ig | 99.35% | 99.32% | 99.49% |
| Stress teljesítés 48 s-ig | 96.85% | 96.94% | 96.84% |
| Shift P95 inclusion (s) | 16.46 | 16.23 | 14.88 |
| Stress P95 inclusion (s) | 23.97 | 24.07 | 22.52 |
| Shift bájt/egyedi tx | 10290.94 | 10224.60 | 10375.48 |
| Stress bájt/egyedi tx | 10961.13 | 10937.26 | 11128.04 |
| Stress átlag elődhivatkozás/új blokk | 3.70 | 2.00 | 6.00 |
| Stress pozíciók feletti többletblokk | 229.67 | 242.83 | – |

A két elődös változat a szabad DAG-6 terhelési ablakban mért tx/s-ának 98.20%-át (shift) és 96.43%-át (stress) adja. A stressz teljesítési aránya kismértékben magasabb (+0.10 százalékpont), és a teljes modellezett kommunikációs bájt/tx ~1.71%-kal alacsonyabb; a feltételes P95 azonban nagyobb. Stresszben mind a hat párosított magban a DAG-6 tx/s-a nagyobb (különbség 3.81–10.44 tx/s). Az új normál magok mindegyikében is a DAG-6 vezet. Nem igazolt általános fölény. A szabad DAG és a többrétegű 3D közötti eredeti nagy elfogadási veszteség megszűnt. A 2 elődös változat egyszerű, kisebb becsült hivatkozási költségű kontrollként érdemes tovább vizsgálni, de nem végleges protokoll.

### Korlátok és mérőszámok

A tx/s utólag elfogadott egyedi tranzakciók a 36 s terhelési ablakban létrehozott blokkokból /36 s, NEM finalized TPS. A teljesítés az összes érkezésből 48 s-ig előállított és utólag megtartott blokkokban szereplők aránya. A P95 csak megtartott tx-ek feltételes blokkba kerülési ideje, nem valós véglegességi vagy kézbesítési idő. A teljes adatforgalom a modell becsült bájtja, sikertelenül indított csomagokkal. Az üzenetsorok később ürülnek ki: stresszben ~76 s a blokképítési ablak után a két elődös 3D-nél. A főkönyvi geometria és a kommunikációs overlay különböző gráf; a szabad DAG ugyanazt az overlayt kapja. A geometriai szomszédság önmagában nem jelent jobb P2P átviteli kapacitást. Nincs külön erőforrás- vagy energiaigény-mérés, termelési PoW, nyílt tagság, teljesen decentralizált felfedezés, biztonságegyenértékű konszenzus. A rögzített helyi koordinátareprezentáns korlátozza az új blokkok lehetséges elődválasztását. Az állapotegyezés kiürítés után nem online finality. Hat mag rövid futásokkal nem általánosítási/statisztikai bizonyítás. A `3D_multi` és `3D_multi2` közötti különbség csak az új elődhivatkozási választás, nem egyszerre több új optimalizálás. Az eredeti gazdasági modell érintetlen.

## English summary

v0.13 removes exclusive geometric site occupancy while retaining real linked-parent triangle closure. Both layered variants retain every dependency-valid immutable block; a locally known minimum (depth,hash) block represents each site for frontier generation only. Parallel blocks may occupy the same coordinate due to differing local views. They remain in the ledger but nonrepresentatives are not selected as direct parents in this first implementation. No global layer index or independent fourth geometric dimension is implemented. `3D_multi` references the existing representative-neighbor set; `3D_multi2` references exactly two actually linked representatives, preserving the regular triangle. Original 3D and idealized free DAG-6 controls are unchanged. Identical 16-peer FCC communication overlay, damped 8-candidate shortcuts, self controller, pull propagation, 30-second request timeout, shared ports, exogenous proposals, transactions and churn. 24 matched runs with seeds 81–83 and 18 additional runs with fresh seeds 91–93. All 42 converge after message drain; 12 archived control comparisons and 2 fresh repeats match deterministic fields exactly. Layered variants retain 100% of produced blocks. The two-parent variant reaches 98.20%/96.43% of free DAG-6 shift/stress included throughput over six paired seeds, with slightly lower modeled bytes/transaction and nearly identical 48-second completion, but higher conditional inclusion P95. No demonstrated general superiority, production consensus, real mining, power or finality. Geometry and communication topology are distinct. See Hungarian details and the CSVs for method and exact measurements. No economic decision changed.

## Reproduction

Python 3, standard library. In this directory:

```sh
python build_v013.py
python experiment.py --seeds 81 82 83 --models 3D 3D_multi 3D_multi2 dag6 --arms adaptive8 --workers 4 --out results_paired.csv
python experiment.py --seeds 91 92 93 --models 3D_multi 3D_multi2 dag6 --profiles shift --arms adaptive8 --workers 4 --out results_holdout_shift.csv
python experiment.py --seeds 91 92 93 --models 3D_multi 3D_multi2 dag6 --profiles stress --arms adaptive8 --workers 4 --out results_holdout_stress.csv
# Extract raw_results.zip for the archived references and repeat results.
python summarize.py
```

Compare rows by model/profile/seed/arm, not order. CPU times naturally differ. For repeat verification run `python verify_repeat.py` (two new selected runs), then summarize. `raw_results.zip` contains original paired/holdout rows, excluded pilot, reference_v012 and repeat rows. Summary groups separate original paired, fresh holdout, and combined results; combined original 3D contains three seeds only (do not compare its combined row against six-seed averages as a paired result). The full chat ZIP also contains the raw CSVs. All inherited Python dependencies are preserved byte-for-byte from v0.12. No external compute used.
