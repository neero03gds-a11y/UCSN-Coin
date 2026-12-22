# UCSN rendszer – képességek a blokk terjesztésétől a fizetésig

2026. december 22. · UCSN-Coin, `prototype` ág. Az **S05** az önálló folyamatokkal és saját adatbázisokkal működő zárt R2-P9 v2 teszthálózat. A **rendszerlabor** az R2-P9 v1, az R2-P9 v2 és a DAG-2 összehasonlítható futtatója. A **rétegpróba** egy megnevezett mechanizmust vizsgál meghatározott topológiával és terheléssel. A **v3** külön fejlesztési ágon követhető. A projekt jelenleg kutatási és teszthálózati szakaszban van. [A prototípusok áttekintése][overview] · [S05 hálózati útmutató][kit]

**Tartalom** · [Védelem és a Wallet kapcsolata](#vedelem) · [Blokkgráf](#blokk) · [Blokkterjesztés](#terjesztes) · [Adaptív kommunikáció](#utkereses) · [Konszenzus és bányászat](#konszenzus) · [Fizetés](#fizetes) · [Gazdasági motor](#gazdasag) · [Közösségi funkciók](#kozosseg) · [Helyreállítás](#helyreallitas) · [Mérések](#meresek)

<a id="vedelem"></a>

## A Wallet és a Coin közös működése · 2026. december 22.

**Mit garantál a vizsgált rendszer?** A lezárt fizetés azonosítója és a fogadó jóváírása összetartozik. A foglalás idején a címzett még nem költheti el az összeget. Megszakításkor a résztvevők az eredeti megbízás állapotát ellenőrzik. Az ismételt beadás után ugyanahhoz az azonosítóhoz egy jóváírás maradt mind a négy főkönyvben. A négy példány ugyanazt a könyvelési eseményt tárolja.

| Védett adat vagy művelet | Milyen hibát előzünk meg? | Hogyan működik és hol ellenőrizhető? |
|---|---|---|
| A hálózat és a tag azonosítása | Más hálózat, téves csomópont vagy korábbi lekérdezés válasza ne igazoljon fizetést. | A hálózatazonosítót a közös induló állapothoz, a tagokhoz és a fizetési szabályokhoz kötjük. A tárca ellenőrzi a várt tagkulcsot és a kéréshez kötött Ed25519-aláírást. Az első profilt ellenőrzött csatornán kell átadni. [Coin-kiszolgáló][node-code] · [Tárcakliens][wallet-client] |
| A gépek közötti forgalom | Az útvonalhoz hozzáférő fél ne tudja kiolvasni a fizetési adatokat vagy észrevétlenül átírni a szállított üzenetet. | Az S05 tesztátjáró és a Windows helyi közvetítője TLS 1.3-at használ. A kliens az előre átadott tanúsítványt ellenőrzi. Az alap Coin RPC a saját gép visszacsatolási címén maradt. A TLS a labor szállítási megoldása, a Coin közvetlen TCP-portjára nem terjed ki. [Átjáró][wallet-link] · [Indítás][wallet-nodes] |
| Bolti QR és foglalás | Két fizető közül csak az lásson igazolt sikert, akinek a megbízása teljesült. | A fogadó aláírja a kérést. Az első igazolt foglalás lezárja a kérésazonosítót. A tárca a saját fizetésazonosítót egyezteti a fogadó végleges igazolásával. A másik vevő foglaltságot lát. Újrahasználható címre több külön fizetés továbbra is lehetséges. [Fizetési szabály][pr] · [Tárcaellenőrzés][wallet-proof] |
| Elszámolás és helyreállítás | Egy megszakadt kapcsolatból ne keletkezzen új terhelés vagy korai jóváírás. | A foglalás, a terhelés és a jóváírás egymáshoz kötött igazolásokat kap. A három szavazóból kettő szükséges. A csomópont a tartós állapotból folytat, a végleges blokkot és az egyenleget együtt menti. Újraindítás előtt és után egyeztek a nyugták, az aláírók és az egyenlegek. [Elszámolás][settle] · [Helyreállítás][tests] |
| Nyugta és egyenleg elérése | A tárca egyetlen lassú vagy kieső átjáró miatt ne mutasson téves meghiúsulást. | A tárca előre ismert, ellenőrzött taghoz csatlakozhat. Az eredeti fizetés nyugtáját kéri le. A már aláírt befogadót nem cseréli ki. A nyugta másodlagos olvasása nem pótolja a blokképítőt vagy a szavazati többséget. [Útvonalváltás][wallet-recovery] |
| Kulcsok és újraindítás | A kulcs elvesztése ne tegye elérhetetlenné a függő fizetést. | A csomópont saját helyi azonosítót és adatbázist tart fenn. A fizető kulcsa a tárcában marad. A páros teszt a jelmondatos tár mellett külön titkosított naplóban őrzi a kérelmet és a nyugtát. Lezárásig megőrzendő a kulcs, a hozzáférés és a megbízás. Fennmaradó egyenlegnél továbbra is szükség van a kulcsra. [Tárcafunkciók][wallet-list] |
| Blokképítők és tesztpool | Ugyanaz a munkafeladat vagy megismételt találat ne okozzon dupla elszámolást. | A Q18 próbában két külön blokkazonosító és egyetlen fizetési jóváírás keletkezett. A Q19-próba a találat tárolása után újraindította a helyi tesztpoolt. Az ismételt beadás azonos visszaigazolást adott. Mindkét ellenőrzés külön, egygépes laborban zajlott. [Poolprotokoll][pool] · [Q19-próba][pool-test] |

**Mit mértünk?** A kétgépes hálózat három szavazóból és egy olvasóból állt. A Macen egy blokképítő működött. A tartós főkönyv két fizetése megmaradt az átállás után. A három külön TLS-mérési körben összesen 36 fizetés és 12 rendszerüzenet zárult le. A 33 mesterséges késleltetés nélküli fizetés mediánja 552,5 ms, a p95 827,9 ms volt a beadástól az ellenőrzött nyugtáig. A korábbi 165 helyett 68 nyugtalekérdezés kellett, miközben a medián 60,4 ms-mal nőtt. [Mérési feltételek és döntések][wallet-report] · [Mérési adatok][wallet-data]

**Mi a következő próba?** A két gép most szándékos laborfeltétel. A Windows kiesése egyszerre két szavazót érinthet, a Mac kiesése az egyetlen aktív befogadót érinti. A későbbi háromgépes elrendezésben a Mac, a Windows és a Lubuntu egy-egy szavazót kapna. Két külön befogadóval, közvetlen kapcsolatban maradó szavazókkal és két tesztpoollal kell ellenőrizni az egygépes kiesést. A közös router kiesése ettől külön eset. A mobilinternet, a valós bányászati eloszlás és a tartós üzemi terhelés még nincs igazolva.

A mérés Coin-verziója `841bc6f863d05e21760c95f4684ae94d307d0dbb`, a Wallet-verzió `7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2`. A Coin jelen frissítése a funkciólistát pontosítja. A tárca és a laborátjáró módosításait a Wallet repó tartalmazza.

<a id="blokk"></a>

## 1. Blokkgráf, genezis és elődválasztás

A **blokk elődhivatkozása** azt rögzíti, mely korábbi blokkokra épül az új blokk. A **kommunikációs kapcsolat** két csomópont között visz adatot. A **terjesztési fa** azt adja meg, hogy egy termelő blokkját melyik csomópont mely szomszédainak továbbítja. Ezért a fizetés útvonala megváltozhat anélkül, hogy a már elfogadott blokk elődei vagy pénzügyi eredménye megváltoznának. [Geometria][r2] · [Kommunikációs módok][modes]

| Képesség | Működés és hatókör | Forrás |
|---|---|---|
| Genezis és hálózati azonosság | Az S05 közös induló állapota a nyitóegyenlegeket, a szavazók nyilvános kulcsait és a fizetési szabályokat rögzíti. Ezekhez hálózatazonosító tartozik. A laborban a genezisből a közösségi rendszerüzenetek címe is előre kiszámítható. | [S05-konfiguráció][kit] · [Rendszercím][ss] |
| R2 térbeli gráf | A kutatási alap egy lapközepes köbös térbeli rács (FCC). Az új blokk két különböző koordinátájú, helyben már elfogadott elődöt választ egy-két rácslépésen belül. A választás az elérhető korábbi blokkok körét bővíti. Egy gördülő időablakból további időbeli előd is felvehető, ha új előzményt tesz elérhetővé. | [R2 kiválasztási szabályok][r2] |
| P9 és DAG-2 | A P9 indexelt, bitmaszkos eljárással gyorsítja ugyanazt az R2-rangsort. A DAG-2 kontroll térbeli közelségi megkötés nélkül választ két elődöt. A közös pénzügyi bemenet lehetővé teszi a szerkezet hatásának összevetését. | [P9 ellenőrzése][p9] · [Három változat][overview] |
| Blokképítés és tartalom | A termelő helyben ismert előzményekből választ. A labor sorosított blokkjához koordináta, elődhivatkozások, tranzakciók és ellenőrizhető igazolások tartoznak. Rendszerüzenet és az abból számolt állapotlenyomat is bekerülhet. Kizárólag rendszerüzenetet hordozó blokk is építhető. | [Blokképítő][wire] · [Rendszerüzenetes blokk][ss] |
| Azonos koordinátájú blokkok (Q18) | Opcionális S05-szabály. Két független bányász azonos koordinátán talált érvényes blokkja külön azonosítóval megmaradhat. A közös utaláshoz egy elszámolás tartozik. A késői befogadás opcióval a következő lezárás még átveheti a második blokkot és rendezheti a félretett díjrészt. | [Natív S05][s05] · [Sorrend és díjfelosztás][q18] |
| Szabad blokképítés és téridő (v3) | Külön tesztprofil. A termelő FCC-koordinátát adhat meg, vagy determinisztikus szomszédot választhat. Kérhet 2D, 3D, időablakos vagy szabad elődválasztást, illetve a költségalapú választóra bízhatja a módot. A társak a módot, időt, koordinátát és elődöket újraellenőrzik. A hosszú előzményen mért költség nyitott. | [v3 megvalósítás és próbák][v3] |

<a id="terjesztes"></a>

## 2. Blokkterjesztés és helyi elfogadás

Az ábra egy termelő két terjesztési ágát szemlélteti. C már összeállította a blokkot, de az előd pótlásáig vár az elfogadással. D ugyanazt a blokkot a saját, teljes előzményéből azonnal ellenőrizheti.

```mermaid
flowchart TD
    P["Termelő"] --> A["A továbbító"]
    P --> B["B továbbító"]
    A --> C["C összeállítja a blokkot"]
    B --> D["D összeállítja a blokkot"]
    C --> W["Hiányzó előd pótlása"]
    W --> V["C helyben ellenőrzi és menti"]
    D --> U["D helyben ellenőrzi és menti"]
```

1. **Szétküldés.** A 64 csomópontos terjesztési laborban minden forráshoz saját, szélességi bejárással felépített, elágazó fa tartozik. Egy csomópont a fa következő ágaira továbbít. A mérés külön rögzíti az első helyi és az összes résztvevőn megtörtént elfogadást. [Terjesztési fa][modes] · [Elfogadási idők][wire]
2. **Szállítás.** A sorosított próbában a blokk számozott darabokra bomlik. A fogadó ellenőrzi a darabokat, összeállítja a bájtokat és ellenőrzi a teljes tartalmat. Az ütemező az egyes ugrások tényleges kereteit, bájtjait, port- és CPU-használatát számolja. [Blokkdarabok][block] · [Közös hálózati ütemező][sched]
3. **Helyi ellenőrzés.** A csomópont a saját előzményei alapján ellenőrzi a blokkot, a szülőhivatkozásokat és a bizonyítékokat. Hiányzó elődnél várakoztatja a blokkot, majd az előzmény beérkezése után újra megvizsgálja. A hibás blokkot elutasítja, a már elfogadott példányt felismeri. [Helyi blokktár][block] · [Elfogadási folyamat][wire]
4. **Továbbhaladás és pótlás.** Az S02-próbában az előző blokk terjesztése alatt már indulhat a következő köteg sorrendi szavazása. A következő pénzügyi végrehajtás megvárja az előző könyvelést. A visszatérő olvasó lekéri a kimaradt blokkokat és saját állapotából ellenőrzi őket. [Átfedő blokkterjesztés][pub] · [Olvasó felzárkózása][rec]
5. **Natív S05-szinkron.** Egy új szavazó vagy olvasó TCP-n kérheti le a következő lezárást egy elérhető társtól. Ellenőrzi a hálózatot, az előző lezárást, a blokkot és a szavazatokat, újraszámolja a főkönyvet, majd együtt menti a lezárást és az egyenlegeket. Ez az önálló node-okkal kipróbált terjesztési út. [S05 csomópont][s05]

<a id="utkereses"></a>

## 3. Kommunikáció és adaptív útkeresés

| Helyzet | Mit tesz az UCSN? | Megvalósítás |
|---|---|---|
| Háromféle forgalom ugyanazon a fizikai hálózaton | A felhasználói kérések (USER), a rendszerüzenetek (SYSTEM) és a blokkok (BLOCK) külön várakozási sorokat kapnak. A **8+1+1** kísérletben egy küldő–cél párhoz legfeljebb nyolc felhasználói útvonaljelölt, egy rendszerútvonal és az elágazó blokkterjesztés tartozik. A három osztály a közös él- és portkapacitáson osztozik, a szabad keret kölcsönözhető. | [Kommunikációs módok és kvóták][modes] · [Kölcsönözhető utak][borrow] |
| Régión belüli és régiók közötti forgalom | A T01 modell helyi szomszédságokat és távoli gyorskapcsolatokat használ. A többútvonalas továbbítást azonos kapcsolatszám és sávszélesség mellett méri. A v1 és a DAG-2 összehasonlítási hálózatában 536 irányított él van, a v2 modellben a rendszerüzenetek 20 további irányított élt kapnak. Azonos összkapacitáshoz külön kontroll tartozik. | [Regionális továbbítás][multi] · [Prototípusok][overview] · [Azonos kapacitás][eq] |
| A közvetlen út terhelt | A determinisztikus választó a rendelkezésre álló első szomszédoktól hurokmentes folytatásokat képez, és a várható költség és idő szerint rangsorol. A forráshelyi USER-próba ismert stabil vagy egyeztetett gyorskapcsolattal indulhat, és korlátozott kerülőt enged. A választáshoz helyi megfigyeléseket használ. | [Determinisztikus szervezés][organ] · [Forráshelyi nyitott útkeresés][open] |
| Változik egy szomszéd vagy szolgáltatás elérhetősége | A helyi szabály figyeli a közvetlen szomszéd válaszait, a kapcsolat és a CPU várakozását, valamint az adatok frissességét. Az időtúllépést elérhetetlenség gyanújaként kezeli. A távoli útszakasz költsége becslés. Az S05 szavazói aláírt, sorszámozott címhirdetéseket cserélnek és mentenek, így a tárca vagy az olvasó indulás után is találhat elérhető társat. | [Helyi szomszédszabály][neigh] · [S05 társkeresés][s05] |
| Tartós torlódás két régió között | A rétegpróbák terhelési ablak, várható időnyereség és szabad port alapján rendeznek át vagy hoznak létre gyorskapcsolatot. Az eredeti éleket megőrző változat csak a hozzáadott él megszüntetését engedi meg, annak kiürülése után. A két végpont a meglévő hálózaton kéri és nyugtázza a nyitást vagy a lezárást. Nyugtavesztéskor az azonos sorszámú kérést korlátozottan újraküldik. A fogadó ugyanazt a műveletet másodszor is nyugtázhatja újabb kapcsolat létrehozása nélkül. | [Torlódásvezérlés][choke] · [Kapcsolatbővítés][grow] · [Egyeztetés][nego] · [Újrapróbálás][retry] |
| Helyi térkép és munkamegosztás | A térképes kísérletben a fogadó az elfogadott blokkokból ismeri meg a kibocsátó és szomszédai helyét. Hiányos térképnél a jelöltútvonalakhoz tér vissza. A regionális munkamegosztás olvasási vagy előkészítő számítást küldhet szabad kapacitású segítőhöz, majd visszakéri az eredményt. A számlaírás jogosultsága a pénzügyi végpontnál marad. | [Helyi térkép][modes] · [Munkamegosztás][helper] · [Regionális állapot][regions] |
| Gyors rendszerüzenet más forgalom mellett | A v2 Q17-kísérlet külön mérte a részmunkakérés oda-vissza útját. A kölcsönözhető 6,25%-os CPU-kerettel a vizsgált 12-ből 12 válasz a 120 szimulációs időréses határon belül érkezett. A fizetési, blokk- és rendszerforgalom késleltetését is mérték. Ezek a konkrét terhelés eredményei. | [CPU- és útvonalpróba][cpu] |
| Elvész a foglalási jelzés | A gyorsértesítési kísérlet közvetlenül küldi az igazolást. A fogadó ellenőrzi és tartós mentés után nyugtázza. Nyugta hiányában az újrapróbálás a közvetlen út éleit elkerülő útvonalon halad. A közös utolsó kapcsolat kiesését modellező próbában így mind a 84 igazolás célba ért. | [Tartalékút és mérési feltételek][fallback] |
| A tárca befogadót keres | A tárca saját ismert belépési pontból indul, ellenőrzi a hálózati kötést, a szavazó azonosítóját és a végleges állapot frissességét. Az elérhető jelölteknél válaszidőt mérhet, és figyelembe veheti a fogadó által ajánlott csomópontot. Ez a fizetés első hálózati lépése. | [Tárcaoldali csomópontválasztás][wroute] |

<a id="konszenzus"></a>

## 4. Konszenzus, bányászat és blokkjogosultság

| Képesség | Mi történik? | Forrás |
|---|---|---|
| Kérelembefogadás és sorrend | A laborban az L2 a hiteles kérelmek kötegsorrendjére gyűjt szavazatokat. A befogadási próba eltérő függő sorokat egyeztet. A fennmaradt, aláírt kérelmek továbbíthatók, minden példány elvesztésekor az eredeti küldő adhatja be újra. | [Befogadás][admission] · [Sorrendi igazolás][order] |
| Szavazói küszöb és holtverseny | S05-ben azonos jelöltre a három szavazó közül kettő egyező szavazata kell. Három különböző első szavazat esetén a második kör a három aláírt első szavazatból és a magasság szerint forgó termelői sorrendből indul. Két eltérő szavazat önmagában még kevés. | [S05 körváltás][s05] · [Szavazási szabály][memp] |
| Közös idő | A rendszerlabor három aláírt időminta mediánjából képez logikai időt. A protokoll ideje vezérli a referencia- és jogosultsági ablakokat. A milliszekundumos profil azonos időponthoz tartozó események sorrendjét és a ciklushatárokat is teszteli. | [Közös futtató][overview] · [Időfelbontás][s022] |
| Bányászati ágak | A prototípus külön vizsgálja a közvetlen SHA-256d kontrollt, a Bitcoinhoz kapcsolt AuxPoW-t, a KAWPOW és a RandomX ágat. A csomópont a kiválasztott ághoz ellenőrzi a blokk munkabizonyítékát. A Bitcoin-integráció regtesten fut, a dokumentált KAWPOW csomagpróba CPU-s referencia-megvalósítást használ. | [Többágú ellenőrzés][mining] · [S05 feltételek][kit] |
| Ágankénti nehézség és kapacitásfigyelés | A v2 aktív profilja 48 blokkos aktivitási ablakkal szabályozza az ágak célértékeit. A Q17-kísérletek a részmunkák ritkulását, másik szomszédon lekérhető friss mintát, több pool egyidejű vizsgálatát és a kapacitás visszatérését modellezik. Az elmaradt válasz oka lehet útvonalkésés is. | [Célértékek][target] · [Kapacitásjelek][tele] · [Másik szomszéd][partial] · [Több pool][multiPool] |
| Külső bányász és pool | A pool eltárolja a feladatot és célértékeit. A kliens részmunkát vagy blokkértékű találatot ad be és nyugtát kap. Elveszett nyugta után ugyanaz a beadás azonosítható. A kiválasztott bizonyíték újraindítás után is továbbítható. A Bitcoin Core kiesése alatti próba a többi ágon folytatta az UCSN-blokképítést. | [Q19 feladatok és kiesés][pool] |
| Blokkjutalom és díjrész | A főkönyv a jóváhagyott blokkhoz rendeli a bányász jutalmát és díját. A Q18 próbában az érvényes második bányász járandósága is követhető. A pool részmunkanyugtája, a pool belső díjazása és az UCSN főkönyvi jóváírása külön elszámolás. | [Blokkcsoport díjelszámolása][q18] · [Pool kapcsolat][kit] |

<a id="fizetes"></a>

## 5. Egy bolti fizetés végrehajtása

| Lépés | Mi történik a hálózaton? | Mit tekinthet igazoltnak a fogadó? |
|---|---|---|
| 1. Kérés | A tartós kérés azonosításához a hálózat, a fogadó, az összeg és a kérésazonosító tartozik. A fizető megbízásának külön fizetésazonosítója van. A fogadó csomópontjának azonosítója a tárcának útvonalajánlást is adhat. A bolt a saját kéréséhez nem igényli előre a fizető címét. Az új S05 hálózatokon a szabály alapértelmezett, az összevont Wallet fejlesztői ágán a két vevő jóváhagyását is ellenőriztük. | A fizetési kérés még nyitott. [Hálózati szabály][pr] · [QR a tárcában][qr] |
| 2. Ajánlat és aláírás | A befogadó ajánlatot ad. A küldő ellenőrzi az összeget, a fogadót, a díjakat és a teljes terhelést, majd saját kulcsával jóváhagyja. A csomópont az aláírást, a hálózati kötést, a megbízás feltételeit és a rendelkezésre álló fedezetet ellenőrzi. | Az aláírt megbízás beadható. A foglalási igazolás még külön lépés. [Fizetési szabályok][pay] · [Befogadás][s05] |
| 3. Foglalás | A kiválasztott jelölthöz kapcsolt foglalás két szavazói igazolással csökkenti a küldő elkölthető fedezetét. Az első igazolt foglalás lezárja a fizetési kérést. Más, közben lezárt blokkok önmagukban nem járatják le. | **Ez a bolti gyors visszajelzés.** Ellenőrizhető, mely kéréshez mekkora összeget foglaltak. A fogadó oldalán az összeg még függő. [Értesítési igazolás][s05] · [Egyszeri teljesítés][pr] |
| 4. Terhelés | A résztvevők az előző fázishoz és ugyanahhoz a blokkhoz kötött aláírásokkal igazolják a küldő terhelését. A napló rögzíti az elért fázist, így megszakítás után az eredeti megbízás folytatható. | Követhető az elszámolás állapota. [Elszámolási fázisok][settle] · [Megszakítási próba][tests] |
| 5. Jóváírás és végleges nyugta | A jóváíráshoz is két érvényes szavazat kell. A node egy adatbázis-tranzakcióban írja ki a végleges blokkot és egyenlegeket. A függő foglalás megszűnik, a bejövő összeg elkölthetővé válik. | A végleges nyugta és az egyenleg egyeztethető. Ugyanazon megbízás ismételt beadására ugyanaz a végleges nyugta kérhető vissza. [Natív véglegesítés][s05] |
| 6. Újracsatlakozás vagy másik fizető | A kérés aktuális állapota azonosítóval visszakereshető. A tárcaoldali próbában új jóváhagyás előtt ellenőrzik, teljesítette-e már valaki. Bizonytalan kimenetelnél az eredeti aláírt megbízás ismételhető. | A lezárt kéréshez új fizető sem hozhat létre második jóváírást. [Csomóponti próba][pr] · [Mentett utalás][qr] |

**Mikor kötelező a folytatás?** A közös rendszerlabor szabálya az igazolt foglaláshoz és az értesítés, illetve az elszámolás elindításához köti a teljesítési kötelezettséget. A fogadó tárolási nyugtája késhet vagy elveszhet. A fennmaradó kötelezettséget az újraindult rendszer a mentett bizonyítékból folytatja, amikor ismét eléri a szükséges résztvevőket. [Kötelező teljesítés és megszakítási próbák][commitment]

**Számpélda a mért S05-próbából.** 1 000 000 atom vételár, 0,50% jutalék és 5 atom üzemeltetési díj mellett a küldő foglalása 1 005 005 atom. Az 5 000 000 atomos induló egyenlegéből ekkor 3 994 995 atom elkölthető. A lezárás után a címzett végleges egyenlege 1 000 000 atom. A leállítás és az eredeti megbízás ismételt beadása mellett is egy jóváírás született. [Csomóponti jegyzőkönyv][s05]

**Fogadás bezárt tárcával.** A címzett közvetítője ellenőrizheti a hálózati igazolást, és foglalási értesítést készíthet a tárcafolyamat leállítása után is. A teljes Cake iPhone-szimulátoros próbájában egy rendszerértesítés, újranyitás után egyetlen bejövő tétel és 1 000 000 atom végleges egyenleg volt. A fizikai iPhone és az Apple internetes APNs-kézbesítése külön igazolást igényel. [Jegyzőkönyv és nyers eredmény][cake]

<a id="gazdasag"></a>

## 6. Gazdasági motor – M01–M10

A könyvelési egység az atom, 1 UCSN = 100 000 000 atom. A rendszer külön kezeli a közösségi jutalékot, az üzemeltetési díjat, a már kibocsátott összegek visszaosztását és az új kibocsátást. Az alábbi szabályok közös gazdasági motorjához az S05 csak a bekapcsolt hálózati profilban kínál tárcaműveletet vagy lekérdezést. [Döntési jegyzék][dec] · [Bekötött modellek és paraméterek][lab]

| Modul | Képesség | Forrás |
|---|---|---|
| M01 · Terhelés | Normál fizetéskor a fogadó a teljes vételárat kapja. A küldő terhelése a vételár, a közösségi jutalék és az üzemeltetési díj összege. A hálózat kezel normál 0,50%-os, feltételes 0,25%-os és önkéntesen magasabb kulcsot. A külön engedélyezett 50/50-es fizetésnél mindkét fél aláír, előre látszik a két jutalékrész, a nettó jóváírás és a teljes terhelés. | [S05 díjajánlat és megosztás][s05] |
| M02 · Referenciaforgalom | Legfeljebb 365 nap gördülő forgalma az alap. Elsődleges a beérkező forgalom, ennek hiányában a kimenő. A motor elkülöníti a tulajdonosi utalást, a díjakat és a közösségi járandóságot. | [Referencia szabályai][dec] · [Tárcaszámítás][wallet] |
| M03 · Kedvezmény hatása | A kedvezményesen küldött összeg, a referenciaforgalom és a referenciaidő határozza meg a visszaosztásból történő átmeneti kizárást. A fennmaradó időhöz az új kizárás hozzáadódik, tört nap is elszámolható. | [M01–M03 a laborban][lab] · [Igazolható kimutatás][reports] |
| M04 · Létfenntartási index | Egy tárca ciklusonként egy adatot adhat az alapélelmezés UCSN-ben kifejezett értékéről. A modell a medián körül szűr, a megmaradt adatokból átlagot képez, és kezeli a korábbi index továbbvitelét. | [Index szabályai][dec] · [Modell][lab] |
| M05 · Részvételi jogosultság | A modell a tulajdonos gazdasági aktivitását és kizárását követi. Harminc nap folyamatos inaktivitás után a jogosultság szünetel. A tulajdonos új aktivitása helyreállíthatja, a fennmaradó kizárás figyelembevételével. Az automatikus járandóság külön esemény. | [Jogosultsági döntés][dec] · [Tárcaszabályok][wallet] |
| M06 · Jutalékgyűjtés és visszaosztás | A motor 30 napig gyűjti a jutalékot, a következő időszakban időarányosan vezeti vissza. A tárcák kifizetési időpontjai eltolhatók. A ki nem osztható rész megmarad. A kumulatív számlálók külön tartják nyilván a jutalékból és az aktivitásból megszerzett részt. | [Időzítés és felhalmozás][s022] · [Elosztás][econom] |
| M07 · Normál kibocsátás | A modell külön normál keretet és felezési ciklusokat vezet. Az újonnan kibocsátott összeg, a bányász jutalma és a még rendelkezésre álló keret külön követhető. | [Kibocsátási modell][lab] |
| M08 · Aktivitási kibocsátás | Az első lépcső előzetes aktivitás nélkül indulhat. A dokumentált modellben a második ciklus végétől legalább 10% jutaléknövekedés indít egy új lépcsőt a következő ciklusra. Ellenkező esetben a hátralévő sor eltolódik. Az aktivált lépcső részesedése 33% bányász és 67% közösség. | [Lépcsők és feltételek][overview] |
| M09 · Ciklus- és szezonhatár | A jutalék beszedéskori rendeltetését későbbi visszavezetéskor is megőrzi a motor. A két kibocsátási keret kifutásáig a visszaosztott jutalék a jogosult tárcáké. Utána a modell 33% bányászati és 67% közösségi részt számol. A visszavezetett jutalék elszámolásakor a teljes készlet megmarad. | [Szezonhatár példával][overview] |
| M10 · Fenntarthatóság | A kutatási futtató a bányászbevételt a forgatókönyv szerinti üzemeltetési költséggel veti össze. A tényleges hardver- és energiaköltség, valamint a dinamikus üzemeltetési díj végleges képlete nyitott. | [Gazdasági értelmezés][lab] · [Mérési feladatok][questions] |

A készlet és a blokköz a mérési profil része. A rendszerlabor például 30 milliós keretet használó forgatókönyvet és 180 milliárdos DAG-referenciát is kezel. A rövidített ciklusokkal futó profil a felezést, a keretkimerülést és a kerekítési maradékokat teszi vizsgálhatóvá. [Gazdasági forgatókönyvek][lab]

<a id="kozosseg"></a>

## 7. Tárcalekérdezések, közösségi rendszer és segélyezés

| Képesség | Mit szolgáltat a rendszer? | Forrás |
|---|---|---|
| Egyenleg és előzmények | Végleges, elkölthető és foglalt egyenleg, függő beérkezés, lapozható bejövő és kimenő tételek, azonosító szerinti nyugta és két tárca közötti korábbi teljesült utalás ellenőrzése. A kliens a szavazói és elszámolási bizonyítékokat a várt hálózathoz köti. | [S05 tárcalekérdezések][s05] |
| Saját gazdasági adatok | A tárca az adott lezáráshoz kötve ellenőrizheti saját referenciaforgalmát, kizárását, jogosultságát és a megszerzett, kifizetett vagy függő járandóságát. A hálózati profil választja ki, hogy ez a kimutatás elérhető-e. | [Gazdasági igazolás][reports] · [Tárca API][s05] |
| Névjegy és rendszercím | A tulajdonos aláírt rendszerüzenettel közzéteheti, verziózhatja és visszavonhatja a profilját. A korábbi változatok visszakereshetők. A rendszercímhez külön névtér tartozik, a közzététel adatdíja elkülönül a fizetési jutaléktól. | [Genezishez kötött cím][ss] · [Közösségi műveletek][system] |
| Adathitelesítés és bizalom | Egy szervezet névjegyadatainak egyezése és a szervezet megbízhatósága külön szavazatsor. Adatszavazathoz a node vizsgálja a 30 napon belüli tulajdonosi gazdasági aktivitást. Bizalmi szavazathoz a két tárca közötti végleges utalást ellenőrzi. Az eredmény és előzménye visszaolvasható. | [S05 jogosultsági próbák][s05] · [Állapotindex][s022] |
| Önkéntes kilépés | A tulajdonos megszüntetheti közösségi részvételét. A kilépett tárca pénzt továbbra is küldhet és fogadhat. Kilépés utáni küldéskor a támogatott profilban az alapjutalék 0%, az üzemeltetési díj megmarad. | [Kilépés és következő utalás][s05] |
| Közvetlen támogatás | A projekt elfogadott folyamata szerint a támogató a szervezet által nyilvánosan megadott tárcacímhez kérhet névjegyet, majd normál M01-utalással fizethet. A kedvezményezett felkutatása a közzétett címen alapul. | [Q71 segélyezési döntés][questions] · [Névjegy][ss] |

<a id="helyreallitas"></a>

## 8. Hibatűrés, tartós adatok és üzemeltetés

| Hiba vagy feladat | A rendelkezésre álló képesség | Forrás |
|---|---|---|
| A küldő vagy az egyik szavazó leáll | Az aláírt szavazat és az elszámolási fázis lemezre kerül. A node a megmaradt igazolásból és a társaktól kapott adatokból folytat. A teszt a már igazolt terhelés utáni teljes szavazói leállást is lefedi. | [Natív helyreállítás][s05] · [Foglalás utáni teljesítés][commitment] |
| Hálózati szakadás | Az S06 névterekben futtatott három külön szavazót. Egy leválasztott szavazó mellett a működő pár véglegesített. Teljes 1+1+1 szakadásban a megbízás függő maradt. Visszacsatlakozáskor egyezett az állapot és az eredeti nyugta. | [S06 mérés][s06] · [Szakadási teszt][roll] |
| Hiányos köteg vagy félbeszakadt szavazás | Az S02 külön próbálja a hiányzó eredeti kérelem, az eltérő függő sor, a részben meglevő sorrendi igazolás és a megszakított könyvelés helyreállítását. A pénzügyi eredmény a szabály szerint igazolt sorrendből épül újra. | [Befogadás][admission] · [Sorrend pótlása][order] · [Leválasztott pénzügyi végpont][partition] |
| Késve felzárkózó olvasó vagy elveszett nyugta | Az olvasó saját előző blokkjából ellenőrzi a hiányzó lezárásokat. Az eredeti fizetés nyugtája másik csomóponton is visszakereshető. A gyorsértesítési labor a címzett tartósan mentett igazolását is felhasználta a hiányzó foglalás pótlására. | [Olvasó felzárkózása][rec] · [Értesítési helyreállítás][notice] |
| Adatbázis, index és visszajátszás | Az önálló node saját kulccsal és SQLite-adatbázissal indul. A labor két egyező naplóból újrajátssza a blokkokat és az egyenlegeket. A rendszerüzenetek indexét a blokkal együtt menti, az index újraépítését és a megszakadt írást külön ellenőrzi. | [Ellenőrzőpontok][checkpoint] · [Index és újraépítés][s022] |
| Konfiguráció és frissítés | Az S05 készletben kulcs és közös konfiguráció hozható létre, indíthatók a szavazók és az olvasó, majd összevethetők a három szavazó állapotai és nyugtái. Külön próba cseréli egymás után a régi és új node-csomagokat. A genezist módosító szabályok új hálózatazonosítót adnak. | [Indítócsomag és összevetés][kit] · [Gördülő frissítési próba][upgrade] |

<a id="meresek"></a>

## 9. Szimuláció, mérés és ismert határok

- **Párhuzamosság és terhelésszabályozás.** A labor egymást átfedő fizetési kötegeket, megszabott befogadási sorokat, torlódás miatti halasztást és újraküldést mér. A külön régióközi próba tartós előkészítés és véglegesítés vagy megszakítás mellett vizsgálja az atomi elszámolást. A többes foglalási kísérlet kezeli a szabad fedezetet, a lejáratot és a feloldást. [Párhuzamos könyvelés][over] · [Korlátos sorok][bench] · [Régióközi elszámolás][two] · [Többes foglalás][holds]
- **Költség és skálázás.** A mérésekben elkülönül a blokk összes fogadónál mért terjesztési ideje, a foglalás ideje, a véglegesítés, a CPU-munka, a port- és élterhelés, a bájtforgalom és a tartós tárhely. Az S06 a Linux hálózati névtereinek csatolószámlálóit is méri. A műveleti költség és a modellezett időrés külön érték a fizikai hardveren mért időhöz képest. [Erőforrás-mérések][cost] · [Tartós terhelés][load] · [S06 csatolómérés][s06]
- **Gazdasági és történeti visszajátszás.** Az önálló napi szimulátor történeti bemenetből és forgatókönyvekből számol. A rendszerlabor ugyanazokat a fizetéseket és gazdasági szabályokat futtatja három blokkstruktúrán, hibamentes és kieséses esetben. A parancssori futtató támogat közös tesztcsomagot, ellenőrzést, folytatást és történeti regressziót is. [Napi szimulátor][daily] · [Laborprofilok][lab] · [Parancsok][run] · [Történeti regresszió][history]
- **Kutatási változatok.** A régiók közti számításelosztás, a blokk-összevonás, a kapacitás szerinti kötegelés és az N-SN összehasonlító kísérletei külön visszakereshetők. Az N-SN kutatásból a közös R2-P9/DAG-2 hálózatszervező a determinisztikus útválasztást és a költségalapú kapcsolatkezelést használja. A v3 külön igazolja a szabad blokképítést. [Kapacitás és kötegelés][growth] · [Összehasonlító kísérletek][nref] · [Hálózatszervezés][organ] · [v3][v3]
- **Nyitott integráció.** A teljes fizikai hálózat tartós, földrajzilag elosztott terhelését, az energia- és fenntartási költségeket, a végleges díjképletet és a nyilvános teszthálózati kiadást a projekt továbbra is követi. Az egygépes labor, a három önálló node, a szimulátoros mobilpróba és a v3 ág eredményei az itt megjelölt környezetükben értelmezhetők. [Integrációs terv][integr] · [Sprintterv][sprints] · [Döntési és mérési kérdések][questions]

[overview]: README.md
[kit]: S05_TESTNET.md
[r2]: ../../simulations/computational/block_geometry/R2_SELECTION.md
[modes]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/THREE_MODES.md
[ss]: GENESIS_SYSTEM_ADDRESS.md
[p9]: ../../simulations/computational/block_geometry/I04_1_exact_P9/README.md
[wire]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_serialized_stage.py
[s05]: S05_NODE.md
[q18]: ../../experiments/mining/Q18_PEER_ORDER.md
[v3]: https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/r2-p9-v3/docs/prototype/V3_INTEGRATION.md
[block]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py
[sched]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_serialized_wire.py
[pub]: PUBLICATION_OVERLAP.md
[rec]: READ_REPLICA_CATCHUP.md
[borrow]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/BORROWABLE_ROUTES.md
[multi]: ../../simulations/computational/block_geometry/T01_multipath/README.md
[eq]: ../../experiments/equal_capacity/S03.md
[organ]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/DETERMINISTIC_NETWORK.md
[open]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3c3c2_open_route_wire.py
[neigh]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_local_neighbor_policy.py
[choke]: ../../simulations/computational/block_geometry/T03_2_congestion_control/README.md
[grow]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/ADD_ONLY_GROWTH.md
[nego]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3c3b_negotiated_wire.py
[retry]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3c3c1_retry_wire.py
[helper]: ../../simulations/computational/block_geometry/T02_worksharing/README.md
[regions]: ../../simulations/computational/block_geometry/T03_regional_state/README.md
[cpu]: ../../experiments/mining/Q17_CPU.md
[fallback]: ../../experiments/hold_notice/FALLBACK.md
[wroute]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/wallet/adaptive-payment-entry/integration/cake/README.md
[admission]: ADMISSION_RECOVERY.md
[order]: PARTIAL_ORDER.md
[memp]: ../../simulations/computational/system_lab/v2_rounds.py
[s022]: S02_2.md
[mining]: ../../experiments/mining/Q15_MULTI.md
[target]: ../../experiments/mining/Q15_WINDOWS.md
[tele]: ../../experiments/mining/Q17_TELEMETRY.md
[partial]: ../../experiments/mining/Q17_NEIGHBOR_PROBE.md
[multiPool]: ../../experiments/mining/Q17_MULTIPOOL.md
[pool]: ../../experiments/mining/Q19_POOL.md
[pr]: https://github.com/neero03gds-a11y/UCSN-Coin/pull/1
[qr]: https://github.com/neero03gds-a11y/UCSN-Wallet/pull/5
[pay]: ../../simulations/computational/system_lab/v2_payment.py
[settle]: ../../simulations/computational/system_lab/v2_settlement.py
[tests]: ../../simulations/computational/system_lab/test_v2_node.py
[commitment]: ../../experiments/hold_notice/COMMITMENT.md
[cake]: https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/tests/2026-12-21-v2/cake-bezart-tarca.md
[dec]: ../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md
[lab]: ../../simulations/computational/system_lab/README.md
[wallet]: ../../simulations/computational/daily_simulator/wallet.py
[reports]: ../../simulations/computational/system_lab/v2_economic_view.py
[econom]: ../../simulations/computational/daily_simulator/economy.py
[questions]: QUESTIONS.md
[system]: ../../simulations/computational/system_lab/v2_community.py
[s06]: S06_ROTATION.md
[roll]: ../../experiments/testnet/s06_partition.py
[partition]: PARTITION_SETTLEMENT.md
[notice]: ../../experiments/hold_notice/INTEGRATED.md
[checkpoint]: ../../simulations/computational/system_lab/checkpoint.py
[upgrade]: ../../experiments/testnet/s06_rolling_upgrade.py
[over]: PAYMENT_OVERLAP.md
[bench]: BOUNDED.md
[two]: ../../simulations/computational/block_geometry/T05_1_atomic_settlement/README.md
[holds]: ../../simulations/computational/block_geometry/T04_1_multiple_reservations/README.md
[cost]: RESOURCES.md
[load]: SUSTAINED.md
[daily]: ../../simulations/computational/daily_simulator/README.md
[run]: ../../ucsn.py
[history]: ../../simulations/computational/system_lab/historical.py
[growth]: ../../simulations/computational/block_geometry/I05_1_capacity_and_batch/README.md
[nref]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md
[integr]: ../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md
[sprints]: SPRINTS.md
[node-code]: ../../simulations/computational/system_lab/v2_node.py
[pool-test]: ../../experiments/mining/s05_pool_trial.py
[wallet-client]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2/integration/cake/keys/lib/ucsn_lab/ws03/s05.dart
[wallet-link]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2/integration/cake/checks/merchant_qr/network/secure_link.py
[wallet-nodes]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2/integration/cake/checks/merchant_qr/network/nodes.py
[wallet-proof]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2/integration/cake/keys/lib/ucsn_lab/ws03/economy.dart
[wallet-recovery]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7b0ec78591f5493bd37c4fd2bac8a5282cf9f9c2/integration/cake/keys/lib/ucsn_lab/ws03/recovery.dart
[wallet-list]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7bfeb9629da019fea2b5197cbf3a5118fd3ff95f/docs/hu/FUNKCIOK.md
[wallet-report]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7bfeb9629da019fea2b5197cbf3a5118fd3ff95f/integration/cake/checks/merchant_qr/2026-12-22-halozat.md#javitasok
[wallet-data]: https://github.com/neero03gds-a11y/UCSN-Wallet/blob/7bfeb9629da019fea2b5197cbf3a5118fd3ff95f/integration/cake/checks/merchant_qr/2026-12-22-recovery-tls.json
