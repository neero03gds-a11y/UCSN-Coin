# UCSN-Coin · Fejlesztési terv a nyilvános teszthálózatig

2026. december 15. · [English](SPRINTS.en.md) · [Nyitott kérdések](QUESTIONS.md) · [Rendszerleírás](README.md) · [Forráságak](SOURCES.md)

**A projektgazda az alábbi tíz lépés sorrendjét fogadta el.** A sprintenkénti felosztás, a lezárási feltételek és a mérési eljárások munkatervként szolgálnak. Az egyes sprintek időtartama a mérés és az eredmény függvénye. Az S10 végén egy külső résztvevő számára telepíthető tesztverziót és dokumentált indítási próbát várunk. Az éles hálózat indításáról külön döntés szükséges.

## Kiinduló állapot

- A [három prototípus](README.md) közös, egyfolyamatos laborban fut. Az I1–I2 eredményei a vizsgált modellben érvényesek. Az I3–I6 teljes lezárásához még kell egyidejű terhelés, teljes hibavizsgálat, mért hardverköltség és skálázási adat. [I1–I7 eredeti terv](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)
- A [korábbi C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) mindhárom ága, összevetése és I4b2a ellenőrzése sikerült. Rendszerenként 720 kérelem, 649 teljesítés, 71 elutasítás. A C5 sorrend és a C6 végrehajtás külön szakasz. A [24 rövid gazdasági próba](../../simulations/computational/system_lab/evidence/comparison.md) terhelése eltér.
- A [21 értesítési](../../experiments/hold_notice/README.md) és [36 tartalékút-próba](../../experiments/hold_notice/FALLBACK.md) külön kísérlet. Az S01 feladata a közös rendszerbe építés. Az [azonos összkapacitású összevetés](../../experiments/equal_capacity/README.md) előrehozott S03-részmérés. Az [azonos összkeretű C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747) sikeres. A v2 94 241, a v1 és a DAG-2 egyenként 205 955 szimulációs időegységet használt. A teljes S03-hoz az S02 terhelését is meg kell ismételni.
- A [gazdasági döntések](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) és a [nyitott kérdések](QUESTIONS.md) elkülönülnek. Egy mérés önmagában nem módosítja az elfogadott szabályokat.

## Tíz sprint

A mindenkori új képességet R2-P9 v1, R2-P9 v2 és DAG-2 rendszeren ugyanazokkal a bemenetekkel ellenőrizzük. A teljesítménykülönbség mellett a hibát, a kihagyott futást és az eltérő erőforrásokat is feljegyezzük. A meglévő verziókat és a korábbi mérési bizonyítékokat megőrizzük.

<a id="s01"></a>
### S01 · Közös prototípus és fizetési értesítés

**Állapot** – külön kísérletek igazolva, közös integráció nyitott. I3–I5. [Q01–Q05](QUESTIONS.md#q01)

A közös futtatóban lehessen ki- és bekapcsolni az igazolt foglalást követő közvetlen értesítést, a tartós nyugtát, a kapcsolataiban elkülönülő tartalékutat és a fogadótól visszaolvasható bizonyítékot. A tárca külön mutassa a foglalt, függő és elkölthető összegeket.

**Lezárás.** A kikapcsolt állapot reprodukálja a rövid kontrollt. Bekapcsolva mindhárom rendszer teljesíti az értesítés, nyugta és mindkét út elvesztését, késést, ismétlést, újraindítást és versengő javítást. Azonos sorrend mellett a végállapot egyezik, nincs dupla jóváírás vagy igazolatlan felszabadítás. A tárolási nyugta jelentését a felület pontosan jelzi.

<a id="s02"></a>
### S02 · Folyamatos, párhuzamos feldolgozás

**Állapot** – tervezett. I3–I5, H3–H5. [Q06–Q10](QUESTIONS.md#q06)

Közben érkező új kérelmek mellett működjön együtt a sorrendképzés, foglalás, elszámolás, igazolás és blokkterjesztés. A korábbi szakaszos C6 maradjon kontroll. Legyen tartós sor, újrakérés, hálózati szakadás utáni felzárkózás és összeütköző kérelmek végigvezetése.

**Lezárás.** Időrendi eseménynapló igazolja az átfedést. A 720-as terhelésen, üres és túlterhelt időszakban, kiesés és visszatérés mellett is követhető minden kérelem végállapota. Az aktív terhelés és az utólagos sorürítés ideje külön látszik. Mérjük a várakozási sorokat, átvitelt és a késleltetés mediánját, 95. és 99. percentilisét.

<a id="s03"></a>
### S03 · Összevetés azonos erőforrásokkal

**Állapot** – előrehozott szimuláció, a tartós párhuzamos összevetés nyitott. I4 és I6 előkészítése. [Q11–Q14](QUESTIONS.md#q11)

Azonos kérelmek, időzítés, gazdasági profil, CPU-, port- és összesített hálózati keret. A hálózati geometriát és az eltérő hibákat külön közöljük. Az S02 után több topológiával, növekvő terheléssel, azonos kiesésekkel és eltérő induló állapotokkal is ismételjük meg.

**Lezárás.** Futásonként elérhető a bemenet, állapot, sorrend és költség. Telítési próba igazolja a korlátok tényleges működését. Összevethető a forgalom, várakozás, feldolgozás, tárolás és visszaállítás. Azonos végállapot mellett rögzítjük, mely eltérés milyen feltételek között jelentkezik. A három változat megmarad.

<a id="s04"></a>
### S04 · Bányászat és blokkjogosultság

**Állapot** – tervezett. [Q15–Q19](QUESTIONS.md#q15)

Rögzítsük a munkafeladatot, bizonyítékot, célértéket, nehézségállítást, párhuzamos munkák felosztását, blokkelfogadást és jutalmazást. Legyen közös ellenőrző tesztvektor és egyszerű referencia-bányász. A CPU, GPU és együttes végrehajtás mérendő lehetőségek.

**Lezárás.** Ugyanazt a bizonyítékot minden node egyformán ellenőrzi. Az érvénytelen, lejárt vagy ismételt munka kezelése determinisztikus. Versengő blokkok mellett a jogosító blokkszám, kibocsátás, maradvány és a kifizetések összege ellenőrizhető. A hardver kiválasztása az S07 eredményeitől is függ.

<a id="s05"></a>
### S05 · Önállóan indítható node

**Állapot** – tervezett. T06–T09. [Q20–Q25](QUESTIONS.md#q20)

Legyen saját adatkönyvtár, hálózatazonosító, induló állapot, valódi hálózati kapcsolat, társak keresése, kulcskezelés, parancssori felület, tárcakapcsolat, állapotlekérdezés és teljes újraszinkronizálás. A három architektúra külön tesztkonfigurációban indítható. A protokollváltozatok véletlen keveredését ki kell zárni.

**Lezárás.** Külön folyamatok önálló kulccsal és adatbázissal indulnak, csatlakoznak, utalnak, blokkot ellenőriznek és megszakítás után visszaállnak. Új node üres könyvtárból ugyanarra az állapotra jut. A próba nem olvassa másik node adatbázisát, és a hálózati működéshez nincs közös tesztkulcs.

<a id="s06"></a>
### S06 · Zárt fizikai teszthálózat

**Állapot** – fizikai gépek szükségesek. [Q26–Q28](QUESTIONS.md#q26)

Windows, Lubuntu és MacBook külön folyamatokkal, önálló kulcsokkal, érték nélküli tesztegyenlegekkel. Rögzítendő a gépkiosztás, óraeltérés, sávszélesség, verzió és naplózás. Forgassuk a gépek szerepeit a hardverhatás elkülönítéséhez.

**Lezárás.** Mindhárom architektúra teljesít telepítést, csatlakozást, kétirányú fizetést, fizikai kapcsolatvesztést, különválást, visszatérést, gépújraindítást és felzárkózást. Naplókkal igazolt az egyező végállapot, a korábbi nyugták sorsa és az egyszeri könyvelés. Három gép a működést teszteli, nagy hálózati skálázást még nem igazol.

<a id="s07"></a>
### S07 · Valós hardver- és üzemeltetési költség

**Állapot** – fizikai mérés szükséges. [Q29–Q31](QUESTIONS.md#q29)

Külön mérjük az üresjáratot, a node működését, a bányászatot és ezek együttes fogyasztását. Rögzítsük a mérőeszközt, hőmérsékletet, CPU/GPU-időt, memóriát, háttértár-növekedést, hálózati irányokat, hasznos munkát, elutasításokat és kieséseket.

**Lezárás.** Megismételhető eredménysor készül azonos bemenetekkel. Ismert a Wh/sikeres utalás, Wh/elfogadott blokk, forgalom és tárolás. A bányász költsége különválik az egyszerű node költségétől. A költségmodell megadja az egységárakat, a mérési bizonytalanságot és az üresjárati korrekciót.

<a id="s08"></a>
### S08 · M01–M10 és gazdasági önfenntartás

**Állapot** – a motor részben működik, véglegesítés az S07 után. I5–I6, SIM-013. [Q32–Q45](QUESTIONS.md#q32)

A döntésjegyzéket, a tényleges kódot és a gazdasági eredményeket tételesen egyeztetjük. Vizsgáljuk az alacsony és nagy forgalmat, a hosszabb szünetet, a 10%-os határt, az eltolódást, a két készlet önálló és együttes kifutását, valamint az azt követő időszakot.

**Lezárás.** Minden atom elszámolható. A tartalékok, függő kifizetések, járandóságok és díjak együtt egyeznek a főkönyvvel. A mért költségek alapján külön látható a fenntartás fedezete és hiánya. A döntések forrással, teszttel és verzióval rendelkeznek. Fedezethiány esetén a paramétereket újramérjük, a közösségi keretet nem fordítjuk üzemeltetésre.

<a id="s09"></a>
### S09 · Egyszerűsítés és optimalizálás

**Állapot** – a teljes T10 alapmérés után. I7. [Q46–Q48](QUESTIONS.md#q46)

Azonosítjuk a költséges vagy egymást átfedő elemeket. Először egyenként kapcsoljuk ki őket, majd a kombinációkat is mérjük. A változatlan kontrollokat, a forrásokat és a visszaállítás útját megőrizzük.

**Lezárás.** Minden átvett módosítás mérhető javulást ad, és az eredeti pénzügyi, helyreállítási és egyszeri teljesítési feltételek változatlanul teljesülnek. A kiválasztott alapkonfiguráció mellett mindhárom változat továbbra is futtatható.

<a id="s10"></a>
### S10 · Nyilvános teszthálózat előkészítése

**Állapot** – tervezett. [Q49–Q56](QUESTIONS.md#q49)

Kiadásjelölt node, bányász és egységes teszttárca, elkülönített tesztérmék, telepítők, induló kapcsolatok, verziókezelés, naplózás, helyreállítási útmutató, hibajelentés és frissítési próba. A [tárca külön fejlesztési tárolója](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/main) a kapcsolódó feladatokat saját ütemezéssel viszi tovább.

**Lezárás.** Külső tesztelő tiszta gépen a dokumentációból telepít, szinkronizál, tesztösszeget fogad, utal, visszaállít és frissít. A támogatott platformok és ismert korlátok nyilvánvalók. Az indítási és visszaállítási próba eredménye alapján külön döntés születik a teszthálózat megnyitásáról.

## Mit jelent a kulcsrakész állapot?

Az S05 célja egy fejlesztő által futtatható node. Az S06 célja egy működő, zárt hálózat. Az S10 célja telepíthető nyilvános tesztverzió és a megnyitás feltételeinek tisztázása. **Éles indulás előtt** szükséges a nyilvános próba kiértékelése, a végleges protokoll és induló paraméterek rögzítése, független felülvizsgálat, a kiadási és helyreállítási folyamat igazolása, valamint külön indulási döntés. Lásd [Q57–Q60](QUESTIONS.md#q57). A felhasználói üzenetküldés és külső pénzügyi kapcsolatok a [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md) szerint későbbi kutatás.

## A terv karbantartása

Egy sprint lezárásakor rögzítendő a commit, a futtatási parancs, az érintett változatok, a bemenet és az eredmény, az eltérés és a visszaellenőrzés. A [közös naplóban](SOURCES.md#updates) szerepeljen a változás, mindkét nyelvű leírásban a tényleges képesség. A [kérdésjegyzékben](QUESTIONS.md) legyen látható az elfogadott döntés és külön annak megvalósítása.
