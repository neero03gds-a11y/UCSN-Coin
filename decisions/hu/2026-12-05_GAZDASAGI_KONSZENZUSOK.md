# Gazdasági konszenzusok – 2026-12-05

[English](../en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8)

[8 tizedesjegy](#ucsn-8) · [180 milliárdos DAG-referencia](#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)

[Díjválasztás](#m01-fee) · [Referenciaforgalom](#m02-reference) · [Időarányos kizárás](#m03-exclusion) · [Létfenntartási index](#m04-index) · [Egyenlegtől független jogosultság](#m05-eligibility) · [Felezés és aktivitási szorzó](#m07-m08) · [Fenntarthatósági vizsgálat](#m10-coverage) · [Teszthálózati költségmérés](#m10-testnet-miner-cost)

<a id="ucsn-8"></a>

## 2026-12-15 · Az UCSN oszthatósága (ACCEPTED)

**1 UCSN = 100 000 000 atom.** A legkisebb átutalható összeg **0,00000001 UCSN**. A nyolc tizedesjegy felülírja a Kaspa-, az alternatív technológiai, a Bitcoin- és a DAG-tanulmány egytizedes kiinduló feltételezését. A korábbi mérések a reprodukálhatóság érdekében megtartják eredeti egységüket. Az UCSN-ben kifejezett összegek, a jutalék és a kibocsátás szabályai ettől változatlanok.

<a id="dag-reference"></a>

### Az összehasonlításhoz használt készlet és időzítés

| Paraméter | Történeti BTC-alapmodell | DAG-kutatási referencia |
|---|---:|---:|
| Teljes készlet UCSN-ben | 30 000 000 | 180 000 000 000 |
| Normál és aktivitási keret UCSN-ben | 21 000 000 / 9 000 000 | 126 000 000 000 / 54 000 000 000 |
| Kibocsátásra jogosító blokkok | 600 másodpercenként 1 | másodpercenként 10 |
| Blokk felezési ciklusonként | 210 000 | 1 260 000 000 |

Mindkét modellben 50 UCSN a kezdeti jutalom jogosító blokkonként. A 6000-szeres méretezést a [DAG-tanulmány](../../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md#dag-hu) vezeti le. A készlet és a blokkütem kutatási paraméter. A jutalék saját 30 napos ciklusa változatlan.

A DAG-referencia 18 000 000 000 000 000 000 atom. Az elszámoláshoz pontos egész számok kellenek. A teljes összeg meghaladja az előjeles 64 bites tartományt. A szorzásokhoz 64 bitnél szélesebb köztes eredmény is szükséges lehet. A tört jutalékok és az utolsó felezési maradvány kezelése továbbra is külön feladat.

**A prototípus pontossági próbája.** A 180 milliárdos modellben 70/30-as felosztás, 1 260 000 000 blokkos ciklus és a nulladik blokktól induló jutalom mellett a normál kibocsátás összege pontosan 126 milliárd UCSN. A 34. ciklusban a maradvány szétosztása miatt a blokkonkénti átlag 1 atomról 11-re emelkedik. A próba a készletkorlátot igazolja. A végig csökkenő jutalom külön megoldást igényel. Utalásonként lefelé kerekítve 0,50%-nál 200, 0,25%-nál 400 elküldött atomra jut először egy egész atom jutalék. Ennél kisebb összegek is átutalhatók.

[Számítás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/daily_simulator/economy.py) · [Tesztek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/simulations/computational/system_lab/test_precision.py)

<a id="m06-m08-20261215"></a>

## 2026-12-15 – Jutalék, aktivitási kibocsátás és a bányászszezon vége (ACCEPTED)

A projektgazda pontosítása felülírja az M06, M08, M09 és G11/G12 korábbi, ezzel ellentétes leírásait, beleértve a december 15-i közös aktiválási szabályt is.

| Forrás | Bányászati rész | Felhasználói rész | Feltétel |
|---|---:|---:|---|
| M06 jutalék a szezon alatt | 0% | 100% | Egyéni jogosultság az első ciklustól |
| M06 jutalék mindkét keret kifutása után | 33% | 67% | Egyéni jogosultság, növekedési küszöb nélkül |
| M08 első aktivitási lépcső | 33% | 67% | Nulla aktivitással is, minden létező tárcának |
| M08 későbbi aktivált lépcső | 33% | 67% | Legalább 10% jutaléknövekedés és rendes egyéni jogosultság |

**M06.** A rendszer a már kibocsátott UCSN-ben beszedett jutalékot 30 napig gyűjti és a következő 30 napban időarányosan új blokkokba helyezi. A blokk előállítása önmagában nem keletkeztet felhasználói jogosultságot. A bányász tárcája a többi tárcával azonos feltételekkel részesülhet felhasználóként. Az újrabányászás nem növeli a készletet. A jogosultak hiánya miatt ki nem osztható rész megmarad.

**M08.** Az első lépcső azonnal indul, és az első blokkszámciklus a viszonyítási alapot is megadja. A második ciklus végén lehet először a következő ciklusra új lépcsőt aktiválni. A közvetlenül előző, azonos hosszúságú blokkszámciklus jutalékát legalább 10%-kal kell meghaladni. A kiinduló hossz 210 000 blokk. A feltétel elmaradásakor az egész hátralévő sorozat eltolódik. Egy siker egy új lépcsőt aktivál, dupla felzárkóztatás nélkül.

**M09.** A bányászszezon akkor ér véget, amikor a normál és az aktivitási keret is nulla. A függő kifizetés már kibocsátott összeg. A blokktermelés folytatódik.

**A prototípus számítási választásai.** A beszedéskori állapot rögzíti a jutalék rendeltetését. Az utolsó készletet felszabadító blokk tranzakciói még a szezonhoz tartoznak. Egy vegyes 30 napos időszakban csak az ezt követően beszedett összegből jár 33% a bányászoknak. A prototípus a normál keret kifutása után is eltolja a sikertelen aktivitási lépcsőt, így nem használ fel feltétel nélkül egy további lépcsőt. Nulla bázis után csak pozitív összeg aktivál. A bányászati hányadot egész alapegységre lefelé kerekítjük. A felhasználói rész maradéka elkülönítve megmarad.

<a id="m10-testnet-miner-cost"></a>

## 2026-12-15 – M10/G12: teszthálózati adatcsomag- és tranzakcióköltség, feltételes fenntartási díj (ACCEPTED research task)

Projektgazdai követelmény: a teszthálózaton meg kell mérni a tranzakció/adatcsomag feldolgozásának és továbbításának tényleges hálózati költségét. Ha a két kibocsátási keret kifutása után az M06 szerint bányászokhoz kerülő 33%-os jutalékhányad nem fedezi a szükséges bányászati/hálózatfenntartási költséget, a hiányt fedező többlet üzemeltetési díjat kell vizsgálni a közösségi jutalékon felül. A többlet díj teljes egészében a bányászati fenntartást illeti, nem kerül a 33/67 arányú közösségi jutalék újabb felosztásába. Ha a fedezet elegendő, ebből az okból nincs szükség külön díjra. A 67%-os közösségi hányad nem csökken. A szezon alatti 0/100 M06 arány és az M08 kibocsátási arány változatlan; a szezon alatti és esetleges jutalom nélküli résidőszakok fenntarthatóságát a többi közvetlen bányászati bevétellel együtt külön kell értékelni.

**Mérési előírás:** rögzítendő a szerializált tranzakció mérete (bájt), a tényleges hálózati forgalom (terjesztés, üzenet, ismétlések és helyreállítás), az ellenőrzés/állapotfrissítés CPU-, memória-, lemez- és energiaigénye, a blokktermelés alapjárati költsége (üres hálózat/blokk), a többlet tranzakciónkénti költség, az átviteli kapacitás, késés és a fenntartó csomópontok hardveres és hálózati működési költsége. Külön mérendők a normál, összetettebb és eltérő méretű tranzakciók, valamint az esetleges tárcaprofil-, szavazási és fizetésikérelem-üzenetek terhelése, ha megvalósulnak. Mérés üresjáratban és több terhelési szinten, ismétlésekkel, azonos hálózati kapacitás mellett; a fizetős és díjmentes protokollműveletek elkülönítve. A fizikai költségből pénzbeli, majd külön UCSN-árfolyamforgatókönyvekkel UCSN-ben kifejezett költség adható; a tesztérme nominális értéke nem piaci ár.

**Szemléltető fedezeti modell (PROPOSED):** azonos elszámolási időszakban C a szükséges fenntartási költség, R a ténylegesen rendelkezésre álló közvetlen bányászati bevétel (szezon után az M06 szerint a felszabadult 33%-os jutalékrész, a megfelelő elszámolási késleltetéssel), mindkettő azonos pénzegységben. A fedezethiány H=max(0,C−R). A szükséges összes kiegészítő díj kiinduló becslése H, az egyes tranzakciók közötti felosztás (adatméret, tényleges erőforrásigény, terhelés), minimum/maximum, időablak, kerekítés, ösztönző- és biztonsági tartalék, nulla tranzakciós forgalom kezelése, valamint ellenőrizhető díjparaméterek nyitottak. Ez nem igazolt költség, nem automatikusan érvényesített protokollszabály. Az M01 felhasználói összterhelésben a véglegesen elfogadott esetleges külön U üzemeltetési díjat a közösségi jutaléktól elkülönítve kell feltüntetni.

Mérés még nem történt; a fizikai teszthálózati teszt és a gazdasági kiértékelés későbbi feladat. A 33/67 felosztás változatlan; nincs új elfogadott díjalgoritmus, nincs integráció.

## Korábbi bejegyzések

Állapot: elfogadott elvek, integrálásra várnak. Ez a nyilvántartás az újabb egyeztetéseket követi; nem módosítja automatikusan a docs/ alapállapotát.
Forrás: december 3–5. projektbeszélgetések elérhető részletei, különösen a december 5-i kifejezett jóváhagyások; [ECO-R002](../../research/hu/2026-12-05_gazdasagi_reform.md), [ECO-R003](../../research/hu/2026-12-05_kozossegi_referencia.md).

| ID | Állapot | Rögzített elv |
|---|---|---|
| G01 | ACCEPTED | Szabad tulajdon, kizárólagos tulajdonosi rendelkezés; nincs tartási díj, tárcaplafon vagy nemzetközi felár. |
| G02 | SUPERSEDED | Normál teljes díj 0,50%, benne fenntartás. [Pontosítás](#m01-fee) |
| G03 | SUPERSEDED | Hitelesített jogi személy kedvezményes díja 0,25% közösségi jutalék + technológiai díj; küldő választ tranzakciónként, fizetési kérelem és minimumösszeg nélkül. [Pontosítás](#m01-fee) |
| G04 | ACCEPTED | Kedvezményes küldő kizárása T=K*N/F nap; fennmaradó kizárások összeadódnak, korábbi kiosztást nem vonunk vissza. [Pontosítás](#m03-exclusion) |
| G05 | ACCEPTED | Első jóváírástól tényleges 1–365 nap, majd gördülő 365 nap; beérkező forgalom elsődleges, hiányában kimenő, aktuális kiadással; mindkettő kifutásakor új tranzakció új referenciaidőszakot indít. [Pontosítás](#m02-reference) |
| G06 | SUPERSEDED | Nulla vagy minimum alatti egyenleg és tulajdonosi inaktivitás egyidejű, folyamatos 30 napja után jogosultságszünet; tulajdon sértetlen; újraaktiválható. [Aktuális jogosultság](#m05-eligibility) |
| G07 | ACCEPTED | Egynapi alapélelmezés UCSN-ben, önkéntes egyenlő súlyú tárcaadatbevitel; 30 napos medián körüli ±50% szűrés és maradék átlaga mint elfogadott kutatási alap; kötelező külső árfolyamforrás nincs. [Pontosítás](#m04-index) |
| G08 | ACCEPTED | Egyenlő, időarányos, díjmentes visszaosztás; a puffer nem finanszíroz fenntartást. [Pontosítás](#m06-m08-20261215) |
| G09 | ACCEPTED | Minden tárca saját 30 napos esedékessége a létrehozásától számítva, időben eltolva a terhelés mérséklésére. Kifizetés feltétele, hogy a rendelkezésre álló érték az adott időben jogosultak között arányosan elosztható legyen. Nem külön önkényes vagy élelmezési összegküszöb. A korábbi hónap elseje szerinti időzítést ez felváltja. Nem kiosztható maradvány továbbhalmozódik. [Pontosítás](#m06-m08-20261215) |
| G10 | PARTIAL | Véges készlet, normál felezés elfogadott; korábban elfogadott 30M = 21M + 4,5M + 4,5M történeti modell, a későbbi 21M+9M, 42M, 70/30 és 80/20 változatok miatt a jelenlegi pontos készletarány és plafon nem lezárt. [Pontosítás](#dag-reference) |
| G11 | PARTIAL | Normál kibocsátással fordított irányban növekvő aktivitási komponens, véges plafonon belül; első ciklus referencia, következő ciklus az előző jutalékmennyiségét meghaladja; elmaradáskor a teljes aktivitási kibocsátási ütem eltolódik, nincs kétciklusnyi dupla aktiválás. Pontos görbe, ciklus és arány nyitott. [Pontosítás](#m06-m08-20261215) |
| G12 | PARTIAL | Fenntartás külön díjelemből, bányászati korszak után is biztosítandó; hitelesítői átmenet vizsgálati irány, csak igazolt biztonság esetén. Pontos díj és fedezet nyitott. [Pontosítás](#m10-coverage) |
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

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A projektgazda elfogadta: a lezárt gazdasági ciklusban teljesített feltétel (az előző ciklus közösségi jutalékösszegének meghaladása) a következő 210 000 blokkos ciklus aktivitási keretét aktiválja. A keret blokkonként arányosan, a normál bányászati jutalom mellett kerül kibocsátásra. A normál jutalom a bányászt illeti; az extra aktivitási komponens valamennyi jogosult gazdasági szereplő és bányász közös jutalma, nem a blokkot előállító bányász kizárólagos bevétele. Sikertelen feltétel esetén a következő aktivitási lépcső eltolódik, összevonás nélkül. Az első ciklus referencia. A kibocsátás és a jogosultaknak történő kiosztás külön folyamat; a G09 szerinti időzítés alkalmazása és a pontos elszámolás összehangolandó.
Matematika: ha a következő lépcső kerete A_k, az aktivált ciklus blokkonkénti aktivitási kibocsátása A_k/210000, egyébként nulla. A kerekítési maradvány kezelése, a jogosultak közötti pontos részesedés és a normál blokkjutalom kifutása utáni blokkfenntartás nyitott. A 70/30 és 1,3 szorzó preferált vizsgálati irány; a nyolc lépcső és négyéves időtartam szimulációs feltételezés, nem e döntés része.
Első tanulmány: kollektív kibocsátás megőrzése és kiegészítése folyamatos ütemezéssel; 15–17. visszaosztási és egyenlőségi elvek megőrzése, a két külön forrás elszámolása egyeztetendő; fenntarthatóság kiegészítése időben simított jutalmazással. Státusz: ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G11/G12: bányászat a normál blokkjutalom kifutása után (ACCEPTED)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A normál blokkjutalom megszűnése nem jelenti a bányászat vagy a blokktermelés megszűnését. A bányászok továbbra is biztosítják a blokktermelést és a tranzakciók hitelesítését, így az esetleg fennmaradó aktivitási keret a teljesített gazdasági feltételek szerint továbbra is blokkonként kibocsátható. A bányászok bevételi forrása ekkor a külön hálózatfenntartási tranzakciós díj és – jogosultság esetén – a kollektív aktivitási jutalom rájuk eső része. A sikertelen aktivitási ciklusokban és a teljes készlet kifutása után is szükséges a folyamatos blokktermelés; ennek gazdasági fedezete G12 vizsgálati feladata, nem bizonyított önfenntartás. A későbbi hitelesítési technológia esetleges változása nem e döntés tárgya.
Első tanulmány: a véges kibocsátás, kollektív jutalmazás és autonóm fenntarthatóság elveinek megőrzése és kiegészítése a normál kibocsátás utáni blokktermelés folytonosságával. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G12: dinamikus, piaci alapú fenntartási díj (ACCEPTED DIRECTION)
A technológiai díj dinamikus meghatározásánál a hálózat biztonságos fenntartásának gazdasági szükséglete és a kereslet–kínálat (terhelés és rendelkezésre álló kapacitás) egyaránt figyelembe veendő. Cél a fenntarthatóság, nem a bevétel maximalizálása. A pontos algoritmus, mérőszámok, díjkorlátok és mérték a választott technológiától függnek; nyitottak. A közösségi jutalék külön gazdasági komponens, a technológiai díjjal együtt adja a felhasználó terhelését. Kötelező további működési vizsgálat a kettő együttes vállalhatósága (normál és kedvezményes tranzakciók, eltérő terhelés és forgalom), valamint a fenntartás fedezete a kibocsátás alatt és után. A korábbi normál 0,50%-os teljes díj és kedvezményes 0,25%-os közösségi jutalék viszonyát a dinamikus technológiai komponenshez egyeztetni kell; ez a döntés nem módosítja automatikusan a korábbi díjkonszenzust. Első tanulmány: fenntarthatóság és közösségi visszaosztás megőrzése; dinamikus díjszabályozás kiegészítés, együttes díjterhelés vizsgálata szükséges. Elfogadott kutatási irány, nem végleges díjmodell, nem INTEGRATED.

## 2026-12-05 – G13: adományozás és kollektív felelősség (ACCEPTED)
Az adományozás normál gazdasági tranzakció. A technológiai díj és a normál közösségi jutalék egyaránt alkalmazandó; nincs adományozás címén külön díjkedvezmény vagy többletjutalom. Az adományozó az általános jogosultsági szabályok szerint részesül a közösségi visszaosztásból és a kollektív aktivitási kibocsátásból. Az adományozás önkéntes segítségnyújtás, a jutalék ettől elkülönülő kollektív felelősségvállalás. G12 pontosítás: a dinamikus technológiai díj egységes szabályok szerint minden tranzakciótípusra vonatkozik, az adományozás sem kivétel. Pontos díjmérték továbbra is nyitott. Első tanulmány: önkéntes segítségnyújtás és közösségi felelősség megőrzése; külön adományozói gazdasági előny mellőzése, egyenlő jogosultsági szabályok megerősítése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G14: segélyszervezetek választási szabadsága (ACCEPTED)
A hitelesített segélyszervezet számára is elérhető a normál és kedvezményes tranzakció közötti választás, az általános időarányos kizárási következményekkel. A technológiai díj egységes szabályok szerint alkalmazandó. A közvetlen segélyezés és a hosszú távú közösségi hozzájárulás közötti döntést a szervezet maga hozza meg; külön segélyszervezeti kiváltság nincs. Első tanulmány: önkéntesség, szabad rendelkezés, egyenlőség és kollektív felelősség megőrzése és kiegészítése. ACCEPTED, nem INTEGRATED.
Kapcsolódó G03/G04 kutatási kérdés (PROPOSED): a kedvezmény és azonos következményeinek kiterjesztése minden normál felhasználóra is, valamint mindenki számára önkéntes többletjutalék lehetősége; az általános kiterjesztés még nem véglegesített döntés. G13 külön adományozási kedvezményének hiánya változatlan.

<a id="m01-fee"></a>

## 2026-12-05 – G02/G03/G04/G12/G14: egyetemes díjválasztás és elkülönített díjak (ACCEPTED)
Minden gazdasági szereplő (magánszemély, vállalat, segélyszervezet és más felhasználó) tranzakciónként azonos feltételekkel választhat: normál 0,50% közösségi jutalék + dinamikus üzemeltetési díj; kedvezményes 0,25% közösségi jutalék + dinamikus üzemeltetési díj; önkéntesen emelt, normál mérték feletti közösségi jutalék + dinamikus üzemeltetési díj. A kedvezményhez az elfogadott G04 időarányos jogosultságkizárás változatlanul kapcsolódik; a többlet nem ad külön jogosultságot vagy jutalmat. A korábbi jogi személyre korlátozott kedvezmény és a normál 0,50%-os, üzemeltetést magában foglaló teljes díj e döntéssel felülírt (SUPERSEDED). Az üzemeltetési díj külön, kereslet–kínálat és fenntartási szükséglet szerint dinamikus; pontos algoritmusa technológiafüggő és nyitott. A G13 szerint az adományozás önmagában nem keletkeztet külön kedvezményt; az általános választási szabadság mindenkit megillet. A két díj együttes vállalhatóságát továbbra is vizsgálni kell. Első tanulmány: 11 szabad rendelkezés, 12 közösségi jutalék, 14–17 visszaosztás és egyenlőség; egyetemes választási szabadság megerősítése, díjmodell módosítása, fenntarthatóság megőrzése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G15: államok egyenrangú gazdasági részvétele (ACCEPTED)
Az állam ugyanolyan gazdasági résztvevő, mint bármely más felhasználó. Csatlakozása önkéntes, szuverenitását megtartja. Az általános díjválasztás (0,50% normál, 0,25% kedvezményes időarányos kizárással, önkéntesen emelt jutalék; mindegyikhez külön dinamikus üzemeltetési díj), jogosultsági és visszaosztási szabályok változatlanul érvényesek rá. Nincs külön gazdasági vagy irányítási előjog, illetve kötelező GDP-arányos hozzájárulás; a korábbi ilyen hozzájárulási elképzelés felülírt. A hitelesített állami státusz az azonosíthatóságot és átláthatóságot szolgálja, nem kiváltság. Első tanulmány: egyenlőség, önkéntesség, szuverenitás, decentralizáció és kollektív felelősség megőrzése és kiegészítése; külön állami gazdasági szabály mellőzése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – Önkéntes identitásvállalás és közösségi bizalom (INTEGRATED)
Projektgazdai jóváhagyással a [filozófiai tanulmány](../../docs/hu/01_FILOZOFIA.md) VI. részében új 36. fejezet: a nyilvános segélykérői identitás hitelesíthetősége, vállalatok és államok önkéntes példamutatása, egyének szabad identitásvállalása, a pénz tabujának meghaladása mint civilizációs lehetőség. Megőrzi a 3., 4., 6., 7., 20–22. és 35. fejezet egyenlőségi, bizalmi, szabadsági és magánéleti alapelveit. Nem vezet be általános azonosítási kötelezettséget vagy kiváltságot. Kizárólag e filozófiai kiegészítés integrált; a többi döntés státusza változatlan.

## 2026-12-05 – G11/G12: fennmaradó aktivitási keret kettős szerepe (ACCEPTED)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A normál blokkjutalom kifutása után a soron következő még fel nem használt aktivitási lépcső kizárólagos bányászati jutalomként, gazdasági aktiválási feltétel nélkül használható fel. Ha ugyanakkor a kollektív gazdasági feltétel teljesül, a következő rendelkezésre álló lépcső közösségi jutalomként aktiválható; ebből minden jogosult, a bányászokat is beleértve, részesül. Példa: ha a 6., 7. és 8. lépcső maradt, a 6. a bányászati jutalom, a 7. csak teljesített gazdasági feltétel esetén a kollektív jutalom. Mindkét komponens 210 000 blokk alatt arányosan kerül kibocsátásra, ugyanazon véges aktivitási keretből, kettős elszámolás nélkül. Ha nincs további szabad lépcső, további kollektív kibocsátás nem lehetséges. Ez a normál blokkjutalom kifutása utáni speciális szabály kiegészíti a korábbi G11/G12 döntést; a közösségi jutalékból történő visszaosztás változatlan. Az egymást követő ciklusok pontos állapotátmenete és az elosztási matematika még kidolgozandó. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 23. kollektív teljesítmény; megőrzés és kiegészítés, a feltétel nélküli fenntartási komponens és a feltételes közösségi komponens elkülönítésével. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – G11/G12: utolsó aktivitási lépcső elsőbbségi szabálya (ACCEPTED)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A normál blokkjutalom kifutása után, ha már csak egyetlen fel nem használt aktivitási lépcső maradt, és a gazdasági aktiválási feltétel teljesül, a bányászok ezt a lépcsőt valamennyi jogosult számára bányásszák ki, saját közösségi részesedésüket is beleértve. Ha a feltétel nem teljesül, az utolsó lépcső kizárólagos bányászati jutalomként kerül kibocsátásra. A 210 000 blokkra arányosított kibocsátás, a külön üzemeltetési díj és a véges készletkorlát változatlan. Ez felülírja az előző G11/G12 döntés kizárólagos bányászati elsőbbségét az egylépcsős határesetben; több fennmaradó lépcső esetén a korábbi kettős felhasználási szabály érvényes. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 23. kollektív teljesítmény; megőrzés és kiegészítés az utolsó lépcső közösségi rendeltetésének feltételes elsőbbségével. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M01–M10 matematikai kutatási rend és M01 díjelszámolás (ACCEPTED)
Elfogadott sorrend: M01 tranzakciós díjak és közösségi jutalék; M02 gördülő referenciaforgalom; M03 időarányos kizárás; M04 közösségi létfenntartási index; M05 dinamikus minimális egyenleg és jogosultság; M06 puffer és időarányos visszaosztás; M07 normál bányászati kibocsátás; M08 kollektív aktivitási kibocsátás; M09 kibocsátási ciklusátmenetek; M10 gazdasági önfenntartás.
M01: T a címzettnek szánt összeg, r a választott jutalékszorzó (normál 0,005; kedvezményes 0,0025; önkéntesen emelt >0,005), U a dinamikus üzemeltetési díj UCSN-ben. J=T*r; D=J+U; küldő teljes terhelése T+D=T*(1+r)+U; fogadó jóváírása T. A díjak a küldőt terhelik, nem a címzettnek szánt összegből kerülnek levonásra. A közösségi jutalék a pufferbe, U a hálózatfenntartásra kerül. Az elfogadott díjmentes protokoll-visszaosztás kivétel, nem normál felhasználói tranzakció. A kerekítés és U pontos algoritmusa nyitott. Első tanulmány: 11. szabad rendelkezés, 12. jutalék, 14–17. közösségi érték és díjmentes visszaosztás, 25–26. tulajdonosi rendelkezés: megőrzés és matematikai konkretizálás. ACCEPTED, nem INTEGRATED.

<a id="m02-reference"></a>

## 2026-12-05 – M02: közösségi visszaosztás kizárása a referenciaforgalomból (ACCEPTED)
A közösségi jutalékból származó visszaosztás nem számít bele a beérkező referenciaforgalomba. A G05 gördülő referenciaforgalmi alapelvei változatlanok: legfeljebb 365 nap, elsődlegesen beérkező forgalom, annak hiányában kimenő forgalom, új tárcánál tényleges referenciaidő. A visszaosztás jóváírása növeli a tárca egyenlegét, de önmagában nem növeli a beérkező referenciaforgalmat. A kollektív aktivitási kibocsátás és egyéb speciális jóváírások referenciaforgalmi kezelése nem része ennek a döntésnek. Első tanulmány: 15–16. közösségi visszaosztás és egyenlő részesedés megőrzése; a gazdasági referencia elkülönítése a visszaosztástól matematikai kiegészítés. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M02: kollektív aktivitási jutalom kizárása a referenciaforgalomból (ACCEPTED)
A kollektív aktivitási kibocsátásból származó közösségi jutalom, a jutalékalapú visszaosztáshoz hasonlóan, nem része a beérkező referenciaforgalomnak. Mindkét jóváírás növeli a tárca egyenlegét, de nem a beérkező referenciaértéket. A normál bányászati jutalom és az egyéb fenntartói bevételek kezelése e döntésben nincs meghatározva. A G05 és M02 korábbi szabályai változatlanok. Első tanulmány: 15–16. közösségi visszaosztás és egyenlő részesedés, 23. kollektív teljesítmény; megőrzés és a közösségi jövedelem referenciaforgalomtól való matematikai elkülönítése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M02: bányászati és üzemeltetési bevételek (ACCEPTED)
A normál bányászati jutalom és az üzemeltetési díjból származó fenntartói bevétel beleszámít a beérkező referenciaforgalomba, mivel elvégzett munka, illetve hálózatfenntartási szolgáltatás gazdasági ellenértékei. A közösségi jutalék visszaosztása és a kollektív aktivitási jutalom továbbra sem számít bele. A G05 gördülő referencia szabályai változatlanok. Első tanulmány: 10. hálózatfenntartás gazdasági ellenszolgáltatása, 15–16. közösségi visszaosztás, 23. kollektív teljesítmény; megőrzés és a munkajövedelem, illetve közösségi jövedelem matematikai elkülönítése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M02: kimenő referenciaforgalom alapja (ACCEPTED)
A kimenő referenciaforgalomba kizárólag a címzettnek utalt T összeg számít bele. A közösségi jutalék (J) és a dinamikus üzemeltetési díj (U) nem része a referenciaforgalomnak. A kimenő referencia az alkalmazandó gördülő időszakban teljesített tulajdonosi utalások T összegeinek összege, az aktuális utalást is beleértve, amikor a kimenő referencia alkalmazandó. Az M01 szerinti teljes terhelés T+J+U változatlan. A G05 beérkező referencia elsőbbsége és a korábbi M02 jóváírási szabályok változatlanok. Első tanulmány: 11. szabad rendelkezés, 12. jutalék, 14–16. közösségi érték; megőrzés és a gazdasági értékátadás matematikai elkülönítése a díjaktól. ACCEPTED, nem INTEGRATED.

<a id="m03-exclusion"></a>

## 2026-12-05 – M03: pontos időarányos jogosultsági kizárás (ACCEPTED)
A kizárás időtartama D=K/F*N nap, ahol K a kedvezményesen átutalt összeg, F az M02 szerint meghatározott referenciaforgalom, N a referenciaidőszak napjainak száma (legfeljebb 365). A tört napokat időarányosan kell elszámolni, egész napra kerekítés nélkül. Minden új kedvezményes tranzakció kizárási időtartama hozzáadódik a még fennmaradó kizárási időhöz. A lejárt idő nem kerül újra felszámításra. A pontos protokollszintű időfelbontás és determinisztikus időmérés technológiai kidolgozásra vár. Első tanulmány: 3. egyenlőség, 11. szabad rendelkezés, 12. jutalék, 15–16. visszaosztás; megőrzés és az időarányos következmények matematikai pontosítása. ACCEPTED, nem INTEGRATED.

<a id="m04-index"></a>

## 2026-12-05 – M04: közösségi referencia folytonossága (ACCEPTED)
Ha egy 30 napos ciklusban nem érkezik új létfenntartási adat, az utolsó érvényes közösségi referenciaérték változatlanul érvényben marad, amíg új referenciaérték meg nem állapítható. A medián körüli ±50%-os szűrés és a fennmaradó értékek számtani átlaga változatlan. Az induló referencia és a minimális mintanagyság külön nyitott kérdés. Első tanulmány: 16. egyenlő részesedés és 29. autonóm, kiszámítható működés; megőrzés és a közösségi referencia folytonosságának matematikai kiegészítése. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M04/M05: indulás közösségi referencia nélkül (ACCEPTED)
Az első érvényes közösségi létfenntartási referencia megállapításáig a dinamikus minimális egyenleghez kötött jogosultsági feltétel nem alkalmazandó. Nincs mesterséges induló referenciaérték. Az egyéb elfogadott jogosultsági szabályok változatlanok; az első érvényes referencia megállapításának minimális mintanagysága és az M05 aktiválásának pontos időbeli átmenete még nyitott. Első tanulmány: 11. szabad rendelkezés, 16. egyenlő részesedés, 29. autonóm működés; megőrzés és az indulási állapot meghatározása. ACCEPTED, nem INTEGRATED.

## 2026-12-05 – M04: mintanagyság és nyilvános részvételi adat (ACCEPTED)
Nincs egynél nagyobb kötelező minimális mintanagyság: már egyetlen érvényes adatközlésből is meghatározható a közösségi referenciaérték. Egy adat esetén a medián és a szűrt számtani átlag azonos a közölt értékkel. A referenciaérték mellett nyilvánosan megjelenítendő az adott ciklus érvényes adatközlőinek száma; ez a reprezentativitás értelmezését segíti, nem jogosultsági vagy érvényességi küszöb. Nulla adat esetén az utolsó érvényes referencia marad hatályban; ha ilyen még nincs, az M04/M05 indulási szabály érvényes. A 30 napos ciklus, az egyenlő súly és a medián körüli ±50%-os szűrés változatlan. Első tanulmány: 4. bizalom, 7. átláthatóság, 16. egyenlőség, 29. autonóm működés; megőrzés és a részvétel átláthatóságának kiegészítése. ACCEPTED, nem INTEGRATED.

<a id="m05-eligibility"></a>

## 2026-12-05 – M05/G06: vagyoni feltételtől független aktivitási jogosultság (ACCEPTED)
A közösségi részesedés aktivitási jogosultsága kizárólag a gazdasági aktivitástól függ, a tárca egyenlegétől nem. Folyamatos 30 napos gazdasági inaktivitás esetén a jogosultság szünetel, a tulajdonosi gazdasági aktivitás újbóli megkezdésekor helyreáll, az esetleg fennmaradó M03 szerinti időarányos kizárás sérelme nélkül. Automatikus közösségi jóváírás önmagában nem tulajdonosi aktivitás. A korábbi G06 egyenlegminimum és inaktivitás együttes feltétele, illetve az M04/M05 indulási egyenlegfeltétel felülírt (SUPERSEDED). Az M04 közösségi létfenntartási index megmarad önálló gazdasági és vásárlóerő-mutatóként, nem jogosultsági küszöb. A tulajdonosi aktivitás pontos eseménydefiníciója és időmérése külön konkretizálható. Első tanulmány: 3. egyenlőség, 11. birtoklás szabadsága, 15–16. visszaosztás; megőrzés és a vagyoni helyzettől független jogosultság megerősítése. A jogosultságszünet nem vagyonelvonás. ACCEPTED, nem INTEGRATED.

## 2026-12-06 – M06: megújuló bányászati jutalékkészlet (elfogadott modellirány)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A gazdasági forgalomból származó jutalék már kibocsátott UCSN-t helyez vissza a bányászható készletbe, a teljes készletkorlát növelése nélkül. E megújuló készletre nincs felezés. A külön üzemeltetési tranzakciós díj elhagyása a modellirány része: egyetlen jutalék fedezné a hálózat fenntartását és a közösségi részesedést. Amennyiben az adott ciklusban a közösségi jogosultsági feltételek teljesülnek, az újrabányászott jutalék 50%-a a bányászoké, 50%-a a jogosult felhasználóké. Ha nem teljesülnek, az adott ciklus teljes újrabányászott jutaléka (100%) a bányászokat illeti; nincs továbbvitt felhasználói hányad. A ciklus időtartama, a kollektív aktiválási feltétel pontos meghatározása, az egyéni jogosultság és a csoporton belüli elosztás matematikája, valamint a blokkonkénti felszabadítás még nyitott. A fenntarthatóság szimulációval vizsgálandó. Az M01/G12 korábbi külön díjas és az M06 közvetlen pufferes modelljének végleges felülírása az új modell részletes lezárásakor történhet. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 12–16. jutalék és visszaosztás, 23. kollektív teljesítmény; megőrzés és a mechanizmus módosítása. Elfogadott modellirány, nem INTEGRATED.

## 2026-12-06 – M06: közösségi részesedés kollektív aktiválása (ACCEPTED)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A megújuló bányászati jutalékkészlet közösségi hányadának aktiválásához ugyanaz a szigorú növekedési feltétel alkalmazandó, mint az aktivitási készletnél: J_n > J_(n-1), ahol J_n az adott lezárt ciklus teljes jutalékmennyisége. Teljesüléskor 50% a bányászoké és 50% az egyénileg jogosult felhasználóké; egyenlőség vagy csökkenés esetén 100% a bányászoké. A felhasználói hányad nem halmozódik későbbi ciklusra. A ciklus időtartama, az első referencia nélküli ciklus elosztása és a lezárás utáni felszabadítás időzítése még meghatározandó. Első tanulmány: 10. hálózatfenntartás, 12–16. jutalék és visszaosztás, 23. kollektív teljesítmény; a kollektív növekedési elv kiterjesztése. ACCEPTED, nem INTEGRATED.

## 2026-12-06 – M06: egységes 30 napos gazdasági ciklus (ACCEPTED)
A jutalékból újrabányászható készlet kollektív aktiválási feltételét egymást követő, egységes 30 napos hálózati gazdasági ciklusok lezárt jutalékmennyisége alapján kell értékelni. Ez a ciklus független a normál bányászat felezési ciklusától és nem módosítja az eredeti aktivitási készlet kibocsátási ciklusát. A tárcánként eltolt egyéni kifizetési időpontok külön kezelendők. Az első összehasonlítási alap nélküli ciklus elosztása, a ciklus kezdetének technikai rögzítése és a felszabadítás ütemezése még nyitott. Első tanulmány: 14–16. puffer és visszaosztás, 23. kollektív teljesítmény, 29. autonóm működés; az elfogadott elvek időbeli konkretizálása. ACCEPTED, nem INTEGRATED.

## 2026-12-07 – M06: első gazdasági ciklus (ACCEPTED)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
Az első 30 napos gazdasági ciklus teljes jutaléka (100%) a bányászokat illeti, mivel még nincs előző ciklushoz tartozó összehasonlítási alap. Az első lezárt ciklus teljes jutalékmennyisége J_1 lesz a második ciklus referenciája. A második ciklustól az elfogadott J_n > J_(n-1) feltétel érvényes; az első ciklusból nincs továbbvitt felhasználói hányad. A felszabadítás időzítése és blokkonkénti ütemezése továbbra is nyitott. Első tanulmány: 10. hálózatfenntartás, 14–16. visszaosztás, 23. kollektív teljesítmény; az indulási állapot konkretizálása. ACCEPTED, nem INTEGRATED.

## 2026-12-07 – M06: következő ciklusban történő egyenletes újrabányászás (ACCEPTED)
Az n-edik 30 napos gazdasági ciklusban összegyűlt teljes jutalék a lezárás után, az (n+1)-edik 30 napos ciklus során egyenletesen válik újrabányászhatóvá. Az elosztási arányt az n-edik ciklus lezárásakor rögzíti a rendszer az elfogadott növekedési feltétel szerint (első ciklus: 100% bányászok; később növekedéskor 50–50%, egyébként 100% bányászok). Az (n+1)-edik ciklus új jutalékai elkülönítve gyűlnek, és csak a soron következő ciklusban szabadíthatók fel. Nincs új pénzkibocsátás vagy felezés a megújuló készletben. A névleges blokkonkénti összeg, a változó blokkszám miatti eltérések és a legkisebb pénzegységre kerekítés pontos kezelése még nyitott. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 14–16. visszaosztás, 29. autonóm működés; az időbeli mechanizmus konkretizálása. ACCEPTED, nem INTEGRATED.

## 2026-12-07 – M06: időarányos felszabadítás (ACCEPTED)
A megújuló bányászati jutalékkészlet felszabadításának ütemét az eltelt idő, nem a létrehozott blokkok száma határozza meg. A következő 30 napos ciklusban az elméleti kumulatív felszabadítható összeg F(t)=J_n*t/D, ahol D=30 nap és 0<=t<=D. Ez az elérhető készlet felső határa, nem automatikus kifizetés: a tényleges felszabadítás blokktermeléshez kötött. A konszenzusidő, egész pénzegységekre kerekítés és blokkhiány esetén felgyűlt összeg kezelése még nyitott. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 14–16. visszaosztás, 29. autonóm működés; az időarányos mechanizmus konkretizálása. ACCEPTED, nem INTEGRATED.

## 2026-12-07 – M06: elosztási arányok összehasonlító szimulációja (ACCEPTED research task)

> Az arányok és az aktiválás kérdésében az újabb döntés az irányadó. [Jutalék, aktivitási kibocsátás és szezonhatár](#m06-m08-20261215)
A kollektív növekedési feltétel teljesülésekor két változatot kell összehasonlítani: A: 50% bányászok, 50% jogosult felhasználók; B: 33% bányászok, 67% jogosult felhasználók. Mindkét változatban a feltétel nem teljesülésekor, illetve az első ciklusban 100% a bányászoké. A szimuláció azonos gazdasági forgalmi pályák mellett vizsgálja a bányászati bevételt, a közösségi visszaosztást és a hálózat fenntarthatóságát, különösen a normál készlet kimerülése után. A végleges arányról csak a szimulációk és értékelés után születik döntés. Az 50–50% marad az eddigi elfogadott modell kiinduló változata, nem végleges választás. A 33–67% kutatási alternatíva, nem integrált szabály. Első tanulmány: 10. hálózatfenntartás, 15–16. visszaosztás, 23. kollektív teljesítmény; összehasonlító vizsgálat, az alapelvek változatlanok.

## 2026-12-07 – M06: felhalmozódott jutalék felszabadítása blokktermelési szünet után (ACCEPTED)
A blokktermelés lassulása vagy szünetelése alatt időarányosan felszabadíthatóvá vált, de még ki nem bányászott jutalék teljes egészében hozzáférhető a következő érvényes blokk kibányászásakor. A felhalmozódás ciklushatáron is megmarad, az egyes eredeti ciklusokhoz rendelt elosztási arányok változatlanok. Nem keletkezik új pénz, és a még időarányosan fel nem szabadított készlet nem vehető igénybe előre. A konszenzusidő és a legkisebb pénzegységre kerekítés technikai részletei nyitottak. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 14–16. visszaosztás, 29. autonóm működés; a megszakítás utáni folytatás konkretizálása. ACCEPTED, nem INTEGRATED.

## 2026-12-07 – M06: közösségi jóváírás technológiai alternatívái (ACCEPTED research task)
Gazdasági cél: a blokkhoz tartozó közösségi jutalom valamennyi jogosult számára egyidejűleg keletkezzen, a bányászati jutalommal összhangban. Technológiai kutatásban összehasonlítandó: A) tárcánként eltolt 30 napos kifizetés, közösségi pufferrel és a jogosultság időarányos elszámolásával; B) blokkonkénti közvetlen egyidejű jóváírás minden jogosultnak, oszthatósági pufferrel; C) blokkonkénti egyidejű jogosultságszerzés, közös kumulatív elszámolási mutatóval és összevont, késleltetett vagy igénybevételkori tárcaelszámolással, külön blokkonkénti tárcatranzakciók nélkül. Vizsgálandó a hálózati terhelés, tárhely, számítási költség, skálázhatóság, jogosultságváltozás, tényleges rendelkezésre állás, kerekítés és maradék kezelése; az elszámolás konszenzusszinten ellenőrizhető legyen. A gazdasági jogosultságszerzés és a tényleges jóváírás külön fogalom. A technológiai kutatás eredménye alapján választandó a hatékony megoldás. Az eredeti eltolt kifizetési modell addig nem kerül felülírásra; az oszthatósági puffer pontos szabálya sem végleges. Az M06 30 napos hálózati gazdasági ciklusa és a korábban elfogadott elosztási feltételek változatlanok. Első tanulmány: 14–17. puffer, egyenlő visszaosztás, díjmentesség; 28–29. egyszerűség, autonóm működés; megőrzés és technológiai alternatívák vizsgálata. ACCEPTED research task, nem INTEGRATED.

## 2026-12-07 – M07: normál bányászati felezés megőrzése (ACCEPTED)
A normál, véges eredeti bányászati készlet kibocsátásánál megmarad a felezési mechanizmus. A jutalékból megújuló bányászható készletre nem vonatkozik felezés, mert annak rendeltetése a gazdasági körforgás és a folyamatos hálózatfenntartás. A felezési ciklus pontos mértékegysége és hossza e döntésben nincs újonnan véglegesítve; a korábbi blokkszámalapú kiinduló modell változatlan. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 29. autonóm működés; az eltérő készletfunkciók megőrzése. ACCEPTED, nem INTEGRATED.

<a id="m07-m08"></a>

## 2026-12-07 – M07/M08: felezési ciklus és aktivitási szorzó (ACCEPTED baseline)

> [Ciklushossz a blokkütem függvényében](#dag-reference). A 210 000 blokkos példa a történeti BTC-időalapot követi.
A normál bányászatnál egyelőre megmarad a 210 000 blokkonkénti felezés. A feltételes többlet-aktivitási készlet egymást követő kibocsátási lépcsői a normál bányászati jutalom csökkenésével ellentétes irányban, 1,33-as szorzóval növekednek (A_(k+1)=1,33*A_k). Ez felülírja a korábbi 1,3-as szimulációs kiinduló szorzót. A növekedés az aktivitási lépcsőkre, nem a sikertelen ciklusok számára vonatkozik; a korábban elfogadott eltolási és aktiválási szabályok változatlanok. A véges aktivitási kerethez normalizálás és a lépcsők száma még meghatározandó; a megújuló jutalékkészlet külön, felezés nélküli mechanizmus. Első tanulmány: 9. véges készlet, 10. hálózatfenntartás, 23. kollektív teljesítmény; kibocsátási paraméterek konkretizálása. ACCEPTED baseline, nem INTEGRATED.

<a id="m10-coverage"></a>

## 2026-12-07 – M10: állandó és dinamikus jutalékkulcs (ACCEPTED research task)

> [Aktuális M06 megosztás](#m06-m08-20261215). A korábbi arányvizsgálatok történeti példák.
A jutalékkulcs végleges meghatározása nyitott. A fenntarthatósági szimulációkban összehasonlítandó az állandó normál 0,50% és kedvezményes 0,25% kiinduló modell, valamint a gazdasági körülményekhez igazodó dinamikus jutalékkulcs. A dinamikus szabály képlete, bemenetei, korlátai és a kedvezményes kulcshoz való viszonya még nem elfogadott. Mindkét változatot azonos forgalmi forgatókönyvek és a két M06 elosztási arány mellett kell értékelni, különösen a teljes eredeti készlet kifutása után. A külön üzemeltetési díj elhagyásának modellirányát és a hálózati költségek fedezetét együtt kell vizsgálni. A végleges választás a szimulációk után történik. Első tanulmány: 10. hálózatfenntartás, 12–13. jutalék, 29. autonóm működés; az alapelvek megőrzése, paraméterválasztás nyitott. ACCEPTED research task, nem INTEGRATED.

## 2026-12-09 – M06: folyamatos, tartozásalapú közösségi elszámolás (PROPOSED refinement)
A projektgazda új megoldási iránya: a tranzakciók rögzített jutalékából, a részt vevő tárcák nyilvántartásából és az elfogadott egyéni jogosultsági feltételekből a rendszer meghatározza a közösségi részesedéseket az újrabányászás során. A megszerzett, de még ki nem fizetett részesedés teljes fedezetű követelésként (a rendszer tartozásaként) szerepel; a kifizetések a későbbi blokkokban fokozatosan teljesíthetők, nem szükséges valamennyi tárca egyidejű jóváírása. Szemléltető egyenlet: D_i(új)=D_i(régi)+R_i-K_i, ahol R_i az adott időpontban megszerzett új részesedés, K_i a tényleges kifizetés, 0<=K_i<=D_i(régi)+R_i. A követelés későbbi jogosultságszünet esetén is megmarad. A közösségi jutalékrész fedezetét elkülönítve kell nyilvántartani, kettős készletelszámolás nélkül. Ez a korábbi M06 C (kumulatív elszámolás) és a terhelésben eltolt kifizetés összekapcsolásának kutatási lehetősége, nem végleges protokollszabály. Vizsgálandó a jogosultak egyedi, nem tranzakciószám szerinti meghatározása; az összes tárca blokkonkénti bejárása nélküli kumulatív nyilvántartás; determinisztikus, minden követelést előbb-utóbb rendező kifizetési sorrend; blokk-kapacitás, elmaradások és kerekítés kezelése. A jogosultság keletkezésének és a tényleges kifizetésnek az időpontja különbözhet. Az M06 korábbi technológiai alternatívái, ciklusai és elosztási arányainak vizsgálata változatlan. Első tanulmány: 14–17. közösségi érték, egyenlő és díjmentes visszaosztás; 28–29. egyszerűség, autonómia; megőrzés és technológiai kiegészítés. PROPOSED, nem INTEGRATED.

## 2026-12-09 – M06: részleges kifizetés és folytatólagos tartozásrendezés (PROPOSED refinement)
A projektgazda pontosítása: a rendszer sorrendben rendezi az egyéni közösségi követeléseket az adott blokkban kifizethető közösségi készlet erejéig. Ha egy követelés meghaladja a fennmaradó kifizethető összeget, részleges kifizetés történik, a fennmaradó követelés pedig megmarad és a következő blokkban folytatható. Példa: Béla 5, Józsi 3, Juli 8 UCSN követelésével és 13 UCSN blokkbeli kifizetési kerettel Béla 5, Józsi 3, Juli 5 UCSN-t kap, Juli 3 UCSN fennmaradó követelését a következő blokk(ok) rendezik. Szemléltető matematika: K_i=min(D_i,L_b), D_i'=D_i-K_i, L_b'=L_b-K_i, ahol D_i az elszámolandó egyéni követelés, L_b a még kifizethető közösségi keret, K_i a kifizetés. Az újonnan megszerzett részesedések külön hozzáadódnak a követeléshez. A kifizetési folyamat ott folytatódik, ahol megszakadt; az egyéni jogosultság megszűnése nem törli a már megszerzett követelést. A teljes fedezetet és az adott blokkban ténylegesen kifizethető összeget elkülönítve kell kezelni: a követelés fedezete nem számolható kétszer, és még fel nem szabadított jutalék nem költhető el előre. A példa meglévő közösségi követelések rendezését mutatja, nem további pénzkibocsátást. A determinisztikus kifizetési sorrend, kerekítés, új követelések és blokk-kapacitás kezelése technológiai kutatás tárgya; nincs új döntés az M06 arányairól vagy ciklusairól. Első tanulmány: 14–17. közösségi érték és egyenlő, díjmentes visszaosztás; 28–29. egyszerűség, autonómia; megőrzés és technológiai kiegészítés. PROPOSED, nem INTEGRATED.

## 2026-12-09 – M06: tárcalétrehozási sorrendű, folytatólagos kiosztás (PROPOSED refinement)
A projektgazda javaslata szerint a közösségi járandóságok kifizetési rangsora a tárcák létrehozási sorrendjéhez köthető. Javasolt technológiai megvalósítás: állandó, körkörösen bejárt sorrend, amelyben az új tárcák a sor végére kerülnek, a kifizetési mutató blokkok között megmarad, és a részben teljesített járandóság rendezése folytatódik a következő blokkban. A sor végén a feldolgozás visszatér az elejére; a sorrend nem befolyásolja a megszerzett részesedés nagyságát, és az egyéni jogosultság szünetelése nem törli a korábbi követeléseket. Nulla követelésű tárca átugorható. A tárca létrehozásának konszenzusszinten igazolható eseménye, az azonos időpontú létrehozások determinisztikus sorrendje, a már folyamatban lévő részfizetés alatt keletkező új követelések elkülönítése és a minden jogosultat belátható időben elérő ütemezés vizsgálandó. A sorban előrébb állók újabb járandóságai nem akadályozhatják tartósan a későbbiek kifizetését. A körkörös megoldás és részletszabályai kutatási javaslatok, nem új elfogadott protokollszabályok. Első tanulmány: 15–17. aktivitásalapú, egyenlő és díjmentes visszaosztás; 28–29. egyszerűség, autonómia; megőrzés és technológiai kiegészítés. PROPOSED, nem INTEGRATED.

## 2026-12-09 – M06: időablakos, lezárt tárcalistájú kiosztási kör (PROPOSED refinement)
A projektgazda új követelménye: a folyamatos kiosztásnak meghatározott teljesítési időablakkal kell rendelkeznie, hogy a tárcák számának növekedése ne húzza el korlátlanul az újrakezdést. Javasolt megvalósítás: a kiosztási kör kezdetén rögzített tárcalista és az elszámolandó járandóságok pillanatképe (létrehozási sorrend); az új tárcák és az újonnan megszerzett részesedések a következő körben számolandók el, miközben a jogosultság szerinti követelés folyamatosan keletkezik. A kör időben korlátozott, korábbi befejezés esetén új kör indítható. A határidőig nem teljesített követelések megmaradnak, elsőbbségi elszámolásuk vizsgálandó úgy, hogy más követelések se szoruljanak ki tartósan. A teljesítési időablak hossza még nincs elfogadva; 30 nap az összehasonlítandó kiinduló javaslat, nem azonos a meglévő 30 napos gazdasági ciklussal vagy a tárcánként eltolt kifizetési időponttal. A határidő betarthatósága függ a rendelkezésre álló fedezettől, a felszabadítható készlettől, a blokktermeléstől, a blokkok kifizetési kapacitásától és a jogosultak számától. A technológiai kutatásban mérendő a kifizetési késés, körhossz, hátralék, feldolgozási kapacitás és a terhelés növekedése. Az időablak nem jogosít fel pénzkibocsátásra, korábbi követelés törlésére vagy előre nem felszabadított készlet felhasználására. Első tanulmány: 15–17. egyenlő, időarányos és díjmentes visszaosztás; 28–29. egyszerűség, autonómia; megőrzés és a kifizetési folyamat időbeli konkretizálásának kutatása. PROPOSED, nem INTEGRATED.

<a id="eco-r004-recipient-deduction"></a>
## 2026-12-17 – ECO-R004/Q68: fogadói jutalékrész levonhatósága (ACCEPTED, részleges)

Projektgazdai döntés: „Le vonható az utalásból az osztott jutalék.” A megosztott közösségi jutaléknál a fogadó önként vállalt része levonható a beérkező utalásból; e részhez nem kell előzetes külön fogadói fedezet. A beérkező és a nettó jóváírt összeg különbözik a jóváhagyott fogadói résszel. Mindkét fél előzetes jóváhagyása szükséges. Az [ECO-R004](../../research/hu/2026-12-05_kozos_jutalek.md) más gazdasági és technológiai döntései nyitottak: az ajánlat pontos bruttó/nettó jelentése, a megosztási arány és kulcs, a maradék atom, U viselője, M02–M05, lejárat, visszavonás, hálózati atomi elszámolás. Az M01 küldőoldali díjviselés alapmodellje és az éles integráció státusza változatlan. ACCEPTED a fogadói hozzájárulás finanszírozására; PARTIAL ECO-R004, nem INTEGRATED.

<a id="eco-r004-fixed-half"></a>
## 2026-12-17 – ECO-R004/Q68: rögzített 50/50 jutalékmegosztás (ACCEPTED, részleges)

Projektgazdai döntés: „Rögzített 50/50.” A megosztott közösségi jutaléknál a küldő és a fogadó egyenlő hányadot, 50–50%-ot vállal; a megosztási arány nem választható. Mindkét fél előzetes jóváhagyása szükséges. A fogadói saját rész a beérkező összegből levonható. A páratlan egész atom maradékának kezelése külön döntést igényel. A díjkulcs, az üzemeltetési díj U viselője, az ajánlat bruttó/nettó jelentése, M02–M05, lejárat, visszavonás és hálózati atomi elszámolás továbbra is nyitott. A szokásos M01 fizetésben a küldő állja a teljes díjat, változatlanul. ACCEPTED a megosztási arányra; PARTIAL ECO-R004, nem INTEGRATED.

<a id="eco-r004-settlement"></a>

## 2026-12-21 – ECO-R004/Q68: a megosztott utalás elszámolása (ACCEPTED)

A kérelem bruttó összege T. A közösségi jutalék kulcsa 0,5%, megosztása fix 50/50. Az egész atomokban kifejezett J jutalékból a küldő lefelé kerekített felet fizet; a fogadó viseli az esetleges páratlan maradék atomot is. A fogadó része levonható a beérkezésből. A külön U üzemeltetési díjat a küldő fizeti. A küldő kimenő referenciaforgalma T, a fogadó bejövő referenciaforgalma a tényleges nettó jóváírás. 1000 UCSN kérelemnél a küldő terhelése 1002,50 + U, a fogadó jóváírása 997,50, a közösségi jutalék 5 UCSN. A referenciák 1000 és 997,50 UCSN. A kérelmet mindkét fél jóváhagyja.
