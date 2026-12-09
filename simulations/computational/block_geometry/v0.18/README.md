# UCSN block_geometry v0.18 — relaxed geometry and marginal ancestor coverage

2026-12-09 · EXPLORATORY / PROPOSED. Continuation of C2 from v0.16. No economic or consensus decision changed. The central-block variants in v0.17 are not included.

## Magyar összefoglaló

Kutatási kérdés: növelhető-e a C2 irányított elődelérhetősége a geometriai előírások fokozatos lazításával, miközben megmarad a rövid irányítatlan hash-gráfútvonal és az alacsony hivatkozási költség? Ugyanazt a mohó (greedy) többletőselérhetőségi választást geometria nélküli DAG-on is kipróbáltuk. A mohó kiválasztás nem bizonyított globális optimum. A kiválasztás kizárólag helyileg elfogadott blokkok és ismert elődtörténetük alapján történik.

### Modellek

- C2 (`3D_time_coverage`): változatlan v0.16, két kötelező, egymással hash-kapcsolatban álló közvetlen geometriai előd, opcionális, gördülő 30 s-on belüli távoli harmadik előd a maximális többletelérhetőség szerint.
- R1 (`3D_relax1`): lokálisan üresnek ismert koordináta, legalább két különböző foglalt közvetlen szomszédkoordinátával; a két térbeli elődnek nem kell már összekapcsolódnia. A két különböző koordinátájú elődöt mohó többletőselérhetőségi szabállyal választjuk (tehát a háromszögkényszer és a két előd rangsora együttesen változik). A C2 távoli, 30 s-os harmadik elődje változatlan.
- R2 (`3D_relax2`): ugyanaz a célpozíció-front és elődválasztás, de az első két előd a célpozíciótól 1–2 FCC-rácslépésnyire lehet, különböző koordinátákról. A 30 s-os harmadik előd ugyanaz a C2-szabály; az előd nem lehet azonos koordinátájú vagy közvetlen térbeli szomszéd. A két geometriai előd közé kerülhet egy kétlépésnyi távoli blokk is.
- R3 (`3D_relax3`): ugyanaz a célpozíció-front, de a hash-elődök bármely helyileg ismert, elfogadott blokkok lehetnek. A mohó algoritmus az elérhető új őshalmaz nagyságát maximalizálja lépésenként; egyezéskor a kisebb FCC-távolság, frissebb idő és hash rangsorol. Minimum 2 előd, a harmadik csak pozitív többlet esetén. Nincs kötelező 30 s-os ablak vagy háromszög az elődökre. A geometriai helyfoglalás továbbra sem kizárólagos; a célpozíció kijelölése megmarad, de nem szabja meg a hash-elődök érvényességét.
- DAG-2/3/6: változatlan tip-first kontrollok.
- `dag3_opt`: ugyanaz a mohó elődválasztás és 2–3 előd, a geometriai döntetlenfeloldás nélkül. Nincs kötelező 30 s-os ablak. A szabad DAG bootstrapját használja, míg R3 az eredeti FCC bootstrapot. Az összehasonlítás ezért nem izolálja teljesen a geometriai preferencia hatását (a koordináták a hash-re is hatnak).

Az első két blokkos greedy választásnál a kiválasztott előd teljes őshalmaza (az elődöt is beleértve) bekerül az addigi unióba. A második és harmadik jelölt rangsora a még hiányzó bitset-elemek számát használja. A megvalósítás exact immutable ancestor bitseteket gyorsítótáraz, de a teljes program számítási költsége nincs a virtuális bányászati időből levonva. A mérésben a két új geometriai előd kiválasztása és a geometriai kényszerek feloldása nem minden esetben külön faktor. A célpozíciók tulajdonospreferenciája a v0.16-ból marad. A változatlan kommunikációs overlay minden modellnél ugyanaz.

### Mérések

Az örökölt v0.16 motor, 16 peer, azonos 80 kezdőblokk (modelltípusonként), v0.12 pull blokkterjesztés, 30 s timeout, adaptív8 kapcsolatok, self szabályozás, 4-es portfaktor, 40 tx/blokk, 72 s terhelés + 24 s regenerálódás + tényleges üzenetsor-kiürülés. 3×24 s fázis, 101–103. magok, két profil. 24 új futás + 24 azonos feltételű v0.16 archív kontroll = 48 fő összehasonlított eset, összesen 898 560 beérkezés és 54 289 új, megtartott blokk. 3 további ellenőrző futás (101, stress, C2/R2/DAG-3 Opt.) sikeres: 112/116/116 közös determinisztikus mező, minden egyezik. A CPU-időket kizártuk az egyezésből. A 48 fő esetben minden előállított blokk megmaradt és 16/16 peer azonos blokkhalmazt ismert az üzenetsorok kiürülése után.

| Modell | Shift tx/s | Stress tx/s | Stress legkorábbi tx/s | Stress teljesítés | Stress kB/tx | Stress mintás irányított elérés | Stress irányítatlan út | Előd/blokk stress |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | 200.71 | 192.44 | 198.29 | 95.56% | 14.32 | 36.13% | 4.36 | 2.98 |
| R1 | 199.76 | 193.05 | 198.23 | 95.59% | 14.33 | 37.50% | 4.29 | 2.99 |
| R2 | 200.03 | 192.63 | 197.84 | 95.49% | 14.35 | 40.89% | 4.37 | 2.97 |
| R3 | 201.05 | 190.92 | 196.82 | 95.20% | 14.36 | 43.75% | 5.14 | 2.34 |
| DAG-2 | 200.99 | 192.98 | 198.50 | 95.50% | 14.26 | 42.25% | 8.48 | 2.00 |
| DAG-3 | 200.96 | 189.33 | 195.05 | 95.01% | 14.49 | 43.23% | 7.73 | 3.00 |
| DAG-6 | 200.75 | 192.46 | 197.71 | 95.55% | 14.39 | 43.62% | 5.71 | 6.00 |
| DAG-3 Opt. | 201.11 | 191.52 | 197.05 | 95.06% | 14.42 | 43.55% | 8.74 | 2.34 |

Az irányított elérhetőség táblázatbeli értékei 512 véletlen blokkpár/futás (1536/modell/profil) alapján számolt átlagok. Pontos bitsetes elérhetőség stresszben, az összes új blokkpárra: C2 34.35%, R1 37.00%, R2 39.55%, R3 41.28%, DAG-2 40.31%, DAG-3 Opt. 41.73%. DAG-3 és DAG-6 régi archív adataiban nem áll rendelkezésre mindhárom pontos érték, ezért ezeknél csak a mintás eredményt használjuk. Az R3 mintás elérésben kismértékben magasabb az Opt. DAG-3-nál, de pontos mérésben 0.45 százalékponttal alacsonyabb; nem bizonyított fölény. Az R2 pontos irányított elérhetősége mindhárom stresszmagban javult a C2-höz képest (+5.20 százalékpont átlag), az út hossza lényegében azonos. R3 szintén mindhárom magban több őst ér el, de az út 17.9%-kal hosszabb a C2-hez képest. R1 áteresztőképesség-növekedése a C2-höz képest mindhárom stresszmagban pozitív, átlag +0.61 tx/s; a DAG-2-höz képest csak +0.069 tx/s és egyetlen magban vezet. Időrendben legkorábbi blokkba kerülésben R1 nem javít érdemben a C2-n. A háromszögzárás természetesen kialakuló aránya az új R1/R2/R3 stresszfutásokban 47.38%/27.41%/2.06%; az utóbbi már lényegében kötetlen hash-gráf. A tisztán geometria nélküli greedy DAG-3 Opt. háromszögaránya 47.27%; háromszög előfordulása önmagában nem jelent geometriai szabályosságot (bármely két kiválasztott előd között létező közvetlen hash-él alapján mérve). A kiválasztás CPU-ideje a szimulátorban R1/R2/R3 ~2.96/3.25/3.72 s, DAG-3 Opt. ~0.41 s egy stresszfutás során; a geometriai frontier számítás is benne van. Ez nem fizikailag mért bányászati költség, és nem szerepel a virtuális feldolgozási időben. A 3D geometriával szemben a szabad DAG-2 a modellben alacsonyabb bájtköltséget, rövidebb kronologikus P95-öt ad. Nem igazolt általános fölény. Az R2 a legígéretesebb geometriai kompromisszum; R3 és optimalizált DAG további kontrollok, C2 változatlan referencia.

### Korlátok

Az utólagos elszámolás szerinti tx/s nem finalized TPS. A függőségi mélység alapján az ismétlődő tranzakciók elsőként elszámolt példánya változhat; az időrendben első előfordulást külön közöljük. Az irányítatlan gráfút nem fizikai P2P-út. Rögzített, kicsi hálózat, három mag, szintetikus független tranzakciók, örökölt kommunikációs és erőforrásmodell. A 30 s-os időablakhoz nincs konszenzusszintű timestamp-validáció. Nincs online finality, PoW, aláírások, egymástól függő UTXO-k, valós CPU/memória/energia-benchmark, gazdasági elszámolás. Az R3 és a DAG-3 Opt. bootstrapja eltér, így nem kizárólag geometriai döntetlenfeloldást mérünk. Nem állapítható meg szignifikáns áteresztőképességi fölény. A kísérlet során választott 2-es rádiusz, greedy rangsor, minimum 2/max 3 hivatkozás és a harmadik él pozitív marginális nyereség feltétele nem elfogadott protokollparaméterek.

## English summary

v0.18 tests progressive relaxation of C2's geometry. R1 removes mandatory linked-pair closure while keeping two unit-neighbor parents at distinct coordinates, greedily selected for marginal ancestor coverage; R2 expands that spatial radius to two hops, preserving the local frontier and C2's optional rolling-30-second third reference. R3 keeps the FCC placement frontier but chooses any locally accepted parents by greedy marginal ancestor coverage with proximity only as a tie-break; no mandatory temporal window. It retains two references and adds a third only if positive marginal gain. Optimized DAG-3 uses the same greedy rule without geometry and has a different (original free-DAG) bootstrap. Identical physical communication overlay, 16 peers, 72 s arrivals + 24 s recovery, same seeds 101–103, two profiles. 24 measured new runs and 24 matched v0.16 archived controls, plus three exact repeat checks. See HU table above. No substantive throughput improvement. R2 preserves short paths while improving directed ancestor reach. R3 nearly matches optimized free DAG's directed reach with shorter undirected paths, but loses some chronological throughput and almost all direct triangle closure. Exact all-pair and sampled reach must not be mixed; full exact data unavailable for archived DAG-3/DAG-6. Neither short graph paths nor simulated accepted throughput prove network speed or finality. Greedy choice cost measured only as simulator CPU time, not charged to modeled nodes. No economic/consensus change.

## Reproduction

Python 3 standard library. The byte-preserved v0.16 generated `selection_sim.py` and helpers are included. From this directory:

```sh
python build_v018.py
python experiment_v018.py --seeds 101 --models 3D_relax1 3D_relax2 3D_relax3 dag3_opt --workers 4 --out seed101.csv
python experiment_v018.py --seeds 102 103 --models 3D_relax1 3D_relax2 3D_relax3 dag3_opt --workers 4 --out seed102103.csv
python experiment_v018.py --seeds 101 --models 3D_time_coverage 3D_relax2 dag3_opt --profiles stress --workers 3 --out repeat.csv
# Extract raw_results.zip for v016_reference.csv if using the GitHub directory.
python summarize_v018.py
```

Compare rows by model/profile/seed. CPU timings vary. Optional full rerun: omit `--models` and pass all three seeds to experiment_v018.py. The main results explicitly mark the reused archive rows, rather than calling them new executions. All main measurements, summary, deltas and verification are preserved. No external compute used.
