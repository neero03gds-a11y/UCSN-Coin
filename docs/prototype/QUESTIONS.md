# UCSN-Coin · Nyitott kérdések és mérési feladatok

**Tárcafrissítés · 2026. december 15.** [W ↔ S ↔ Q](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [W03.7](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w03-7) · [W04.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-3) · [W04.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-4) · [W08.2](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w08-2) · [ECO-R004](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/hu/2026-12-05_kozos_jutalek.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-testnet-miner-cost)

2026. december 15. · [English](QUESTIONS.en.md) · [Sprintterv](SPRINTS.md) · [Források](SOURCES.md) · [Döntéstérkép](../hu/09_AKTUALIS_FORRASOK.md)

A jelenleg azonosított 72 tételből **37 döntés (D)**, **35 mérés vagy megvalósítási ellenőrzés (M)**. A D jelű kérdésekhez javaslat és bizonyíték kell. Az M jelű feladatot a fejlesztő teszttel zárja le. Q01–Q56 és Q61–Q72 a tíz sprinthez, Q57–Q60 az éles indulás előtt elvégzendő értékeléshez tartozik. A sorszám állandó. Lezáráskor kerüljön a sorba dátum, döntés vagy mért eredmény, hivatkozás és külön a megvalósítás állapota. Új tétel új számot kap.

## Mihez tartjuk magunkat?

Az alábbiak a [döntésjegyzék](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) és a [tárcaterv W03.1](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md) szerinti kiindulópontok. A későbbi pontosítás felülírja az ugyanott megőrzött történeti változatot. A kód lefedettségét külön kell ellenőrizni.

- [8 tizedesjegy](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8), 1 UCSN = 100 000 000 atom. A [DAG-referenciaprofil](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) 180 milliárd UCSN-t vizsgál, ebből 126 milliárd normál és 54 milliárd aktivitási készlet. A számokat ebben a profilban kell tesztelni. Az éles induló értékekhez lásd Q32–Q35.
- [M01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) szerint a fogadó T-t kap, a küldő T + J + U összeget fizet. Az alapeset 0,50%, a kedvezményes 0,25%, önkéntes többlet lehetséges. Az üzemeltetési díj külön tétel. [M10](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-coverage) a fenntarthatóságot méri.
- [M02](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m02-reference) 365 napos gördülő referencia. A normál bányászat és fenntartói bevétel beleszámít, a közösségi visszaosztás és a kollektív aktivitási jutalom kimarad. [M03](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m03-exclusion) időarányos, összeadódó kizárás.
- [M04](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m04-index) 30 napos adatsor, a medián körüli ±50%-os sávba eső értékek átlaga. Egy érvényes adat is elegendő. Új adat híján az utolsó referencia él. A közlők száma megjelenítendő.
- [M05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m05-eligibility) szerint nincs egyenlegminimum. Folyamatos 30 nap tulajdonosi gazdasági inaktivitás szünetelteti a jogosultságot. Az automatikus kifizetés önmagában nem aktivitás. Visszatéréskor a fennmaradó kizárás érvényes marad. Az első aktivitási lépcső külön kivétel.
- [M06](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) a már kibocsátott jutalékot 30 napig gyűjti, majd a következő 30 napban időarányosan új blokkokba teszi. Nincs növekedési feltétel. Az első ciklustól a jogosult felhasználóké a teljes összeg. Csak **mindkét készlet kifutása után** jár 33% a bányászoknak és 67% a jogosultaknak. A bányász felhasználóként is jogosult lehet. G09 a tárca létrehozásától eltolt 30 napos esedékesség és arányos oszthatóság. A technikai teljesítést Q43–Q44 vizsgálja.
- [M07 és M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m07-m08) normál felezés, az aktivitási lépcsők szorzója 1,33. Az [aktuális M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) minden megnyíló lépcsőjében 33% a bányászoké és 67% a közösségé. Az első azonnal indul, nulla aktivitással is részesülnek a meglévő tárcák. A második azonos blokkszámú ciklus végén lehet először a közvetlenül előző jutalékösszeghez mérni a legalább 10%-os növekedést. Siker esetén a következő ciklusban egy lépcső indul, egyébként a teljes hátralévő sorozat tolódik. Nincs dupla pótlás.
- Egységes tárca, választható nyilvános státusz, hozzá kapcsolható hivatkozás vagy cégadat és külön közösségi hitelesítés. Nincs tárcakapacitás-korlát vagy státuszból automatikusan járó pénzügyi előny.
- Mindhárom architektúra megmarad. A foglalási jelzés és tárolási nyugta elkülönül a végleges jóváírástól. A szabad üzenetküldés és külső pénzügyi integráció a [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md) későbbi kutatása.

## Műszaki és gazdasági források

[Integráció](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) · [Hangolási lista](../../simulations/computational/block_geometry/T05_integrated_scheduling/TUNING_REGISTER.md) · [Újrahasználat](../../simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) · [Matematikai koncepció](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) · [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md) · [P01](../../simulations/computational/daily_simulator/P01_WARMUP_REPORT.md) · [Mérés](../../experiments/equal_capacity/README.md)

## [S01 · Közös prototípus és fizetési értesítés](SPRINTS.md#s01)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q01"></a>Q01 | M | [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6) · 2026-12-15 · Az igazolt foglalás és indítás utáni visszavonhatatlanság eldőlt. Ellenőrizzük a sorrendet, tranzakciót, címet, összeget és tartós kötelezettséget összekötő fogadói bizonyítékot. Külön állapot a tárolási nyugta, az igazoltan járó, még függő összeg és az elkölthető végleges jóváírás. [15 újraindítási próba](../../experiments/hold_notice/COMMITMENT.md). |
| <a id="q02"></a>Q02 | M | [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6) · 2026-12-15 · Időtúllépés, nyugtahiány vagy bármelyik fél kiesése sem szabadíthatja fel a fizetéshez kötött összeget. Hosszú hálózati szakadás, megszakadt írás, replikakiesés, ismételt bizonyíték és versengő helyreállítás után is ellenőrizzük az egyszeri teljesítést. [15 újraindítási próba](../../experiments/hold_notice/COMMITMENT.md). |
| <a id="q03"></a>Q03 | M | Mekkora nyugtahatár, újrapróbálkozási szám és üzenetélettartam megfelelő? Hasonlítsuk össze a 6, 16, 21 és adaptív időrést, a második 44 időréses határt és az offline esetet. [Előzetes mérés](../../experiments/hold_notice/PARALLEL.md) |
| <a id="q04"></a>Q04 | M | Milyen útvonal és átjáró marad elérhető közös él, csomópont vagy régió kiesésekor? Mennyibe kerül a tartalékút keresése, igazolása és fenntartása? |
| <a id="q05"></a>Q05 | M | Ki észleli és kéri a hiányzó bizonyítékot? Milyen tartós azonosító, nyugta, időadat, megőrzési idő és ismétlésvédelem kell a fogadónál és az esetleges köztes tárolóknál? Mérjük a versengő javításokat. [Integrált próbák](../../experiments/hold_notice/INTEGRATED.md). Elfogadva: a végleges jóváírás után a foglalási értesítés újraküldése lezárható. A megőrzési idő nyitott. |
| <a id="q61"></a>Q61 | D | W04.2–3. Milyen azonosító, címzés, verzió, aláíró és bizonyíték tartozzon a kérelemhez, elfogadáshoz, elutasításhoz, foglaláshoz, nyugtához, helyreállításhoz és profilválaszhoz? Mely adatokat szabad továbbítani? W03.12: rendszercímre címzett aláírt adatüzenet, típus, érintett tárca, díj, hálózati útválasztás, sorrend/ismétlésvédelem és ismeretlen típus elutasítása; nem pénzügyi célcím. [A laborban megvalósított rész és mért hatóköre](GENESIS_SYSTEM_ADDRESS.md). Az éles paraméterek nyitottak. |
| <a id="q64"></a>Q64 | D | W04.2. Mikor jár le vagy vonható vissza a címzett kérelem? Mi dönt párhuzamos elfogadás és visszavonás esetén? Hogyan kötjük a két fél jóváhagyását ugyanahhoz az összeghez és feltételhez, legfeljebb egy teljesítéssel? A W04.6 szerinti kötelező teljesítés kezdetétől nincs visszavonás. |

## [S02 · Folyamatos, párhuzamos feldolgozás](SPRINTS.md#s02)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q06"></a>Q06 | M | Hogyan fussanak egyszerre a beérkezés, a sorrendképzés, az elszámolás és a blokképítés? Vizsgáljuk tételek közötti függőségekkel, üres és teljesen elutasított köteggel is. [Átfedő befogadás](PAYMENT_OVERLAP.md) kipróbálva. A következő köteg [helyi szavazása a blokkterjesztés alatt](PUBLICATION_OVERLAP.md) működött. A folyamatos feldolgozás még nyitott. |
| <a id="q07"></a>Q07 | M | Mekkora köteg, várólista, keret és töredék használható? Mérjük a hiányos üzenetek lejáratát, a torlódáskezelést és a USER, SYSTEM, BLOCK osztályok közös keretének elosztását. [Megmértük az elszámolási üzenetek várakozását](PAYMENT_OVERLAP.md). A sorok mérethatára még nyitott. |
| <a id="q08"></a>Q08 | M | Mi történik versengő foglalással, részben átfedő tranzakcióval, késői döntéssel és elavult munkával a teljes könyvelésig? Azonosítsuk a döntési pontot és az egyetlen érvényes végállapotot. |
| <a id="q09"></a>Q09 | M | A [vezető nélküli helyreállítás](SPRINTS.md#s02) a vizsgált esetekben sikerült. Folyamatos terhelésnél, ha az igazolt foglalás után kiesik a tesztben rögzített értesítésküldő, a többi replika eljuttatja-e ugyanazt az értesítést? Versengő ismétlések és visszatérés után is egyezzen az állapot, egyetlen terheléssel és jóváírással. Nincs vezetőválasztás. |
| <a id="q10"></a>Q10 | M | Mi történik megszakított naplóírás, elveszett helyi napló, hálózati szakadás, sorrendcsere, duplikáció és újraindítás esetén? Határozzuk meg a biztonságos leállás és újraindulás feltételeit. [Megszakított naplóírást](PUBLICATION_OVERLAP.md) teljesen mentett sorrenddel teszteltünk. [Folyamatleállás után egy vagy két mentett tanúsítványpéldányból](PARTIAL_ORDER.md) sikerült folytatni, ismételt megszakítás után is. [Tanúsítvány nélkül](UNFINISHED_ORDER.md) teljes aláírt kérelemkészlettel és késő válaszokkal is teszteltük. [Részleges befogadásnál](ADMISSION_RECOVERY.md) teszteltük a szétszórt példányokat és a kliens újraküldését. Egy tároló elérhetetlensége mellett még nyitott a helyreállítás. |
| <a id="q62"></a>Q62 | M | Mit okoz a kérelmek, profilolvasás és szavazatok egyidejű terhelése a fizetések sorában? W03.11: mérjük a közzététel/frissítés tényleges kódolt méretét, továbbítását, ellenőrzését, tárolását és offline lekérdezését a közzétevői adatköltség meghatározásához. Vizsgáljuk az offline visszatérést, ismétlést, hibás sorrendet és a fizetés előrehaladását túlterheléskor is. [Eredmények a három változaton](READ_REPLICA_CATCHUP.md). [36 új próba](PAYMENT_OVERLAP.md) elkülönítette a teljes sorürítésre várás idejét. A tartós fizetési terhelés még mérendő. [A blokkterjesztést és a szavazást](PUBLICATION_OVERLAP.md) függő névjegylekérések mellett is mértük. |

## [S03 · Összevetés azonos erőforrásokkal](SPRINTS.md#s03)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q11"></a>Q11 | M | Melyik topológia milyen terhelésnél előnyös? Az összesített sávkeret mellett azonos késleltetés, fizikai költség, kiesési teher és erőforrás-eloszlás mellett is mérjük mindhármat. |
| <a id="q12"></a>Q12 | M | Milyen csomópontszám, forgalomminta, időtartam, véletlenmag és ismétlésszám reprezentatív? Rögzítsük a telítést, a stabil áteresztést, a sorok növekedését, a mediánt és a szélső késést. |
| <a id="q13"></a>Q13 | M | Mekkora legyen a blokk mérete, a szülőjelöltek köre, az útvonalak és tartalékok száma? Vizsgáljuk a P9 rangsorazonosságát és a szülőhiány kezelését is. |
| <a id="q14"></a>Q14 | D | Milyen teljesítmény-, költség- és megbízhatósági feltétel alapján választunk alapértelmezett architektúrát? Az összevetés előtt rögzítsük a súlyokat és a kizáró okokat, az S09-ben ellenőrizzük újra. |
| <a id="q63"></a>Q63 | M | Mekkora az egyes üzenettípusok többlete azonos összkeret mellett? Mérjük külön a szerializált méretet, ugrásonkénti forgalmat, ismétlést, helyreállítást, késést és CPU-t, fizetésenként és műveletenként is. |

## [S04 · Bányászat és blokkjogosultság](SPRINTS.md#s04)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q15"></a>Q15 | D | Mi legyen a munkabizonyíték algoritmusa, bemenete és ellenőrzési szabálya? A korábbi SHA-256d és AuxPoW ötletek státuszát is tisztázzuk tesztvektorokkal. |
| <a id="q16"></a>Q16 | M | CPU, GPU vagy együttes végrehajtás célszerű? Hogyan osztjuk fel átfedés nélkül a keresési tartományt, mérjük az elavult munkát és védjük a node erőforrásait? S07-ben kell hardveren igazolni. |
| <a id="q17"></a>Q17 | D | Mi a célzott blokköz, a nehézségállítás ablaka, határa és újraindítási szabálya? Vizsgáljuk hirtelen kapacitásváltozás és hosszú leállás mellett. |
| <a id="q18"></a>Q18 | D | Mely párhuzamos vagy versengő blokkok jogosítanak jutalomra? Hogyan hat a végleges sorrend, átszervezés és árva blokk az egyszeri kibocsátásra és tranzakciós díjakra? |
| <a id="q19"></a>Q19 | D | Hogyan működjön az önálló és a közös bányászat, a munkamegosztás, a részmunka igazolása és a pool elszámolása? Mely funkciók kellenek az első tesztverzióhoz? |

## [S05 · Önállóan indítható node](SPRINTS.md#s05)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q20"></a>Q20 | D | Milyen futtatókörnyezet, programnyelv és hordozható adatformátum legyen? Rögzítsük a hálózatazonosítót, induló blokkot, konfigurációt, verziózást és a három változat elkülönítését. W03.12: genezishez kötött, fenntartott nem pénzügyi rendszercím, amelyet minden egységnek csatlakozáskor ismernie kell; formátum és csatlakozáskori ellenőrzés, genezisben rögzítés vagy determinisztikus származtatás, hálózati/variáns elkülönítés és címütközés elutasítása nyitott. [A laborban megvalósított rész és mért hatóköre](GENESIS_SYSTEM_ADDRESS.md). Az éles paraméterek nyitottak. |
| <a id="q21"></a>Q21 | D | Hogyan jön létre igazolhatóan egy tárca? Mi a címek és a tárca kapcsolata, az aláírási séma, kulcsmentés, visszaállítás, címadatvédelem és kulcsváltás? A közös laboratóriumi kulcsot ki kell vezetni. |
| <a id="q22"></a>Q22 | D | Milyen csomóponti szerepek, tagsági szabályok és döntési küszöbök szükségesek? A három tesztreplika közül kettő egyetértésének feltételeit milyen nyílt hálózati bizalmi modell váltja fel? |
| <a id="q23"></a>Q23 | M | Hogyan működjön a társak felderítése, újracsatlakozás, üzenethitelesítés, verzióegyeztetés, időszinkron és teljes visszatöltés? Mely hálózati végpontok és interfészek szükségesek? |
| <a id="q24"></a>Q24 | M | Mennyi előzményt őrizzünk meg, mi törölhető biztonságosan és mi kell a hiteles visszaállításhoz? Vizsgáljuk a naplózást, pillanatképeket, részleges szinkront, adatbázisváltást és sérülést. |
| <a id="q25"></a>Q25 | D | Mely API- és SDK-verzió, parancs, esemény, bizonyíték és hibakód szükséges a három rendszer közös tárcakapcsolatához? Legyen külön az elérhető, foglalt, függő, jóváírt, megszerzett és kifizetett összeg. Mitől válik érvénytelenné egy hálózati díjelőnézet? |
| <a id="q65"></a>Q65 | M | W08.2. Összeilleszthető-e a közös tárca-API a Cake Wallet rögzített verziójával? Vizsgáljuk a licencet, függőségeket, kulcsformátumot, címzést, aláírt küldést, állapotlekérést és a szükséges saját kódot. Eltérésnél mérjük a tartalékjelölteket is. |
| <a id="q66"></a>Q66 | D | W03.1–12 elfogadva: Infó lekérés gomb; aláírt, visszaolvasható nyilvános profil tranzakciószerű üzenetként a hitelesített gráfban, a közzétevő viseli a közzététel/frissítés adatköltségét. Offline címzett esetén a gráfállapotból is lekérhető. W03.12: a közzétételi üzenet címzettje a genezishez kötött logikai rendszercím; az érintett tárca külön mező. Nyitott: pontos mezők/méret, cím/verzió és közösségi értékelés bizonyítéka, közvetlen/gráf út sorrendje, tárolás, visszavonás, díjképlet és költség R2-P9/DAG2 esetén. [A laborban megvalósított rész és mért hatóköre](GENESIS_SYSTEM_ADDRESS.md). Az éles paraméterek nyitottak. |

## [S06 · Zárt fizikai teszthálózat](SPRINTS.md#s06)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q26"></a>Q26 | M | Milyen konfiguráció, elszigetelt teszthálózati címzés és portkiosztás működik a Windows, Lubuntu és MacBook gépeken? Hogyan forgatjuk a bányász, teljes node és kliens szerepeket? |
| <a id="q27"></a>Q27 | M | Mi történik valódi kapcsolatvesztés, gépkiesés, régiószakadás, teljes áramszünet és eltérő órák esetén? Mi a felzárkózási idő és hogyan ellenőrizzük a végállapotot? |
| <a id="q28"></a>Q28 | M | Milyen hosszú tartóssági próba, csomópontszám és földrajzi eloszlás kell a következő lépéshez? Hol fordul át a szimulált viselkedés valódi hálózati szűk keresztmetszetbe? |

## [S07 · Valós hardver- és üzemeltetési költség](SPRINTS.md#s07)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q29"></a>Q29 | M | Mekkora az üresjárati és terhelt energiaigény szerepenként? Melyik gép és CPU/GPU-beállítás adja a legjobb elfogadott munka/Wh értéket tartósan, hőkorlátozás mellett is? |
| <a id="q30"></a>Q30 | M | Mennyi a tényleges lemezírás, tárhely-növekedés, memóriaigény és fizetett hálózati forgalom csomópontonként? A teljes hálózat ugrásonkénti bájtjait külön mérjük. |
| <a id="q31"></a>Q31 | D | Mely áram-, adat-, tárolási és eszközköltség-feltételezésekkel számoljunk? Hogyan számoljuk el a közös erőforrást és a bizonytalanságot tranzakciónként, blokkonként és időszakonként? |
| <a id="q67"></a>Q67 | M | M10/G12. Mennyibe kerül az üres blokkhoz képest egy további adatcsomag és egy teljes művelet? Több terhelésen, eltérő méretnél mérjük a fizetős és díjmentes műveleteket, üzenettípusokat, ismétlést és helyreállítást. Kerüljük a közös költségek kétszeri beszámítását. |

## [S08 · M01–M10 és gazdasági önfenntartás](SPRINTS.md#s08)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q32"></a>Q32 | D | M07–M09. Milyen végleges készlet, normál és aktivitási keret, induló egyenleg és kezdőjutalom illik a mért blokkütemhez? A 180 milliárd, 126/54 milliárd és 50 UCSN jelenleg referenciaérték. |
| <a id="q33"></a>Q33 | D | M07. Mi számít kibocsátásra jogosító blokknak, és mennyi legyen a ciklushossz? A 10 blokk/s és 1 260 000 000 blokk a DAG-próba feltételezése. Egyeztessük az S04 szabályaival. |
| <a id="q34"></a>Q34 | D | M07. Hogyan oszlik el a felezési maradvány a készlet túllépése és jutalomugrás nélkül? A jelenlegi próba 34. ciklusában az átlag 1-ről 11 atomra nő. |
| <a id="q35"></a>Q35 | D | M08. Hány aktivitási lépcső legyen, milyen kezdőértékkel és normalizálással? A labor nyolcat használ. A rögzített 1,33-as növekedés mellett minden atom férjen bele a keretbe. |
| <a id="q36"></a>Q36 | D | M08–M09. Véglegesítendő a nulla összehasonlítási alap, a tartós sikertelenség a normál készlet kifutása után és az utolsó lépcső elszámolása. A labor pozitív értéket vár nulla után és továbbra is eltol. |
| <a id="q37"></a>Q37 | D | M06/M09. A szezonhatárt átlépő ciklusban végleges-e a beszedéskori megosztás és az utolsó kibocsátó blokk szezonon belüli kezelése? Mi a determinisztikus kerekítés és a maradék sorsa? |
| <a id="q38"></a>Q38 | D | M01/M10. Maradjon-e hosszú távon a 0,50% és 0,25% vagy legyen mért feltételhez kötött kulcs? Hogyan kezeljük az atom alatti jutalékot, az önkéntes többletet és a számítási túlcsordulást? |
| <a id="q39"></a>Q39 | D | M10/G12, W04.4. A mérést és a külön kijelzést elfogadtuk. A két készlet kifutása után csak a mért hiányra vizsgált U teljes egészében a bányászati fenntartásé, a 67% érintetlen. Milyen időablak, képlet, határok, frissítés és kerekítés szükséges? Mi történik nulla forgalomnál? Kontroll a rövid labor U = 0 modellje. |
| <a id="q40"></a>Q40 | D | M02. Hogyan számít az újrabányászott jutalék bányászati része, a vegyes bevétel és a referenciaablak határnapja? A rendes bányászati és fenntartási jövedelem besorolása már eldőlt. |
| <a id="q41"></a>Q41 | M | M03/M05. Mi a determinisztikus időfelbontás és az azonos időpontú események sorrendje? Mely tulajdonosi műveletek indítják újra az aktivitást? Ellenőrizzük a 30. napot, a tört idejű és összeadódó kizárásokat. |
| <a id="q42"></a>Q42 | D | M04. Mi történik, ha a szűrés után nem marad érték, illetve ha még nincs referencia? Hogyan bizonyítható és tehető közzé az adatközlők száma a privát adatok megőrzésével? |
| <a id="q43"></a>Q43 | M | M06/G09. Melyik megoldás skálázható? Vessük össze az eltolt kifizetést, a közvetlen blokkonkénti jóváírást és a kumulatív mutatóval összevont elszámolást. Mérjük az időarányosságot, költséget és késést. |
| <a id="q44"></a>Q44 | D | M06. Hogyan kezeljük a részfizetést, hátralékot, sorrendet, új jogosultakat, lezárt tárcalistát, kimaradt blokkokat és a kiosztási kör határidejét? A 30 napos gyűjtés és felszabadítás már rögzített, a teljesítési ablak külön kérdés. |
| <a id="q45"></a>Q45 | M | M10/G12, SIM-013. Mikor fedezik a ténylegesen hozzáférhető bevételek a mért költséget a szezonban, jutalomszünetben és utána? A késleltetett 33%-ot csak felszabaduláskor vegyük figyelembe. Milyen tárcapopulációval, árfolyammal, költségekkel, történeti és szintetikus pályákkal mérjünk? A P01 két magja nem igazolt konvergenciát. |
| <a id="q68"></a>Q68 | D | ECO-R004. Elfogadható-e a megosztott jutalék hálózati szabálya? Mi a bruttó vagy nettó alap, az arány, a kulcs, a maradék atom és az esetleges U viselője? Hogyan érinti mindkét fél M02–M05 állapotát? |
| <a id="q69"></a>Q69 | M | ECO-R004. Kísérleti módban két jóváhagyással pontosan egyszer könyvelhető-e mindkét fél és a teljes jutalék? Hiányzó jóváhagyás, lejárat, elégtelen fedezet, hiba vagy ismétlés után se maradjon részleges könyvelés. Az M01 kontroll maradjon azonos. |

## [S09 · Egyszerűsítés és optimalizálás](SPRINTS.md#s09)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q46"></a>Q46 | M | Mely mechanizmusok hagyhatók el külön és együtt a T10 alapméréshez képest? Azonos kontrollon mérjük az ellenőrzés, útvonaljavítás, ütemezés és naplózás hatását. |
| <a id="q47"></a>Q47 | D | Melyik architektúra legyen az alapértelmezett, és milyen szerepet kapjon a másik kettő? Mindháromnak meg kell maradnia reprodukálható összehasonlításra. |
| <a id="q48"></a>Q48 | D | Mely paraméterek legyenek protokollszinten rögzítve és melyek hangolhatók helyben? Mi a verzióváltás, visszaállítás és az opcionális gyors csatorna mérési rendje? |

## [S10 · Nyilvános teszthálózat előkészítése](SPRINTS.md#s10)

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q49"></a>Q49 | D | W08.2. Az öt célplatform közül melyiket és milyen sorrendben támogatjuk a mérések után? Mi a minimum gépigény, telepítési és frissítési út, diagnosztika és tesztcsomag? Az Apple-kiadásra van projektgazdai lehetőség, a build még igazolandó. |
| <a id="q50"></a>Q50 | D | Hogyan különül el a teszthálózat címtartománya, érték nélküli érmekészlete, kezdőállapota, induló társlistája, újraindítása és adatmegőrzése? |
| <a id="q51"></a>Q51 | D | [W03.16](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/90613061261e1bf812cdd100395954947bd17075/docs/hu/01_OTLETJEGYZEK.md#w03-16) elfogadva. Egy tárcának egyszerre legfeljebb egy nyilvános státusza lehet. A négy lehetőség a magánszemély, a vállalkozó/vállalat, a segélyszervezet és az állam. A közzétételkor az új státusz váltja a régit, a korábbi névjegy megmarad. A [W03.17](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/c38a820c8784cbf13e36d3a8b5c6766d7a47b3d3/docs/hu/01_OTLETJEGYZEK.md#w03-17) szerint magánszemély nyilvános profil nélkül is utalhat és fogadhat. Róla nincs adathitelesítés vagy bizalmi értékelés. A korábbi szervezeti szavazatok külön megmaradnak. A [W03.18](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/c38a820c8784cbf13e36d3a8b5c6766d7a47b3d3/docs/hu/01_OTLETJEGYZEK.md#w03-18) a három szervezeti státusznál legalább egy ellenőrizhető nyilvános forrást ír elő. A forrás közzétett módosításakor új adathitelesítés kell. A link önmagában nem igazolja az adatokat. A [W03.19](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/cd67c6f92a2164af633355802a637244ca780046/docs/hu/01_OTLETJEGYZEK.md#w03-19) külön mezőben kéri a vállalkozások és a segélyszervezetek adószámát és nyilvántartási számát. A közzététel feltételei és az állami azonosítók még nyitottak. A bányász és a hitelesítő kimarad a listából. A státusz önmagában nem ad gazdasági jogosultságot. Hogyan tárolhatók, módosíthatók és vonhatók vissza a hivatkozások, cégadatok, csatolmányok és a külön hitelesítési jelzés? |
| <a id="q52"></a>Q52 | D | W03.3, W03.5–8. A két külön százalékos szavazás és a hitelesítés többségi elve elfogadott. W03.10: a tulajdonos nem írhatja át saját közösségi összesítéseit; azok az érvényes hálózati szavazatokból származnak. [W03.13](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/hu/01_OTLETJEGYZEK.md#w03-13) · [W03.14](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/hu/01_OTLETJEGYZEK.md#w03-14) · [W03.15](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/57bbe1a2cb62ea7ca576aac22429293ea1aedc58/docs/hu/01_OTLETJEGYZEK.md#w03-15). Szavazónként, értékelt tárcánként és típusonként egy módosítható szavazat érvényes. Aktív tárca tulajdonosa magánszemélyként is hitelesítheti a közzétett szervezeti névjegyverziót. A W03.17 szerint magánszemélyről egyik típusú szavazat sem adható le. A tulajdonos 30 napos inaktivitása után új aktivitásig szünetel az adathitelesítési szavazat leadása és módosítása. A korábbi szavazat az adott verzióra érvényes marad. A bizalmi szavazathoz teljesült utalás kell a két tárca között, a névjegyfrissítés ezt a szavazatot megőrzi. A hálózati igazolás és a verzióhoz kötés még fejlesztési feladat. A minimumrészvétel, döntetlen, hozzájárulás, vitatás, visszavonás, rotáció és adatvédelem nyitott. |
| <a id="q53"></a>Q53 | D | W04.3. Normál beérkezés automatikus. A Fogadás menü csak megosztott jutalékú kérelmet indíthat. Mi látszik, amíg az ECO-R004 nem aktív? A küldés, QR, jutalék, díjelőnézet, jogosultság, visszaosztás, mentés, automatizálás és offline működés mely részei legyenek az első tesztkiadásban? |
| <a id="q54"></a>Q54 | M | Hogyan bizonyítjuk a kiadás eredetét, a telepítő ellenőrizhetőségét, az adatmigrációt és a hibás frissítés visszaállítását? Külső gépen is ismételhető-e a teljes próba? |
| <a id="q55"></a>Q55 | D | Milyen nyilvános mérőszámok, hibajelentési folyamat, adatkezelési határok és leállítási feltételek tartoznak a próbaüzemhez? Ki fogadja és értékeli a visszajelzést? |
| <a id="q56"></a>Q56 | D | Mely konkrét elfogadási feltételek teljesülésekor nyitható meg a teszthálózat? Milyen hibák zárják ki a nyitást? A közzététel külön döntés. |
| <a id="q70"></a>Q70 | M | W08.2. Melyik célplatformon igazolt a fordítás, telepítés, mentés, visszaállítás, címkezelés, fizetés és frissítés? Mérjük az új és módosított fájlokat, saját kódot, függőségeket és a platformonkénti eltérést. |
| <a id="q71"></a>Q71 | D | W06.1 elfogadva: külső weboldalon közzétett tárcacím, W03 cím alapú névjegy és normál M01-utalás; külön hálózati segélykatalógus és támogatási adathalmaz nélkül. Nyitott: a W03 nyilvános profil adatköre, közzétételi hozzájárulása és visszavonása, valamint az első tesztkiadás támogatott mezői. |
| <a id="q72"></a>Q72 | M | W04/W07. Offline vagy háttérben lévő tárcán mikor érkezik értesítés, mikor kell újraszinkronizálni? Ellenőrizzük a régi díjelőnézet, az ismételt jelzés és az elmaradt nyugta kezelését. Időzített küldést csak külön engedélyezett próbában vizsgáljunk. |

## Éles indulás előtt

| ID | Típus | Nyitott tétel |
|---|---|---|
| <a id="q57"></a>Q57 | M | Mit bizonyított a nyilvános teszthálózat tartós működése, valódi résztvevőkkel és eltérő gépekkel? Van-e nyitott pénzügyi, helyreállítási, kulcskezelési vagy rendelkezésre állási hiba? |
| <a id="q58"></a>Q58 | D | Mi az éles konszenzus, az esetleges hitelesítői átmenet feltétele és a hosszú távú ösztönzés? Rögzítendő a nyílt tagság, független ellenőrzés, frissítési rend és a váltás elhalasztásának lehetősége. |
| <a id="q59"></a>Q59 | M | Mi a független protokoll-, kód-, gazdasági és üzemeltetési felülvizsgálat eredménye? Mi tartozik az alkalmazás és a segélyezési szolgáltatások adatkezelési, működtetési és jogi vizsgálatába? |
| <a id="q60"></a>Q60 | D | Mely forrásverzió, tesztbizonyíték, induló készlet, hálózatazonosító és induló blokk engedhető élesbe? Ki és milyen dokumentált döntéssel engedélyezi a kiadást vagy a halasztást? |
