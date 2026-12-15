# Infrastruktúra

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Hálózati részvétel, konszenzus és bányászat.

[Angol változat](../en/04_INFRASTRUCTURE.md)

## Életciklus-infrastruktúra – 2026. december 4.

Kezdetben bányászok, teljes ellenőrző csomópontok, P2P kommunikáció, tárcák és főkönyvi tárolás szükséges. A SHA-256d PoW és AuxPoW vizsgált technológia, nem végleges választás. Az egyesített bányászat nem garantálja automatikusan a szülőhálózat biztonságát.

A későbbi hitelesítési korszakban a számítási verseny helyett digitális aláírásokkal működő, közösségi felhatalmazáson alapuló konszenzus vizsgálandó. A meglévő főkönyv, egyenlegek és tulajdonosi jogok folytonossága követelmény. Független teljes csomópontok továbbra is ellenőrzik a protokollt.

A hitelesítők számára biztonságos kulcskezelés, hálózati rendelkezésre állás, ellenőrizhető szolgálati státusz és hibatűrés szükséges. A személyazonosság ellenőrizhetősége nem jelent érzékeny dokumentumok nyilvános főkönyvi tárolását. A tényleges hardver-, sávszélesség-, tárolási és fenntartási költségek mérendők.

A tranzakciós díj a fenntartás forrása; a közösségi puffer ettől elkülönül. A váltás csak igazolt biztonság és működőképesség esetén történhet meg.


## Aktualitási és eltérési megjegyzések – 2026-12-14

- A külön fenntartási díj történeti/összehasonlító modell; M06 újrabányászható jutalék, M10 fenntarthatósági vizsgálat. [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- A bányászat a normál készlet után is folytatódhat; az alternatív hitelesítői átmenet nem automatikus. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md).
- A tényleges kutatási hálózati mechanizmusok: [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Újrahasznosítási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md), [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). A modellezett CPU/port/élkeret és késleltetés nem valós hardvermérés.
- I7 fizikai/logikai szétválasztás csak I6/T10 után, külön kutatás. [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
