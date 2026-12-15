# SIM-002 – Normál bányászati kibocsátás

> **Irányadó döntések** · [180 milliárdos DAG-referencia](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Felezés és aktivitási szorzó](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m07-m08)

Dátum: 2026-12-03–04
Kutatási állapot: ELMÉLETI – nem futtatott szimuláció.
Koncepcionális állapot: ACCEPTED (felezés elve / halving principle); készlet nyitott / supply open.
Kapcsolódó gondolatmenet: 2026-12-03–04 / gazdasági és technológiai kutatás.
[English](../en/SIM-002_normal_issuance.md)

## Cél, feltételezések, képlet és példák
Véges készlet és felezés. A korábbi 30M tisztán felezett szemléltetés képlete K_n=S/2^(n+1), n=0,1,...; kumulatív S_n=S*(1-2^(-n-1)); S=30M esetén 15M, 7,5M, 3,75M, 1,875M. H blokk/ciklus esetén kezdő blokkjutalom S/(2H). Ez nem azonos a 21M normál komponenssel: utóbbinál S=21M, első korszak 10,5M. Az eltérő készletfeltételezéseket nem szabad összemosni.

## Összefésülés az első tanulmánnyal
[01_FILOZOFIA.md](../../../docs/hu/01_FILOZOFIA.md): Véges kibocsátás és hálózati életciklus: megőrzés; pontos készlet, blokkidő és kerekítés nyitott.

## Korlátok és forrás
Projektbeszélgetések elérhető kivonatai, 2026-12-03–04; a számítások elméleti példák, nem empirikus eredmények. Teljes eredeti beszélgetésszöveg és futtatási napló nem áll rendelkezésre. Nem módosítja az alapdokumentációt.
