# UCSN — DAG-alapú kibocsátási méretezés és oszthatóság / DAG emission scaling and divisibility

2026-12-10 · ECON-DAG-01 · PROPOSED / rögzített kutatási irány, nem elfogadott végleges paraméter, nem INTEGRATED.

<a id="dag-hu"></a>

## Magyar

> [8 tizedesjegy](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215). A 2026. december 15-i döntés az oszthatóságot rögzíti. A december 10-i méretezési alternatívák kutatási példák.

### Kiinduló probléma és korábbi felvetés

A Bitcoin-időalapú M07–M09 kiinduló modell 600 s/blokk, 210 000 blokk/felezési ciklus, 50 UCSN kezdeti normál jutalom, preferált 21 M normál + 9 M aktivitási készlet. A párhuzamos R2-P9/DAG-2 blokktermelés ennél lényegesen több blokkot eredményezhet. A korábbi beszélgetésben felvetett arányos névleges érmekészlet-emelést és az oszthatóság csökkentésének lehetőségét meg kell őrizni a DAG-kutatásban. Az eredeti [Kaspa KT kutatás](../../../research/kaspa-tech/README.md) már dokumentálta a 10 BPS, 180 milliárd, 70/30, **egy tizedesjegy**, 50 UCSN, 1,33 szorzó és 8 vizsgált lépcső konfigurációját, különálló elméleti alternatívaként. Ez a feljegyzés e kutatás átvezetése a saját R2-P9/DAG-2 fejlesztési követelményekbe, nem végleges paraméterválasztás. A korábbi teljes beszélgetés szó szerinti ellenőrzése nem történt meg.

### Arányos méretezés (A alternatíva)

Legyen f a konszenzus által kibocsátásra jogosítónak tekintett blokkok célzott átlagos száma másodpercenként; t = 1/f az effektív átlagos időköz, nem a párhuzamos ágak külön-külön vett blokkideje. S = 600 f = 600/t. A névleges készlet és ciklusblokk-szám arányos emelésének modellje:

- normál készlet: 21 000 000 × S; aktivitási készlet: 9 000 000 × S; összesen: 30 000 000 × S;
- ciklus: 210 000 × S kibocsátásra jogosító blokk; a névleges ciklusidő változatlanul 126 000 000 s (~4 év);
- kezdeti normál jutalom: 50 UCSN; felezési szorzó 0,5; aktivitási lépcsőszorzó 1,33, lépcsőszám és normalizálás nyitott;
- a 70/30 preferált készletarány megmarad. A 30 M alap és a 70/30 nem végleges paraméter.

| Célzott jogosító blokk/s | S | Normál készlet | Aktivitási készlet | Teljes készlet | Blokk/ciklus |
|---:|---:|---:|---:|---:|---:|
| 1/600 | 1 | 21 M | 9 M | 30 M | 210 000 |
| 1 | 600 | 12,6 milliárd | 5,4 milliárd | 18 milliárd | 126 M |
| 10 | 6000 | 126 milliárd | 54 milliárd | 180 milliárd | 1,26 milliárd |

A 10 blokk/s Kaspa-szerű szemléltető kontroll, nem UCSN-mérési eredmény vagy választott cél. Azonos relatív kibocsátási pálya csak azonos normalizált feltételek, azonos aktiválási döntések és megfelelő ciklusmérés mellett következik. A nagyobb névleges készlet önmagában nem jelent nagyobb reálértéket.

### További összehasonlítandó változatok

B: változatlan névleges készlet, a jutalom arányos csökkentése (50/S), a ciklus arányos növelése. C: konszenzusidőhöz kötött kibocsátási keret, a ténylegesen jogosító párhuzamos blokkok között determinisztikus felosztással. A/B névleges ciklusideje csak stabil célütem mellett teljesül; C külön időbizonyítási kutatást igényel. Egyik alternatíva sem elfogadott végleges megoldás. Futás közbeni blokksebesség-változás nem emelheti automatikusan a rögzített készletplafont.

### Oszthatóság és kerekítés

Az [elfogadott pontosság 8 tizedesjegy](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8). 180 milliárd UCSN = 18 000 000 000 000 000 000 atom. A régi egytizedes modell és a korábbi négytizedes mérések történeti kontrollok. Továbbra is vizsgálandó a kumulatív különbségképzés, díjmaradvány és fedezett halasztott elszámolás vizsgálandó, a belső tört követelés nem költhető atom. Kis utalások tiltása nem elfogadott. M01 százalékos díjak, M06 közösségi követelések, részfizetés, késleltetett kiosztás, oszthatósági puffer, M07 felezés (a késői jutalmak törtek), M08 lépcsők és maradék kezelése mind vizsgálandó. Egész számú atomi egységekkel, determinisztikus kerekítéssel, dokumentált maradvány-nyilvántartással és szigorú készletkorláttal kell tesztelni; egész érmés modell nem jelent automatikusan alkalmas mikrofizetési modellt. Mérendő a kifizetési késés, legkisebb gazdaságos utalás, kerekítési torzítás és jogosultsági egyenlőség.

### Technológiai és gazdasági követelmények

A nyers DAG-blokkszám, elfogadott blokkok száma, kibocsátásra jogosító blokk/egység, konszenzusidő, tranzakció-véglegesség és 30 napos gazdasági ciklus külön fogalmak. A párhuzamos blokkok jogosultságát, determinisztikus sorrendjét, ciklushatárt, kiesés/újracsatlakozás hatását és a többszörös kibocsátás kizárását mindkét főkönyvi modellben azonos garanciákkal kell vizsgálni. A megújuló M06 jutalékkészlet időarányos felszabadítása, a 30 napos gazdasági ciklus, M02–M05 időalapú szabályai és a meglévő közösségi követelések változatlanok; az M08 blokkszámciklus a kiválasztott kibocsátási órához igazítandó. Névleges méretezési összehasonlításnál a bemeneti egyenlegeket, forgalmat, ár- és költségreferenciákat is konzisztensen normalizálni kell.

Ütemezés: T05–T06 változatlanul folytatódik; T07–T09 során a konszenzusidő és a kibocsátási egység technológiai tisztázása, az M07–M10 integráció előtt paraméterezett összehasonlító szimuláció, T10-ben azonos gazdasági feltételek. Nyitott: tényleges célütem, időmérés, a véges készlet végleges választása, kerekítés, idő- és blokkfüggő kibocsátás összevetése. Korábbi kód és eredmények változatlanok; ez nem végrehajtott szimuláció.

### Összefésülés az első tanulmánnyal

[Filozófiai tanulmány](../../../docs/hu/01_FILOZOFIA.md): 9. véges készlet — megőrzés, névleges paraméter újraméretezése vizsgálandó; 10. hálózatfenntartás — megőrzés, blokksűrűség és ösztönző összehangolása; 14–17. közösségi érték és egyenlő visszaosztás — megőrzés, oszthatóság és maradvány kezelése; 23. kollektív teljesítmény — megőrzés, összehasonlítható ciklusok; 28–29. egyszerűség és autonómia — kiegészítés, determinisztikus kibocsátási óra. Az elfogadott gazdasági szabályok e feljegyzéssel nem módosulnak.

<a id="dag-en"></a>

## English

> [8 decimal places](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215). The December 15 decision fixes precision. The December 10 supply scenarios remain research examples.

### Problem and earlier proposal

The Bitcoin-time M07–M09 reference assumes 600 s/block, 210,000 blocks per halving cycle, 50 UCSN initial normal subsidy and a preferred 21 M normal + 9 M activity allocation. Parallel R2-P9/DAG-2 block production may yield far more blocks. Preserve the earlier proportional nominal supply scaling and reduced divisibility proposal as research. The original [Kaspa KT research](../../../research/kaspa-tech/README.md) already documents 10 BPS, 180 billion, 70/30, **one decimal**, 50 UCSN, a 1.33 multiplier and eight experimental activity stages as a separate theoretical alternative. This record carries that research into the native R2-P9/DAG-2 development requirements, without finalizing parameters. The full earlier thread has not been independently recovered verbatim.

### Proportional scaling (A)

Let f be the target average consensus-defined reward-bearing blocks per second, t = 1/f their effective mean interval (not the per-branch interval), S = 600 f = 600/t. Scale normal supply to 21,000,000 × S, activity supply to 9,000,000 × S, total to 30,000,000 × S, and cycle length to 210,000 × S reward-bearing blocks. Retain the 50 UCSN starting normal subsidy, 0.5 halving factor, 1.33 activity-stage multiplier and preferred 70/30 allocation; stage count and normalization remain open. Nominal cycle duration remains 126,000,000 s (~4 years).

At 1 reward-bearing block/s: 12.6 B normal + 5.4 B activity = 18 B UCSN, 126 M blocks/cycle. At 10/s: 126 B + 54 B = 180 B UCSN, 1.26 B blocks/cycle. The 10/s Kaspa-like example is illustrative, not a measured or selected UCSN target. Relative issuance is comparable only with normalized inputs, matching activation decisions and suitable cycle measurement. Nominal supply is not real value.

### Alternatives and divisibility

B: retain nominal supply, divide initial subsidy by S (50/S), scale cycle length by S. C: consensus-time emission budget with deterministic allocation among eligible parallel blocks. A/B depend on stable target rate for nominal cycle duration; C needs separate time-proof research. None is a final protocol; changing block rate at runtime must not automatically increase a fixed supply cap.

The [accepted precision is 8 decimal places](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8). 180 billion UCSN = 18,000,000,000,000,000,000 atoms. The one-decimal model and the earlier four-decimal simulations remain historical controls. Compare cumulative-difference issuance, fee residuals and backed deferred settlement; internal fractional claims are not spendable atoms. Prohibiting small transfers is not an accepted rule. Test M01 percentage fees, M06 entitlements, partial payments, delayed distribution and divisibility buffer, M07 fractional late halving rewards, M08 stage allocations and residuals using integer atomic units, deterministic rounding, explicit residual accounting and strict supply conservation. Measure payment delays, minimum economical transfer, rounding bias and entitlement equality. Whole coins are not automatically suitable for micropayments.

### Requirements and scheduling

Raw DAG block count, accepted block count, reward-bearing unit, consensus time, transaction finality and the 30-day economic cycle are distinct. Define eligibility, deterministic ordering, cycle boundaries, interruption/recovery and prevention of duplicate issuance with equivalent guarantees for both ledger candidates. Preserve time-proportional M06 renewable levy release, the 30-day economic cycle, M02–M05 time-based rules and already accrued community claims; align the M08 block-count cycle with the selected issuance clock. Normalize nominal balances, turnover and price/cost references consistently.

Continue T05–T06 unchanged. Clarify consensus time and issuance units during T07–T09, compare parameterized emission/divisibility models before M07–M10 integration, and use matched economics at T10. Open: actual target rate, clock, final supply, rounding, comparison of block- and time-based issuance. No earlier code/results changed; no new simulation executed.

### Reconciliation with the first study

[Philosophical study](../../../docs/en/01_PHILOSOPHY.md): §9 finite supply — preserve, investigate nominal scaling; §10 network maintenance — preserve, align incentives with block density; §§14–17 community value and equal distribution — preserve, address divisibility and residuals; §23 collective performance — preserve comparable cycles; §§28–29 simplicity and autonomy — extend with deterministic issuance clock. This research record does not amend accepted economic rules.

## Kapcsolódó források / Related project sources

- [M01–M10 HU](../../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) / [EN](../../../research/en/2026-12-07_mathematical_economic_concept.md)
- [Fejlesztési sorrend / Development sequence](DEVELOPMENT_SEQUENCE.md)
- [R2 kiválasztása / R2 selection](R2_SELECTION.md)
- [Eredeti Kaspa KT kutatás / original Kaspa KT research](../../../research/kaspa-tech/README.md)
