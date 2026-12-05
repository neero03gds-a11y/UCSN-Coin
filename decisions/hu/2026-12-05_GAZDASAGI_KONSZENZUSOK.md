# Gazdasági konszenzusok – 2026-12-05
Állapot: elfogadott elvek, integrálásra várnak. Ez a nyilvántartás az újabb egyeztetéseket követi; nem módosítja automatikusan a docs/ alapállapotát.
Forrás: december 3–5. projektbeszélgetések elérhető részletei, különösen a december 5-i kifejezett jóváhagyások; [ECO-R002](../../research/hu/2026-12-05_gazdasagi_reform.md), [ECO-R003](../../research/hu/2026-12-05_kozossegi_referencia.md).

| ID | Állapot | Rögzített elv |
|---|---|---|
| G01 | ACCEPTED | Szabad tulajdon, kizárólagos tulajdonosi rendelkezés; nincs tartási díj, tárcaplafon vagy nemzetközi felár. |
| G02 | ACCEPTED | Normál teljes díj 0,50%, benne fenntartás. |
| G03 | ACCEPTED | Hitelesített jogi személy kedvezményes díja 0,25% közösségi jutalék + technológiai díj; küldő választ tranzakciónként, fizetési kérelem és minimumösszeg nélkül. |
| G04 | ACCEPTED | Kedvezményes küldő kizárása T=K*N/F nap; fennmaradó kizárások összeadódnak, korábbi kiosztást nem vonunk vissza. |
| G05 | ACCEPTED | Első jóváírástól tényleges 1–365 nap, majd gördülő 365 nap; beérkező forgalom elsődleges, hiányában kimenő, aktuális kiadással; mindkettő kifutásakor új tranzakció új referenciaidőszakot indít. |
| G06 | ACCEPTED | Nulla vagy minimum alatti egyenleg és tulajdonosi inaktivitás egyidejű, folyamatos 30 napja után jogosultságszünet; tulajdon sértetlen; újraaktiválható. |
| G07 | ACCEPTED | Egynapi alapélelmezés UCSN-ben, önkéntes egyenlő súlyú tárcaadatbevitel; 30 napos medián körüli ±50% szűrés és maradék átlaga mint elfogadott kutatási alap; kötelező külső árfolyamforrás nincs. |
| G08 | ACCEPTED | Egyenlő, időarányos, díjmentes visszaosztás; a puffer nem finanszíroz fenntartást. |
| G09 | ACCEPTED | Minden tárca saját 30 napos esedékessége a létrehozásától számítva, időben eltolva a terhelés mérséklésére. Kifizetés feltétele, hogy a rendelkezésre álló érték az adott időben jogosultak között arányosan elosztható legyen. Nem külön önkényes vagy élelmezési összegküszöb. A korábbi hónap elseje szerinti időzítést ez felváltja. Nem kiosztható maradvány továbbhalmozódik. |
| G10 | PARTIAL | Véges készlet, normál felezés elfogadott; korábban elfogadott 30M = 21M + 4,5M + 4,5M történeti modell, a későbbi 21M+9M, 42M, 70/30 és 80/20 változatok miatt a jelenlegi pontos készletarány és plafon nem lezárt. |
| G11 | PARTIAL | Normál kibocsátással fordított irányban növekvő aktivitási komponens, véges plafonon belül; első ciklus referencia, következő ciklus az előző jutalékmennyiségét meghaladja; elmaradáskor a teljes aktivitási kibocsátási ütem eltolódik, nincs kétciklusnyi dupla aktiválás. Pontos görbe, ciklus és arány nyitott. |
| G12 | PARTIAL | Fenntartás külön díjelemből, bányászati korszak után is biztosítandó; hitelesítői átmenet vizsgálati irány, csak igazolt biztonság esetén. Pontos díj és fedezet nyitott. |
| G13–15 | REVIEW | Adományozás, segélyezés, állami részvétel korábbi elvei visszakeresendők és az új gazdasági reformhoz illesztendők; nem állítjuk, hogy nincs korábbi konszenzus, és nem véglegesítünk találgatással. |

## G09 technológiai és matematikai határ
A 30 napos esedékesség és az arányos oszthatóság elfogadott. Az elszámolás és kifizetés elkülönítése lehetséges megvalósítás, nem végleges algoritmus. A legkisebb elszámolható egység, a maradvány könyvelése, jogosultsági időmérés, egyidejű esedékességek és pontos pufferallokáció vizsgálandó. Azonos jogosultság nem eredményezhet eltérő részesedést pusztán az eltérő esedékesség miatt.

## Összefésülés az első tanulmánnyal
[01_FILOZOFIA.md](../../docs/hu/01_FILOZOFIA.md)
| Elv | Művelet |
|---|---|
| 11 gazdasági szabadság | Megőrzés; jogosultságszünet nem vagyonelvonás. |
| 12 jutalék | Módosítás: két díjopció. |
| 14 puffer | Megőrzés; elkülönítés és maradvány. |
| 15 visszaosztás | Módosítás: egyéni 30 napos esedékesség, természetes oszthatóság. |
| 16 egyenlő részesedés | Kiegészítés: időarányosság, eltolt kifizetés melletti egyenlőség. |
| 17 díjmentesség | Megőrzés. |
| Kollektív kibocsátás | Megőrzés és kiegészítés; fordított görbe, ciklusfeltétel és eltolás. |
| Fenntarthatóság és autonómia | Megőrzés; külön díjfedezet és közösségi referencia. |

Integráció: 01–08 magyar és angol dokumentum, továbbá SIM-001 és SIM-004 kapcsolódó feljegyzései. A korábbi G09 nyitott státuszt ez a döntés felülírja, de a végrehajtási algoritmust nem zárja le.
A források nem teljes nyers archívum; bizonytalan korábbi döntések nem kerülnek ACCEPTED állapotba. A 70/30 és 80/20, a díjmérték és a kibocsátási görbe nem új döntések.

## 2026-12-05 – G11: folyamatos aktivitási kibocsátás (ACCEPTED)
A projektgazda elfogadta: a lezárt gazdasági ciklusban teljesített feltétel (az előző ciklus közösségi jutalékösszegének meghaladása) a következő 210 000 blokkos ciklus aktivitási keretét aktiválja. A keret blokkonként arányosan, a normál bányászati jutalom mellett kerül kibocsátásra. A normál jutalom a bányászt illeti; az extra aktivitási komponens valamennyi jogosult gazdasági szereplő és bányász közös jutalma, nem a blokkot előállító bányász kizárólagos bevétele. Sikertelen feltétel esetén a következő aktivitási lépcső eltolódik, összevonás nélkül. Az első ciklus referencia. A kibocsátás és a jogosultaknak történő kiosztás külön folyamat; a G09 szerinti időzítés alkalmazása és a pontos elszámolás összehangolandó.
Matematika: ha a következő lépcső kerete A_k, az aktivált ciklus blokkonkénti aktivitási kibocsátása A_k/210000, egyébként nulla. A kerekítési maradvány kezelése, a jogosultak közötti pontos részesedés és a normál blokkjutalom kifutása utáni blokkfenntartás nyitott. A 70/30 és 1,3 szorzó preferált vizsgálati irány; a nyolc lépcső és négyéves időtartam szimulációs feltételezés, nem e döntés része.
Első tanulmány: kollektív kibocsátás megőrzése és kiegészítése folyamatos ütemezéssel; 15–17. visszaosztási és egyenlőségi elvek megőrzése, a két külön forrás elszámolása egyeztetendő; fenntarthatóság kiegészítése időben simított jutalmazással. Státusz: ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G11/G12: bányászat a normál blokkjutalom kifutása után (ACCEPTED)
A normál blokkjutalom megszűnése nem jelenti a bányászat vagy a blokktermelés megszűnését. A bányászok továbbra is biztosítják a blokktermelést és a tranzakciók hitelesítését, így az esetleg fennmaradó aktivitási keret a teljesített gazdasági feltételek szerint továbbra is blokkonként kibocsátható. A bányászok bevételi forrása ekkor a külön hálózatfenntartási tranzakciós díj és – jogosultság esetén – a kollektív aktivitási jutalom rájuk eső része. A sikertelen aktivitási ciklusokban és a teljes készlet kifutása után is szükséges a folyamatos blokktermelés; ennek gazdasági fedezete G12 vizsgálati feladata, nem bizonyított önfenntartás. A későbbi hitelesítési technológia esetleges változása nem e döntés tárgya.
Első tanulmány: a véges kibocsátás, kollektív jutalmazás és autonóm fenntarthatóság elveinek megőrzése és kiegészítése a normál kibocsátás utáni blokktermelés folytonosságával. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G12: dinamikus, piaci alapú fenntartási díj (ACCEPTED DIRECTION)
A technológiai díj dinamikus meghatározásánál a hálózat biztonságos fenntartásának gazdasági szükséglete és a kereslet–kínálat (terhelés és rendelkezésre álló kapacitás) egyaránt figyelembe veendő. Cél a fenntarthatóság, nem a bevétel maximalizálása. A pontos algoritmus, mérőszámok, díjkorlátok és mérték a választott technológiától függnek; nyitottak. A közösségi jutalék külön gazdasági komponens, a technológiai díjjal együtt adja a felhasználó terhelését. Kötelező további működési vizsgálat a kettő együttes vállalhatósága (normál és kedvezményes tranzakciók, eltérő terhelés és forgalom), valamint a fenntartás fedezete a kibocsátás alatt és után. A korábbi normál 0,50%-os teljes díj és kedvezményes 0,25%-os közösségi jutalék viszonyát a dinamikus technológiai komponenshez egyeztetni kell; ez a döntés nem módosítja automatikusan a korábbi díjkonszenzust. Első tanulmány: fenntarthatóság és közösségi visszaosztás megőrzése; dinamikus díjszabályozás kiegészítés, együttes díjterhelés vizsgálata szükséges. Elfogadott kutatási irány, nem végleges díjmodell, nem INTEGRATED.

## 2026-12-05 – G13: adományozás és kollektív felelősség (ACCEPTED)
Az adományozás normál gazdasági tranzakció. A technológiai díj és a normál közösségi jutalék egyaránt alkalmazandó; nincs adományozás címén külön díjkedvezmény vagy többletjutalom. Az adományozó az általános jogosultsági szabályok szerint részesül a közösségi visszaosztásból és a kollektív aktivitási kibocsátásból. Az adományozás önkéntes segítségnyújtás, a jutalék ettől elkülönülő kollektív felelősségvállalás. G12 pontosítás: a dinamikus technológiai díj egységes szabályok szerint minden tranzakciótípusra vonatkozik, az adományozás sem kivétel. Pontos díjmérték továbbra is nyitott. Első tanulmány: önkéntes segítségnyújtás és közösségi felelősség megőrzése; külön adományozói gazdasági előny mellőzése, egyenlő jogosultsági szabályok megerősítése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G14: segélyszervezetek választási szabadsága (ACCEPTED)
A hitelesített segélyszervezet számára is elérhető a normál és kedvezményes tranzakció közötti választás, az általános időarányos kizárási következményekkel. A technológiai díj egységes szabályok szerint alkalmazandó. A közvetlen segélyezés és a hosszú távú közösségi hozzájárulás közötti döntést a szervezet maga hozza meg; külön segélyszervezeti kiváltság nincs. Első tanulmány: önkéntesség, szabad rendelkezés, egyenlőség és kollektív felelősség megőrzése és kiegészítése. ACCEPTED, nem INTEGRATED.
Kapcsolódó G03/G04 kutatási kérdés (PROPOSED): a kedvezmény és azonos következményeinek kiterjesztése minden normál felhasználóra is, valamint mindenki számára önkéntes többletjutalék lehetősége; az általános kiterjesztés még nem véglegesített döntés. G13 külön adományozási kedvezményének hiánya változatlan.

## 2026-12-05 – G02/G03/G04/G12/G14: egyetemes díjválasztás és elkülönített díjak (ACCEPTED)
Minden gazdasági szereplő (magánszemély, vállalat, segélyszervezet és más felhasználó) tranzakciónként azonos feltételekkel választhat: normál 0,50% közösségi jutalék + dinamikus üzemeltetési díj; kedvezményes 0,25% közösségi jutalék + dinamikus üzemeltetési díj; önkéntesen emelt, normál mérték feletti közösségi jutalék + dinamikus üzemeltetési díj. A kedvezményhez az elfogadott G04 időarányos jogosultságkizárás változatlanul kapcsolódik; a többlet nem ad külön jogosultságot vagy jutalmat. A korábbi jogi személyre korlátozott kedvezmény és a normál 0,50%-os, üzemeltetést magában foglaló teljes díj e döntéssel felülírt (SUPERSEDED). Az üzemeltetési díj külön, kereslet–kínálat és fenntartási szükséglet szerint dinamikus; pontos algoritmusa technológiafüggő és nyitott. A G13 szerint az adományozás önmagában nem keletkeztet külön kedvezményt; az általános választási szabadság mindenkit megillet. A két díj együttes vállalhatóságát továbbra is vizsgálni kell. Első tanulmány: 11 szabad rendelkezés, 12 közösségi jutalék, 14–17 visszaosztás és egyenlőség; egyetemes választási szabadság megerősítése, díjmodell módosítása, fenntarthatóság megőrzése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G15: államok egyenrangú gazdasági részvétele (ACCEPTED)
Az állam ugyanolyan gazdasági résztvevő, mint bármely más felhasználó. Csatlakozása önkéntes, szuverenitását megtartja. Az általános díjválasztás (0,50% normál, 0,25% kedvezményes időarányos kizárással, önkéntesen emelt jutalék; mindegyikhez külön dinamikus üzemeltetési díj), jogosultsági és visszaosztási szabályok változatlanul érvényesek rá. Nincs külön gazdasági vagy irányítási előjog, illetve kötelező GDP-arányos hozzájárulás; a korábbi ilyen hozzájárulási elképzelés felülírt. A hitelesített állami státusz az azonosíthatóságot és átláthatóságot szolgálja, nem kiváltság. Első tanulmány: egyenlőség, önkéntesség, szuverenitás, decentralizáció és kollektív felelősség megőrzése és kiegészítése; külön állami gazdasági szabály mellőzése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – Önkéntes identitásvállalás és közösségi bizalom (INTEGRATED)
Projektgazdai jóváhagyással a [filozófiai tanulmány](../../docs/hu/01_FILOZOFIA.md) VI. részében új 36. fejezet: a nyilvános segélykérői identitás hitelesíthetősége, vállalatok és államok önkéntes példamutatása, egyének szabad identitásvállalása, a pénz tabujának meghaladása mint civilizációs lehetőség. Megőrzi a 3., 4., 6., 7., 20–22. és 35. fejezet egyenlőségi, bizalmi, szabadsági és magánéleti alapelveit. Nem vezet be általános azonosítási kötelezettséget vagy kiváltságot. Kizárólag e filozófiai kiegészítés integrált; a többi döntés státusza változatlan.
