# Kompatibilitási kutatás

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
