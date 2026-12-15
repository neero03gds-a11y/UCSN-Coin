# SIM-013 P01 · Történeti bemelegítéses mérés

A mérés a `482577aa4f2951a09cba62a6d2e332292b255c81` kódot használta. A 2026. április 17. és május 23. közötti megfigyelt napi bemeneten 30 napos bemelegítést (április 17.–május 16.) és hét értékelt napot (május 17–23.) futtattunk. Az induló gazdasági állapot modellezett, nulla egyenlegű. Az input a rögzített BTC manifestből származott. A modell aktívcím-kalibrációval, 50 000 cím/tárca konfigurációval és napi legfeljebb 24 reprezentatív igénnyel futott.

| Tárcakapacitás | Teljesített igényérték, 13013-as mag | Teljesített igényérték, 13014-es mag |
|---:|---:|---:|
| 16 | 91,96% | 90,87% |
| 64 | 34,87% | 37,29% |
| 256 | 0,00% | 2,50% |
| 1024 | 0,00% | 0,00% |

A mutató a teljesített igény atomértéke osztva az összes igény atomértékével a hét értékelt napon. A nyolc futás sorosan, alacsony Windows folyamatprioritással futott, összesen 5,391 másodperc processzoridővel. A nyers mérési fájl helye az UCSN MCP-n `results/SIM013-P01-20261208/P01_warmup_results.json`. SHA-256 `2296610fe65123a02fa8fd92a6efc9c522d8e09d904d3c678f1d3368ad17e521`. A részletes input-eredet és a napi értékek a helyi JSON-ban találhatók.

A két mag mindegyikében a fedezettség érzékeny maradt a tárcakapacitásra. A P01 gazdasági konvergenciája nyitott. A mérés a választott bemelegítésre, reprezentatív igénykorlátra és szereplőkiválasztásra vonatkozik. A teljes történelmi futás ebből a mérésből nem indult el.
