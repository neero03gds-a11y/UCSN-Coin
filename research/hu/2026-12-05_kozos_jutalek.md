# ECO-R004 – Közösen vállalt közösségi jutalék

[Díjválasztás](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) · [Egyenlegtől független jogosultság](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m05-eligibility) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

Dátum: 2026-12-05. Státusz: PROPOSED – elméleti kutatásra félretéve, integráció nem jóváhagyott.

## Felvetés
A küldő és a fogadó önkéntesen megoszthatja a közösségi jutalék fizetését. Mindkét fél saját hozzájárulását külön jóváhagyja; egyik sem rendelkezhet a másik vagyonával. Az M01 alapmodell változatlan.

## Elméleti matematika
T a címzettnek szánt bruttó átutalás, r a választott jutalékszorzó, U az üzemeltetési díj, p a küldő által vállalt jutalékhányad (0 és 1 között). J=T*r; küldői rész p*J, fogadói rész (1-p)*J. Példa: T=10000, r=0,005, p=0,5: 25+25=50 UCSN kerül a pufferbe. A küldő terhelése 10025+U, a fogadó nettó egyenlegváltozása 9975 UCSN. Az üzemeltetési díjat a példa szerint a küldő állja. A megosztás nem csökkenti a pufferbe jutó összeget. Ez csak szemléltető elszámolás, nem végleges szabály.

## Megvalósítási lehetőség
Tárcában közös tranzakciótervezet, választott arány, mindkét fél aláírása; natív többaláírásos vagy egyenértékű atomi elszámolás vizsgálandó. A kétoldalú hozzájárulás nem külső terhelési jogosultság. A tárcafelület önmagában nem feltétlenül elegendő: a protokoll támogatása technológiafüggő. Okosszerződés nem előfeltétel.

## Nyitott kérdések
Kedvezményes díj esetén a két fél jogosultsági következménye, referenciaforgalma, nettó/bruttó elszámolás, kerekítés, lejárat, visszavonás, technológiai díj viselése és az atomi végrehajtás. A normál M01 és G04 szabályok mindaddig változatlanok, amíg külön integrációs döntés nem születik.

## Első tanulmányhoz viszonyítás
3. egyenlőség, 5. együttműködés, 6. erkölcsi szabadság: megőrzés és lehetséges kiegészítés. 12–14. jutalék és puffer: megőrzés, kizárólag fizetési mód bővítése. 25–27. tulajdonosi rendelkezés és külső rendelkezés kizárása: megőrzés, a kétoldalú aláírás pontos protokollja egyeztetendő. Integráció későbbi külön döntés alapján.
