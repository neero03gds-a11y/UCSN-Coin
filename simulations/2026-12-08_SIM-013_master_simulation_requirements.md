# UCSN Coin – SIM-013 teljes szimulációs követelményjegyzék / Master simulation requirements

[8 tizedesjegy](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

[8 decimal places](../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

[2026-12-15 · M06/M08 döntés](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) · A korábbi mérési eredményeket az eredeti szabályokkal kell értelmezni.

**Verzió / Version:** 0.1 · **Dátum / Date:** 2026-12-08
**Állapot / Status:** a projektgazda kérésére rögzített kutatási és fejlesztési követelményjegyzék; az itt javasolt paraméterértékek nem új gazdasági konszenzusok. A működési státusz kiinduló ellenőrzése: 32f7fb8f210ff706e622390860e6e5b651e2e299, fejlesztési ág sim-013/daily-simulator-v0. Az aktuálisan futó történelmi kísérleteket nem módosítja és nem állítja le. Nem új szimulátor, hanem a meglévő szimulátor közös, verziózott fejlesztési és kutatási ellenőrzőlistája.

## 0. Cél és forráshierarchia / Scope and authority

A cél nem egy előre feltételezett sikeres UCSN-gazdaság megalkotása, hanem annak mérése, hogy az elfogadott gazdasági mechanizmusok milyen feltételek mellett működnek, milyen egyéni és kollektív következményekkel járnak, és mikor fedezhető a hálózat fenntartása. A BTC idővonala történelmi külső környezet és kontroll, nem az UCSN ösztönzőire adott emberi reakciók megfigyelése. A saját gazdasági viselkedést, a visszacsatolásokat és a jövőbeli pályákat szimulálni kell. A kutatás a rendeltetésszerű gazdasági működésre összpontosít.

Elsődleges hivatkozások:
- [M01–M10 v0.1 matematikai koncepció](../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), blob 76daa1e90f391a1ba5600d9721142c5533555465.
- [Gazdasági konszenzusok, időrendi napló](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md).
- [Filozófiai koncepció](../docs/hu/01_FILOZOFIA.md).
- [SIM-001–012 elméleti kutatások](theoretical/README.md), [SIM-013](2026-12-07_SIM-013_torteneti_visszajatszas.md), [P00 végrehajtási specifikáció](2026-12-08_SIM-013_P00_execution_specification.md).
- [Napi implementációs feladat](computational/2026-12-08_SIM-013_daily_simulator_implementation.md), [BTC adatintegráció](results/2026-12-08_BTC_daily_input_integration.md).
- Codi P01 mérése: [32f7fb8](https://github.com/neero03gds-a11y/UCSN-Coin/commit/32f7fb8f210ff706e622390860e6e5b651e2e299).

A frissebb elfogadott elvek elsőbbséget élveznek a korábbi dokumentumok még nem integrált szövegeivel szemben. M01–M10 és a későbbi jóváhagyott döntések az elsődleges matematikai referenciák. A korábbi minimumegyenleg, tartási díj, pénzelvonás, tárcaplafon, szerepkörhöz kötött díj, GDP-arányos kötelező hozzájárulás nem része a jelenlegi alapmodellnek. A régi SIM-011 minimumegyenleg történeti kutatási változat, nem visszavezetendő szabály. A technológiai konszenzus kiválasztása külön kutatási feladat.

Jelölések: **F** = elfogadott szabály vagy rögzített modellirány; **P** = vizsgálandó, paraméterezhető alternatíva; **H** = viselkedési vagy külső feltételezés; **O** = nyitott döntés. Megvalósítási állapot: **I** = implementált legalább prototípusban (nem egyenlő teljes validációval); **R** = részleges; **N** = nem igazolt megvalósítás; **V** = adott verzión, adott tesztben/futásban validált; **NA** = nem alkalmazható az adott módban. Minden későbbi státuszváltozáshoz commit, konfiguráció, teszt/futtatás és eredményhivatkozás kell. Az alábbi státuszok kiindulók, nem végleges elfogadási igazolások.

## 1. Üzemmódok / Experiment modes

| ID | Mód | Szükséges viselkedés | Határ |
|---|---|---|---|
| MODE-00 | R0 BTC megfigyelt referencia | Eredeti napi BTC-adatok, kibocsátás, állomány, címek, aktivitás, díjak; kontrollszámítás | Nem teljes történeti UTXO-főkönyv; a korábbi nyers minta opcionális ellenőrzésre megmarad |
| MODE-01 | R1 összesített kontroll | Azonos rögzített forgalmi pálya, UCSN díj- és készletmechanika, ciklusok | Nincs egyéni fedezeti bizonyíték; negatív nettó forgalmi állomány külön stresszjelzés |
| MODE-02 | R2 fedezetalapú szereplőmodell | Egyéni egyenleg, jogosultság, valóban teljesíthető átutalás, elszámolás; közös külső igény | A kereslet külső, a többletaktivitás még nem endogén |
| MODE-03 | R3 adaptív UCSN-gazdaság | Saját igények, költés, megtakarítás, díjválasztás, részvétel, jövedelem-visszaforgatás; az M01–M10 motor változatlan | Feltételezett magatartás, nem megfigyelt UCSN-történet |
| MODE-04 | R4 szintetikus folytatás | Történelmi checkpoint folytatása a normál és teljes készletkifutáson túl, vagy teljes szintetikus kontrollpálya | Nem történelmi adat; függetlenül kapcsolható R2/R3 viselkedés |

R0/R1 összehasonlítás, R2 teljes történelmi feltáró futás, majd R3 visszacsatolás és R4 kifutás utáni kutatás. A futó R2 vizsgálatok konvergencia hiányában is használhatók feltáró mérésre; végleges gazdasági következtetéshez külön konvergencia/érzékenység szükséges. Egyetlen megfigyelt BTC-idősorhoz sem illesztünk kényszerrel sikeres UCSN-eredményt.

## 2. Bemenetek, idő, kalibráció / Inputs and clock

| ID | Követelmény | Állapot |
|---|---|---|
| D01 | Genezis 2009-01-03, napi UTC-idővonal, BlkCnt, rekonstruált magasság és halving-napok; BTC genezis nem elkölthető; UCSN genezis külön paraméter | I/V részben |
| D02 | IssTotNtv, SplyCur, BTC normál kibocsátás és készleteltérés; valódi állomány nem azonos névleges kibocsátással | I |
| D03 | AdrBalCnt és AdrActCnt: címszám-proxy, nem személyszám vagy tényleges tárcaszám; szereplőszám és napi részvétel külön | I/R |
| D04 | TxCnt, TxTfrCnt, becsült gazdasági forgalom, FeeTotNtv; darabszám és érték külön, forrásdefiníció és mértékegység | I |
| D05 | Megfigyelt, forrás által becsült, levezetett nulla, imputált, szintetikus és hiányzó adatok külön jelölése; eredeti érték nem írható felül | I |
| D06 | Bemeneti hash, séma, dátumfolytonosság, forrásverzió/licenc, cserélhető adatadapter; későbbi javított idősor új verzió | I |
| D07 | 30 napos hálózati ciklus, tárcánként eltolt 30 napos kifizetés, 365 napos referencia, 210000 blokkos ciklus külön órák; szigorú határ- és eseménysorrend, no-block napok | I/R |
| D08 | Napon belüli szintetikus blokk-/tranzakcióidők; egyenletes és alternatív eloszlás; ciklushatár pontos elválasztása, UTC napbesorolási eltérés naplózása | I/R |
| D09 | Forgalomnormalizálás: névleges, plafonarányos, opcionálisan aktuális készlethez/forgási sebességhez igazított; a zéró indulás kezelése; nincs BTC–UCSN árfolyamazonosság | I/R |
| D10 | Szintetikus BTC-tárcagazdaság ugyanazon igénygenerátorral; BTC szabályok és díjreferencia; kalibrációs cél/eltérés több időszakban, külön kiértékelési ablak | N |
| D11 | Külső ár-, költség-, kapacitás-, létfenntartási és opcionális szereplői adatok; egység, dátum, forrás és bizonytalanság; BTC-adat nem UCSN-ár vagy reál-GDP | R |
| D12 | Teljes genezistől fejlődő állapot vagy teljes történelmi checkpoint; hideg modern időablak csak megjelölt terhelési próba | R |

Rögzített első bemenet: BTC_daily_merged_v01_2026-12-08, manifest SHA-256 fa156acbad6aa88283c554668c52a9d3469845df64b05270c06b0b97526c5732. 6548 UTC nap (2009-01-03–2026-12-07), ebből 6350 nap hálózati lefedettséggel 2026-05-23-ig (6 korai részleges kibocsátás-adat), 5726 mindkét forrással, 624 hiányzó forgalmi nap (258 TxCnt=0 levezethető nulla, 366 pozitív TxCnt becslés), 198 utolsó nap csak forgalommal. Az első teljes hálózati horizont 2009-01-03–2026-05-23, nem december 7. A pontos 840000. halving dátum forrásnap-besorolási eltérése dokumentált; a forrást nem módosítjuk. A hiányok pótlása Cseti kutatási feladata; a három becslési változat nem helyettesíti a bizonytalanság dokumentálását.

## 3. M01–M10 – kötelező gazdasági függőségek / Economic dependency register

| ID | Szabály és függőség | Típus | Kiinduló állapot |
|---|---|---|---|
| E01.01 | Tranzakció T és r → J=T*r; küldő K=T+J+U, fogadó T; fedezetvizsgálat, díjmentes protokollkifizetés | F | I |
| E01.02 | Minden szereplő azonos díjválasztása: kedvezményes 0,25%, normál 0,5%, önkéntes emelt; emelt díj nem ad többletjogot | F/P | I/R |
| E01.03 | Kedvezményes tranzakció → M02/M03; nem a díj puszta számszerű értéke, hanem az explicit díjtípus; dinamikus normál/kedvezményes szabályok elkülönítése | F/O | R |
| E01.04 | Külön U vagy U=0; kereslet, kapacitás, fenntartási szükséglet → dinamikus U/r; képlet, korlát, alkalmazkodás üteme nyitott | P/O | R/N |
| E01.05 | Közösen vállalt díj csak külön ECO-R004 hipotézisként, mindkét fél hozzájárulásával, nem alapmodell | P | N |
| E02.01 | Első jóváírástól tényleges 1–365 nap, majd gördülő ablak; beérkező elsődleges, hiányában kimenő aktuális T-vel; mindkettő kifutásakor új referencia | F | I |
| E02.02 | Gazdasági bevétel, adomány, normál bányászat és fenntartási munkajövedelem számít; közösségi visszaosztás és aktivitási közösségi bevétel nem; újrabányászott bányászhányad munkajövedelem-besorolása külön megerősítendő | F/O | I/R |
| E03.01 | D=(T_k/F)*N nap; pontos idő, összeadódó fennmaradó kizárás, nincs korábbi megszerzett részesedés visszavonása | F | I |
| E04.01 | Önkéntes 1 pozitív adatközlés/tárca/30 nap, azonos súly, medián ±50%, megmaradók átlaga a következő ciklusra; nincs induló mesterséges alapérték; adat nélkül előző érvényes, üres szűrés nyitott | F/O | R: függvény megvan, teljes ciklusgyűjtés és validálás szükséges |
| E05.01 | Utolsó tulajdonosi gazdasági aktivitás <30 nap és kizárás nulla → jogosult; automatikus jóváírás nem aktivitás; vagyonfüggetlen | F | I |
| E05.02 | Új aktivitás → újra jogosultság, ha kizárás megszűnt; tulajdon és megszerzett követelés megmarad; induló jogosultság/aktivitási esemény definíciója explicit | F/O | I/R |
| E06.01 | 30 napos jutalékgyűjtés. A szezon alatt 0/100, a normál és aktivitási készlet teljes kifutása után 33/67 bányász/felhasználó. Egyéni jogosultság az első ciklustól, növekedési feltétel nélkül. | F | I/V R1 |
| E06.02 | Lezárt jutalék következő 30 nap során eltelt idővel arányosan elérhető; tényleges újrabányászás csak blokknál; blokkhiány áthúzódik, eredeti arány változatlan; nincs felezés, nincs új eredeti kibocsátás | F | I |
| E06.03 | A blokk közösségi hányada / adott blokk jogosultjai (azonos időben azonos jog); bányász is jogosult lehet; nulla jogosult és atommaradék elkülönített puffer, időbeli hozzárendelés nyitott | F/O | I/R |
| E06.04 | Jogosultságszerzés és elkölthető jóváírás külön: A eltolt 30 nap, B blokkonkénti, C kumulatív/igénybevételkor; azonos jogosultság mellett azonos gazdasági követelés; likviditás eltérhet | P | I/R: kumulatív mutató tényleges skálázható megoldása nem igazolt |
| E07.01 | Véges eredeti készlet, normál bányászati rész; felezés 210000 blokkonként kiindulásként; pontos atomkerekítés és normál kifutási pont explicit | F/P/O | I/V R1 |
| E08.01 | Kollektív eredeti aktivitási készlet véges; növekvő normalizált lépcsők A_k=A_0*q^k, q=1,33 kiindulás; lépcsőszám nyitott | F/P | I |
| E08.02 | Első lépcső az első 210000 blokkban, 33/67 minden tárcával nulla aktivitásnál is. A második ciklustól pozitív W_j és 10 W_j ≥ 11 W_(j-1) esetén a következő szabad lépcső a következő ciklusban indul, 33/67 arányban | F | I/V R1 |
| E08.03 | Aktivitási közösségi kibocsátás valamennyi jogosultnak, beleértve jogosult bányászokat; M06 elszámolással összehangolva, eredete külön nyomon követhető | F | I/R |
| E09.01 | Sikertelen feltétel → következő még fel nem használt lépcső és teljes maradék sorrend eltolódik; nincs dupla összevont felzárkóztatás, nincs automatikus növekedés várakozás miatt | F | I |
| E09.02 | A normál készlet kifutása önmagában nem váltja át az M06 arányát. A prototípusban az M08 eltolása fennmarad, egy siker egy lépcsőt aktivál. | F/O | I, szintetikus egységteszt |
| E09.03 | Teljes eredeti kifutás → csak megújuló készlet, továbbra is blokktermelés kell; a blokktermelés tényleges fennmaradása nem előre bizonyított | F/H | R: teljes hosszú távú futás szükséges |
| E10.01 | V_n=ΣT_i, forgalommal súlyozott r_eff, J_n=V_n*r_eff; tényleges bányászati jövedelem, 30 napos B*P>=C_H és V_min=C_H/(r_eff*p_eff*P) kifutás után, pozitív nevező mellett; szükséges, nem elégséges feltétel | F | R |
| E10.02 | Ár-, költség-, blokktermelési és díjváltozások hatása; szétválasztani a jutalék növekedését, amely forgalmi/összetételi/r-változásból keletkezik; nem azonos reálgazdasági növekedéssel | P/H | N/R |
| E11.01 | Minden eseménynél S_max=S_B+S_A+S_F+S_R+S_P; a készletek diszjunktak, újrabányászás nem új kibocsátás; R2/R3-ban nemnegatív egyenlegek és követelések | F | I, pilotban V |
| E11.02 | Külön állapot az összegyűlt, felszabadítható és újrabányászott jutaléknak; normál/aktivitási/megújuló forrás szerinti jogosultság, kifizetés, maradvány; nettó és bruttó jövedelem külön | F | R |
| E12.01 | Adományozás közvetlen, önkéntes, gazdasági tranzakció; nincs külön díj-, jogosultsági vagy többletjutalom-kiváltság, általános díjválasztás | F | I szabály, N külön szereplői kutatás |
| E12.02 | Segélyszervezet, magánszemély, vállalat, állam azonos szabályok szerint; hitelesítés/önkéntes identitás az átláthatóságért, nem gazdasági privilégium; nincs kötelező GDP hozzájárulás | F | R/N |
| E12.03 | A segélyezés és adományforgalom hatása külön vizsgálandó; közvetlen segítség, szervezeti elosztás és tényleges végfelhasználás; nincs BTC-ből kitalált adománycél | H | N |

Tételes kód–követelmény–teszt kapcsolat szükséges minden E-azonosítóhoz. A jelenlegi kódlista nem bizonyít teljes M01–M10 megfelelőséget. Az M04 vásárlóerő-mutató, nem jogosultsági minimum vagy automatikus támogatási szabály. M08 és M06 két külön ciklus, azonos szigorú növekedési elvvel. A blokktermelés utáni hitelesítői technológia csak elkülönített, jóváhagyott kutatási változat lehet; nem a főmodell kényszerű átállása.

## 4. Szereplők, tranzakciók és visszacsatolás / Agent and demand model

| ID | Szimulálandó tényező | Követelmény |
|---|---|---|
| A01 | Populáció | Fokozatos belépés, kilépés, visszatérés, új/aktív/inaktív tárcák; eltérő tárca- és résztvevőszám; az egyenleg nem törlődik |
| A02 | Szereplőtípusok | Magánszemély, vállalkozás, adományozó, segélyfogadó, segélyszervezet, állam, bányász/fenntartó; több szerep lehetséges, azonos protokolljog |
| A03 | Vagyoni állapot | Tényleges történeti fejlődés genezistől; induló nulla, illetve külön normalizált/ellenőrzött checkpoint; jövedelemforrás és tulajdonmegmaradás |
| A04 | Gazdasági tevékenység | Jövedelem, kiadás, fogyasztás, megtakarítás, üzleti fizetés, önkéntes adomány mint külön gazdasági eseménycímke; nem kötelező költés |
| A05 | Tranzakciós igény | Napi darab és érték, értékeloszlás, fizető/fogadó kiválasztás, időzítés, súlyozás és egyéni fedezet; teljesült és elutasított külön |
| A06 | Szereplők részvétele | BTC-aktívcím arány csak R2 referencia; tartósan aktív, változó aktivitású, inaktív, ritka/nagy, rendszeresen kis értékű résztvevők; szereplők viselkedésének időbeli korrelációja |
| A07 | Díjválasztás | Rögzített normál/kedvezményes/emelt, vegyes arány, illetve döntés a megtakarított jutalék és a várható közösségi jövedelem összevetésével; előző ismert információból, nem jövőből |
| A08 | Közösségi jövedelem hatása | Külön mérni jóváírt és még függő jövedelmet; választható költés/visszaforgatás/megtakarítás, eltérő késleltetéssel; csak elkölthető fedezetből új igény |
| A09 | M06/M08 visszacsatolása | Többletaktivitás → tényleges forgalom → jutalék → közösségi allokáció/jóváírás → új aktivitás; nincs előírt pozitív növekedés |
| A10 | Bányászati viselkedés | Jövedelem, költség, részvétel, jutalomkoncentráció; opcionálisan endogén blokktermelés/kapacitás, külön a BTC-vezérelt exogén blokkórától; nincs automatikus fedezet |
| A11 | Díj- és kapacitásválasz | Változó költség/torlódás → opcionális U/r, tranzakcióhalasztás, csökkenő/növekvő kereslet; nyitott képlet konfigurált hipotézisként |
| A12 | Adományozási/segélyezési körforgás | Adomány gyakorisága/összege, segélyezett csoport költése, szervezeti továbbítás; forrás és felhasználás külön, kettős forgalomértelmezés nélkül |
| A13 | Külső és belső hatások | Gazdasági sokk, forgalomváltozás, új szereplők, költségváltozás, helyreállás; változás oka elkülönítve a protokollhatástól |
| A14 | Reálgazdasági értelmezés | Létfenntartási index és opcionális szintetikus áruk/jövedelmek; monetáris forgalom/forgási sebesség önmagában nem GDP vagy jólét; ilyen eredmény csak külön reálgazdasági modellben állítható |

R2 A01/A03/A05/A06 részben implementált; M03/M05 és tényleges jóváírás már befolyásolja a fedezetet. A07–A13 adaptív visszacsatolása nem igazoltan kész. R3 feladata ezeket külön kapcsolható viselkedési komponensekként megvalósítani, közös M01–M10 motorral. A rendszerhasználati és közösségi jövedelem új forgalmi igénye nem automatikusan új pénz. Az összes új igény forrását (külső alapigény, belső aktivitás, elhalasztott igény) naplózni kell; egymásba ágyazott hatások nem számolhatók kétszer. Az adaptív és exogén pályákat azonos kiinduló feltételekkel hasonlítsuk.

## 5. Paraméterjegyzék / Parameter registry

Az értékek alább vizsgálati pontok, nem új elfogadott protokollértékek. Az F szabályok eltérő értékei kizárólag külön jelölt hipotézisben változtathatók. Nem szükséges minden érték teljes Descartes-szorzatát lefuttatni.

| ID / config key | Paraméter | Kiinduló és vizsgálandó változatok | Típus |
|---|---|---|---|
| P01 total_supply | Eredeti készlet | 30M preferált; korábbi 42M csak külön történeti hipotézis, nem fő rács | P |
| P02 normal_percent | Normál/aktivitási arány | 70/30 (21+9M), 80/20 (24+6M) | P |
| P03 block_cycle | Normál és aktivitási ciklus | 210000 blokk; külön órák és határtesztek | F/P |
| P04 subsidy_factor | Normál felezés | 0,5; harmadolás/negyedelés csak külön jóváhagyandó alternatíva | F/P |
| P05 activity_ratio | Növekedési szorzó | 1,33 elfogadott kiinduló; 1,30 történeti kontroll, 1,5 és 2 érzékenység | P |
| P06 activity_steps | Normalizált lépcsőszám | 8 kiinduló; 4, 12 érzékenység | P |
| P07 miner_percent | Bányászati hányad | Aktivált M08 esetén 33%. M06 a szezon alatt 0%, utána 33%. | F |
| P08 fee_tiers | Díjtípusok és kulcsok | 0,25%, 0,5%, önkéntes 1% és 2% példák; dinamikus normál/kedvezményes külön | F/P |
| P09 fee_mode | Díjképlet | állandó, dinamikus, vegyes; dinamikus képlet és korlát nincs lezárva | P/O |
| P10 operating_fee | Üzemeltetési díj U | 0 és külön pozitív U, terhelési/fedezeti függvények | P/O |
| P11 discount_share | Kedvezményes díj választásának aránya | 0/25/50/75/100% eseményszám és érték szerint mérve; adaptív | H |
| P12 uplift_share | Emelt díj választása | 0, opcionális alacsony/közepes/magas; a kedvezményes és normál aránnyal konzisztens | H |
| P13 fee_choice_rule | Díjválasztási viselkedés | véletlen, szereplőspecifikus, megtakarítás és elvesztett várható részesedés összevetése | H |
| P14 economic_period / reference_window | Időablakok | 30 napos M06, 30 napos M05 és kifizetés, 365 napos M02; nem szabad összemosni | F |
| P15 settlement | Közösségi jóváírás | offset/block/cumulative-claim; jogosultságszerzés időpontja és elkölthetőség külön | P |
| P16 remainder_policy | Oszthatóság és nulla jogosult | konzerváló, verziózott pufferalternatívák; eredeti időszakhoz rendelés vizsgálandó | O |
| P17 reference_income_policy | Referencia bevételtípus | elfogadott gazdasági bevételek; megújuló bányászati bevétel besorolása külön | O/F |
| P18 genesis / rounding / ordering | Technikai pénz- és időkezelés | clock_only/normal_reward, egész atomok, maradvány, határesemény-sorrend | O |
| P19 normalization | Forgalom skálája | nominal/stock_ratio, külön turnover-alapú hipotézis; érzékenység | P/H |
| P20 gap_factor | Hiányzó forgalom | low/base/high = 0,5/1/2 jelenlegi mediánbecslésre; oksági/retrospektív elkülönítve | P |
| P21 population_capacity | Reprezentatív tárcák | 16/64/256/1024, további lépcsők mérés alapján; 50k cím/tárca csak kezdeti konfiguráció | P |
| P22 demand_resolution | Reprezentatív eseményszám | 24/96/384/1536 párosított első vizsgálati rács; külön finomítás 128/512/2048, szükség szerint több | P |
| P23 amount_distribution | Tranzakciós értékeloszlás | egyenletes, ferde, forrással kalibrált ha elérhető; számlálási súly nem jogosultsági súly | H |
| P24 participant_model | Aktív szereplők | BTC referencia, szabad UCSN-aktivitás, tartós/változó keverék, több eltérő részvételi szint | H |
| P25 spending_propensity | Általános költés és megtakarítás | alacsony/közepes/magas, szereplőnként heterogén; nincs kényszer | H |
| P26 reinvestment | Közösségi jövedelem újraforgatása | 0/25/50/75/100%; eltérő késleltetés, megtakarítás; csak tényleges jóváírásból | H |
| P27 participation_response | Részvételi és jogosultsági reakció | passzív, mérsékelt, aktív, adaptív, nulla ösztönzőhatás kontroll | H |
| P28 role_mix | Szereplőtípusok aránya | háztartás, vállalkozás, segélyezés, állam, bányász; egyenrangú szabályok | H |
| P29 donation_policy | Önkéntes adományozás | nulla/alacsony/közepes/magas, alkalmi/rendszeres; fogadói költés és elosztás | H |
| P30 mining_distribution | Bányászati részvétel/jutalom | egyenletes vs koncentrált résztvevők, explicit bányászhalmaz, költségérzékeny változat | H |
| P31 block_availability | Blokkóra és kapacitás | BTC-blokkszám, szünetek, szintetikus lassulás; később opcionális bevétel/költség válasz | H |
| P32 food_reports | M04 | adat nélkül; szintetikus vagy külső adatok; változó részvételi és árpálya | H |
| P33 price_and_cost | M10 külső érték, hálózatfenntartás | közös értékmérőben alacsony/közepes/magas, dokumentált egységek, nincs garantált UCSN-ár | H |
| P34 growth_and_shocks | Külső gazdasági pályák | növekedés, stagnálás, csökkenés, sokk/helyreállás; rögzített és endogén forgalom külön | H |
| P35 seed / initial_state / horizon | Reprodukció | 13013,13014 kezdeti magok; több mag a bizonytalanság méréséhez, genezis/checkpoint, teljes és kifutás utáni horizont | P |
| P36 behavior_mode | Gazdasági visszacsatolás | R1/R2 off; R3 külön kapcsolók és függvényverziók; 0%-os viselkedési hatás kontroll | P/H |

Rögzíteni kell minden paraméter mértékegységét, érvényes tartományát, kategóriáját (szabály/alternatíva/hipotézis), alapértékét, forrását, függőségeit, a futásban ténylegesen alkalmazott értéket. A változtatás mindig új futás/config hash; nem írható át korábbi eredmény. A dinamikus díj és adaptív viselkedés konkrét képletei Cseti/Gábor egyeztetendő kutatási hipotézisek, Codi nem véglegesíti őket gazdasági szabályként.

## 6. Kötelező mérések és export / Measurement register

Az adatokat teljes hálózatra, szereplőcsoportokra és ahol értelmes egyéni tárcára is bontva kell megőrizni. Napi UTC, lezárt 30 napos, 210000 blokkos és éves összesítés, valamint teljes futás; érdemi eseményeknél pontos szimulációs idő. Átlagot, mediánt, kvantiliseket és eloszlást a nevezővel/súlyozással együtt közölni.

| ID | Mérőszámcsoport | Kötelező mezők |
|---|---|---|
| K01 | Idő és lefedettség | dátum, blokk/magasság, ciklusindex, forrásállapot, megfigyelt/becsült/szintetikus napok száma |
| K02 | Öt készlet | normal_unissued, activity_unissued, spendable, renewable (gyűjtött / zárolt / felszabadítható), community_pending; összeg, eltérés, eredeti kibocsátás |
| K03 | Kibocsátás | napi és kumulatív normál, aktivitási bányászati/közösségi kibocsátás, blokkérték, maradék, kifutás időpontja |
| K04 | Forgalom | igényelt és teljesített összeg/darabszám, teljesítetlen összeg/darabszám, tényleges reprezentatív eseményszám és képviselt darab, indok, érték- és darabfedezettség |
| K05 | Jutalék és teljes terhelés | J, U, K, tényleges forgalommal súlyozott r_eff, díjtípus szerinti darab és érték, küldői teher, emelt összeg, rounding |
| K06 | Növekedési feltételek | aktuális és előző J_n/W_j, különbség és arány (nulla nevező külön), teljesülés, aktivált/eltolt lépcső, elmaradt ciklus, forgalmi vs díjváltozási hozzájárulás |
| K07 | Megújuló készlet | begyűjtött, esedékes, időarányosan elérhető, tényleges újrabányászás, blokkhiány és backlog, miner/community eredet, maradék |
| K08 | Bányászati jövedelem | normál, kizárólagos aktivitási, megújuló, külön üzemeltetési, általános jogosulti részesedés külön; szereplői koncentráció, költség és fedezet |
| K09 | Közösségi jövedelem | M06 és M08 külön; megítélt, függő, kifizetett, elkölthető, maradék; jogosultankénti összeg, kvantilisek, egyenlőség, várakozási idő |
| K10 | Jogosultság | tulajdonosi aktivitás, 30 napos inaktivitás, kizártak száma/ideje, jogosult arány, újraaktiválódás; szereplőnként M02 be/ki F, N, D és eseményok |
| K11 | Populáció és kalibráció | BTC-címek/aktív címek, modell célpopuláció, tényleges populáció, napi résztvevő/aktív/jogosult szám, születés/kilépés/visszatérés, súly és kalibrációs eltérés |
| K12 | Egyenleg és vagyoneloszlás | eloszlás, Gini, top 1/10% részesedés, alsó 50%, medián, percentilisek, nulla egyenleg, nettó jövedelem, elkölthető vs követelés; súlyozott és nem súlyozott értelmezés |
| K13 | Likviditás és forgási sebesség | teljesült gazdasági forgalom / egyértelműen megnevezett átlagos elkölthető készlet, napi/30 napos/éves; közösségi kifizetés utáni költés, megtakarítás; protokolljóváírás nem új gazdasági tranzakció |
| K14 | Visszacsatolás | külső és endogén igény/forgalom, újraforgatás jövedelemtípus szerint, díjváltás, várható és realizált részesedés, aktivitási válasz, időbeli késés, kontrollhoz viszonyított különbség |
| K15 | Létfenntartás | M04 adatközlők, szűrés előtti/utáni érték, megtartott szám, referencia érvényessége; közösségi jövedelem / napi élelmezési referencia, hiány esetén NA |
| K16 | Önfentartás | 30 napos költség C_H, tényleges jövedelem B, P, fedezeti hányados, szükséges V_min, hiány, fedezett időszakok és blokktermelési feltételezések; normál kifutás előtt/után és teljes kifutás után külön |
| K17 | Segélyezés | adományozott és ténylegesen fogadott összeg, díj, szervezeti továbbítás, célcsoport szerinti jövedelem/kiadás, felhasználási arány, közvetlen vs közvetett támogatás; személyi azonosítás nélküli szintetikus szerepek |
| K18 | Eltérések | BTC kontroll vs megfigyelt BTC, R1 vs R2 vs R3, külön paraméterkülönbségek, populáció- és mintavétel-érzékenység, magok közti szórás, hiányzó adatok hatása |
| K19 | Technikai működés | CPU/falióra, követett és tényleges RAM-csúcs ahol elérhető, tárhely, esemény/s, checkpoint és folytatás, elszámolási módok írási/olvasási terhelése |
| K20 | Minőség és bizonytalanság | tesztmátrix státusza, minden megsértett invariáns, negatív R1 stressznapok, konvergencia, becslési hibák, futáskorlátok, nyitott/NA mezők, készletmegmaradási ellenőrzés |

A tárca súlya, a címszám és a képviselt tranzakciók száma nem keverhető a tényleges tárcaegyenleggel. Egyszerű, súlyozatlan prototípusban az eredmények a reprezentatív populációra vonatkoznak. Egyéni jogosultságot nem szabad a tranzakciószám szorzójával utólag felskálázni. Gazdasági növekedésre csak az adott modellben definiált mutató alapján következtetünk. A láncon belüli tranzakciós volumen növekedése nem bizonyít reálgazdasági fejlődést vagy szegénységcsökkenést.

Kimeneti szerződés: run_id, mode, scenario_id, code_commit és forrásfájlhash-ek, dataset_id/hash, config/hash, seed, kezdő/záró állapot, UTC idő/magasság, tesztjelentés, állapot, summary.json, napi és ciklusonkénti CSV vagy lekérdezhető SQLite, egyéni tárcaállapot és reprezentatív tranzakciós eseménynapló; K01–K20 mezőlista és mértékegységek. Nagy adatok csak helyben. Cseti számára az MCP-n olvasható lekérdezések legyenek elérhetők; ne legyen szükség teljes többgigabájtos exportok beolvasására. Hiányzó funkció mezője null/NA és indok, nem mesterséges nulla.

## 7. Vizsgálati sorrend / Experiment programme

| ID | Kutatási csomag | Összehasonlítás |
|---|---|---|
| X01 | Meglévő R1 | 24 = 2 készletarány × 2 elosztás × 2 állandó kulcs × 3 gap; ellenőrizni a meglévő eredményeket, negatív állományt, teljesülési okokat |
| X02 | Teljes történelmi R2 feltárás | Genezis–2026-05-23; 2 arány × 2 elosztás × normál/kedvezményes/vegyes = 12 alapvilág, amennyiben a jelenlegi futtatás ezt fedi; tényleges configból állapítandó meg, nem feltételezett eredmény |
| X03 | P01/P02 konvergencia | Párosított populáció/eseményméret (16/24,64/96,256/384,1024/1536) és külön-külön méretnövelés; legalább két mag első méréshez; megfelelő érett állapot, nem 2026-os hidegindítás |
| X04 | Kibocsátási érzékenység | 70/30 és 80/20, q és m; aktiválások, normál/közös készlet felhasználása, eltolódások és kifutás |
| X05 | Jutalékválasztás és jogosultság | állandó/dinamikus, U=0/külön U, normál/kedvezményes/emelt, vegyes és adaptív; M02–M05 következmények |
| X06 | Elszámolás | A/B/C azonos jogosultsági eseménysor, megítélt részesedés egyezése, eltérő hozzáférési idő és technikai terhelés; blokkhiány, nulla jogosult, kerekítés |
| X07 | R3 visszacsatolások | nincs viselkedési reakció kontroll; passzív/mérsékelt/aktív/adaptív, 0/25/50/75/100% közösségi jövedelem-visszaforgatás; egyenként, majd kombinációban |
| X08 | Gazdasági környezet | növekedés, stagnálás, visszaesés, helyreállás, szereplőbővülés; több mag, külön BTC-referencia és belső viselkedés |
| X09 | Segélyezés és szereplői eloszlás | közvetlen adomány, szervezeti továbbítás, eltérő szereplő- és költési eloszlás; közösségi érték/vagyoneloszlás |
| X10 | Kifutás | normál készlet vége, aktivitási lépcsők végállapota, teljes eredeti kifutás, megújuló-kizárólagos több 30 napos ciklus; átmenetek mindkét növekedési állapotban |
| X11 | Önfentartás | a két keret kifutása előtt és után külön, állandó vs dinamikus és külön U vs U=0, ár/költség és forgalmi érzékenység; feltételezett blokkreakció külön |
| X12 | Célzott kombinációk | Egyparaméteres hatás után legfontosabb kölcsönhatások, párosított magok/azonos külső sokkok, kontrollfutások; többváltozós érzékenység szükség szerint |

A konvergenciavizsgálat során azonos gazdasági léptékű és aggregált igényű mintákat hasonlítsunk össze. A fix 24 igény/nap és növekvő populáció nagy, összevont tranzakciókat hozott létre; a 37 napos nulla kezdőállapotú modern próba 5353 blokknál tartott, miközben érett BTC-forgalmat kapott. P01-ben a teljesülés a 16 tárcás 90,87–91,96%-ról 1024 tárcánál nullára esett két mag mellett. Ez nem igazolja az UCSN gazdaság kudarcát vagy sikerét. Vizsgálni kell a tranzakciófelbontást, szereplői likviditást, aktív csoport kiválasztását és kezdeti állapotot. Elfogadható konvergenciatűrés, mérőszám, időablak és magszám a mérés előtt rögzítendő; cél nem a 100% tranzakciós teljesülés, hanem a mérés skálafüggetlenségének megítélése. A feltáró teljes történeti futás eredményét ettől még értékeljük, világos korlátokkal.

## 8. Validáció és elfogadási kapuk / Acceptance

| ID | Feltétel |
|---|---|
| V01 | M01–M10 tételes P00 tesztmátrix + E-azonosítók, pozitív és határértékek; 25 P01 teszt jelentett sikerét nem tekintjük teljes lefedettségnek |
| V02 | Minden funded esemény után pénzkészlet és nemnegativitás; jutalék egyszeri levonása, jogosultság és kifizetés kettős számítás nélkül |
| V03 | Díjtípus és díjkulcs külön; aktuális utalás M02 fallback, 365 napos kifutás, törtnapos M03, 30 nap határ és korábbi jog megőrzése |
| V04 | M04 cikluson belüli adatgyűjtés, egy/tárca, szűrés, következő ciklus, adat nélküli állapot; nincs jogosultsági minimum |
| V05 | M06 egyéni jogosultság az első körben is, növekedéstől független 0/100 → 33/67, szezonhatárt átlépő gyűjtés, késleltetett felszabadítás, nulla jogosult és kerekítési maradék |
| V06 | M07/M08 nulla bázis, 9,99% / 10% / 10,01%, ciklushatárok, génesis, lépcsők normalizálása, első lépcső egyszer és feltétel nélkül, további aktiválás legkorábban a harmadik ciklusban, eltolás, M09 egy utolsó lépcső, pontos normál és teljes kifutás, utána M06 |
| V07 | M10 egységek, időszaki B/C/P, r_eff és p_eff, V_min, nulla nevező/hiány, normál és megújuló jövedelmek elkülönítése |
| V08 | Determinisztikus futás és checkpoint folytatás, azonos config/adat/kód/mag mellett egyező gazdasági állapot és export; független világok |
| V09 | R1/R2/R3 kontroll: azonos külső igény és normalizálás ahol alkalmazható; R3 visszacsatolás kikapcsolásával R2-höz hasonlítható; nincs jövőbeli adat felhasználása oksági módban |
| V10 | Adat- és modellbizonytalanság külön; gap faktorok, populáció, eseményfelbontás, magok, viselkedési hipotézisek; kalibráció és teszt külön időszak |
| V11 | Technikai erőforráskapu, 50GB HDD és 75GB SSD minimális tartalék a meglévő ütemterv szerint; mért futási költség, checkpoint és csak jóváhagyott helyi futtatás |
| V12 | Eredményekből nem következtetünk a decentralizáció/valós jólét bizonyítására; filozófiai megfelelőség: véges készlet, egyenlőség, önkéntesség, tulajdonosi szabadság, közvetlen segítség; új gazdasági döntés külön elfogadással |

Súlyos invariáns- vagy matematikai hiba: érintett futás megállítása, megőrzött bizonyíték, javított új futás. Nem konvergáló/gyenge gazdasági eredmény: önmagában nem szoftverhiba; megőrzendő feltáró eredmény. A szoftverhibát nem szabad a gazdasági modell önkényes megváltoztatásával elfedni.

## 9. Fejlesztéskövetés és munkamegosztás / Maintenance

Codi: minden D/E/A/P/K/X/V azonosítóra vezessen megvalósítási és tesztlefedettségi táblát (ID, status, code_path, test_id, commit, run_id, evidence_path, limitation, next_task). Frissítsen státuszt csak tényleges bizonyíték alapján. A futások konkrét konfigurációja és eredménye változatlan marad. A szimulátor bővíthető interfészei, paraméterezése, hatékonysága, később kezelőfelülete a meglévő P00 és implementációs terv szerint építendő ki. A legfontosabb közeli technikai cél az R2 megbízható történeti működése, a skálázási torzítás csökkentése, az R3 viselkedési motor hozzáadása és a célzott kísérletek futtathatósága.

Cseti: hiányzó történeti adat kutatása, kísérlet-konfiguráció és feltételezések megfogalmazása, matematikai és gazdasági ellenőrzés, eredményelemzés, a követelményjegyzék frissítése és változási javaslatok. Gábor: kutatási prioritás, gazdasági elv és új konszenzus elfogadása. Kód futtatása a helyi Codi/futtató feladata; a felhős UCSN MCP olvasási/írási, napló- és lekérdezési hozzáférése nem közvetlen végrehajtás.

A jegyzék v0.1 nem ír felül korábbi konszenzust vagy futó munkát. A pontos viselkedési képletek, dinamikus díjak, normalizálási alternatívák, konvergencia-küszöbök és költség-/árforgatókönyvek további kutatási döntések. A kísérleti értékek nyíltan változtathatók új konfigurációban; a szabályváltozások külön döntési naplóba kerülnek. A teljes megvalósítottságot nem állítjuk addig, amíg a követelményekhez nincs megfelelő implementációs és validációs bizonyíték.

## English navigation

This is the Hungarian master register with stable, language-independent requirement IDs and English configuration/metric keys. Section 1: experiment modes; 2: data, timing and BTC reference; 3: canonical economic dependencies; 4: actor behaviour and endogenous feedback; 5: parameter registry; 6: measurement/export contract; 7: staged experiment programme; 8: validation gates; 9: ownership and evidence tracking. Canonical rules, research alternatives, behavioural hypotheses and open decisions are intentionally separated. A full English translation is not included in this initial working version; the existing English M01–M10 and P00 documents remain authoritative references. No new economic consensus is declared.
