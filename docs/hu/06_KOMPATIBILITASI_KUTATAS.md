# Kompatibilitási kutatás

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Interfészek, függőségek, licencek és ellenőrzési eredmények.

[Angol változat](../en/06_COMPATIBILITY_RESEARCH.md)

## Kutatási program – 2026. december 4.

A következő vizsgálatok tervezettek, nem lezárt kompatibilitási eredmények.

| ID | Vizsgálat |
|---|---|
| K01 | Namecoin/AuxPoW, ASERT, rövid blokkidő és ABLA illeszthetősége |
| K02 | UTXO és natív gazdasági állapot determinisztikus feldolgozása |
| K03 | OpenCBDC/Calvin párhuzamos feldolgozás és banki kötegelés decentralizált adaptációja |
| K04 | Kollektív kibocsátási görbék, véges készlet, kerekítés és mérföldkő-továbbvitel |
| K05 | Közösségi puffer párhuzamos aggregálása és tömeges díjmentes kiosztás |
| K06 | Tárcaadatvédelem és jogosultság igazolása |
| K07 | Hitelesített személyazonosság, Sybil-ellenállás, bizalmi felülvizsgálat, rotáció |
| K08 | BFT/VRF, összejátszás, cenzúra, biztonság és rendelkezésre állás |
| K09 | PoW–hitelesítői átmenet, főkönyvi folytonosság és hibás átmenet kezelése |
| K10 | Tranzakciós díjak fedezete, terhelési és költségmodell |
| K11 | Állapotszinkron, pruning, hálózati kapacitás, licenc és függőségek |
| K12 | Invariánsok, reorg, kettős költés, fuzz és hálózati szimuláció |

Mérendő a tényleges csomóponti teljesítmény, a konszenzusbiztonság és a díjfedezet. A mesterséges, szabályos forgalom nem kizárandó, hanem stresszforgatókönyv. Nem készült forráskód-integráció, benchmark vagy biztonsági bizonyítás.

Kiinduló források: [Bitcoin Core](https://github.com/bitcoin/bitcoin), [Namecoin Core](https://github.com/namecoin/namecoin-core), [OpenCBDC](https://github.com/mit-dci/opencbdc-tx), [Calvin](https://www.cs.umd.edu/~abadi/papers/calvin-sigmod12.pdf), [CometBFT](https://github.com/cometbft/cometbft), [RFC 9381](https://www.rfc-editor.org/rfc/rfc9381).


## Aktualitási és eltérési megjegyzések – 2026-12-14

- A „nem készült forráskód-integráció, benchmark” mondat a december 4-i állapotot jelöli, nem a mait. [R2-P9 / DAG-2](../../simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md), [T05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/README.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md), [Fejlesztési állapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md) tartalmaz kutatási implementációkat és méréseket, nem éles biztonsági bizonyítást.
- K02/K03/K12: replikált állapot, foglalás, hitelesített tranzakciók, szállítás és blokktárolás – [Újrahasznosítási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md), [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md).
- K04/K05/K10: [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md), [DAG economic scaling](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md). K01/K06–K09/K11 végleges kompatibilitása nincs igazolva; tárca és külső integráció külön kutatás. [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md).
