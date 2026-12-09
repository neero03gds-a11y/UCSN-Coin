# UCSN I03 — FCC mintázatalapú R2 / Pattern-based exact R2

2026-12-10 · KÍSÉRLETI KUTATÁS / EXPLORATORY. Az I01/I02 és a gazdasági szabályok változatlanok. Nem végleges protokollparaméter. Az I03 mintázatalapú gyorsítás mérése megtörtént; az alábbi további DAG-2 ihletésű alternatívák csak kutatási lista, nincsenek implementálva vagy tesztelve.

## Magyar összefoglaló

### Megvalósítás

Az I02 `bucketed` pontos R2 kiválasztását az FCC-rács transzlációs szimmetriájával egyszerűsítjük. A 12 közvetlen eltolásból előre felépíthető a 54 darab, 1–2 lépésnyi eltolás és a távolságuk. A lefordított koordinátasablonok immutable, korlátos gyorsítótárat kapnak. Az üres, még nem építhető pozíciók 12 bites foglaltsági maszkjában az egyes bitek különböző szomszédkoordinátákat jelentenek. A második különböző bit megjelenése után elegendő a frontier-jelzés; a teljes 12 bites foglaltságot nem kell tovább fenntartani. Azonos koordinátájú új blokk nem számít új szomszédnak. Minden peer saját, kizárólag helyileg elfogadott blokkokból frissített monoton indexet tart fenn. Az eredeti tulajdonospreferencia, RNG, célpozíciók és a két különböző koordinátájú térbeli előd jelölthalmaza változatlan. Az 54 pozíció indexelt közvetlen lekérése kiváltja a teljes elfogadott halmaz térbeli szűrését. A két térbeli előd rangja továbbra is maximális többletőselérhetőség, távolság, idő, hash; teljes rangazonosság esetén az eredeti accepted-halmaz bejárási sorrendje dönt. Az időbeli előd keresése másodpercenkénti helyi időrekeszekből történik, pontos eredeti 0 < t−t_prev ≤ 30 s szűréssel, pozitív többletelérés feltételével. A régi rekeszek eldobhatók, a még érvényes jelöltek őshalmazát továbbra is össze kell hasonlítani. A hash, elfogadás és blokkvalidálás nem változik. Nincs új konszenzusszabály.

Az első teljes 12 bites maszkot fenntartó pilot (401, FCC, hotspot) azonos 660 választást adott, de 0,9243 → 1,0208 ms/blokk lett. A teljes maszk folyamatos frissítése fölösleges volt. Ezután a küszöbnél telítődő indexet és az eltolt sablonok cache-ét használjuk; a pilot külön megőrizve, a fő statisztikában nem szerepel. Ez az implementációs döntés kísérleti választás.

### Azonos I01 paraméterek és ellenőrzés

27 teljes integrált R2 futás: 401–403 mag, FCC/regional_free/free, local75/hotspot/corridor. 64 peer, 8 régió, 268 kapcsolat, 1024 tárca, 2400 kérés/s, 1,8 s érkezés + kiürítés, 40 tx/blokk, 400 ms-os flush, T04.1 multi és teljes blokktovábbítás. A változatlan I02 bucketed és az I03 selector minden blokképítési eseménynél azonos lokális nézetből, azonos RNG-állapotból fut; sorrendjük váltakozik. Az I03 eredménye kerül a szimulációba. A mérés process_time_ns alapú, indexszinkronizálást tartalmaz, kezdeti üres indexobjektumok létrehozását és shadow ellenőrzést nem. Az I01 mind a 27 megfelelő JSON-sorával összevetjük a 97 nem-időzítési mezőt, valamint az I02 választási digestet. Minden koordináta, elődlista, szerep és RNG-állapot egyezik: 20 380 új blokk és 2619 determinisztikus archív mező. Minden választás változatlan; minden pénzügyi eredmény és gráfmutató azonos. Három külön egységteszt: stencil transzláció, monoton többrétegű foglaltság, időablak határ és késői régi beérkezés. A teljes I01 munkaterhelés nem éri el a 30 s-os időablakot; a lejáró időrekeszek helyességét ezért külön szintetikus egységteszt ellenőrzi, nem hosszú terhelésmérés.

### Eredmények

| Profil | I02 bucketed ms/blokk | I03 ms/blokk | Megtakarítás | Gyorsabb eset |
|---|---:|---:|---:|---:|
| Mind | 1,079794 | 0,972052 | 9,98% | 21/27 |
| local75 | 1,268700 | 1,083241 | 14,62% | 9/9 |
| hotspot | 0,964803 | 0,900023 | 6,71% | 5/9 |
| corridor | 1,005880 | 0,932892 | 7,26% | 7/9 |

Topológiánként az átlagos I02 → I03 CPU-idő: FCC 1,0225 → 1,0977 ms (+7,35% költség, 5/9 gyorsabb eset); regionális szabad 1,0182 → 0,8388 ms (−17,61%, 8/9); teljesen szabad 1,1987 → 0,9796 ms (−18,28%, 8/9). Ezért az FCC elsődleges modellen nem igazolt gyorsítás; az I02 marad a stabil kiválasztott referencia, az I03 kutatási jelölt. A futások heterogén CPU-idői miatt nem bizonyított általános topológiafüggő hatás.

Az egyedi párosított megtakarítás −81,27% és +45,73% közé esik; a negatív szélsőérték egy corridor eset. Nem igazolt általános futásonkénti gyorsulás. Blokkszámmal súlyozva 1,090892 → 0,978490 ms/blokk. A két aktuális átlag aránya 1,111×. Az archivált DAG-2 0,299039 ms/blokk nem új, azonos időben mért referencia; az I02 korábbi 0,813663 ms értéke sem vethető közvetlenül össze az új abszolút időkkel. Mindkét I02 és I03 aktuális mérés azonos futásban történik. Az első seed első végleges hotspot futása önálló, egy workerrel történt; a többi négy workeres, magonként futtatott batch. A process CPU mérés és a cache-megosztás, hardverterhelés és rövid minta változékonyságot okozhatnak. A grafikus és pénzügyi eredmények pontos egyezése ettől független.

Az utolsó választáskor megtartott 64 peer indexkonténereinek (Python sys.getsizeof, a belső listák/setek/dictek is; hivatkozott blokk/koordináta/egész objektumok és immutable cache-ek nélkül) összesített átlaga 13 940 579 B (I02) és 14 310 260 B (I03), kb. +2,65%. Nem teljes vagy csúcs process memória; a mintázatcache és az őshalmazok memóriája nincs benne. Az időindex többletlistákat tart fenn. Az I01/I02 teljes CPU/energiabudget, online konszenzus és hosszú távú élőképesség továbbra sem vizsgált; az elődkeresési CPU nincs levonva a virtuális kapacitásból. Az eredmény implementációs optimalizálás, nem TPS-nyereség. I03 továbbvizsgálható, I02 marad pontos kontroll.

### DAG-2 forrásvizsgálat — kizárólag további ötletek (nem tesztelve)

Az I01 `engine/ledger_stage.py:Ledger.select` DAG-2 ága az elfogadott blokkok elődjeiből képezi a `used` halmazt, a blokkokat csökkenő (depth,hash) sorrendben rendezi, majd először a `used`-ban nem szereplő lezáratlan ágakat (tip), aztán a többi blokkot választja, két elődig. Nem számít minden jelöltnél teljes őshalmaz-többletet. Az R2-ben ezzel szemben két térbeli és opcionális időbeli kapcsolat pontos őshalmaznyeresége határozza meg a rangsort. Ebből származó lehetőségek, külön későbbi tesztekre:

| ID | Alternatíva | Megjegyzés |
|---|---|---|
| P1 | Inkrementális, helyi tip-index és prioritási sor | Új elfogadott blokk frissíti a lezáratlan ágakat; nem kell a teljes accepted halmazt újrarendezni. DAG-2 pontos optimalizálása; R2 jelöltindexhez is hasznos. |
| P2 | Tip-first térbeli és időbeli jelöltek | A 54-es térsablonon és 30 s-os időablakon belül a tip előnyben; szükség esetén fallback. Az eredeti R2 rangsor megváltozik. |
| P3 | Olcsó mélység/idő/hash rangsor | Teljes őshalmaz-nyereség helyett olcsó jelzőszám, vagy csak döntetleneknél exact coverage. Az őselérhetőség sérülhet. |
| P4 | Pontos nyereségkeresés felső korlátokkal | Cache-elt őshalmazméret és maradék felső korlát alapján csak olyan jelöltet hagyunk ki, amely biztosan nem előzheti a legjobbat (döntetleneket megtartjuk). Szabályazonos megvalósítás is lehetséges. |
| P5 | Korlátozott jelölthalmaz, teljes keresés ritkábban | Pl. top-K tip vagy térbeli/időbeli csoport legjobbjai, pontos többlet csak a shortlistre. Külön közelítő R2 modell. |
| P6 | Harmadik előd csak érdemi marginális nyereségnél | A mai pozitív nyereség feltétel helyett küszöb, két előd elegendő ha a harmadik haszna kicsi. Új szabály, a gráfminőség mérendő. |

Az ötletek nem futottak le. A következő kiválasztásnál az I03 és I02 pontos kontrollok, a DAG-2 egyidejű CPU-kontroll, a fenntartási és memória-költség, valamint a szerkezeti minőség együttes vizsgálata szükséges. A geometriát nem lazítottuk. Nincs gazdasági változás.

## English summary

I03 preserves exact I02 R2 selection on the 27 I01 configurations (64 peers, 3 overlays, 3 profiles, 3 seeds). It uses the translated FCC 12/54 offsets, an occupancy bitmask only until the second distinct occupied neighbor, cached stencils, direct spatial lookup, and rolling per-second local time bins. Original candidates, coverage rank, tie order and RNG are preserved. A full-mask diagnostic was slower and is not part of the final 27. The final paired mean process CPU is 1.079794 → 0.972052 ms/block (9.98% saving, 21/27 faster, 6 slower); weighted 1.090892 → 0.978490. All 20,380 selections and post-selection RNG states and 2,619 archived deterministic fields match. Three unit tests pass; the 30-second expiration is tested synthetically because the main workload is shorter. Timing is variable, with shared immutable cache warming and one single-worker main case; CPU is not charged to simulated capacity. Shallow retained index-container memory increases ~2.65%; not full/peak RSS. FCC mean cost increases 7.35%, whereas regional-free/free means decrease 17.61%/18.28%. No demonstrated FCC speedup; retain I02 as baseline and I03 as experimental candidate. No current paired DAG-2 CPU rerun, no new TPS or finality result. DAG-2 source uses tip-first depth/hash order without marginal ancestor scoring. The six alternatives listed above are proposals only, not implemented or tested. I01, I02, economic rules and research baseline remain unchanged.

## Reproduction

Python 3, NetworkX 3.6.1. Use preserved I01 engine and I02 fast_selection.py. Extract I01 and I02 raw_results.zip archives to their own directories if using the repo. Use fresh output directory for independent reruns.

```sh
export PYTHONPATH=../I01_R2_DAG2_integrated/engine:../I02_cpu_selection
python test_pattern.py -v
for s in 401 402 403; do
  python benchmark.py --base ../I01_R2_DAG2_integrated/cases --i02 ../I02_cpu_selection/cases --out cases --seeds "$s" --workers 4
done
python summarize.py
```

In standalone ZIP use `PYTHONPATH=engine:.`, `--base reference_i01`, `--i02 reference_i02`. One single-worker diagnostic final row in the measurement is included in the 401 batch via resume; to repeat this schedule first run `--seeds 401 --models fcc --profiles hotspot --workers 1`. CPU times vary, deterministic fields must match. Full-mask diagnostic can be reproduced by `benchmark_fullmask.py` on that one case in a fresh directory. `raw_results.zip` contains the exact per-case rows, logs and pilot. The SHA references are immutable source commits I01 `76f66de`, I02 `20b154f`. No external compute used.
