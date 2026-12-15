# Aktuális forrástérkép és dokumentációs rend

[Coin ↔ Wallet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [Tárcadöntések](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md) · [Sprintek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.md) · [Nyitott tételek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/QUESTIONS.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-testnet-miner-cost)

[A prototípus fejlesztési terve](../prototype/SPRINTS.md) · [Nyitott kérdések és mérési feladatok](../prototype/QUESTIONS.md)

[Díjválasztás](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) · [Referenciaforgalom](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m02-reference) · [Időarányos kizárás](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m03-exclusion) · [Létfenntartási index](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m04-index) · [Egyenlegtől független jogosultság](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m05-eligibility)

[Felezés és aktivitási szorzó](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m07-m08) · [Fenntarthatósági vizsgálat](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-coverage)

**2026-12-15 · [A jutalék és az aktivitási kibocsátás szétválasztása](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)**

A jutalék a normál és az aktivitási keret együttes kifutásáig teljes egészében a jogosult felhasználóké. A kifutás után 33% a bányászoké és 67% a jogosultaké. Az aktivitási kibocsátás az első lépcsőtől 33/67 arányú. A 10%-os feltétel és az eltolás csak az aktivitási lépcsőkre vonatkozik.

2026-12-14 · Projektgazdai irányelv, nem új protokollszabály.

A történeti tanulmányokat megőrizzük. Az elfogadott gazdasági döntések normatívak; a kutatási dokumentumok a saját státuszuk szerint értelmezendők; a megvalósított kód és a kapcsolódó dokumentáció az implementáció tényleges állapotát igazolja, a teszteredmény csak a mért körre vonatkozik. Eltérés esetén jelölés, közvetlen hivatkozás és egyeztetés szükséges; a kód nem írhatja felül hallgatólagosan a döntést. PROPOSED ≠ ACCEPTED ≠ IMPLEMENTED ≠ VERIFIED. A régi ACCEPTED bejegyzéseket az újabb kifejezett felülírásokkal együtt kell olvasni.

| Téma | Irányadó forrás és státusz |
|---|---|
| Elfogadott oszthatóság és kutatási készlet | [8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [DAG-méretezés](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md#dag-hu) |
| Tulajdon, tárcakapacitás, aktivitás, díjválasztás, referencia | [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) (G01, G14, M02–M05); [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) |
| Megújuló jutalék, két ciklus, kibocsátás és fenntarthatóság | [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) (M06–M10); M06 a szezon alatt 0/100, utána 33/67, M08 33/67, díj- és készletparaméterek nyitottak |
| Közösségi elsámolás | G09 alapváltozat; M06 A/B/C és 2026-12-09-i tartozásalapú, részleges, sorrendi, időablakos PROPOSED változat: [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) |
| Szimuláció | [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md); [történeti szimulátor](../../simulations/computational/README.md); [külön fejlesztési ág](https://github.com/neero03gds-a11y/UCSN-Coin/tree/sim-013/daily-simulator-v0) |
| Prototípusok tartalma és képességei | [Működés, indoklás és korlátok](../prototype/README.md) · [Forráságak és változásnapló](../prototype/SOURCES.md) |
| R2-P9 v1 · R2-P9 v2 · DAG-2 | [Összehasonlítási szabályok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/README.md#three-systems) · [24 rövid futás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/evidence/comparison.md) · [Mérési adatok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/evidence/comparison.json) |
| Blokkarchitektúra és hálózat | [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Újrahasznosítási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) |
| Tárcaállapot, tranzakciós konszenzus, bizonyíték, kommunikáció, helyreállítás | [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md); [tárcareplika kutatási kód](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/h3_wallet_replica.py); [célzott tesztek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/test_h3_wallet_replica.py) |
| I7 és későbbi integrációk | [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md); nem indulnak a teljes T10 alapmérés előtt |

## Ellenőrzési pillanatkép

A main dokumentáció ellenőrzött kiindulása: [e0c8906b8768](https://github.com/neero03gds-a11y/UCSN-Coin/commit/e0c8906b87682e6596570e25903be34db62aa9b8). Az integrációs ág ellenőrzött pillanatképe: [c0c3b04e7003](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c0c3b04e7003fcc40f0c240f4f3b1ab0d7e20fce/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). A checkpoint I4b2b3c2-FCC-A célzott transzportkontrollt igazolt, FCC-B teljes futását még nem igazolt eredményként rögzíti; I4–I6 nincs lezárva. Élő állapot: [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md). Ez nem önálló kód- vagy tesztaudit.

A 01–08 tanulmányok helyi megjegyzései és ez a térkép együtt olvasandók. Új módosításnál mindkét nyelvet és a vonatkozó hivatkozásokat karban kell tartani.

[English](../en/09_CURRENT_SOURCES.md)
