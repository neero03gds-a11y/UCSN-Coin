# Mérési jegyzőkönyv · 2026. december 15.

> **Korábbi mérés.** Az itt szereplő 182 teszt és 15 futás az akkori összeállításhoz tartozik. A [24 futásos összevetés](comparison.md), a [rendszerleírás](../../../../docs/prototype/README.md) és a [720 kéréses C6](../../block_geometry/T05_integrated_scheduling/C6_RETRY.md) külön követhető.

A [mért eredmények](summary.json) a megújuló jutalékot és az aktivitási kibocsátást külön kezelő modellre vonatkoznak. A [korábbi futás](https://github.com/neero03gds-a11y/UCSN-Coin/tree/603e1b17039e9dbc3c9383201bde1dc1b44e3df2/simulations/computational/system_lab/evidence) eltérő szabályt használt.

## Gazdasági és hálózati ellenőrzés

Mind a 182 teszt sikerült (127 hálózati, 6 atomikus elszámolási, 32 napi szimulációs és 17 gazdasági vagy integrációs teszt). A külön gazdasági próbák lefedik a nulla forgalmat, a jogosult nélküli időszakot, a jutalék megőrzését, a normál készlet kifutása utáni eltolást és a szezonhatárt átlépő elszámolást.

A 15 rövid futás mindegyike sikerült. A három változat (R2-P9 v1, R2-P9 v2, DAG-2 v1) azonos bemenet mellett azonos gazdasági eredményt adott. Futásonként 14 blokk, 42 kérelem, 28 sikeres utalás és 14 fedezethiányos elutasítás szerepelt. A naplókat újranyitottuk és visszajátszottuk. A szimulációból sebességi rangsor nem következik.

| Forgatókönyv | Futások | Jutalékból kifizetve a felhasználóknak (alapegység/futás) | Teljes felhasználói kifizetés az aktivitási részt is beleértve |
|---|---:|---:|---:|
| Alapeset, kieséssel és anélkül | 6 | 18 274 | 1 509 115 495 |
| Határérték, kieséssel és anélkül | 6 | 5 759 | 536 000 000 005 759 |
| Gyorsított kifutás | 3 | 16 771 | 201 016 771 |

## Két külön mechanizmus

A [határértéktesztben](../threshold.json) 1000, 1100, majd 1209 alapegység a beszedett jutalék. Mindhárom összeg teljes egészében a jogosult felhasználóké. A háromblokkos tesztciklusokban az 1100 eléri a 10%-os küszöböt. A következő aktivitási lépcsőből 990 000 teszt-UCSN a bányászoké és 2 010 000 a közösségé. Az 1209 egy alapegységgel elmarad az 1210-es küszöbtől, ezért a következő lépcső eltolódik.

A [gyorsított próbában](../accelerated.json) a normál készlet a 3. blokkban, az aktivitási készlet a 8. blokkban fogyott el. A 8. blokk tranzakciói még a szezonhoz tartoznak. Az alábbi számok a gyűjtéskor rögzített rendeltetést mutatják. A tényleges felszabadítás a következő 30 nap során új blokkokban történik.

| Időszak | Jutalék | Ebből szezon után | Bányászoknak | Jogosultaknak |
|---|---:|---:|---:|---:|
| 1. | 2375 | 0 | 0 | 2375 |
| 2. | 9049 | 0 | 0 | 9049 |
| 3. | 4400 | 2100 | 693 | 3707 |
| 4. | 2100 | 2100 | 693 | 1407 |
| 5. | 1050 | 1050 | 346 | 704 |

## Külön C6 futás

A [720 kéréses C6 futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49424813633) elkülönül a fenti méréstől. Az [R2-P9 v1 feladat](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49424813633/job/152134316899) az azonos élen versengő SYSTEM üzenetekre vonatkozó ellenőrzésnél megállt. A másik két feladatot a rendszer megszakította, az összevetést kihagyta. A [C5 tanúsítványok](c5_reference.json), [foglalási próbák](competition.jsonl) és az [I4b2a kontroll](i4b2a.jsonl) korábbi mérések.

## English

All 182 tests and 15 short runs passed. Economic outcomes matched across the three variants within each scenario. All levies go to eligible users until both original reserves run out. In the compressed transition, 2,100 of 4,400 atoms were collected after exhaustion, giving miners 693 and eligible users 3,707. Only activity issuance uses the 10% growth threshold. The separate 720-request C6 run failed its same-edge SYSTEM contention check on R2-P9 v1. The other arms were cancelled and comparison was skipped.
