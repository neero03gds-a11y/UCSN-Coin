# UCSN-Coin · Fejlesztési terv a nyilvános teszthálózatig

**2026. december 21. · S05 és Cake.** A v2 node és a Cake fejlesztői tárca kezeli a 0,25%-os utalást és a rögzített 50/50-es, két külön jóváhagyású kérelmet. A címzetti foglalási értesítés a node és a CLI oldalán működik. A Cake már ellenőrzi és kijelzi a saját referenciaforgalmat, jogosultságot és járandóságokat. A fogadó megnyitott Cake tárcája jelzi az igazolt foglalást, szakadáskor megtartja az utolsó ismert állapotot, majd helyreállás után megjeleníti az egyszeri végleges jóváírást. [Fogadói szakadáspróba](https://github.com/neero03gds-a11y/UCSN-Coin/blob/54ffd5708dfd0e4b65e3505cbbb57d957bd4bd93/tests/2026-12-21-v2/cake-foglalasi-ertesites-szakadasproba.md). [Négy node és két tárca próbája](https://github.com/neero03gds-a11y/UCSN-Coin/blob/f42772f19db2087a2f602d7fdebb762e0e527b8f/tests/2026-12-21-v2/cake-gazdasagi-kimutatas.md). [Két tárca próbája és a v2 nyitott feladatai](https://github.com/neero03gds-a11y/UCSN-Coin/blob/5f97bfde12bfbfa2916ad7b62e541ebcf952f0a1/tests/2026-12-21-v2/cake-50-50-es-v2-integracio.md)

**A december 21-i ellenőrzés eredménye.** A három helyi S05 csomópont a két jóváhagyású fizetésnél azonos nyugtát, terhelést és jóváírást adott. A fix 0,5%-os példa és a páratlan atom is átment. A címzett CLI ellenőrzi a foglalási és jóváírási szavazatokat. A kedvezményes utalás, kizárási idő és gazdasági adatok bizonyítását a CLI megismételte az újraindított hálózaton. A Q18 díj- és helyreállítási próbákból 10/10 sikeres a laborban. Az önálló node már egy lezárásba foglalja a szavazás előtt megkapott két blokkot, és két alapjutalom mellett egyszer könyveli a közös utalást és díját. [Natív Q18-próba](S05_NODE.md#q18-native). Az új Q18-profilban a következő fizetési vagy rendszerüzenetes lezárás az előző utalás késői testvérblokkját is befogadja. [Késői blokk és díjtartalék](S05_NODE.md#q18-late). Az adaptív hálózati útvonal terhelési próbája, az M04 adatvédelmi kérdései, a fizikai M10/S07 mérés és a teljes Cake-próba továbbra is nyitott. [Parancsok, feltételek és példák](S05_NODE.md)

**Tárcafrissítés · 2026. december 15.** [W ↔ S ↔ Q](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [W03.7](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w03-7) · [W04.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-3) · [W04.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-4) · [W08.2](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w08-2) · [ECO-R004](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/hu/2026-12-05_kozos_jutalek.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-testnet-miner-cost)

2026. december 15. · [English](SPRINTS.en.md) · [Nyitott kérdések](QUESTIONS.md) · [Rendszerleírás](README.md) · [Forráságak](SOURCES.md)

**A projektgazda az alábbi tíz lépés sorrendjét fogadta el.** A sprintenkénti felosztás, a lezárási feltételek és a mérési eljárások munkatervként szolgálnak. Az egyes sprintek időtartama a mérés és az eredmény függvénye. Az S10 végén egy külső résztvevő számára telepíthető tesztverziót és dokumentált indítási próbát várunk. Az éles hálózat indításáról külön döntés szükséges.

<a id="sprint-status"></a>
## Hol tartunk? · 2026. december 17.

**Jelenlegi cél · A rendszer összeállítása.** A Walletet, a v2 node-ot és a jóváhagyott rendszerfunkciókat egy együtt tesztelhető verzióba integráljuk. A verzióhoz rögzíteni kell a Wallet és a Coin commitját, valamint az együttes futtatás módját. Az összeállítást szoftveres integrációs ellenőrzésekkel igazoljuk. A többgépes S06, a fizikai iPhone/APNs és az S07/M10 hardvermérései későbbi szakaszba kerülnek.

**2026. december 22. · Bolti QR.** Elérhető fogadó csomópontnál külön előzetes ping nélkül folytatható a fizetés. Az ép útvonalú és a szakadásos szoftverpróba elkészült. [S06 · PING-01](#ping-01)

**Az [S03 laborpróbái](#s03) elkészültek. A [Q14](QUESTIONS.md#q14) alapján az R2-P9 v2 az elsődleges fejlesztési jelölt. A végleges választás az S07 hardvermérései után következik. Az [S04, bányászat és blokkjogosultság](#s04) folyamatban van. A [Q15](QUESTIONS.md#q15) közös próbája elkészült. A [Q17](QUESTIONS.md#q17) laborpróbái már a hirtelen kapacitásváltozásra és a teljes bányászleállásra is kiterjednek. Az éles paraméterek nyitottak.** Az [S01 fizetési értesítés](#s01) még nyitott. A Walletben már elfogadtuk az [azonnali foglalást és a párhuzamos indítást](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-5), valamint a [kötelező, egyszeri teljesítést és annak tárcabeli megjelenítését](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6).

| Sprint | Jelenlegi állás |
|---|---|
| S04 · Q15 | A [v2 hárommódú blokkellenőrzése](../../experiments/mining/Q15_MULTI.md#v2) BTC-AuxPoW, KAWPOW és RandomX esetén egyező blokkot és egyszeri alapjutalmat adott a három replikán és a helyreállított node-on. A BTC-szülőt Bitcoin Core regtesten is elfogadta. |
| S04 · Q15/Q17 | [Ágankénti célérték a v2-ben](../../experiments/mining/Q15_WINDOWS.md#v2) · 48 bányászott blokkos aktivitási ablak, három replika és naplós helyreállítás. A 9× BTC-pool mellett a beállt CPU- és GPU-arány egyaránt 33% körüli, kiesése után 50% körüli. |
| S04 · Q19 | A [kétbányászos v2-próbában](../../experiments/mining/Q19_POOL.md) a pool 6 és 5 külön részteljesítményt, a hálózat 3 alap-blokkjutalmat könyvelt. Az ismételt beadás, a célváltás és az újraindítás ellenőrzése elkészült. Minden pool maga határozza meg a belső felosztást. Egy poolon belül azonos feltételek mellett egyenlő igazolt munkáért egyenlő díjazás jár. A [célváltás utáni nyugtapróbán](../../experiments/mining/Q19_POOL.md#nyugta) 8/8 futásban egyezett az eredeti és az újraküldött nyugta. A két bányász egyenértékű munkája 512–512 egységet ért. A [külön bányászkliens](../../experiments/mining/Q19_POOL.md#kliens) leállításakor a másik tovább dolgozott. Célváltás után mindkét próbában egyeztek a nyugták és a könyvelés a kontrollal. A [háromágú v2-pool](../../experiments/mining/Q19_POOL.md#active48) külön célértékeket ad ki, az ág saját bizonyítékát ellenőrzi, célváltás után is az eredeti nyugtát adja vissza, és egy aláírt blokkjelölthöz egy teljes bizonyítékot választ. A [Bitcoin Core regtesthez kötött Q19 pool](../../experiments/mining/Q19_POOL.md#regtest) a kettős találatot a továbbítás előtti leállás után is egyszer jutalmazta. A [Core-kiesési próbában](../../experiments/mining/Q19_POOL.md#core-outage) a KAWPOW és a RandomX is blokkot adott, majd a BTC-ág friss szülővel tért vissza. |
| S04 · Q17 | A [Q17 v2 nehézségállítása](../../experiments/mining/Q17_RESTART.md#v2) blokkonként egyező célértéket adott a három replikán és a helyreállított csomóponton folyamatos bányászat, valamint 64T és 256T szünet utáni újraindítás mellett. |
| S04 · Q18 | A [v2 díjkönyvelése](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees) az azonos lezárás, határidő, ismételt beadás és hideg újraindítás próbáin is átment. |
| S01 · Közös futtató | Az R2-P9 v1, az R2-P9 v2 és a DAG-2 mind a 33 célzott próbában a saját kontrolljával egyező pénzügyi eredményt adott. Mind a 15 folyamatmegszakítás után ugyanaz a fizetés folytatódott ép tartós adatokból. [Próbák és hatókör](../../experiments/hold_notice/INTEGRATED.md) |
| S01 · Elfogadva és tesztelve | A visszatérő címzett a végleges jóváírást kapja. A korábbi foglalási értesítés újraküldése nyugta nélkül is lezárul. A bizonyíték megőrzése külön kérdés. |
| S05 · v2 | A [külön kulcsú v2 csomópont](S05_NODE.md) TCP-n üres könyvtárból felzárkózott, majd megszakítás után egyező blokkot és egyenlegeket adott. A [közvetlen utalási próbában](S05_NODE.md#direct-payment) két külső aláírású utalás véglegesült, az elveszett nyugta és az újraindítás után is egyszeri könyveléssel. A [háromfelé oszló szavazás](S05_NODE.md#runoff) forgó termelői sorrenddel, újraindítás után is egyetlen blokkot véglegesített. A [hálózati foglalás és elszámolás](S05_NODE.md#network-settlement) a fogadó leállása és újrabeadás után is egyszer teljesült. [Mindhárom szavazó leállítása után](S05_NODE.md#debit-restart) kettő visszatérése elég volt az igazolt terhelés befejezéséhez. A [laborbizonyíték nélküli blokképítést és a WS03 két tesztkulcsára történő jóváírást](S05_NODE.md#native-settlement) a v2 csomópontokon ellenőriztük. |
| W03.12 · S05 | A [genezis-rendszercím](GENESIS_SYSTEM_ADDRESS.md) működik mindhárom prototípuson. 15 vegyes terhelésű konfigurációt megmértünk (Q62). [18 további futásban](READ_REPLICA_CATCHUP.md) megmértük az olvasó felzárkózását a fizetéssel egyidejű névjegylekérések alatt. |
| [S02 · Laboreredmény](BOUNDED.md) | Replikánként 12 várakozó hellyel mind a hat futásban azonosítónként egyezett az eredmény a kontrollal. Futásonként 480 jóváírás és 240 foglalás előtti elutasítás történt. A sorok kiürültek. |
| [S03 · Azonos erőforrások](../../experiments/equal_capacity/S03.md) | Hat tartós futás, 32 érzékenységi próba, 66 üzenetköltség-mérés és hat telítési konfiguráció. Mindegyik hosszú futásban ugyanaz a 480 fizetés teljesült, és ugyanaz a 240 kérelem kapott elutasítást. Mindhárom prototípus megmaradt. |
| [S04 · Kétféle munkabizonyíték](../../experiments/mining/DUAL.md) | 24 futás, 48 blokk, 3072 helyi elfogadás. Mindkét mód helyreállítható. A külső kapacitás kiesése miatt a következő feladat a nehézségállítás vizsgálata. |

<details>
<summary>Korábbi S02-próbák és kontrollok</summary>

| Próba | Eredmény |
|---|---|
| [S02.4 · Tartós terhelés](#s02-4) | Három ütemezés mindhárom változaton. Futásonként 720 kérelemből 480 teljesült, 240 elutasítást kapott. Mind a 120 versengő párból pontosan az első igazolt kérelem teljesült. A sorok kiürültek. |
| [S02.3 · Q10](#s02-3) | A két elérhető replika 15 esetben már szakadás alatt elszámolt. 12 esetben hiányzott egy eredeti kérelem. Mind a 27 végállapot egyezett a kontrollal, és kilenc folyamatleállás után is sikerült a helyreállítás. |
| [S02.2 · Codi 3–6. pontja](#s02-2) | A milliszekundumos óra, a tartós rendszerállapot, a kumulatív elszámolás és a közös futtató leválasztása elkészült a laborban. |
| [S02.1 · Javítások](#s02-1) | Az aláírt jutalékkulcs és a hálózathoz kötött fizetés mindhárom változaton működik. Négyféle köteget állítottunk helyre az első szavazási kör megszakítása után, összesen 12 esetben. |
| S02 · Q06, Q07, Q62 | [36 próba](PAYMENT_OVERLAP.md) során mértük a befogadást és az elszámolást. Mindhárom replika tartósan rögzítette a következő köteget az elszámolás alatt. Sűrű terhelésnél a helyi ütemezés mindkét jóváírást előrehozta. Az olvasó felzárkózása a szakaszos kontrollhoz képest 19 időréssel hosszabb lett. |
| S02 · Q06, Q10, Q62 | [27 próbában](PUBLICATION_OVERLAP.md) vizsgáltuk a blokkterjesztést és a sorrendképzést. Mind a kilenc párhuzamos esetben a terjesztés alatt indult a szavazás. Az elszámolás megvárta az előző könyvelést. |
| S02 · Q10 | [Hat megszakított futás](PARTIAL_ORDER.md) helyreállt a teljes tanúsítvány egy vagy két mentett példányából. A helyreállítás közbeni újabb megszakítást is mindhárom változaton teszteltük. |
| S02 · Q10 | [21 leállítás a tanúsítvány előtt](UNFINISHED_ORDER.md) a befogadás után, az indításkor, az R/A/B szakaszban és a szakaszváltásoknál. A három replikán már megvolt az összes aláírt kérelem. |
| S02 · Q10 | [21 leállítás befogadás közben](ADMISSION_RECOVERY.md). 12 esetben együtt minden eredeti kérelem megvolt a replikákon. 9 esetben csak a hiányzó eredetik kliensoldali újraküldése után indult szavazás. |
| S02 · Q10 | [27 hálózati szakadás](PARTITION_RECOVERY.md). Az elérhető páros 15 esetben már visszakapcsolás előtt igazolta a sorrendet. 12 esetben egy eredeti kérelem hiányzott. Az elszámolás mind a 27 esetben felzárkózás után indult. |

</details>

## Kiinduló állapot

- A [három prototípus](README.md) közös, egyfolyamatos laborban fut. Az I1–I2 eredményei a vizsgált modellben érvényesek. Az I3–I6 teljes lezárásához még kell egyidejű terhelés, teljes hibavizsgálat, mért hardverköltség és skálázási adat. [I1–I7 eredeti terv](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)
- A [korábbi C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) mindhárom ága, összevetése és I4b2a ellenőrzése sikerült. Rendszerenként 720 kérelem, 649 teljesítés, 71 elutasítás. A C5 sorrend és a C6 végrehajtás külön szakasz. A [24 rövid gazdasági próba](../../simulations/computational/system_lab/evidence/comparison.md) terhelése eltér.
- A [21 értesítési](../../experiments/hold_notice/README.md) és [36 tartalékút-próba](../../experiments/hold_notice/FALLBACK.md) külön kísérlet. Az [S01 közös mérése](../../experiments/hold_notice/INTEGRATED.md) ezekre épül. Az [azonos összkapacitású összevetés](../../experiments/equal_capacity/README.md) előrehozott S03-részmérés. Az [azonos összkeretű C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747) sikeres. A v2 94 241, a v1 és a DAG-2 egyenként 205 955 szimulációs időegységet használt. Az [S03 zárómérésében](../../experiments/equal_capacity/S03.md) az S02 terhelését is megismételtük.
- A [gazdasági döntések](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) és a [nyitott kérdések](QUESTIONS.md) elkülönülnek. Egy mérés önmagában nem módosítja az elfogadott szabályokat.

## Tíz sprint

A mindenkori új képességet R2-P9 v1, R2-P9 v2 és DAG-2 rendszeren ugyanazokkal a bemenetekkel ellenőrizzük. A teljesítménykülönbség mellett a hibát, a kihagyott futást és az eltérő erőforrásokat is feljegyezzük. A meglévő verziókat és a korábbi mérési bizonyítékokat megőrizzük.

<a id="s01"></a>
### S01 · Közös prototípus és fizetési értesítés

**Állapot** – [A közös futtató 33 célzott próbája](../../experiments/hold_notice/INTEGRATED.md) sikerült. Az igazolt végleges jóváírás lezárja a korábbi foglalási értesítés újraküldését. I3–I5. [Q01–Q05](QUESTIONS.md#q01) · [Q61](QUESTIONS.md#q61) · [Q64](QUESTIONS.md#q64)

**Elfogadott indítási sorrend · [W04.5](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-5).** A fizető jóváhagyása és az ellenőrzés után az első pénzügyi lépés a teljes terhelés azonnali lefoglalása. Normál M01 utalásnál ez az összeg, a jutalék és az esetleges U együtt. Az igazolt foglaláskor párhuzamosan indítjuk a hiteles tranzakciós adatok küldését és az elszámolást. A fizetés nem vár kézbesítésre vagy tárolási nyugtára. A fizetési kérelem önmagában nem foglal. Sikertelen foglalásról nem küldhető sikeres jelzés. Újraküldéskor az azonosító változatlan.

A **Kötelező teljesítés · [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6) · 2026-12-15.** A hitelesített, tartós foglalás és az értesítés, illetve az elszámolás elindítása után a hálózat visszavonhatatlanul köteles az eredeti címzettnek az eredeti összeget pontosan egyszer jóváírni. Az indítás a két feladat ütemezése, a kézbesítés és a nyugta nem feltétel. A küldő vagy a fogadó kilépése, az üzenet elvesztése, az időtúllépés és az újraindítás nem törölheti a kötelezettséget. A foglalás csak az azonos fizetés igazolt terhelésével fogyhat el. Megszakításkor a hálózat a megőrzött bizonyítékokból, azonos azonosítóval folytatja az elszámolást, új tulajdonosi jóváhagyás nélkül.

Az egyszerű kérelem, az indítási szándék és a kézbesítési nyugta önmagában nem alapoz meg garanciát. A fogadó az összeghez, címzetthez és tranzakcióhoz kötött kötelezettség ellenőrzése után láthatja a „Garantált, jóváírásra vár” állapotot. Az összeg csak igazolt végleges jóváírás után költhető. Ha a bizonyíték nem ellenőrizhető, a tárca függő állapotot mutat. A késői értesítés nem írhatja felül a jóváírást.

[15 újraindítási próba](../../experiments/hold_notice/COMMITMENT.md) sikerült ép tartós adatokkal. A folytatást, az önálló bizonyíték-ellenőrzést és a kiesés melletti versengő javításokat azóta a [közös futtatóban](../../experiments/hold_notice/INTEGRATED.md) is vizsgáltuk. A kiesés késlelteti a teljesítést, a kötelezettség nem jár le.

[21 különálló próba](../../experiments/hold_notice/PARALLEL.md) sikerült. Mind az 504 foglalásnál azonos időrésben indult mindkét feladat ütemezése. A végleges nyugtaidő nyitott.

W04.2–3. Vizsgáljuk a gyors csatornán a hitelesített kérelmet, elfogadást, elutasítást és profilkérést is. A tárolási nyugta nem fizetési jóváhagyás. **Kiegészítő próba.** A kérelem, az elutasítás, a lejárat és a profilolvasás nem okozhat pénzmozgást. Minden esemény azonosítható, az ismétlés nem indít új fizetést. Az ECO-R004 külön kísérlet marad.

A közös futtatóban lehessen ki- és bekapcsolni az igazolt foglalást követő közvetlen értesítést, a tartós nyugtát, a kapcsolataiban elkülönülő tartalékutat és a fogadótól visszaolvasható bizonyítékot. A tárca külön mutassa a foglalt, függő és elkölthető összegeket.

**Lezárás.** A kikapcsolt állapot reprodukálja a rövid kontrollt. Bekapcsolva mindhárom rendszer teljesíti az értesítés, nyugta és mindkét út elvesztését, késést, ismétlést, újraindítást és versengő javítást. Azonos sorrend mellett a végállapot egyezik, nincs dupla jóváírás vagy igazolatlan felszabadítás. A tárolási nyugta jelentését a felület pontosan jelzi.

<a id="s02"></a>
### S02 · Folyamatos, párhuzamos feldolgozás

**Állapot** – [A laborfeltételek teljesültek](BOUNDED.md) a [d6cea666](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d6cea666935370eb5569d47e13b8bc72c05e317d) változaton. Az idővonalak igazolják a párhuzamos befogadást, a terjesztés közbeni szavazást, a szünetet, a túlterhelést és a felzárkózást. Futásonként mind a 120 versengő pár sorsát a tanúsított sorrend döntötte el. Halasztáskor az eredeti kérelmet a kliens őrizte meg. Több kötegen át tartó szakadás, végleges adatvesztés és független kliensek méretezése még nyitott. I3–I5, H3–H5. [Q06–Q10](QUESTIONS.md#q06) · [Q62](QUESTIONS.md#q62)

**2026. december 15. · [Codi időközi kiértékelésének](id%C5%91k%C3%B6zi%20ki%C3%A9rt%C3%A9kel%C3%A9s.md) ellenőrzése.** A célzott próbák a `197cb2cc` változatot, a `scenario.json` első blokkját és az értesítéses futtatót használták. Az R2-P9 v1, a v2 és a DAG-2 eredménye egyezett.

- **Jutalékkulcs.** Egyetlen 100 atomos utalásnál 25 és 50 bázisponttal is 0 atom a jutalék. Az aláírt kérelem és a sorrend azonos, a gazdasági állapot eltér. A kedvezményes küldő ebben a példában egy napra kiesett a visszaosztásból. Az aláírt kérelemből hiányzik a választott kulcs és a hálózat genezisének azonosítója. A külön bemenetet a napló ellenőrzi.
- **[Q06](QUESTIONS.md#q06) és [Q10](QUESTIONS.md#q10).** A csak profilüzenetet tartalmazó blokk rendesen lefutott. Az első helyi szavazási kör mentése után megszakítva az újraindítás elakadt. A teljesen üres és a kizárólag elutasított utalást tartalmazó köteg rendszerüzenet nélkül a publikálásnál megállt. Egy elutasított utalás és egy profilüzenet együtt megszakítás után is feldolgozható volt.
- **[Q33](QUESTIONS.md#q33).** A csak profilüzenetet tartalmazó első blokkra a labor 50 UCSN normál jutalmat számolt. Az ilyen blokkok kibocsátási jogosultsága nyitott. A javaslatok, az alapértelmezett architektúra [Q14](QUESTIONS.md#q14) szerinti kiválasztása és a sprint sorrendje ügyében nem született új döntés.

<a id="s02-1"></a>
**S02.1 · 2026. december 15. · [Javítások és mérések](S02_1.md)**

- Az aláírt kérelem tartalmazza a jutalékkulcsot. A replikák újraszámolják a jutalékot. A hálózat, a változat, a verzió és a genezis az aláírás része. A 100 atomos próbában a két azonos összegű terhelés már eltérő kérelemhez és a megfelelő jogosultsághoz tartozik.
- Az üres vagy teljesen elutasított köteget rendszerüzenet hiányában az igazolt napló zárja le, blokk és jutalom nélkül. A csak névjegyet tartalmazó blokk újraindítás után is feldolgozható. A labor korábbi jutalmát kontrollként megtartottuk. [Q33](QUESTIONS.md#q33) nyitott.
- A [regressziós teszt](../../simulations/computational/system_lab/test_s021.py) új aláírás nélkül ellenőrzi a folytatást. A régi értesítési adatbázishoz a korábbi kód kell. Új méréshez külön állapotkönyvtár szükséges.

<a id="s02-2"></a>
**S02.2 · 2026. december 15. · [Codi 3–6. pontja és a mérések](S02_2.md)**

- **[Q41](QUESTIONS.md#q41).** Mindhárom változaton tíz logikai blokk haladt át a 30. nap határán egy másodpercnyi ablakban. Külön próbában egy tizenegyedik, azonos időbélyegű köteg mellett is egyetlen cikluszárás történt.
- **[Q62](QUESTIONS.md#q62).** A 100 frissítéshez szükséges korábbi blokklekérések száma csomópontonként 4 950-ről nullára csökkent a rendszerüzenetek ellenőrzésénél. A blokkot és az állapotváltozást együtt mentjük.
- **[Q43](QUESTIONS.md#q43) és [Q44](QUESTIONS.md#q44).** A kumulatív elosztó a jogosultság változásakor frissíti a követeléseket. A visszajátszás a korábbi elosztóval ellenőriz. A teljes állapotvizsgálat költsége továbbra is tárcaszámfüggő.
- **[S09](#s09).** A közös futtató önállóan működik a történeti kísérletek futtatóprogramjai nélkül. Az S09 teljes összevetése továbbra is a T10 alapmérés után következik.

Codi 7–9. pontja az eredeti sprinttervben marad. Az önálló node és kulcskezelés az [S05](#s05), a nyílt hálózat előtti biztonsági vizsgálat a [Q22](QUESTIONS.md#q22) szerinti bizalmi modell és az [S10](#s10) része. A fizikai teljesítményt és költséget az [S06](#s06) és az [S07](#s07) vizsgálja.

<a id="s02-3"></a>
**S02.3 · 2026. december 15. · [Elszámolás hálózatszakadás alatt](PARTITION_SETTLEMENT.md)**

- Az eredeti kétaláírásos szabállyal mindhárom változaton 5 köteg elszámolása fejeződött be a harmadik replika nélkül. Változatonként 4 köteg várt a hiányzó eredetire. Egyetlen replika nem dönthet.
- A visszatérő tag 105 igazolt műveletet vett át. Ugyanennyi ismételt kézbesítés változatlanul hagyta a tárcákat. A 9 külön folyamatleállítás az első terhelés mentését, a visszatérés előtti állapotot és a megkezdett felzárkózást vizsgálta.
- A blokk közzététele, a végleges naplózás és az elkölthető jóváírás igazolása megvárta a felzárkózást. A [Q10](QUESTIONS.md#q10) nyitva marad. Tartós adatvesztést és több kötegre kiterjedő szakadást még mérni kell.

<a id="s02-4"></a>
**S02.4 · 2026. december 15. · [Tartós párhuzamos terhelés](SUSTAINED.md)**

- [Q06](QUESTIONS.md#q06) és [Q08](QUESTIONS.md#q08) · 240 fizetési köteg és egy üres kör. Az új kérelmek tartós tárolása, a következő köteg befogadása és a blokkterjesztés alatti szavazás időpontjai visszakereshetők. A következő pénzügyi szakasz megvárta az előző könyvelést.
- [Q07](QUESTIONS.md#q07) · A 96 kérelmes torlódási szakasz után is követhető az összes azonosító. Külön mérjük az érkezési időszakot és az utólagos sorürítést. Az S02.4 nem alkalmaz felvételi korlátot.
- [Q09](QUESTIONS.md#q09) és [Q10](QUESTIONS.md#q10) · A kieséses futásokban a foglalás után levált az értesítésküldő. Három további kötegben felváltva egy-egy sorrendképző és pénzügyi végpont esett ki. A kimaradt példányokat a kliens ugyanazzal az aláírással küldte újra. A 480 jóváírást mindhárom tárolóból ellenőriztük.
- A korábbi [C6](../../simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) külön történeti kontroll. A mai aláírásokkal és díjakkal végzett szakaszos kontroll ugyanazokat a kérelmeket használja, mint a két új ütemezés.

**Q09 · Korábbi bizonyítékok.** Az [L2.1](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48991686759) 88 tárcapróbája és az [L2.3b](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49001106964) 56 önálló sorrendképzési próbája sikerült. Utóbbi külön vizsgálta mindhárom replika egyenkénti kiesését. Az [I4a](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49161227574) alatt a többi résztvevő a pénzügyi folyamat szünetelése közben is haladt. A [rövid tesztsor](../../simulations/computational/system_lab/evidence/comparison.json) mind a 12 hibás körülmények között végzett futásában három replikafelzárkózás és 21 tanúsítványismétlés történt a három változat négy profilján. A [futtató](../../simulations/computational/system_lab/network.py#L251-L303) váltogatja a kieső replikát és ellenőrzi az állapot változatlanságát az ismételt kézbesítés után. Ezek a kontrollok megmaradnak. A [rögzített értesítésküldő](../../experiments/hold_notice/notice.py#L22) a külön kísérlet része. A Q09 ennek kiesését vizsgálja az S02 egyidejű forgalma mellett. Egy útvonal kiesése önmagában ezt nem modellezi.

**Kiegészítő próba.** Keverjük a fizetéseket a kérelmekkel, névjegylekérésekkel, szavazatokkal és nyugtákkal. A még hiányzó funkciók terhelését jelölt tesztüzenetekkel modellezzük. Offline visszatérés és torlódás után minden művelet sorsa követhető. A véleményezés nem feltétele a fizetésnek.

Közben érkező új kérelmek mellett működjön együtt a sorrendképzés, foglalás, elszámolás, igazolás és blokkterjesztés. A korábbi szakaszos C6 maradjon kontroll. Legyen tartós sor, újrakérés, hálózati szakadás utáni felzárkózás és összeütköző kérelmek végigvezetése.

**Lezárás.** Időrendi eseménynapló igazolja az átfedést. A 720-as terhelésen, üres és túlterhelt időszakban, kiesés és visszatérés mellett is követhető minden kérelem végállapota. Az aktív terhelés és az utólagos sorürítés ideje külön látszik. Mérjük a várakozási sorokat, átvitelt és a késleltetés mediánját, 95. és 99. percentilisét.

<a id="s03"></a>
### S03 · Összevetés azonos erőforrásokkal

**Állapot** – [Az S03 laborfeltételei teljesültek](../../experiments/equal_capacity/S03.md) a [399b4711](https://github.com/neero03gds-a11y/UCSN-Coin/tree/399b47111bb9bdcd014dcc034938d1d33b20f0fd) változaton. [Q11–Q14](QUESTIONS.md#q11) · [Q63](QUESTIONS.md#q63)

Az R2-P9 v2 az alapgráfon, azonos összkeret mellett 45,30%-kal, további kiesésekkel 45,41%-kal kevesebb időrést használt a v1-nél. A [költségtábla](../../experiments/equal_capacity/s03/costs.json) külön mutatja az aláírt üzeneteket és a szimulált borítékokat. A korábbi 56 futás és a C6 kontroll megmaradt. A projektgazda december 15-én elfogadta az R2-P9 v2 elsődleges fejlesztési szerepét. Mindhárom változatot tovább fejlesztjük és összehasonlítjuk. Az S07 valós hardvermérései után külön döntünk az alapértelmezett architektúráról. Az S04 első kérdése a [Q15](QUESTIONS.md#q15).

Azonos kérelmek, időzítés, gazdasági profil, CPU-, port- és összesített hálózati keret. A hálózati geometriát és az eltérő hibákat külön közöljük. Az S02 után több topológiával, növekvő terheléssel, azonos kiesésekkel és eltérő induló állapotokkal is ismételjük meg.

**Lezárás.** Futásonként elérhető a bemenet, állapot, sorrend és költség. Telítési próba igazolja a korlátok tényleges működését. Összevethető a forgalom, várakozás, feldolgozás, tárolás és visszaállítás. Azonos végállapot mellett rögzítjük, mely eltérés milyen feltételek között jelentkezik. A három változat megmarad.

<a id="s04"></a>
### S04 · Bányászat és blokkjogosultság

**Állapot** – folyamatban. [Q15–Q19](QUESTIONS.md#q15)

**[Q15 · Jóváhagyott közös próba](../../experiments/mining/DUAL.md).** A [rangsor](../../experiments/mining/README.md#rangsor) első párosát mindhárom prototípuson kipróbáltuk önálló SHA-256d, szimulált Bitcoin-AuxPoW és mindkét vegyes sorrend mellett. A külön bekapcsolható labor a mentés előtt és helyreállításkor vizsgálja a munkát. Az élő pool, az ASIC és a versengő blokkok jutalmazása nyitott. A kapacitás 90%-ának szimulált kiesésekor az átlagos blokköz a kézi korrekcióig az alapérték 10,10-szeresére nőtt. [Q17 részmunka-jelzés és blokkalapú igazítás](../../experiments/mining/Q17_TELEMETRY.md): a bejelentett és váratlan kiesést, valamint a minták késését önálló modellben összevetettük. Egy megfigyelő a késést is kiesésnek érzékelte. [A meglévő H3 figyelővel végzett próba](../../experiments/mining/Q17_NEIGHBOR_PROBE.md) az egyszeri kérés és válasz hasznos bájtjait, az egyoldalú és közös késést, valamint a csak igény szerint mintát kérő szomszédot vizsgálta. [Q17 bekötés a külön v2 rendszerélekre](../../experiments/mining/Q17_V2_LOAD.md): 85 utalásbeadás és 15 blokkterjesztés mellett 12/12 válasz időben érkezett. További 296 L2 rendszerüzenettel 0/12. [Q17 CPU-keret / elsőbbség / saját út](../../experiments/mining/Q17_CPU.md): azonos 296 L2 üzenet mellett a 6,25%-os keret 12/12 határidőt tartott, a leghosszabb válasz 104 időrés. [Többpoolos mérés a kiválasztott 6,25%-kal](../../experiments/mining/Q17_MULTIPOOL.md): 0–6 pool, párosított beadási és L2 késések, külön utalás a jóváírásig. Az élő hálózati költség és az újraindítás nyitott. [A bányászok visszatérési próbája](../../experiments/mining/Q17_HASH_RETURN.md) mérte a blokkidő helyreállását és a visszatérés utáni blokkszámot. [A v2 csomóponti próbában](../../experiments/mining/Q17_RETURN_PAYMENTS.md) 24 párban átlagosan 566,54 időréssel késett az ellenőrzött jóváírás. [A fogadóoldali visszajátszás szerint](../../experiments/mining/Q17_RETURN_PAYMENTS.md#fogado) a késésnövekedés 93,8%-a már az első tartós jóváírásig jelentkezett. [S01 fogadói üzenet](../../experiments/mining/Q17_HOLD_DELIVERY.md) 48/48 próbában legfeljebb nyolc időréssel követte az igazolt foglalást; helyi tárcaolvasó elkészült. [Fizetési várakozás és negyedik út](../../experiments/mining/Q17_PAYMENT_ROUTE.md) a visszatérési hullámban 847 helyett 368 időrés az első jóváírásig saját forgalomra várva, a negyedik úttal együtt 435. [Teljes bányászleállás és újraindulás](../../experiments/mining/Q17_RESTART.md) során a blokkonként beszámított idő plafonja mérsékelte a blokkáradatot, tartós kapacitásvesztéskor lassította az igazítást.

Rögzítsük a munkafeladatot, bizonyítékot, célértéket, nehézségállítást, párhuzamos munkák felosztását, blokkelfogadást és jutalmazást. Legyen közös ellenőrző tesztvektor és egyszerű referencia-bányász. A CPU, GPU és együttes végrehajtás mérendő lehetőségek.

**Lezárás.** Ugyanazt a bizonyítékot minden node egyformán ellenőrzi. Az érvénytelen, lejárt vagy ismételt munka kezelése determinisztikus. Versengő blokkok mellett a jogosító blokkszám, kibocsátás, maradvány és a kifizetések összege ellenőrizhető. A hardver kiválasztása az S07 eredményeitől is függ.

Két külön, érvényes és elfogadott blokk azonos koordinátán is külön-külön jogosult az ütemezett blokkjutalomra. A közös tranzakció és díja egyszer könyvelhető. A [Q18 könyvelési próba](../../experiments/mining/q18_shared_coordinate.py) hat beérkezési sorrendben, második munkabizonyítékkal és ismételt beadással is ezt adta. A próba bemenete az elfogadott blokkpár. **Döntés (2026-12-16).** Ha azonos koordinátán két külön elfogadott blokk ugyanazt az igazolt utalást tartalmazza, a bányászoknak járó díjrészt felezni kell. Páratlan számú legkisebb egységnél a végleges könyvelési sorrendben első blokk előállítójáé a többletegység (5 egységből az első 3-at, a második 2-t kap). A v2 a hitelesített U üzemeltetési díjat az első lezáráskor terheli. Az első blokk előállítója azonnal megkapja a nagyobbik felet, a maradék az utaláshoz foglalva marad. Ha az azonos koordinátájú második blokk ugyanebbe vagy a következő végleges lezárásba bekerül, a maradék akkor a második előállítóé. Ha a következő lezárásban sincs ilyen blokk, a maradék az első előállítóé, üres lezáráskor is. A határidő után beérkező blokk a saját blokkjutalmát kapja. [Kifizetési és helyreállítási próbák](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees). A küldő egyszer fizet, mindkét elfogadott blokk után jár az ütemezett blokkjutalom. Ugyanazon blokk ismételt beérkezése nem keletkeztet új jogosultságot. Elsőbbséget a korábbi lezárás ad. Azonos lezárásban a kisebb blokksorszám dönt, egyező sorszámnál a kisebb blokkhash. A későbbi lezárásban elfogadott blokk megtartja a későbbi helyét. [Q18 sorrendpróba](../../experiments/mining/Q18_PEER_ORDER.md#melyik-blokk-az-első-a-közös-könyvelésben): 15 v2 futásban az eltérő beérkezések mellett is közös könyvelési sorrendet adott a lezárás magassága, a blokk sorszáma és a hash. A javaslat időrése ettől eltérő sorrendet is adhat. A [v2 fogadói próbában](../../experiments/mining/Q18_PEER_ORDER.md) mindkét blokk megmaradt azonos koordinátán és azonos sorszámnál is. Az azonos tranzakcióazonosítójú, egyező igazolt utalást minden fogadó az első érvényes példánynál rögzítette. A [véglegesítési próba](../../experiments/mining/test_q18_finalization.py) mindhárom sorrendnél egyező naplót, két külön blokkjutalmat és egyetlen utalást igazolt a helyreállítás után is.

<a id="s05"></a>
### S05 · Önállóan indítható node

[A közös futtatóban igazolt részfeladat: genezisazonosítás, csatlakozás, aláírt közzététel, blokkellenőrzés és helyreállítás.](GENESIS_SYSTEM_ADDRESS.md)

**Állapot** – folyamatban. A [külön kulcsú v2 csomópont](S05_NODE.md) TCP-n üres könyvtárból felzárkózott, majd megszakítás után egyező blokkot és egyenlegeket adott. T06–T09. [Q20–Q25](QUESTIONS.md#q20) · [Q65](QUESTIONS.md#q65) · [Q66](QUESTIONS.md#q66)

<a id="eco-r005-records"></a>
**ECO-R005 · Visszaosztási események rögzítése és visszakeresése**

2026-12-24 · **Nyitott fejlesztési feladat** · [Nyilatkozat](../../research/hu/2026-12-23_onkentes_jutalekfelajanlas.md#eco-r005-declaration) · [Wallet WS04](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#ws04) · [WS06–WS07](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#ws06) · [S08 elszámolás](#eco-r005-settlement)

A node ellenőrizze a hálózatot, az eseménytípust és verziót, az aláíró jogosultságát, az aláírást és az előzményhivatkozásokat. Az eseményhez tartozzon egyedi azonosító, érintett tárca, időpont és véglegesítéskor blokkhivatkozás, blokkon belüli sorrend és nyugta. A függő kérelem különüljön el a végleges eseményektől.

| Esemény | Rögzítendő adatok |
|---|---|
| Nyilatkozat | Tárca, szöveg és verzió, aláírás, közzététel, külön engedélyezett név. A végleges közzététellel a semleges tárca résztvevővé válik. |
| Szokásfigyelő jelzés | Jelzésazonosító, algoritmusverzió, időablak, ok és ellenőrizhető eseményhivatkozások. |
| Vétóügy és válasz | Ügyazonosító, jelzés, érintett nyilatkozat, indoklás, válasz és állapot. |
| Szavazat | Ügy, jogosultság igazolása, szavazó és előjel. Ügyenként és jogosultanként legfeljebb egy érvényes szavazat számít. |
| Felfüggesztés | Ügy, érintett tárca, első érvényes negatív voks azonosítója és hatály kezdete. Az ügy további voksai nem indítják újra az időszakot. |
| Nyilvános óvás | Azonosító, ügy, érintett tárca aláírása, jóváhagyott üzenetszöveg, hivatkozások, időpont, érdemi elbírálás és az elfogadás vagy elutasítás igazolása. |
| Szavazatmódosítás | Ügy, óvás, azonos szavazó, előző voks, új előjel és aláírás. A korábbi változat történeti adat. Azonos előzményre érkező ütköző módosítások közül csak egy léphet hatályba. |
| Visszatartás és pótlás | Érintett tárca, ügy, eredeti elszámolási időszak és járandóságtétel, atomösszeg, az óvást elfogadó döntés és a jóváírás nyugtája. |
| Döntés és kizárás | Ügy, érvényes pozitív és negatív darabszám, lezárás, döntési bizonyíték, hatály és eredmény. A korábbi nyilatkozat visszakereshető marad. |
| Egyéves felajánlás | Rendelkezésazonosító, kedvezményezetti típus és azonosító, megosztás, 25%, 50%, 75% vagy 100%, kezdet, lejárat, önálló névjóváhagyás, aláírás. |
| Elszámolás | Ciklus, rendelkezés, tényleges járandóság, saját rész, kedvezményezettenkénti atomösszeg és végleges nyugta. |

**Belső üzenetek és nyilvános óvás · [Wallet WS08](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#eco-r005-inbox).** Az UCSN hálózatán titkosított, címzett értesítés kapcsolja az érintettet az ügyhöz, a felfüggesztéshez, a döntéshez és a jóváíráshoz. A szavazók kapjanak értesítést az óvásról és az újraértékelés megnyílásáról. A belső üzenet tartalma és olvasottsága maradjon ki a nyilvános naplóból. A főkönyvön külön aláírt nyilvános óvás jelenjen meg. Az ügyazonosító alapján az eredeti voks, módosítása, a döntés és a pótlás nyugtája is visszakereshető legyen a megfelelő hozzáféréssel. A kézbesítés és az olvasás nem feltétele a hálózati állapotváltásnak. Kapcsolatszakadás után eseményenként és címzettenként egy értesítést mutassunk.

**Lekérdezés.** Tárcaazonosítóval kérhető legyen az aktuális állapot és a lapozható időrend. Esemény-, ügy-, rendelkezés- vagy nyugtaazonosítóval a kapcsolódó előzményeket is adjuk vissza. A kedvezményezett azonosítója és a ciklus alapján ellenőrizhetők legyenek a jóváírások. A lekérdezés adja meg a vizsgált végleges blokkot. Az eredmény korábbi blokkig visszajátszható legyen. A nyilvános név nem egyedi kulcs. Jóváhagyás nélkül a név a beküldött adatból is maradjon ki. A nyilvános válaszban ne legyen saját pénzügyi kimutatás vagy magánadat.

**Lezárási próba.** Azonos beadáskor ugyanaz az azonosító és végleges nyugta jár. Azonos azonosító eltérő tartalommal, hamis aláírás és idegen ügyhöz csatolt szavazat elutasítandó. A napló és az indexek újraindítás, index-újraépítés, kapcsolatszakadás, újbóli beadás és negyedik node felzárkózása után is ugyanazt az állapotot, sorrendet és nyugtát adják ugyanazon végleges blokknál. Az ellenőrzés fedje le a bejelentés előtti, a nyitott és a lezárt ügy állapotát is.

**[Cake Wallet alapváltozat · W08.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/45c2a17ad6cf20fe2ebae81e60512e31516f6942/docs/hu/07_CAKE_INTEGRACIOS_SPRINT.md#coin).** A tárca fejlesztése párhuzamosan indulhat, egyértelműen jelölt helyi tesztadatokkal. Az aláírás maradjon a készüléken, a Coin elérését közös modul kezelje. Az első közös próbához egyeztetett tesztcímek és aláírási példák ([Q21](QUESTIONS.md#q21)), valamint verziózott felület ([Q25](QUESTIONS.md#q25)) kell a hálózat azonosításához, az egyenleg, az előzmények és a díjak lekéréséhez, az aláírt utalás beküldéséhez és az állapot újracsatlakozás utáni egyeztetéséhez. A [Coin belső A → B próbája](../../simulations/computational/system_lab/test_wallet_baseline.py) összehasonlítási alapot ad az egyenlegekhez és az igazolt jóváíráshoz. A labor maga ír alá. A [közös WS06–S05 próbában](../../simulations/computational/system_lab/s05_exit_roundtrip_test.dart) a tárcák a végleges részvételhez tartozó díjat mutatták és írták alá, az oda-vissza utalás nyugtái egyeztek. A sprint sorrendje változatlan.

A v2 a [Q25 szerinti címenkénti egyenleget](S05_NODE.md) a végleges összeggel, foglalással, elkölthető összeggel és függő bejövő jóváírással adja vissza. A három szavazó és az olvasó próbája a kétaláírásos foglalástól az újraindításon át a végleges nyugtáig ellenőrzi a nézetet.

**Közös Wallet Core és API.** Azonos tesztkliens kérjen címet, egyenleget, jogosultságot, kifizetési állapotot, igazolást és hálózati díjelőnézetet mindhárom rendszertől. Küldjön aláírt próbautalást és ellenőrizze a végállapotot újracsatlakozáskor. A hálózat az összeg, a jutalék, az esetleges U és a teljes terhelés hiteles forrása. A W08.2 kompatibilitási próba és a végleges tárcaválasztás külön feladat.

Legyen saját adatkönyvtár, hálózatazonosító, induló állapot, valódi hálózati kapcsolat, társak keresése, kulcskezelés, parancssori felület, tárcakapcsolat, állapotlekérdezés és teljes újraszinkronizálás. A három architektúra külön tesztkonfigurációban indítható. A protokollváltozatok véletlen keveredését ki kell zárni. W03.12 (Q20, Q61): tervezzük és ellenőrizzük a genezishez kötött, normál fizetési címtől elkülönített logikai rendszercímet, amelyet minden egység csatlakozáskor ismer és ellenőriz, továbbá rendszerüzenet-típusonkénti hitelesítést és decentralizált feldolgozást, helyes és hibás/ismételt bemenetekkel; a pénzügyi regressziók maradjanak változatlanok.

**Lezárás.** Külön folyamatok önálló kulccsal és adatbázissal indulnak, csatlakoznak, utalnak, blokkot ellenőriznek és megszakítás után visszaállnak. Új node üres könyvtárból ugyanarra az állapotra jut. A próba nem olvassa másik node adatbázisát, és a hálózati működéshez nincs közös tesztkulcs.

<a id="s06"></a>
### S06 · Zárt fizikai teszthálózat

**Állapot** – fizikai gépek szükségesek. A [zárt hálózat indítócsomagja](S05_TESTNET.md) külön gépenkénti kulcsot, közös konfigurációt és három aláírt csomóponti eredményt összevető parancsot ad. Az önálló S05 a Q19 pool mindhárom ágának konkrét bizonyítékát ellenőrzi. Az első fizikai hálózati futás még hátravan. [Q26–Q28](QUESTIONS.md#q26)

<a id="ping-01"></a>
**Elfogadott döntés · 2026-12-22.** A bolti QR a hálózatot és a fogadó csomópont azonosítóját adja meg. A tárca ismert vagy felderített végponton kérdez rá a fizetési adatokra (`payment-info`). Érvényes válasz után külön PING-01 üzenet nélkül folytatható a szokásos fizetési folyamat. A válasz a lekérdezés pillanatában igazolja az elérhetőséget. [A Wallet útvonalválasztó kódja](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/651e0f7195b79d23bd3bff35e5a2926bc2cf0f2f/integration/cake/keys/lib/ucsn_lab/ws03/payment_route.dart)

**Végrehajtott mérési terv.** [Eredmények és reprodukció](S06_MERCHANT_QR.md). Az összevont Wallet bolti QR-próbája után ugyanazt a terhelést futtassuk a változatlan v2 kontrollal és az opcionális felderítéssel. Mindkét változaton legyen egy ép útvonalú eset és egy, amelyben az igazolt foglalás után megszakítjuk a fogadó kapcsolatát. Rögzítsük az előzetes lekérdezés többletidejét és forgalmát, a gyorsértesítés célba érését és idejét, valamint helyreállás után az egyszeri végleges jóváírást.

**PING-01 · Proaktív adaptív útvonalfelderítés (2026-12-20).** A v2-höz kapcsolt, jóváhagyott kutatási terv. Az első működő szoftverváltozat és négy kontrollált próba elkészült. A kísérleti változatban érvényes címzett cím megadásakor, jóváhagyás előtt egyetlen oda-vissza, pénzügyi állapotot nem módosító felderítő üzenet indul a meglévő adaptív szomszédfigyelés alapján. Az érintett node-ok késleltetési, terhelési és ismert alternatív szomszédkapcsolati adatokat adnak hozzá; a feladó ezekből előzetesen kedvezőbb útvonalat választhat. A meglévő menet közbeni adaptív korrekció és az időbeli gyors kapcsolatok megmaradnak. A címzett tárca offline lehet, ha a hálózati cél feloldható. Ez nem a W03 névjegy-lekérdezés, és nem indít utalást vagy foglalást. Először ellenőrizni kell a v2 tényleges szomszédfigyelési és útvonalválasztási kódját. Azonos terhelési és kiesési mintával összevetendő a változatlan v2 és az egyetlen oda-vissza pinges változat, kapacitásfoglalás nélkül. Mérendő: jóváhagyástól véglegesítésig eltelt idő, torlódás, útvonalkorrekciók, CPU és többletforgalom; lejárt vagy hiányzó válasz esetén visszaesés a meglévő útvonalválasztásra. A felderítés gyakoriságát korlátozni kell, a jelentett terhelést mért eredményekkel ellenőrizni. A pénzügyi és egyszeri teljesítési invariánsok nem változhatnak. Ebben a szakaszban az összevont szoftver integrációját ellenőrizzük. A fizikai próbák külön szakaszban következnek.


**S06 v2 · GitHub-próba a közzétett csomagból.** A `12ec4d5` kiadást három külön Linux hálózati névtérben indítottuk el. Anna utalása mindhárom szavazón véglegesült. Ezután az első szavazó hálózati csatolóját leválasztottuk a hídról. Béla visszautalása közben a blokkmagasságok 1/2/2-re váltottak. Visszakapcsolás után ugyanaz az első folyamat automatikusan felzárkózott. A három végleges blokkazonosító, az egyenlegek és mindkét nyugta egyezett. Béla aláírt megbízásának újrabeadása az eredeti nyugtát adta vissza. Anna 4 244 995, Béla 748 745 elkölthető atommal zárt, foglalás és függő bejövő tétel nélkül. [GitHub-futás és letölthető mérési jegyzőkönyv](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50071928841)

**Q24/Q54 · Gördülő frissítés és mentés.** A `6fbb1d7` és a `12ec4d5` közzétett, SHA-256-tal ellenőrzött csomagokat külön Python-környezetből futtattuk Linuxon. Három node egyenként frissült; az új termelő két régi szavazó és a régi termelő két új szavazó mellett is véglegesített. A magasság-1 offline mentést külön könyvtárban, az eredeti identitás leállítása után indítottuk el: magasság-3-ra felzárkózott, a három blokk, a nyugták és az egyenlegek egyeztek. SQLite integritásellenőrzés és ismételt beadás sikerült. [Mérési futás és bizonyíték](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50083791277). A fizikai, eltérő operációs rendszerű és valódi adatformátum-váltási próba még nyitott.

**Q25 · Gazdasági tárcakapcsolat.** A külön bekapcsolható [M01–M03 tesztprofil](S05_NODE.md#wallet-economy) 25 bázispontos fizetést, pontos kizárási időt és végleges blokkhoz kötött referencia-, jogosultsági és járandósági bizonyítékot ad. A Linux, macOS és Windows indításpróbában a három szavazó és az újraindított node eredménye egyezett; a [teljes kiadási futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706362) és a [háromváltozatú összevetés](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706252) sikerült. Magasabb terhelés, a másik két prototípus hálózati felülete és a Cake oldali bizonyíték-ellenőrzés még nyitott. A Q68 megosztott jutalék nem elfogadott integráció.

**Q27/Q28/Q25/Q67 · [Forgó szakadás és műveletenkénti mérés](S06_ROTATION.md).** Két külön GitHub-futásban a kiadott `53cceef` csomagon mindhárom szavazó levált, a két élő szavazó véglegesített, majd az 1+1+1 szakadásban megállt a véglegesítés. Pár visszatérésekor az ötödik, megőrzött utalás új aláírás nélkül lezárult; ismételt szakadás, felzárkózás és tárca-váltás után a nyugták, egyenlegek és gazdasági bizonyítékok egyeztek. A bővített futás 720 aláírt alkalmazásüzenetet mért 1/5/15 párhuzamossággal, külön alapjárati és csatolóforgalommal. A fizikai gép, tartós skálázás és a Cake UI még nyitott.

**Fizikai gépek előtt javasolt integrációs sorrend**

1. Q24/Q54 – két kiadott ZIP között csomópontonkénti frissítés a meglévő adatkönyvtárral. A régi és az új verzió együttes futása alatt ellenőrizzük a nyugtákat, a szavazóazonosságot és az egyszeri könyvelést. Külön példányon ellenőrizzük a mentés visszaolvashatóságát.
2. Q27/Q28 – a szakadáspróbában forgassuk a leválasztott szavazót. Mindhárom szavazót különválasztva mérjük a véglegesítés megállását, majd páronkénti visszakapcsolás és ismételt szakadás mellett a felzárkózás idejét.
3. Q25/W08.3 – ugyanaz a tárcakliens saját kulccsal és mentett megbízással kérje le két külön node-ról az egyenleget, az előzményeket és a nyugtát. Újracsatlakozáskor a korábban függő művelet ugyanahhoz a végleges terheléshez vezessen.
4. Q67 – a csomagolt node próbái rögzítsék műveletenként a hálózati bájtokat, az időt és az adatbázis növekedését, az alapjárati forgalmat külön mérve. A fizikai gépek energiafogyasztása az S07 méréséhez tartozik.

Windows, Lubuntu és MacBook külön folyamatokkal, önálló kulcsokkal, érték nélküli tesztegyenlegekkel. Rögzítendő a gépkiosztás, óraeltérés, sávszélesség, verzió és naplózás. Forgassuk a gépek szerepeit a hardverhatás elkülönítéséhez.

**Lezárás.** Mindhárom architektúra teljesít telepítést, csatlakozást, kétirányú fizetést, fizikai kapcsolatvesztést, különválást, visszatérést, gépújraindítást és felzárkózást. Naplókkal igazolt az egyező végállapot, a korábbi nyugták sorsa és az egyszeri könyvelés. Három gép a működést teszteli, nagy hálózati skálázást még nem igazol.

<a id="s07"></a>
### S07 · Valós hardver- és üzemeltetési költség

**Állapot** – fizikai mérés szükséges. [Q29–Q31](QUESTIONS.md#q29) · [Q67](QUESTIONS.md#q67)

**M10/G12 mérés.** Üres blokkhoz mérjük egy további csomag és egy művelet költségét. Külön sor szükséges a méret, terjesztés, újraküldés, helyreállítás, ellenőrzés és állapotírás adatairól. Az elérhető normál utalás, kérelem, profil, szavazat és közösségi jóváírás vizsgálandó több terhelésen, külön a díjmentes műveletekkel. A hiányzó funkciót jelöljük mérés nélkül.

Külön mérjük az üresjáratot, a node működését, a bányászatot és ezek együttes fogyasztását. Rögzítsük a mérőeszközt, hőmérsékletet, CPU/GPU-időt, memóriát, háttértár-növekedést, hálózati irányokat, hasznos munkát, elutasításokat és kieséseket.

**Lezárás.** Megismételhető eredménysor készül azonos bemenetekkel. Ismert a Wh/sikeres utalás, Wh/elfogadott blokk, forgalom és tárolás. A bányász költsége különválik az egyszerű node költségétől. A költségmodell megadja az egységárakat, a mérési bizonytalanságot és az üresjárati korrekciót.

<a id="s08"></a>
### S08 · M01–M10 és gazdasági önfenntartás

**Állapot** – a motor részben működik, véglegesítés az S07 után. I5–I6, SIM-013. [Q32–Q45](QUESTIONS.md#q32) · [Q68](QUESTIONS.md#q68) · [Q69](QUESTIONS.md#q69)

<a id="eco-r005-settlement"></a>
**ECO-R005 · Szokásfigyelés, közösségi vétó és egyéves felajánlás**

2026-12-24 · **Nyitott fejlesztési feladat** · [S05 napló](#eco-r005-records) · [Wallet WS07](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#ws07) · [WS08](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#ws08) · [ECO-R005](../../research/hu/2026-12-23_onkentes_jutalekfelajanlas.md) · [Korábbi csalásmérés](../../experiments/redistribution/README.md)

1. **Jelzés.** Összehasonlítandó minták az ismétlődő közös pénzforrás, az összehangolt fizetési időpontok és a visszaosztás közös célra gyűjtése. Mérjük a találatokat és a téves jelzéseket azonos terhelés mellett egy- és többtárcás kontrollon, családokon és telefonfarmon. A jelzés indoklása legyen reprodukálható. Közös node, IP-cím, név vagy felajánlás önmagában nem alap kizárásra. A jelzés önmagában nem függeszti fel a jogosultságot, és nincs szavazati súlya.
2. **Szavazás.** Csak az adott ügy érvényes szavazatait számoljuk. N a kizárást támogató negatív, P a részvételt támogató pozitív darabszám. Ha N + P pozitív, a százalékok rendre 100 × N / (N + P) és 100 × P / (N + P). Nulla voksnál nincs százalék. Szabályos lezáráskor a közösségi vétó feltétele **N > P**, a kijelzett százalék kerekítésétől függetlenül. A névjegy értékelése nem szavazat ebben az ügyben.
3. **Hatály.** A végleges kizárás a hatályától a visszaosztást érinti. A tárcából továbbra is lehet küldeni és fogadni, és a tulajdonos helyreállíthatja a tárcát. A helyreállítás és az újraközlés nem törli a döntést. A gazdasági jogosultság, az M03/M05, az önkéntes kilépés és a közösségi kizárás külön okként maradjon lekérdezhető.
4. **Felajánlás.** A résztvevő felajánlás nélkül megtartja a teljes járandóságát. Egy évre **25%, 50%, 75% vagy 100%** választható hitelesített segélyszervezeteknek, a hálózatot fenntartó bányászoknak vagy megosztva. A teljes felajánlást egyszer számoljuk az adott ciklusban ténylegesen járó részből. A saját rész és az összes kedvezményezettnek könyvelt atomok összege egyezzen a járandósággal. A bányászoknak felajánlott rész külön tétel. Az alapjutalom és az üzemeltetési díj változatlan. Az elszámolás offline Wallet mellett is egyszer történjen meg. Lejárat után a régi rendelkezésből ne induljon új továbbítás. A nyilatkozat és a felajánlás neve csak külön-külön engedéllyel kerülhet nyilvánosságra.

<a id="eco-r005-pairs"></a>
**Magántárcák közötti teljesült utalások · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#eco-r005-pairs)**

Elsőként azt mérjük, hogy ugyanabban az időszakban melyik privát cím melyik másik privát címnek hányszor utalt. A közös címzett próbája külön kontroll marad.

- **Számlálás.** Rögzített hálózaton és végleges ellenőrzőpontnál a kezdőponttól a végpontig, a végpontot már kihagyva számoljuk az időszakban véglegessé vált átutalásokat. Az A → B és B → A irányhoz külön darabszám, atomösszeg és időrend tartozzon. Azonos összegű, önálló utalások külön számítanak. Egy teljesítés egyedi főkönyvi azonosítója csak egyszer számít, akkor is, ha több blokk vagy nyugta tartalmazza. Kérelem, foglalás, függő vagy elutasított megbízás nem teljesítés.
- **Besorolás.** Két különböző, a teljesítéskor magáncímként besorolt végpont szükséges. A szervezeti és az ismeretlen eseteket külön mérjük. A nyilvános névjegy hiánya nem bizonyít magánstátuszt. Több cím egy tárcaként csak igazolt összerendelés esetén kezelhető. A történeti besorolás hálózati forrását még ellenőrizni kell.
- **Vizsgálandó javaslat.** Mutassuk meg a kétirányú forgalom időbeli közelségét is. Minden A → B teljesítés után keressük az első szigorúan későbbi B → A teljesítést, és fordítva. Hiányzó ellenirányt külön jelöljünk. Egy ellenirányú esemény több megfigyelésben is a következő lehet, de az összegbe csak egyszer kerül. Az időbeli közelségből nem következik azonos pénz eredete vagy közös tulajdon.

**Kis szintetikus próba · 2026-12-24.** A [0, 180) időablakban A → B a 0., 60. és 120. időegységben teljesült. B → A az első esetben a 15., 75. és 135., a másodikban az 1., 61. és 121. időegységben. Utalásonként 1 000 000 atommal mindkét esetben irányonként 3 teljesítés és 3 000 000 atom adódott. A → B után az ellenirányig eltelt idő rendre 15, 15, 15 és 1, 1, 1. Ezek próbaadatok, nincs kijelölt riasztási küszöb.

Az eredeti hat rekordhoz sorrendben az első rekord másolatát és foglalását, egy függő, egy elutasított, egy bolti, egy ismeretlen címzettű és egy pontosan a végpontra eső tételt adtunk. A 13 rekord minden ciklikus eltolását kipróbáltuk eredeti és fordított sorrendben is. A két mintán mind az 52 sorrendi ellenőrzés a várt eredményt adta. Helyi számlálási próba előre megadott státuszokkal. A node-ok és a Wallet közös mérése még hátravan.

**Következő szimuláció.** Azonos időtáv, tranzakciószám és bruttó forgalom mellett hasonlítsuk össze a családi támogatást, a közös kiadások gyors rendezését, az ismétlődő oda-vissza utalást és az A → B → C → A kört. Legyen azonos eseménysor eltérő valós indokkal is. Ilyenkor ugyanazt kell mérni, és az indok nem dönthető el a főkönyvből. Mérjük a téves jelzést és a kihagyott esetet mintánként. Teszteljük külön az egyes párokban nem látható köröket. A darabszám és az időzítés önmagában nem indít szavazást vagy felfüggesztést.

<a id="eco-r005-evidence"></a>
**Főkönyvi hivatkozások ellenőrzése · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#eco-r005-evidence)**

Tervezett algoritmus és próbák. A konkrét gyanús minták és küszöbök még nyitottak. A főkönyv egy eseménysort igazolhat. Az érintettek szándéka és a csalás ténye ebből önmagában nem következik.

1. **Rögzített bemenet.** Az [S05 ügyéhez](#eco-r005-records) tartozzon a hálózat, a végleges ellenőrzőpont, az érintett nyilatkozat és tárca, a vizsgált időszak, a szabály azonosítója és verziója, a tranzakcióazonosítók, a kifogás és az indoklás. Az aláírt voks ugyanennek a változatnak az azonosítójára hivatkozzon. Utólag ne lehessen alatta kicserélni az adatokat.
2. **Ellenőrzés.** A node a saját igazolt főkönyvéből olvassa ki az eseményeket. Vizsgálja a véglegességet, az időszakot, a tárca szerepét, az irányt és a szabály által megkövetelt kapcsolatot. Egy tranzakció egyszer számít, több blokkban is. Az adott szabály teljes vizsgálati körét a rögzített állapotból építse fel, hogy egy válogatott lista ne torzíthassa az eredményt. Kizárólag azonos szabályverzióval, egész atomokkal és főkönyvi sorrenddel számoljon.
3. **Eredmény és hatály.** A hiányosan szinkronizált node várjon a pótlásra. A bizonyítottan hibás, idegen vagy a mintát nem igazoló hivatkozást indoklással utasítsuk el. Ismeretlen szabály esetén sem igazolható a minta. A sikeres ellenőrzés nyugtáján szerepeljen a szabály, az ellenőrzőpont, a felhasznált tételek és az eredmény. Csak az ellenőrzött ügyhöz tartozó [első érvényes negatív szavazat](#eco-r005-appeal) függeszthet fel. A jelzés, a nyugta és az óvás sem szavazat.
4. **Ismétlés.** Azonos tárca, szabály és azonos igazolt eseménysor esetén a sorrendcsere, új bejelentő, átírt indoklás vagy új beküldési azonosító ne indítson újabb felfüggesztést. Elfogadott óvás után próbáljuk újra ugyanazokat a tételeket. Külön vizsgálandó a részben átfedő ügyek és az utólag beérkező új bizonyítékok kezelése.

**Kontrollpróba.** Kizárólag tesztminta legyen két különböző feladó utalása B-nek. A → B és C → B megfelel. A → B kétszer, illetve A → B és C → D nem felel meg. Két vásárló fizetése ugyanannál a boltnál szintén megfelel, pedig szabályos lehet. Ezt a téves gyanú kockázataként mérjük. A próbát ne engedélyezzük felfüggesztési szabályként. Négy node-on eltérő érkezési sorrenddel, újraindítással és felzárkózással is azonos végleges eredményt és indokkódot várunk. Mérjük külön a téves jelzéseket, a téves felfüggesztéseket és a fel nem ismert eseteket.

**A hivatkozások külön próbája.** A mesterséges főkönyv tételei sorrendben 1 (A → B), 2 (C → B), 3 (C → D), 4 (A → B) és az 1 másolata. Csak a megadott hivatkozásokat ellenőrizve [1,2] és [2,1,1] → azonos találat, [1,1] és [1,4] → kevés különböző feladó, [1,3] → idegen tétel, [1,9] → teljes főkönyvnél hiányzó tétel, [1,2] szinkronizálás előtt → függőben. Ismételjük meg eredeti sorrendben, fordítva, majd az első egy, illetve két elemet a sor végére téve. Ez a részpróba a teljes időszak elemzését és a szavazást nem vizsgálja.

<a id="eco-r005-appeal"></a>
**Felfüggesztés, óvás és visszamenőleges elszámolás · 2026-12-24**

- **Első negatív voks.** A szabályosan megnyitott ügyben az első jogosult, hitelesített és véglegesen rögzített negatív szavazat időpontjától függesszük fel a visszaosztási jogosultságot. Nem kell hozzá negatív többség. Az önálló jelzés, a bejelentés, a pozitív vagy érvénytelen voks nem váltja ki. A végleges kizárást továbbra is csak a lezárt szavazás döntheti el.
- **Függő tételek.** A felfüggesztés kezdetétől a normál elszámolásban időszakonként meghatározandó, mennyi járt volna az érintettnek az adott felfüggesztés nélkül, a többi jogosultsági feltételt megtartva. A tételt elkülönítve tartsuk nyilván. Ne lehessen elkölteni, továbbítani vagy másoknak újra kiosztani. Korábbi egyenleget ne vonjunk el.
- **Érdemi óvás.** Az ügyhöz kötött nyilvános üzenet után az érdemi felülvizsgálatban a szavazó megtarthatja vagy új aláírt eseménnyel módosíthatja saját voksát. A módosítás az előző érvényes voks helyére lép. Számítsuk újra a darabszámokat és százalékokat. Az óvás puszta beérkezése vagy az időközi arány változása nem elfogadó döntés.
- **Elfogadás.** Az igazolt elfogadó döntés szüntesse meg az adott ügyhöz tartozó felfüggesztést. A teljes, egyébként járó összeget az eredeti tételek alapján visszamenőleg, egyszer kell jóváírni. A jóváírás és a tétel rendezetté tétele egyetlen oszthatatlan művelet legyen. Az eredeti járandóságtétel azonosítójával zárjuk ki a kettős jóváírást újrapróbálás, átfedő ügy vagy újraindítás esetén is.

**Elfogadási próba.** Két pozitív voks után az első negatív már felfüggeszt. További két negatív voks után az állás 3/2. Érdemi óvás után egy negatív voks pozitívra módosul. Az új eredmény 2/3, azaz 40% és 60%. Külön igazolt elfogadáskor a felajánlás nélküli példában 120 000 és 80 000 visszatartott atom után pontosan 200 000 atom jár vissza. A másodszor beadott döntés újabb jóváírása 0 atom. Azonos nyugta és tételes előzmény legyen látható a négy node-on és a visszatérő Walletben. Érvénytelen vagy más tárca nevében beadott óvás ne nyisson újraértékelést.

**Közös próba a Wallettel.** Lezárt ügyben 51/49 negatív/pozitív voks kizárást eredményez, 49/51, 50/50 és 0/0 nem. A 10 001/10 000 esetben azonosra kerekített százalék mellett is a negatív többlet dönt. 1 000 000 atom járandóságnál a négy arány rendre 250 000, 500 000, 750 000 és 1 000 000 atomot irányít át. A 75%-os vegyes próbában például 500 000 atom jut a segélyszervezetnek, 250 000 a bányászoknak és 250 000 marad a tárcánál. Teszteljük a nulla járandóságot, a lejáratot, a hibás arányt, a megismételt elszámolást és a két névengedély mind a négy kombinációját.

**Nyitott döntések.** A jelzési küszöb, szavazói jogosultság, részvételi minimum, lezárási idő, az óvás érdemi vizsgálatának és elfogadásának feltételei, a függő összeg sorsa elfogadó döntés nélkül, a végleges kizárás hatálybalépése, az egyéves időszak határesetei, atomkerekítés és a bányászok közötti felosztás szabálya még tisztázandó.

**Kiegészítő próba.** Azonos egységben és időszakban hasonlítsuk össze a mért költséget és az elérhető bevételt. A szezon és a jutalomszünet külön sor. Mindkét keret kifutása után elegendő fedezetnél az erre szolgáló U nulla. Hiány esetén a vizsgált pótdíj teljesen a bányászati fenntartásé. A közösségi 67% és az M08 arány érintetlen. Külön, kapcsolható ECO-R004 próbán vizsgáljuk a kétoldalú, oszthatatlan elszámolást az M01 kontroll mellett.

**Q69 · [Elkülönített ECO-R004 labor](../../experiments/shared_levy/README.md).** Egyetlen SQLite tranzakcióval, két szerephez kötött Ed25519-jóváhagyással, normál/emelt kulccsal és kísérleti bruttó T-vel 126 egész-atomi kombinációt, hét regressziós tesztet, öt tényleges folyamatmegszakítást és párhuzamos újrabeadást ellenőriztünk. A helyi próba és a [Linux-, macOS- és Windows-CI](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092819789) sikerült. Ez nem hálózati integráció. A [2026-12-17-i részleges Q68 döntés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-recipient-deduction) elfogadta a fogadói rész levonhatóságát a beérkező utalásból; külön fogadói fedezet nem szükséges. [Rögzített 50/50 arány](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-fixed-half) elfogadva; v2 laborban más arány nem hajtható végre, nyolc helyi teszt sikeres. A december 21-i hálózati változatban a kérelem bruttó, a díjkulcs 0,5%, a jutalék páratlan atomja a fogadót terheli, az U-t a küldő fizeti. A referenciaforgalom a küldőnél a bruttó, a fogadónál a nettó összeg. [Hálózati és Cake-próbák](https://github.com/neero03gds-a11y/UCSN-Coin/blob/5f97bfde12bfbfa2916ad7b62e541ebcf952f0a1/tests/2026-12-21-v2/cake-50-50-es-v2-integracio.md)

A döntésjegyzéket, a tényleges kódot és a gazdasági eredményeket tételesen egyeztetjük. Vizsgáljuk az alacsony és nagy forgalmat, a hosszabb szünetet, a 10%-os határt, az eltolódást, a két készlet önálló és együttes kifutását, valamint az azt követő időszakot.

**Lezárás.** Minden atom elszámolható. A tartalékok, függő kifizetések, járandóságok és díjak együtt egyeznek a főkönyvvel. A mért költségek alapján külön látható a fenntartás fedezete és hiánya. A döntések forrással, teszttel és verzióval rendelkeznek. Fedezethiány esetén a paramétereket újramérjük, a közösségi keretet nem fordítjuk üzemeltetésre.

<a id="s09"></a>
### S09 · Egyszerűsítés és optimalizálás

**Állapot** – a futtató leválasztását előrehoztuk az [S02.2-be](#s02-2). A teljes mérés a T10 alapmérés után következik. I7. [Q46–Q48](QUESTIONS.md#q46)

Azonosítjuk a költséges vagy egymást átfedő elemeket. Először egyenként kapcsoljuk ki őket, majd a kombinációkat is mérjük. A változatlan kontrollokat, a forrásokat és a visszaállítás útját megőrizzük.

**Lezárás.** Minden átvett módosítás mérhető javulást ad, és az eredeti pénzügyi, helyreállítási és egyszeri teljesítési feltételek változatlanul teljesülnek. A kiválasztott alapkonfiguráció mellett mindhárom változat továbbra is futtatható.

<a id="s10"></a>
### S10 · Nyilvános teszthálózat előkészítése

**Állapot** – tervezett. [Q49–Q56](QUESTIONS.md#q49) · [Q70](QUESTIONS.md#q70) · [Q71](QUESTIONS.md#q71) · [Q72](QUESTIONS.md#q72)

**Nyilvános státusz · [Q51](QUESTIONS.md#q51).** A W03.16 szerint külön teszteljük az egyszeres kijelölést, a piszkozat módosítását, a közzétételt és a korábbi változat visszakeresését. Ellenőrizzük a közzétett státuszt és a korábbi szervezeti szavazatok megőrzését. A W03.17 szerint a magánszemély névjegy nélkül is utalhat és fogadhat, róla nem lehet szavazni. A W03.18 a másik három státuszhoz legalább egy ellenőrizhető nyilvános forrást ír elő. Próbáljuk ki a közzétételt forrás nélkül, külön-külön mindkét linkkel, együtt és módosítás után. A W03.19 szerint a vállalkozásoknál és segélyszervezeteknél a meglévő adószámot és nyilvántartási számot külön kell megadni. Teszteljük mind a négy kombinációt és a közzétett változás utáni új adathitelesítést. A W03.21 szerint a vállalkozások és a segélyszervezetek megfelelő forrás esetén akkor is közzétehetik a névjegyet és kaphatnak adathitelesítési szavazatot, ha a nyilvános oldalról hiányzik a tárcacím.

**Segélyszervezet · W03.22.** A hivatalos, nyilvános nyilvántartási adatlap saját weboldal nélkül is elegendő forrás. Teszteljük a meglévő azonosítók megadását és azt, hogy a link önmagában nem ad közösségi hitelesítést.

**Állami névjegy · W03.20.** Ellenőrizzük az ország hivatalos nevét, az eljáró intézményt, annak meglévő azonosítóját és a kormányzati vagy intézményi hivatkozást. A teljes UCSN-cím összevetésekor külön eredmény legyen az egyezés, a címhiány, az eltérés és az oldal elérhetetlensége. Az egyezés önmagában nem ad közösségi hitelesítést.

**Szavazási jogosultság · [Q52](QUESTIONS.md#q52).** A W03.13–15 ellenőrzésekor vizsgáljuk a teljesült utalást, a 30 napos aktivitási határt, az újraaktiválást és a névjegyverziókat. Új szervezeti névjegy közzétételekor az adathitelesítés induljon újra. Magánszemély a szavazói feltételek szerint értékelhet szervezetet. Magánszemélyről egyik típusú szavazat sem adható le. Az S02 terhelési próbája tesztszavazatokat használ.

**Tárcaátvételi próba.** A W08.2 alapján a Cake Wallet az elsődleges jelölt. iOS, Android, macOS, Windows és Linux külön eredménysort kap. Ellenőrizzük a W03 névjegyet, szervezeti címzettnél a két független értékelést és a szavazat nélküli állapotot. A W03.10 szerint a tulajdonos ne tudja átírni a saját közösségi összesítéseit. W03.11: ellenőrizzük a nyilvános profil közzétételét és frissítését, a közzétevői adatköltség elszámolását és az offline címzett aktuális profiljának hiteles gráfállapotból való lekérdezését, a Q62/Q66 szerinti méréssel és protokollpontosítással. W03.12: ellenőrizzük a genezis-rendszercímre címzett profil- és szavazatüzeneteket, a díjelszámolást és a normál utalásoktól való elkülönítést. Az M01 utalás fogadói művelet nélkül működjön. W03.9/W03.11/W06.1: cím beírásakor jelenjen meg az Infó lekérés gomb; csak megnyomásakor induljon lekérdezés. A névjegy közvetlen érvényes válasz vagy hiteles gráflekérdezés alapján jelenjen meg; ha egyik sem elérhető, legyen egyértelmű állapotjelzés. A normál M01 utalás teljesíthető legyen külön segélykatalógus vagy segélytranzakció nélkül. A Fogadás menü csak támogatott megosztott kérelemhez használható. Jóváhagyás előtt látható legyen a külön jutalék, az esetleges U, a teljes terhelés és a nettó jóváírás. A felület jelezze az elérhetetlen funkciókat.

Kiadásjelölt node, bányász és egységes teszttárca, elkülönített tesztérmék, telepítők, induló kapcsolatok, verziókezelés, naplózás, helyreállítási útmutató, hibajelentés és frissítési próba. A [tárca külön fejlesztési tárolója](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/main) a kapcsolódó feladatokat saját ütemezéssel viszi tovább.

**Lezárás.** Külső tesztelő tiszta gépen a dokumentációból telepít, szinkronizál, tesztösszeget fogad, utal, visszaállít és frissít. A támogatott platformok és ismert korlátok nyilvánvalók. Az indítási és visszaállítási próba eredménye alapján külön döntés születik a teszthálózat megnyitásáról.

## Mit jelent a kulcsrakész állapot?

Az S05 célja egy fejlesztő által futtatható node. Az S06 célja egy működő, zárt hálózat. Az S10 célja telepíthető nyilvános tesztverzió és a megnyitás feltételeinek tisztázása. **Éles indulás előtt** szükséges a nyilvános próba kiértékelése, a végleges protokoll és induló paraméterek rögzítése, független felülvizsgálat, a kiadási és helyreállítási folyamat igazolása, valamint külön indulási döntés. Lásd [Q57–Q60](QUESTIONS.md#q57). A felhasználói üzenetküldés és külső pénzügyi kapcsolatok a [POST-R001](../../research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md) szerint későbbi kutatás.

## A terv karbantartása

Minden fejlesztési lépésnél, új döntésnél vagy mérési eredménynél frissítsük mindkét nyelven a [jelenlegi állást](#sprint-status) és az érintett sprintet. Rögzítsük, mi változott, mi igazolt, mi nyitott és mi következik. A már elfogadott Wallet-döntésre a W-azonosítójával hivatkozzunk, a mérési állításhoz kapcsoljuk az eredményt. A „Hol tartunk?” kérdésre ebből a tervből válaszolunk.

Egy sprint lezárásakor rögzítendő a commit, a futtatási parancs, az érintett változatok, a bemenet és az eredmény, az eltérés és a visszaellenőrzés. A [közös naplóban](SOURCES.md#updates) szerepeljen a változás, mindkét nyelvű leírásban a tényleges képesség. A [kérdésjegyzékben](QUESTIONS.md) legyen látható az elfogadott döntés és külön annak megvalósítása.
