# Technológiai koncepciótanulmány – v0.1

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Elsődleges technológiai jelöltek és alternatívák, az elfogadott modell alapján.

[Angol változat](../en/05_TECHNOLOGICAL_CONCEPT.md)

## Technológiai kutatási irány – 2026. december 4.

A követelmény önálló, decentralizált, natív gazdasági protokoll, külső általános okosszerződések nélkül. A jelöltek nem igazoltan kompatibilis komponensek.

| Terület | Jelölt / módosítás |
|---|---|
| Kezdeti konszenzus | Bitcoin/Namecoin SHA-256d és AuxPoW; módosítás szükséges |
| Kapacitás | BCH ASERT és ABLA, BIP152; adaptáció és mérés |
| Állapot | UTXO + natív gazdasági állapot; egyedi fejlesztés |
| Párhuzamosság | OpenCBDC és Calvin determinisztikus feldolgozási elvei; decentralizált adaptáció |
| Tárca | HD kulcsok, Schnorr, címadatvédelem; BIP32/340/352 kutatása |
| Hálózat | P2P, BIP324, pruning, Utreexo és állapotszinkron vizsgálata |
| Kollektív kibocsátás | Natív konszenzusfüggvény, készletkorlát, mérföldkövek; egyedi fejlesztés |
| Visszaosztás | Kötegelt, determinisztikus és díjmentes kiosztás; egyedi fejlesztés |
| Hitelesítés | Hitelesített identitás, időszakos bizalmi státusz, rotáció; egyedi fejlesztés |
| Későbbi konszenzus | BFT/VRF és hibrid átmenet vizsgálata; nem elfogadott algoritmus |

A Visa/Mastercard feldolgozási elvei (párhuzamosság, kötegelés, hibatűrés) és az OpenCBDC nyílt kutatási implementációja vizsgálandó. A központi engedélyezés nem vehető át. Az OpenCBDC laboreredményei nem tekinthetők decentralizált UCSN teljesítménymérésnek.

A gazdasági motor külön kezeli a kibocsátást, a tranzakciós díjat, a közösségi jutalékot és puffert, a jogosultságokat és az auditot. A közösségi bizalom nem helyettesíti a független protokollellenőrzést. A hitelesítői kiválasztás és a konszenzusváltás külön biztonsági kutatást igényel.


## Aktualitási és eltérési megjegyzések – 2026-12-14

- A táblázat 2026-12-04-i jelöltlista, nem aktuális végleges architektúra. R2-P9 és DAG-2 összehasonlító implementáció: [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md); közös integráció: [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md), [Újrahasznosítási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md).
- Natív gazdasági állapot: [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md); díj/puffer módosítás M06/M10. A tárca kriptográfiája és felhasználói státuszai nem véglegesítettek.
- A forrásoldali foglalás, terhelés, fogadói jóváírás, hitelesített üzenetkezelés, tartós replikák és blokkvalidálás kísérleti forrásai és korlátai: [T05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/README.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
- DAG kibocsátási méretezés és oszthatóság: [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md); I7 egyszerűsítés csak reprodukálható I6 után. Későbbi kommunikáció/API: [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md).
