# ECO-R003 – Közösségi létfenntartási referencia

[Díjválasztás](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) · [Egyenlegtől független jogosultság](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m05-eligibility) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

Dátum: 2026-12-05 | Állapot: ACCEPTED – integrálásra vár.
[English](../en/2026-12-05_community_reference.md)

A minimum egy ember egynapi alapvető élelmezésének költsége, nem fix érmemennyiség. A közösség közvetlenül UCSN-ben közli a helyi költséget. A tőzsdei árfolyam felhasználói információ, nem kötelező protokollfüggőség.

## Elfogadott irány
Önkéntes, díjmentes, egyenlő súlyú adatbevitel a tárcában, résztvevőnként egy érték 30 napos ciklusonként. A teljes adathalmaz mediánja M; megtartjuk a [0,5*M; 1,5*M] tartományt, majd számtani átlagot képezünk a következő ciklusra. ±50% elfogadott kutatási kiindulópont. A számítás nyilvánosan ellenőrizhető; a kizárt adatok statisztikailag megőrizhetők.
Példa: 5×5, 60×9, 8×10, 2×1, 3×2, 3×30, 1×300: 82 adat, 1043 összeg, átlag 12,7195; medián 9; szűrt 73 adat, 645 összeg, átlag 8,835616. Az eredeti példa USD-ben, a tényleges bemenet UCSN-ben.
A közösség helyzetét tükrözi, nem szükségszerűen a világ népességét. Külön aláírt, nem pénzügyi üzenettípus vizsgálandó, nem végleges implementáció. Az index a visszaosztás és segélyezés vásárlóerejének mérésére is használható.

## Összefésülés az első tanulmánnyal – kötelező
[01_FILOZOFIA.md](../../docs/hu/01_FILOZOFIA.md)
| Elv | Kapcsolat | Integráció |
|---|---|---|
| Autonómia, decentralizáció | Megőrzés és erősítés | Nincs kötelező külső árfolyamforrás. |
| 11. Gazdasági szabadság | Kiegészítés | Minimum csak jogosultsági feltétel, nem tulajdoni korlát. |
| 15–16. Visszaosztás és egyenlőség | Kiegészítés | Létfenntartási referencia és egyenlő adatközlési súly. |
| 17. Díjmentes visszaosztás | Megőrzés | Adatbevitel is díjmentes, külön funkció. |
| Segélyezési rendeltetés | Kiegészítés | Vásárlóerő és élelmezési napok mint eredményességi mutató. |
| Közösségi részvétel | Új filozófiai elem | A résztvevők maguk alakítják a gazdasági referenciaértéket. |

Nyitott: induló érték, minimális minta, egységes élelmiszerkosár, hiányzó ciklusadatok, kerekítés, tárcaazonosítás és üzenettípus.
[Integráció](../../decisions/hu/2026-12-05_ECO-R002-R003.md).
