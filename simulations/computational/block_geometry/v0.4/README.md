# UCSN geometric BlockDAG v0.4 — adaptive performance control

**2026-12-09 · EXPLORATORY / PROPOSED.** Kísérleti technológiai kutatás, nem elfogadott UCSN-protokoll. / Experimental technology research, not an approved UCSN protocol. Provisional ID: `block_geometry/v0.4`. Economic rules unchanged; reconciliation with the original philosophical study remains pending.

## Magyar összefoglaló

Cél: az erőforrások és a kívánt feldolgozási célidő alapján működő helyi visszacsatolás vizsgálata, a 3D FCC geometriai BlockDAG és a szabad DAG-6 kontroll azonos külső terhelése mellett. A v0.3 moduljaira épül; új motor: `adaptive_sim.py`.

96 fő eseményvezérelt futás (2 topológia × 2 profil × 8 szabály × 3 véletlenmag). 748 800 szintetikus független tranzakció-beérkezésből 664 094 került a futások utólag megtartott blokkjaiba (összesített, nem független események). Négy kiválasztott fő futás reprodukciója minden determinisztikus mezőben egyezett. A pilot és a reprodukciók nincsenek beleszámítva a 96 fő futásba.

### Paraméterek

16 virtuális csomópont, azonos ±1/±2 ring overlay, irányonként 50–150 ms terjedési késleltetés, 30 másodperces ajánlati időablak (10 s/fázis), majd kézbesítési sor kiürítése. 80 közösen ismert előzetes blokk mindkét topológián, tranzakció nélkül. A gyors csomópontok negyede négyszeres relatív ajánlati kapacitással rendelkezik; ez a csoport fázisonként eltolódik. Az aggregált Poisson blokképítési lehetőségek és az összes beérkező tranzakció azonosak minden szabály/topológia esetén az adott mag és profil mellett. 250 bájt/tranzakció; blokk méretmodellje örökölt a v0.2-ből. A sávszélesség irányított kapcsolatonként értendő, az adás kezdetekori értékkel; folyamatban lévő adás közben nem változik.

| Profil | Fázis | Beérkező tx/s | Ajánlat/s | Link Mbit/s |
|---|---:|---:|---:|---:|
| shift | 0 | 100 | 18 | 2 |
| shift | 1 | 420 | 18 | 1 |
| shift | 2 | 220 | 13 | 2 |
| stress | 0 | 100 | 18 | 1 |
| stress | 1 | 500 | 12 | 0,35 |
| stress | 2 | 220 | 20 | 1 |

### Vezérlési szabályok

- `v03_20`: v0.3 jellegű (nem azonos forgatókönyv) helyi kimenő, vissza nem igazolt tranzakciószám / induló kapacitás; fix 20 tx/blokk, fix útvonal, egyenletes koordináta-hash preferencia, fallback. Minden ajánlati lehetőséget felhasznál.
- `fixed40`: azonos, 40 tx/blokk. A nagyobb blokk felső hatása külön kontrollálva.
- `capacity40`: késleltetett állapotjelentésekből dinamikus útvonal és célpont, fix 40-es felső határ, minden ajánlati lehetőséget felhasznál, változatlan geometriai pozíciópreferencia.
- `full1` / `full3`: az előző kapacitásvezérlés mellett kapacitással súlyozott koordináta-preferencia, 1/3 s puha célidő, üres és kicsi friss soroknál ajánlatkihagyás, 8–40 közötti dinamikus blokk-kapacitás. A kihagyott ajánlati lehetőség nem bizonyít megtakarított PoW-ot.
- `oracle3`: teljes link-sor, összes kiküldött és még nem első alkalommal blokkba tett tranzakció, valamint pillanatnyi kapacitás ismerete; nincs telemetriaforgalom; idealizált összehasonlítás, nem decentralizált algoritmus és nem bizonyított elméleti felső korlát.
- `work1`: teljes adaptív 1 s célidő, de felhasznált ajánlatnál a blokkba mindig legfeljebb 40 elérhető tx kerül (nem mesterségesen korlátozott batch). Üres és kicsi friss sor kihagyása megmarad.
- `lean1`: `work1` ritkább, 2,5 s periódusú jelentéssel.

A kapacitásjelentés 1 s periódusú (kivétel lean1), csomópontonként eltolva; a helyi sorhossz, saját ajánlati ráta, kimenő linkek szabadulási ideje és sávszélessége szerepel. A jelentések 64+16×linkszám bájtos becsült üzenetek, ugyanazon sorokon terjednek, mint a blokkok és tranzakciók. A küldő saját kimenő sorainak állapotát és a megérkezett jelentéseket ismeri; az idegen sor becslését idővel exponenciálisan diszkontálja, saját még vissza nem igazolt kiküldéseit hozzáadja (lehet kettős számlálás). A célpont becsült költsége: számított kézbesítési idő + (becsült sor+1)/(ajánlati ráta×max blokk-kapacitás) + 0,5/ajánlati ráta. Dijkstra a pillanatnyi becsült link-költségekre; az út a küldéskor rögzül. A helyi állapot a fogadott blokkban szereplő első tranzakció-inclusiont tekinti visszajelzésnek (nem véglegesség). A teljes adaptív geometriai pozíciópreferencia helyben számított kapacitásarányos bucket, fallbackkel; nincs kizárólagos helyfoglalás. A soros kapacitásképlet: max(8, ceil(q/max(1, ráta×max(0,05, célidő−legidősebb várakozás))), ceil(q/2)), 40-re korlátozva.

### Eredmények — 3D (3 mag átlaga)

| Szabály | shift tx/s | shift P95 s | shift 3s-on belül | stress tx/s | stress P95 s | stress 3s-on belül |
|---|---:|---:|---:|---:|---:|---:|---:|
| v03_20 | 201.98 | 10.22 | 61.3% | 210.32 | 12.41 | 47.9% |
| fixed40 | 227.30 | 7.64 | 73.4% | 242.89 | 11.01 | 55.4% |
| capacity40 | 229.21 | 4.44 | 85.2% | 233.90 | 9.28 | 62.5% |
| full1 | 231.60 | 4.18 | 86.0% | 233.71 | 9.55 | 61.2% |
| full3 | 226.92 | 3.94 | 84.0% | 230.38 | 9.44 | 59.1% |
| oracle3 | 234.06 | 2.89 | 90.7% | 261.37 | 7.89 | 74.4% |
| work1 | 229.03 | 3.94 | 85.2% | 233.73 | 9.44 | 62.0% |
| lean1 | 220.60 | 6.10 | 79.8% | 236.13 | 10.07 | 60.2% |

A shift/full1 az azonos 40-es felső korlátú fix kontrollhoz képest 1,9% több utólag elszámolt egyedi tranzakciót, 45,4% kisebb P95-öt, 12,6 százalékponttal nagyobb 3 s-on belüli arányt adott. Az ajánlatok ~36%-a kimaradt; adatforgalom/tx 13,68 vs. 13,54 kB (nem adatforgalmi megtakarítás). A stress/capacity40 kevesebb tranzakciót számol el, de rövidebb P95-öt és nagyobb határidős arányt ad, mint a fixed40. A ritkább jelentés 60%-kal csökkenti a jelentésforgalmat, de nem minden körülményben jobb: shift esetben romlik a feldolgozás. A full1 1 s-os puha célt a shift profilban az összes beérkező tranzakció 53,1%-a, a stress profilban 33,2%-a teljesítette. A célidők nem garantáltak. A szabad DAG-6 ugyanezen full1 beállítással 229,50 / 235,37 tx/s (shift/stress); a kis eltérések 3 mag mellett nem igazolnak topológiai fölényt.

### Korlátok és döntési helyzet

A P95 csak az utólag megtartott blokkokban szereplő egyedi tranzakciók blokkba kerülési ideje, nem véglegesség. `within_1` / `within_3` az összes beérkező tranzakcióhoz viszonyít (a kimaradók határidőt nem teljesítenek). Az időablakon belül készült, utólag megtartott egyedi tx/s nem finalized TPS. A stress középső fázisában a 12 ajánlat/s × 40 tx = 480 tx/s névleges várható felső teljesítmény kisebb az 500 tx/s terhelésnél, még az egyéb veszteségek nélkül is. A szimuláció a teljes kézbesítés utáni állapotegyezést és a geometriai invariánsokat ellenőrzi; nem online konszenzus. Minden tranzakció független, aláírás nélküli, egyetlen címzetthez megy, megbízható kézbesítéssel, nincs újraküldés/kiesés, változó tagság, valós PoW, gazdasági elszámolás vagy fizikai energiafogyasztás. A csomópontok kapacitása a saját lokális konfigurációból ismert, nem valódi mérés; azonos ismert P2P topológia és induló kapacitások. Nincs önálló CPU/memória-szűk keresztmetszet modell, a relatív bányászati ráta absztrakció. A statikus és adaptív szabályok azonos felső korláttal is összehasonlítva, de nincs teljes faktoros abláció: a full szabály egyszerre változtat több komponenst. A `cpu_s` csak a szimulátor futási költsége. 3 mag és rövid 30 s profil, nincs szignifikanciaigazolás; az összesített tranzakciószám ismételt, szintetikus eseteket tartalmaz. A kisebb blokképítési szám nem igazolt energia-megtakarítás. Az eredmény a célidő / áteresztőképesség közötti kompromisszumot mutatja, nem a geometriai konszenzus fölényét.

## English — summary and reproduction

96 main runs with three paired seeds, two load profiles, two block topologies and eight policies; four selected runs reproduced exactly except CPU time. The Hungarian methods/tables above give the parameters and metrics. The experiment implements decentralized-information dispatch and path scoring from delayed, in-band reports; capacity-weighted coordinate preferences, optional skipping and dynamic transaction caps. It compares fixed 20 and fixed 40 caps, dynamic routing alone, joint control with 1 s/3 s targets, a full-information oracle, a work-conserving batch variant and a slower-report variant. Oracle is an informational benchmark, not an implementable distributed protocol. Node capacities change across three 10 s phases, and all variants share exogenous proposal opportunities. No policy generates extra mining capacity. Each source sends to a single destination; all blocks propagate over the same ring graph. Fixed40 wins on total included throughput in stress among non-oracle policies; local capacity-aware control reduces latency and improves the fraction meeting the deadline, but can cost throughput. Full1 approaches parity between geometric and free DAG controls. Target latency is soft, not achieved for all inputs. There is no measured energy saving, real-time consensus/finality, signed/dependent transactions, CPU/memory bottleneck modeling, churn, failures, retries, or economic integration. Skipped opportunities are not evidence of saved real mining work. All reported P95s are per-run conditional inclusion percentiles averaged over three seeds; deadline fractions include missing transactions as failures. The same small set of seeds was used for tuning variants. No formal topology decision follows.

Run from this directory, Python 3, stdlib only:

```sh
python adaptive_sim.py --workers 4 --seeds 3 --csv reproduced.csv
```

Optional: `--profiles shift stress`, `--models 3D dag6`, `--policies ...`, `--peers 16`. Raw data: `adaptive_results.csv` (96 runs); grouped means and sample SDs for three key metrics: `summary.csv`. The reproduction command emits policies in a different row order; compare by profile/model/policy/seed. Runtime naturally varies. The included v0.3 helper modules are unchanged. Further research: stress-sensitive policy switching and independent larger holdout sweeps, delayed/partial state reports, control overhead, and online consensus with dependent transactions.
