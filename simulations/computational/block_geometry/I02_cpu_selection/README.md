# UCSN I02 — Exact R2 parent-selection CPU optimization

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI KUTATÁS

[I01 comparison decision](../I01_R2_DAG2_integrated/COMPARISON_DECISION.md) · [I01 original experiment](../I01_R2_DAG2_integrated/README.md), commit `76f66de3f5c6da53a78cf5af124164f90bdbeee2`. Decision commit `efedd868421a53b504f4f44ca17b2b6bda2a181e`.

## Magyar összefoglaló

Cél: az R2 geometriai és kauzális elődválasztásának CPU-költségét csökkenteni, az I01 eredeti koordináta- és elődválasztási eredményének módosítása nélkül. A szabad DAG-2 továbbra is fejlesztési kontroll. Az I01 és a gazdasági szabályok változatlanok. Nem új konszenzusmechanizmus.

### Változatok

- `original`: a változatlan I01 `Ledger.select` referencia. Minden választáskor ismert koordináták és frontier újraépítése, forráspreferenciához koordináta-hash számítás, térbeli és időbeli greedy rangsor.
- `stateless`: minden választáskor újraépített, de különböző foglalt koordinátákra alapozott index; az immutable koordináta → preferált forrás leképezés korlátos LRU-cache-ben; térbeli jelöltek koordinátaindexből; az időbeli rangsor csak a pozitív, aktuális legjobb nyereséget elérő jelöltnél számítja a döntetlenfeloldó távolságot. Ugyanaz a rangsor és RNG-sorrend.
- `incremental`: az előző, de csomópontonként saját, csak helyileg elfogadott blokkokból lazán frissített monoton index. A foglalt koordinátákhoz tartozó blokkok listája, a szomszédos foglalt koordináták száma és az alkalmas üres frontier pozíciók halmaza fennmarad. Egy új réteg azonos koordinátán nem növeli a foglalt szomszédkoordináták számát. Az indexet csak elődválasztáskor szinkronizáljuk; az elődkeresési mérés tartalmazza a szinkronizációt. Nem használ más peer állapotát vagy jövőbeli blokkot.
- `bucketed`: a frontier pozícióknál csak a 0/1/2+ foglalt szomszéd kategóriát tárolja; a két vagy több foglalt szomszéddal rendelkező üres pozíciókat a változatlan H(coord) mod 64 tulajdonospreferencia szerint csoportosítja. Csak az adott forráshoz tartozó jelölteket rendezi, vagy ha nincs ilyen, a teljes alkalmas halmazt. A statikus H-cache nem megosztott konszenzusállapot, csak immutable függvénycache. Az üres/foglalt és többes koordinátaszabály, a 2 lépéses térbeli rádiusz, a 30 s-os időablak, a pontos őshalmaz-marginalitás és a determinisztikus RNG változatlan.

A geometriai index monotóniát feltételez, mint az I01 befogadási szabálya; visszavonás, pruning vagy állapotreorganizáció esetén újraépítés vagy explicit törlési támogatás szükséges. A geometriai koordináták nem adnak külön jogosultságot és az eredeti forráspreferencia nem tulajdonjogi kizárólagosság.

### Mérések és módszer

I01 mind a 27 R2 konfigurációja (401–403 mag, FCC/regional_free/free overlay, local75/hotspot/corridor profil), eredeti 64 peer, 8 régió, 268 kapcsolat, 1024 tárca, 2400 kérés/s, 1,8 s érkezés + kiürítés, 40 tx/blokk, 400 ms-os flush, T04.1 multi és teljes blokktovábbítás. A 9 külön korábbi háromváltozatos pilot nem része a 27 fő eredménynek. A fő futásban minden választás ugyanazon lokális nézeten, ugyanazon RNG-állapotból négyszer megtörténik; a sorrendet ciklikusan forgatjuk. A koordináta, rendezett hash-elődazonosítók, térbeli és időbeli szerepek, valamint a választás utáni RNG-állapot pontosan egyezik. A szimulátor a `bucketed` eredményt használja, a pénzügyi eredményeket és gráfmutatókat az eredeti I01 JSON-sorhoz hasonlítjuk. A CPU-költségek kizárólag a választási hívások Python process_time_ns különbségei, a szinkronizálás költségével együtt. Az első üres indexobjektum létrehozása, az összehasonlító mérőkód, RNG visszaállítása és eredményellenőrzés a mérésen kívül van. A változatok ugyanazon futáson belül immutable gyorsítótárakat közösen használnak; a ciklikus sorrend csökkenti, de nem szünteti meg a cache-melegítési torzítást. A teljes szimulátor ideje nem hasonlítható az eredetihez a négyszeres shadow végrehajtás miatt. Az elődkeresési CPU nem terheli a virtuális csomóponti keretet, ezért a változatlan TPS nem mutat valós kapacitásnyereséget. A DAG-2 CPU-értékei archivált I01 adatok, nem frissen megismételt DAG-2 benchmark.

### Eredmények — 27 futás átlagos ms/blokk értékeinek átlaga

| Megvalósítás | Process CPU ms/blokk |
|---|---:|
| Eredeti R2 | 3,9594 |
| Stateless | 4,1434 |
| Inkrementális | 1,1629 |
| Csoportosított inkrementális | 0,8137 |
| DAG-2 (archivált referencia) | 0,2990 |

A `bucketed` 79,45%-kal kisebb CPU-idő (4,87× gyorsulás a két átlag arányaként); mind a 27 esetben gyorsabb az eredetinél és az egyszerű inkrementálisnál. Párosított csökkenés 76,82–81,84%. A stateless önmagában nem hoz stabil javulást (8/27 futásban gyorsabb). Blokkszámmal súlyozva az eredeti / bucketed 3,9670 / 0,8151 ms. Az új változat az archivált DAG-2 átlagánál még kb. 2,72× költségesebb; ez eltérő mérési időben kapott tájékoztató arány, nem új párosított DAG-2 CPU-mérés.

| FCC profil | Eredeti | Inkrementális | Bucketed | Csökkenés |
|---|---:|---:|---:|---:|
| local75 | 3,5298 | 1,0661 | 0,7654 | 78,32% |
| hotspot | 3,9760 | 1,2253 | 0,8332 | 79,04% |
| corridor | 4,6941 | 1,3225 | 0,9164 | 80,48% |

Mind a 20 380 új blokk választása és RNG-állapota egyezik mind a négy változatban; a 27 futás mindegyike 97 determinisztikus mezőben egyezik az eredeti I01-gyel, 2619 mező-összehasonlítás. A sikeres elszámolás, végső egyenleg, gráfút és irányított elérés változatlan. Az I01 integrált mérésben nincs valódi decentralizált véglegesség. A gyorsulás nem a szabályok vagy a jelölthalmaz lazításából származik.

### Memória és életképesség

A gyorsítás tárhely/memória ellenében történik. A mérésben a `bucketed` index csomópontonként helyi; a csúcsérték a 64 peer összesítése (a választáskor megfigyelt), legfeljebb 59 473 indexelt blokkbejegyzés és 96 874 üres pozícióindex-bejegyzés a tulajdonosi másodindexet is beleszámítva. Ezek struktúraelemszámok, nem bájtban mért memória vagy egyetlen csomópont igénye. Owner-cache csúcs a futások végén legfeljebb 1415 elem. A tárolási költséget és a hosszú távú növekedést külön kell mérni. Nincs csomópontkiesés, rollback, pruning, hálózati partíció, valódi bányászat vagy online konszenzus az I02-ben. A gyorsítótár a blokkgráf validitási szabályát nem módosítja.

### Döntési javaslat és következő kutatás

A `bucketed` változat a további R2-kutatás elsődleges CPU-optimalizált jelöltje; az eredeti R2 és DAG-2 marad kontroll. Nem cseréljük le visszamenőleg az I01 vagy a korábbi R2 kódját. Következő: (1) önálló, izolált CPU/memória benchmark nagyobb lokális nézetekkel, a DAG-2 egyidejű, optimalizált kontrolljával; (2) index invalidálás, újracsatlakozás, állapotmentés, memóriafelső korlát; (3) az elődkeresési, indexfenntartási és vezérlési költség tényleges beárazása a virtuális CPU-keretben; (4) teljes blokktartalom helyett kompakt terjesztés megfelelő adat-elérhetőségi garanciákkal. A távoli jelölthalmaz és őshalmaz számítás további költségpont; bounded approximation csak külön kísérletben, az eredeti R2-től elkülönítve. T05 elosztott atomi teljesítés továbbra is nyitott. A választott implementáció és mérési sorrend kísérleti döntés. Nincs gazdasági vagy végleges protokollváltozás.

## English summary

Exact R2 implementation optimization, preserving I01's placement, candidate set, ranking, parent roles and RNG choices. Compare original selection, stateless rebuild, lazy peer-local incremental index, and bucketed incremental index that groups eligible positions by the unchanged source preference. Shadow all four selectors on every selection in all 27 original R2 cases, rotating order. All 20,380 selections and post-selection RNG states match; all 27 runs reproduce 97 deterministic archived I01 fields each. Mean per-case process CPU ms/block: 3.9594, 4.1434, 1.1629, 0.8137. Bucketed saves 79.45% (4.87×), all 27 cases faster. Archived DAG-2 mean is 0.2990 ms, not a contemporaneous CPU control. Index maintenance is included, initial empty object creation and instrumentation excluded; shared immutable cache warming remains a limitation. Peak index element counts are not measured memory bytes. No change in state, graph quality or modeled throughput; CPU costs are not charged to the virtual budget. Monotone local views only. Keep both models and the original reference; candidate optimization, not a production or economic decision. Next isolate CPU/memory, validate rebuild/pruning, charge resource costs, and investigate compact propagation.

## Reproduction

Python 3, NetworkX 3.6.1 (same I01 dependencies). In the repository extract I01 `raw_results.zip` into its directory to access `cases/`. The I02 benchmark requires the preserved I01 engine at the original commit, not a modified ledger engine. From I02:

```sh
PYTHONPATH=../I01_R2_DAG2_integrated/engine python benchmark.py --base ../I01_R2_DAG2_integrated/cases --out cases --models fcc regional_free free --workers 4
python summarize.py --cases cases --out summary.csv
```

Use a new empty `--out` directory for independent reruns. CPU times vary, all deterministic results must match. In the standalone ZIP use `PYTHONPATH=engine` and `--base reference_cases` instead. `results.csv` and `summary.csv` are derived from complete per-case JSON rows; `raw_results.zip` contains the 27 rows and run log. No external compute used.
