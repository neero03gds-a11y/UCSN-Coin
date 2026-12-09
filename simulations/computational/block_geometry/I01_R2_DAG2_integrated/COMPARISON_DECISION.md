# I01 — R2 és DAG-2 összehasonlítási döntés / Comparative research decision

2026-12-10 · A felhasználó által jóváhagyott **párhuzamos kutatási irány**. Nem végleges konszenzus- vagy protokolldöntés. Az R2 az elsődleges geometriai jelölt, a DAG-2 az egyenrangú fejlesztési kontroll. Mindkét modellbe azonos feldolgozási fejlesztések kerülnek.

## Magyar

### Alap és reprodukálható mérés

[I01 teljes jelentés](README.md) · [összesítés](summary.csv) · [párosított eltérések](paired_deltas.csv) · [ellenőrzések](verification.csv) · [nyers szimulációs adatok](raw_results.zip) · [forrás és futtató](engine/run_cases.py). Rögzített eredeti commit: `76f66de3f5c6da53a78cf5af124164f90bdbeee2`. Az I01 forráskódja és mérési állománya változatlan.

81 új eset: 54 integrált R2/DAG-2 és 27 blokkrögzítés nélküli T04.1 kontroll, 3 párosított mag (401–403), 3 forgalmi profil, 3 kommunikációs overlay. 64 csomópont, 8 régió, 268 kapcsolat, 1024 tárca, 2400 kérés/s, 1,8 s érkezés + kiürítés. 349920 ismételt szintetikus kérelem, 40760 új blokk, 128 sikeres ellenőrzés. A T04.1 multi feldolgozás és a T03.2 adaptív kommunikáció mindkét modellben azonos; 40 tx/blokk, 400 ms-os helyi flush, teljes blokkterjesztés. Az állapotmódosítás az orákulumon történik, majd a blokk rögzíti az elszámolt tranzakciókat.

| Overlay | Profil | T04.1 kontroll | R2 sikeres/s | DAG-2 sikeres/s |
|---|---|---:|---:|---:|
| FCC | local75 | 1962,96 | 702,22 | 702,22 |
| FCC | hotspot | 1190,37 | 457,41 | 457,41 |
| FCC | corridor | 794,63 | 392,22 | 392,22 |
| Regionális szabad | local75 | 1968,89 | 695,74 | 695,74 |
| Regionális szabad | hotspot | 1226,85 | 447,04 | 447,04 |
| Regionális szabad | corridor | 865,56 | 380,74 | 380,74 |
| Teljesen szabad | local75 | 1876,48 | 563,33 | 563,33 |
| Teljesen szabad | hotspot | 1179,44 | 443,89 | 443,89 |
| Teljesen szabad | corridor | 1067,41 | 418,15 | 418,15 |

A mért elszámolási ütem mind a 27 párosított esetben egyezik. Nem finalized TPS. FCC normál esetben 7,59 tx/s jutott minden peerhez az 1,8 s-os ablak végéig. A teljes blokkterjesztés a hop-forgalom 71,3–81,4%-át foglalja el; 4,30–5,11 tx/blokk átlag a 40-es felső határ mellett.

### Szerkezeti és CPU-összehasonlítás

| FCC hotspot | R2 | DAG-2 |
|---|---:|---:|
| Pontos irányított elődelérés | 80,48% | 47,50% |
| Irányítatlan átlagos hash-gráfút | 4,67 | 16,82 |
| Átlagos előd/blokk | 2,97 | 2 |
| Elődválasztás process CPU ms/blokk | 4,27 | 0,29 |
| P95 kérés beérkezésétől minden peer befogadásáig | 7410 ms | 7440 ms |

R2: +32,98 százalékpont irányított elérés (kb. +69,4% relatív), −72,2% irányítatlan úthossz; ~14,7-szeres CPU-költség a kerekített értékekből. Az R2 mind a kilenc overlay–profil átlagában jobb szerkezeti mutatókat ért el. A geometriai hash-út nem fizikai P2P út és nem konszenzusbizonyíték. A DAG-2 számításilag egyszerűbb. A nyers R2 blokkméret ~4–4,6%-kal nagyobb, de 1000 B-os kerekítés mellett azonos csomagszám adódott. A tényleges elődkeresési CPU nincs levonva a virtuális keretből; az azonos modellezett elszámolás nem igazolt éles egyenértékűség.

### Élőképesség és döntés

Mindkét modellben minden kérelem eldől, minden foglalás felszabadul, a pénzmegmaradás és az orákulumreferencia egyezik, minden blokk minden peerhez eljut a kiürítés végére. A folyamatos üzemi stabilitás, formális liveness, hálózati partíció, regionális állapotvesztés és elosztott véglegesség nem igazolt. Nincs bizonyított összesített győztes. Az R2 szerkezetileg erősebb az I01 vizsgált feltételei mellett, a DAG-2 erőforrásigénye kisebb.

### Jóváhagyott további irány

1. **CPU-költség csökkentése elsőként:** lokális koordináta- és frontier-index, változatlan eredményű inkrementális frissítés, determinisztikus hash-cache, jelölt-rangsorolás optimalizálása. A pontos azonosságot (koordináta, elődök, rangsor, tranzakcióállapot, gráfmutatók) ellenőrizni kell. Az index fenntartása, memória, CPU- és vezérlőköltség együtt mérendő. Ha a pontos algoritmus túl drága, külön kísérletben vizsgálható korlátozott jelölthalmaz; az nem tekinthető változatlan R2-nek.
2. **Adatmozgatás csökkentése:** azonos garanciájú regionális batch, tömör blokk / fejléc + célzott pull, deduplikáció, megfelelő redundancia és adat-elérhetőség. A fejléc önmagában nem igazolja az adatok meglétét.
3. **Teljes erőforrásillesztés:** CPU-terhelés visszacsatolása a szimulált kapacitásba, azonos fizikai CPU/memória/sávszélesség, eltérő csomagméretek és hosszabb állandó terhelés. A DAG-2 optimalizálása is szükséges, nem csak az R2-é.
4. **Élőképesség és pénzügyi véglegesség:** T05 atomi commit/abort, decentralizált foglalás, hálózatkiesés és helyreállítás; csak ezután értékelhető a teljes rendszer valódi működése.

Az R2 marad kutatási jelölt, nem cél önmagában a geometria igazolása. Ha azonos feltételek mellett a nettó előny nem indokolja a többletköltséget, a DAG-2 előnyben részesíthető. A gazdasági szabályok és az I01 változatlanok. A CPU-kutatás külön verzióban történik.

## English

User-approved research direction: retain R2 as the primary geometric candidate and DAG-2 as the equally equipped control; no production protocol selection. I01 is frozen at commit `76f66de`. The table above gives matched 81-case results. All 27 R2/DAG-2 pairs yield identical modeled financial processing rates; both fully drain and match the simulator's atomic financial oracle. This is not equal real-world finalized throughput, as ledger recording follows the oracle, CPU selection cost is not charged, and packet rounding hides R2's larger payload. In FCC hotspot, R2 exact causal reach is 80.48% vs 47.50%, mean undirected hash distance 4.67 vs 16.82, measured selection CPU 4.27 vs 0.29 ms/block, and transaction-to-all-peer-reception P95 7410 vs 7440 ms. No overall winner and no formal liveness/security proof. Full replication dominates traffic (71.3–81.4%). Prioritize exact CPU optimization, accounting for index maintenance and memory; separately test compact propagation and data availability, budgeted CPU/network resources and longer steady load, then T05 atomic settlement and failures. Both models receive the same enhancements. No economic change.
