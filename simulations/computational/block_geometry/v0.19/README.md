# UCSN block_geometry v0.19 — R2 vs free DAG-2 capacity sweep

2026-12-09 · EXPLORATORY / PROPOSED. User-approved comparison of the unchanged v0.18 R2 and free DAG-2 under increasing offered transaction load. No consensus, economic or production architecture decision.

## Magyar összefoglaló

Cél: a v0.18 két kiválasztott modelljének terhelhetőségét összevetni, új kapcsolódási algoritmus nélkül. A `3D_relax2` (R2) megtartja a többrétegű FCC koordinátákat, két rácslépésen belüli térbeli elődök mohó választását és az opcionális, pozitív őselérési nyereségű távoli 30 s-os időkapcsolatot. `dag2`: két előd, tip-first szabad DAG. Azonos 16 peer, közös fizikai FCC overlay, v0.7 nyolcjelöltes csillapított gyorskapcsolatok, v0.5 self, v0.12 pull (30 s timeout), dedup, változatlan 40 tx/blokk felső határ, 250 B/tx, eredeti útvonalválasztás. A modell nem valódi PoW/UTXO vagy online konszenzus.

3×24 s tranzakcióterhelés, 24 s további blokképítés és retry, utána a tényleges hálózati üzenetsorok kiürítése. A stresszprofil beérkezései (100,500,220 tx/s) szorozva 0,25/0,5/0,75/1/1,5/2 faktorral, egészre kerekítve. Minden más változatlan. A névleges Poisson blokkajánlati ráták 18/12/20 s⁻¹, fázisonként négy nagyobb kapacitású peer négyszeres súllyal; portsebességek 4/1,4/4 Mbit/s irányonként. A churn a v0.18 hosszú stresszprofilja: 14/15 későn csatlakozik 14 s-nál; 1/5/9/13 offline 24–46 s; 3/11 offline 58–68 s. Azonos seed és faktor esetén a modellek külső bemenete párosított. A szorzók a terhelés alakját nem változtatják meg; az átlag nem konstans beérkezési ráta. A középső fázis névleges blokkkapacitása kiesés nélkül 12×40=480 tx/s (várható érték), tehát az 1,5×/2× profil 750/1000 tx/s csúcsa ezt eleve meghaladja.

36 fő futás (2 modell × 6 faktor × 3 seed, 101–103). 708 480 szintetikus beérkezés, 590 860 utólag elfogadott egyedi tranzakció-esemény, 37 040 létrehozott és megmaradt blokk, összesített ismételt adatok. Minden futásban 16/16 peer azonos blokkállományt ismert az üzenetsorok kiürítése után. A futásnapló mind a 36 sort tartalmazta, de a beszélgetés megszakítását követően a nyers CSV középső részén 21 613 null bájtból álló hiány keletkezett. 18 teljesen megőrzött sort használtunk, a 18 hiányzó konfigurációt ugyanazzal a kóddal újrafuttattuk; nincs imputáció. Mind a 36 konfiguráció három kerekített naplómezője (időrendi tx/s, teljesítés, időrendi P95) egyezik. A hat 1× futás a v0.18 archivált determinisztikus, nem üres mezőivel is pontosan egyezik (R2: 115 mező/futás; DAG-2: 111 mező/futás). A CPU-idő változó, az archívum-összevetésből kizártuk. A teljes eredmény `capacity_results.csv` a nyers archívumban; `sweep.log`, `resume.log` és `reference_v018.csv` megőrizve. A 36 futás nem 54 független futás; a 18 ismétlés a nyers adatok helyreállítását szolgálta.

### Eredmények (3 párosított mag átlaga)

| Faktor | Átlagos offered tx/s | R2 időrendi tx/s | DAG-2 időrendi tx/s | R2 teljesítés 96 s-ig | DAG-2 teljesítés 96 s-ig | R2 P95 (s) | DAG-2 P95 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,25 | 68,33 | 67,20 | 67,20 | 100,00% | 100,00% | 6,27 | 6,24 |
| 0,5 | 136,67 | 130,27 | 130,58 | 99,98% | 99,99% | 17,20 | 16,53 |
| 0,75 | 205,00 | 173,12 | 174,55 | 97,72% | 98,00% | 27,31 | 27,02 |
| 1 | 273,33 | 197,84 | 198,50 | 95,49% | 95,50% | 37,20 | 36,38 |
| 1,5 | 410,00 | 258,98 | 254,19 | 78,85% | 78,04% | 48,30 | 48,61 |
| 2 | 546,67 | 325,06 | 324,80 | 69,49% | 69,36% | 47,25 | 47,36 |

Az időrendi tx/s az első 72 s alatt létrejött megtartott blokkokban a legkorábbi előfordulások száma/72. Nem véglegességi TPS. A teljesítés az összes beérkező közül a 96 s-os blokképítési határig megtartott blokkokba került egyedi tranzakciók aránya. A P95 csak a bekerült tranzakciók feltételes percentilise; a 2× kisebb P95-e a nagyobb kimaradó hányad mellett nem jelent javuló szolgáltatást. A 0,5× terhelésen is jelentős a késleltetés (17 s körüli P95), tehát a magas végső teljesítési arány nem jelent stabil, folyamatos üzemi kapacitást. Az 1,5× R2 átlagosan 4,79 tx/s (+1,89%) előnyt adott, mindhárom párosított magban pozitív eltéréssel (+1,78…+9,67 tx/s), de három mag és hat szorzó mellett nincs bizonyított általános fölény. 2× mellett az R2 előnye csupán +0,26 tx/s, mindkét modellnél körülbelül 31% nem kerül blokkba a végső határidőig. A mért legnagyobb 325 tx/s nem abszolút maximális vagy fenntartható kapacitás, mert 2× fölött nem mértünk és nincs hosszú állandó terhelésű stabilitásteszt.

### Gráf és erőforrás

| 1,5× terhelés | R2 | DAG-2 |
|---|---:|---:|
| Átlagos irányítatlan legrövidebb út (512 minta/futás) | 4,4089 | 9,4525 |
| Pontos irányított őselérhetőség (összes új blokkpár) | 34,46% | 35,00% |
| Átlagos előd/blokk | 2,96 | 2,00 |
| Elődválasztás/pozíciókeresés CPU ms/blokk | 2,4942 | 0,1405 |
| Becsült teljes továbbított kB/egyedi tx | 15,5361 | 15,6335 |
| 96 s utáni hálózati kiürítés (s) | 308,79 | 307,83 |

A geometriai R2 irányítatlan útjai minden terhelésen kb. feleakkorák, az összes párra számolt irányított elérhetőség viszont mind a hat szorzón kisebb. Az R2 kiválasztási CPU-idő/blokk kb. 16–25× a DAG-2-é; a mutató a jelenlegi Python-algoritmus és a helykeresés költsége (nem tényleges csomóponti idő, nem aszimptotikus bizonyítás). A számítási költséget nem vontuk le a szimulált blokkajánlati lehetőségekből. A teljes szimulátor CPU-ideje ennél sokkal kisebb relatív eltérést mutat. A P2P overlay ugyanaz, és az irányítatlan hash-gráfút nem a fizikai kommunikáció útvonala. 2× mellett mindkét modellnél kb. 400 s további hálózati sorürítés szükséges a 96 s után. Azonosan súlyos közös kommunikációs korlát: a rövidebb főkönyvi gráf önmagában nem gyorsítja a blokkterjesztést. A szűk keresztmetszet pontos okozati megoszlása nem izolált.

**Következtetés:** nincs igazolt általános R2 áteresztőképességi fölény. A szabad DAG-2 egyszerűbb és számításilag olcsóbb referencia. Az R2 megtartható kutatási jelöltként a rövid gráfútjai miatt, de újabb kapcsolódási szabályok előtt indokolt a közös kommunikációs korlát és az elődkeresés valódi költségének vizsgálata, hosszabb állandó terhelésen. A rövid utak csak akkor jelentenek technológiai többletértéket, ha egy tényleges hitelesítési/állapotszinkronizálási eljárás mérhetően kihasználja őket.

Korlátok: 16 rögzített peer, három seed, rövid fázisok, ismert tagság, becsült wire-format, idealizált blokkajánlatok, nincs CPU-költség visszacsatolása, valódi PoW/aláírás/függő UTXO/online véglegesség/energia mérés. A terhelési szorzókat kísérleti célból választottuk. A korábbi v0.18 algoritmusok, gazdasági és konszenzus szabályok változatlanok. Nem igazolt éles hálózati teljesítmény.

## English summary

v0.19 compares unchanged v0.18 R2 and free DAG-2 on the same 16-peer communication layer, adaptive8 links, self controller and pull propagation. Six multipliers (0.25–2) scale only the three-phase stress arrivals, with identical proposals, ports and churn for paired seeds 101–103. 72 s arrivals + 24 s block production/retry + real network drain. All 36 main configurations retain every produced block and converge after drain. An interrupted CSV contained a sparse hole; 18 intact rows were preserved and the missing 18 configurations rerun, not imputed. All 108 rounded original log metrics match, and all nonempty inherited deterministic fields of six baseline archive rows match (115 each R2, 111 each DAG-2). Timings are excluded from exact comparisons. 708,480 synthetic arrivals, 590,860 retained unique inclusion events, 37,040 blocks across repeated scenarios. R2's small 1.5× chronological throughput advantage (+1.89%) holds in these three seeds but does not generalize to other loads. At 2×, both include ~325 tx/s during the offered-load horizon, with ~69.4% completion by the 96 s block cutoff and ~400 s additional network drain. No steady-state maximum has been measured. R2 has much shorter undirected graph distances but slightly lower exact causal reach, and the current Python parent/position selection costs ~16–25× more CPU per block, uncharged in modeled capacity. Both use the same physical overlay. P95 is conditional on inclusion. No finality, real mining, power or production claims; no economic changes.

## Reproduction

Python 3 standard library. The unchanged v0.18 `selection_sim.py` and helpers, plus `build_v018.py`, generate `relaxed_sim.py`. Run from this directory:

```sh
python build_v018.py
python capacity_sweep.py --workers 4 --out reproduced.csv
# Extract raw_results.zip for original reference_v018.csv and sweep.log.
python summarize_capacity.py --input reproduced.csv
```

Compare rows by model/seed/load_factor. CPU timing columns vary. The summary contains means and sample SDs; paired deltas preserve the within-seed range. Verification uses the original rounded log and six v0.18 baseline rows if present. No external compute used.
