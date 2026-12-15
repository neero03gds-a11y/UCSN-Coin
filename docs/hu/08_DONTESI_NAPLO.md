# Döntési napló

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference)

**2026-12-15 · [A jutalék és az aktivitási kibocsátás szétválasztása](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)**

A jutalék a normál és az aktivitási keret együttes kifutásáig teljes egészében a jogosult felhasználóké. A kifutás után 33% a bányászoké és 67% a jogosultaké. Az aktivitási kibocsátás az első lépcsőtől 33/67 arányú. A 10%-os feltétel és az eltolás csak az aktivitási lépcsőkre vonatkozik.

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Azonosító, dátum, döntés, indoklás, forrás és állapot.

[Angol változat](../en/08_DECISION_LOG.md)

## Elfogadott dokumentációs döntések

| ID | Dátum | Döntés | Forrás |
|---|---|---|---|
| DOC-001 | 2026-12-04 | Nyilvános UCSN-Coin tároló; magyar elsődleges dokumentáció, angol változattal. | Projekt-egyeztetés |
| DOC-002 | 2026-12-04 | Jelenleg csak dokumentáció; a prototípus a kompatibilitási kutatás után következik. | Projekt-egyeztetés |
| DOC-003 | 2026-12-04 | Az új működési és gazdasági szabályok közös jóváhagyást igényelnek. | Projekt-egyeztetés |
| DOC-004 | 2026-12-04 | Az adóztatás nem része a jelenlegi technológiai koncepciónak. | Projekt-egyeztetés |

## 2026-12-04 – jóváhagyott irányok

| ID | Döntés | Állapot |
|---|---|---|
| ECO-001 | Véges készlet; kollektív teljesítményhez kapcsolható kibocsátás a felső határon belül, elkülönített előre kibocsátott tartalék nélkül. | Elvi irány jóváhagyva; paraméterek nyitottak |
| ECO-002 | Tranzakciós díj és rendszerhasználati jutalék elkülönül; puffer teljes, egyenlő, díjmentes visszaosztása változatlan. | Jóváhagyva |
| ECO-003 | Szabályos forgalom szándékát nem minősítjük; mesterséges forgalom is jutalékot termel. | Jóváhagyott alapelv |
| NET-001 | A kibocsátás után közösségi bizalmon alapuló hitelesítés lehetőségének kialakítása. | Elvi irány; biztonság igazolandó |
| NET-002 | Hitelesített, időszakos, megkérdőjelezhető és visszavonható szolgálati felhatalmazás; nincs vagyon feletti jog. | Elvi irány |
| NET-003 | A fenntartás díjbevétele a bányászokról a hitelesítőkre szállhat át; közösségi puffer sértetlen. | Elvi irány; fedezet vizsgálandó |
| DOC-005 | A filozófia és a kapcsolódó magyar/angol dokumentáció aktualizálása. | Jóváhagyva |

Forrás: 2026. december 4-i projekt-egyeztetés és a dokumentáció aktualizálásának jóváhagyása. A konkrét készletarányok, konszenzusalgoritmus és díjmérték nem véglegesítettek.

## 2026-12-10 – Nyílt forráskód

| ID | Döntés | Állapot |
|---|---|---|
| DOC-006 | Az UCSN-Coin és mindhárom kutatási iránya nyílt forráskódú, szabadon használható. A megengedő MIT licencet a fejlesztői asszisztens választotta a projektgazda kifejezett irányának megvalósítására; saját kódra és kapcsolódó dokumentációra vonatkozik. A harmadik fél licencei megmaradnak. | Rögzítve a gyökér LICENSE fájlban |


## Aktualitási és eltérési megjegyzések – 2026-12-14

- DOC-002 „csak dokumentáció” történeti állapot; a kísérleti forráskód és mérések azóta elindultak. [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md).
- ECO-002 és NET-003 díj/puffer állításai későbbi M06/M10 kutatási iránnyal módosultak; a végleges modell nincs lezárva. A tételes döntések elsődleges nyilvántartása [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), a matematikai bontás [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- NET-001–002 elvi irány, nem automatikus átállás vagy igazolt kész protokoll.
- 2026-12-14 projektgazdai dokumentációs irány: a döntések, kutatás, tényleges kód és kapcsolódó bizonyítékok az irányadók saját státuszuk szerint; eltérések jelölendők és hivatkoztatandók. [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md).
