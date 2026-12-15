# Működési modell

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Tárcák, tranzakciók, ciklusok és közösségi hitelesítés.

[Angol változat](../en/03_OPERATIONAL_MODEL.md)

## Működési alapelvek – 2026. december 4.

A tárca felett kizárólag tulajdonosa rendelkezik. A rendszer a tranzakció szabályszerűségét ellenőrzi, nem a résztvevő szándékát. A tulajdonos által kezdeményezett automatizálás megengedett; külső rendelkezés nem.

A rendszerhasználati jutalék a közösségi pufferbe kerül; a tényleges értékküszöb elérésekor indul a díjmentes, egyenlő visszaosztás. A tranzakciós díj külön a fenntartást szolgálja.

## Hálózati életciklus

1. Bányászati korszak: blokktermelés, normál és feltételes kollektív kibocsátás.
2. Előkészítő hibrid korszak: a közösségi hitelesítés tesztelése a bányászat mellett (kutatási irány).
3. Kibocsátás utáni korszak: igazoltan biztonságos átállás esetén időszakos közösségi hitelesítők működtetik a konszenzust, új Coin nélkül.

## Hitelesítői szolgálat

Önkéntes jelentkezés, ellenőrizhető azonosság és közösségi felhatalmazás; időszakos, megkérdőjelezhető és visszavonható megbízatás. A feladat a protokoll szerinti blokk-hitelesítés, nem a felhasználók irányítása. A szolgálat ellenértéke a tranzakciós díjból származik. A szerepkör megszűnése nem érinti a vagyont vagy az általános gazdasági jogokat. A független ellenőrzés fennmarad. Az általános felhasználói azonosítás nem követelmény.

A kiválasztás, felülvizsgálat, rotáció, megbízatási idő és díjelosztás algoritmusa nincs véglegesítve.


## Aktualitási és eltérési megjegyzések – 2026-12-14

- A küszöbalapú visszaosztás történeti. G09 kiinduló modell, M06 A/B/C és december 9-i tartozásalapú elszámolás PROPOSED. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- Tárca: M05 30 napos aktivitás, nincs alsó/felső egyenlegkorlát; M02 gördülő referencia, M03 kizárás. [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- A normál kibocsátás kifutása nem szünteti meg a bányászatot; külön hitelesítői átmenet vizsgálati irány. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md).
- A replikált tárcaállapot, fedezetfoglalás, hitelesített debit/credit, üzenetkezelés és helyreállítás kísérleti implementációit a [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md) és [Újrahasznosítási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) követi; teljes M01–M10 még nem igazolt.
