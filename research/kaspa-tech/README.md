# UCSN Coin – Kaspa Tech: technológiai követelmény- és fejlesztési tanulmány

> **Aktuális szabályok** · [8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)
>
> Az alábbi egytizedes példák az eredeti tanulmányt őrzik. Új számításoknál 1 UCSN = 100 000 000 atom.

**T01 / T01.10 · v0.2 · 2026. december 8. · RESEARCHING (elméleti lehetőség, nem ACCEPTED/INTEGRATED)**  
[English mirror](README.en.md)

## 1. Hatókör és kiinduló probléma

A T01 önálló kutatási ág: egy esetleges Rusty Kaspa-alapú UCSN natív, decentralizált fizetőhálózat megvalósíthatóságát vizsgálja. A 2026-12-08-i helyi T01 v0.1 tanulmány és T01.9 pénzegység-vizsgálat folytatása; a jelen dokumentum különálló, fejlesztésindításra előkészített követelményjegyzék. A Kaspa nincs véglegesen kiválasztva. Nem fork, nem protokollspecifikáció, nem fejlesztésindítási jóváhagyás. A régi filozófiai/gazdasági/technológiai tanulmányok változatlanok; az összevetés nem módosítás.

Belső források: [filozófia](../../docs/hu/01_FILOZOFIA.md), [eredeti technológiai tanulmány](../../docs/hu/05_TECHNOLOGIAI_KONCEPCIO.md), [K01–K12](../../docs/hu/06_KOMPATIBILITASI_KUTATAS.md), [M01–M10, 2026-12-07](../hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), [SIM-013 követelmények](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). Az M01–M10 kutatási alap az irányadó a technikai leképezéshez, nem integrált végleges specifikáció.

Kutatási feltételezés: 10 BPS, 180 milliárd UCSN 70/30% arányban, 1 tizedesjegy, 50 UCSN kezdeti névleges blokkjutalom, 126 000 000 másodperc névleges felezési idő, 1,33 aktivitási szorzó és 8 vizsgált aktivitási lépcső. A 80/20%-os, egyéb készlet- és jutalékkulcs-változatok megmaradnak paraméterezett összehasonlításnak. A teljes készlet, a kerekítés, az időalap és az oszthatóság gyakorlati alkalmazhatósága még igazolandó. Egyik érték sem változtatja meg az eredeti gazdasági tanulmányt.

> [A példa aktuális alapegysége · 0,00000001 UCSN](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8)

## 2. Technológiai választék: átvétel, adaptáció, saját fejlesztés

| Terület | Elsődleges kutatási jelölt | Miért és hogyan |
|---|---|---|
| Konszenzus/P2P | Rusty Kaspa v2.1.0, GHOSTDAG, PoW | A működő hálózati infrastruktúra és blokkpárhuzamosság kiindulópont; az UCSN gazdasági állapotot külön integráljuk. |
| Gazdasági könyvelés | UTXO + natív Rust gazdasági állapot | UTXO az értéktulajdonhoz; külön konszenzusállapot a tárcaszintű időbeli adatokhoz. Az összes gazdasági állapot egyetlen globális covenant UTXO-ban soros szűk keresztmetszetet okozhat. Account-only és külön stateful UTXO/covenant összehasonlítandó, nem alapból választandó. |
| Végrehajtás | Meglévő Kaspa párhuzamosság + statikus konfliktusgráf/Rayon; Block-STM/Calvin elvek | Előbb az egyszerűbb megoldást mérjük. A Block-STM végrehajtási elv, nem szükséges Aptos vagy Move VM. |
| Könyvelés/állapot | RocksDB + Sparse Merkle Tree/állapotgyökér, undo/redo | A RocksDB helyi tároló; az ellenőrizhetőséghez külön konszenzus commitment kell. |
| Közösségi kifizetés | Saját kumulatív reward index; teljes referenciaalgoritmus | Egyenlő jogosultság, nem vagyonarányos staking. Csak az oracle-egyezés igazolása után optimalizáljuk. |
| Fizetések | Egyfázisú UTXO; opcionális TigerBeetle-szerű kétfázisú állapotgép | Banki elv, nem banki szerver. A fedezetfoglalás nem feltétlenül gyorsítja a hálózatot. |
| KIP-21/covenants/ZK | Natív Kaspa bizonyítási lehetőségek | Opcionális alkalmazássorrendi/audit igazolások. Nem kész gazdasági állapotgép, nem önálló sharding. |
| Identitás/segély | Natív kulcsok, opcionális W3C VC 2.0 | A gazdasági ID külön a személyazonosságtól, adatok minimális közzététele. |
| Későbbi fenntartás | PoW + M06/M10; opcionális CometBFT/VRF kutatás | Második konszenzus és külső árfolyamforrás nem az első prototípus feltétele. |

Nem javasolt kezdetben: általános okosszerződés-VM, külön központi TigerBeetle/OpenCBDC szolgáltatás, önálló pénzügyi főkönyv vagy bridge, sharding, második konszenzus és ZK-proving minden fizetéshez. A külső algoritmusok minták, nem automatikusan kompatibilis szoftvercsomagok. Az eredeti Bitcoin/Namecoin/AuxPoW, BCH és OpenCBDC/Calvin kutatási ág megmarad összehasonlításnak. A Kaspa választása külön mérési döntés.

## 3. Javasolt végrehajtási architektúra

```mermaid
flowchart TD
 A["Tárca / POS / RPC"] --> B["P2P és mempool"]
 B --> C["BlockDAG / GHOSTDAG: kanonikus elfogadási sorrend"]
 C --> D["Determinista UTXO + gazdasági átmenet"]
 D --> E["Jutalék / jogosultság / index"]
 D --> F["Normál / aktivitási / megújuló készlet"]
 E --> G["Állapot-delta + receipt"]
 F --> G
 G --> H["Konszenzus-ellenőrzött állapotcommitment"]
 H --> I["Atomikus tárolás + undo/redo + pruning"]
 H --> J["Tárcaállapot / audit / visszaigazolás"]
```

A gazdasági motor tiszta függvényként indul, memóriában futó egyszálú oracle-lal. A Kaspa adapter és az állapotcommitment aztán együttesen ellenőrzi a fizetés és a hozzá tartozó gazdasági átmenet érvényességét; a helyi adatbázis nem dönt a pénzteremtésről. Minden új művelet erőforrásköltségét (aláírás, állapotírás, lejárat, commitment, adatméret) be kell építeni a konszenzus vagy tranzakciós mass korlátaiba. A végleges sorrend a DAG átrendeződésekor megváltozhat; az állapotot újra kell számítani. PoW elfogadást nem nevezünk abszolút azonnali véglegességnek.

## 4. Fejlesztési munkacsomagok

P0 = alap és referencia; P1 = teljes gazdasági funkcionalitás; P2 = hálózati integráció és skálázás; P3 = opcionális/későbbi. A nevek és interfészek javasoltak, nem létező Kaspa-crate-ek. A függőségek logikaiak, a KT06/KT09 együtt tervezendő.

### KT00 — Forráskód-alap és izolált fejlesztői hálózat (P0)

**Cél és indok:** A Kaspa ténylegesen átvehető részének rögzítése, anélkül hogy a jelenlegi hálózatát vagy pénzegységét átvennénk. A kiadási jegyzetek és a master kód nem egyenértékűek a reprodukált taggel.

**Átvehető technológia / jelölt:** Rusty Kaspa v2.1.0, rövid kiadási commit 01b532e [S1–S3]. Cargo.lock, Rust toolchain, meglévő Docker/Simpa/tesztek.

**Fejlesztendő:** Rögzítsük a teljes commitot, lockfile-t, toolchaint, platformot, licenceket és függőségeket (SBOM); térképezzük fel a konszenzus és gazdasági adatok útját. Módosítatlan baseline build és devnet; csak külön kísérleti forkban saját genesis, hálózati magic, cím-prefix, portok, hálózati azonosító, seedek és pénzegység. Ne kapcsolódjon a Kaspa mainnethez. Mérjük a PoW/DAA/K paraméterek érzékenységét; a bányászhardver és hash-algoritmus külön döntés.

**Elvárt eredmény / elfogadási feltétel:** Verziózott forrástérkép, build-utasítás, függőségi leltár és megismételhető többcsomópontos devnet; upstream tesztjelentés. Két gépen azonos tesztvektor-eredmény.

**Függőség:** —.

### KT01 — Kanonikus végrehajtási adapter és gazdasági állapotgép (P0)

**Cél és indok:** Az M01–M10 nem lehet tárcafunkció vagy központi szolgáltatás. Minden teljes csomópontnak ugyanazt a gazdasági állapotot kell kiszámítania ugyanabból az elfogadott DAG-sorrendből.

**Átvehető technológia / jelölt:** GHOSTDAG, meglévő UTXO és virtuális állapot; natív, tiszta Rust állapotátmenet [S1,S4].

**Fejlesztendő:** Külön `ucsn-economics` kísérleti crate: `apply(previous_state, ordered_events, rules, consensus_context) -> state_delta + receipts`; ne legyen hálózati, fájl-, falióra- vagy véletlenfüggés. Definiáljuk a normál fizetés, bányászjutalom, közösségi követelés, adomány, árindex, rendszeresemény típusokat. Adapter a kaspa konszenzus elfogadott tranzakcióihoz és mergeset eseményeihez; atomi UTXO+gazdasági ellenőrzés és delta. A gazdasági szabályok és eseményséma verziózottak; a coinbase és a gazdasági események pontos sorrendjét specifikálni kell. Az állapotgyökér nem a mempoolhoz, hanem meghatározott konszenzusállapothoz kötődik.

**Elvárt eredmény / elfogadási feltétel:** Egyszálú referenciaimplementáció; minden elfogadott vagy elutasított esemény pontos szabálya; érvénytelen gazdasági átmenet nem módosít UTXO-t. Azonos inputra byte-azonos állapot/receipt és gyökér.

**Függőség:** KT00.

### KT02 — Pénzegység, aritmetika és készletmegmaradás (P0)

**Cél és indok:** Egy tizedesjegy mellett a felezés, százalékos díj és közösségi osztás nem mindig egész atomi egység. Kerekítés nem változtathat önkényesen pénzmennyiséget.

**Átvehető technológia / jelölt:** Rust `u64` pénzösszeg, ellenőrzött `u128` köztes műveletek, explicit fixpontos/racionális referencia; upstream aritmetikai szabályozás [S2].

**Fejlesztendő:** 1 UCSN = 10 atom; az induló 180 Mrd / 70–30% kutatási konfiguráció 1,8 billió atom (nem végleges kínálat). Paraméteres készlet- és cikluskonfiguráció; a díjkulcs racionális számláló/nevező. Kumulatív különbségképzés a kibocsátáshoz; díjmaradvány és közösségi követelés külön könyvelése. A belső tört követelés nem költhető atom. Vizsgáljuk az azonnali kerekítés, aggregált díjmaradvány és fedezett halasztott elszámolás következményeit; a kis utalások tiltása nem elfogadott. A maradvány tulajdonosa, fedezete, lezárása és túlcsordulási határa specifikációs kapu. Ne használjunk lebegőpontot vagy pénzügyi értéknél hallgatólagos saturating aritmetikát. Minden művelet ellenőrizze Smax = SB + SA + SF + SR + SP (esetleges külön díj útja explicit); foglalt SF, követelés és fedezete nem adódik hozzá kétszer.

**Elvárt eredmény / elfogadási feltétel:** Arany tesztvektorok a határértékekre, 0,1 UCSN-re (1 atomra), százalékos díjra, többmilliárdos összegre és teljes kibocsátási görbére; nulla atomi készleteltérés; pontosan dokumentált kerekítési döntés szükséges integráció előtt.

**Függőség:** KT01.

### KT03 — Konszenzusidő, epochok és ütemezett események (P0)

**Cél és indok:** A 10 BPS nem determinisztikus falióra. A 30/365 napos gazdasági szabályoknak és a bányászati ciklusoknak minden csomóponton azonos határponttal kell működniük.

**Átvehető technológia / jelölt:** Kaspa DAA score, konszenzusból származtatott idő/median-past-time jelöltek, natív epoch-ütemező [S3,S5].

**Fejlesztendő:** Külön `EconomicClock` és `EpochScheduler`: DAA-egyenértékes, konszenzusidő-alapú és elfogadott gazdasági eseményszám alapú változat. Az 1,26 Mrd blokk 126 M másodperc névleges megfelelője, nem nyers blokkszámlálási előírás. Rögzítendő genesis anchor, monoton időpont a kanonikus ágon, holtverseny és határesemény sorrendje, 30 napos hálózati és eltolt egyéni ciklus, 365 napos referencia, több ciklusnyi kihagyás feldolgozása. Korlátos erőforrású, újrajátszható lejárati index (idő + azonosító); logikai jogosultság nem tolódhat el munkasor-hátralék miatt. Reorg esetén az órát és az eseményeket is vissza kell állítani.

**Elvárt eredmény / elfogadási feltétel:** Teszt: 29/30/31 nap, 364/365/366 nap, időhatáron több esemény, eltérő helyi órák, blokktermelési szünet, reorg és 1/10 BPS összevetés. Minden node azonos epochot és jogosultsági időpontot számol.

**Függőség:** KT01, KT02.

### KT04 — UTXO, gazdasági azonosító és jogosultsági előfeltételek (P0)

**Cél és indok:** Egy HD tárca több címet használhat; a cím, a kulcs, a gazdasági jogosult és a személyazonosság nem azonos fogalmak. M02–M05 tárcaszintű állapota tartós kapcsolást igényel.

**Átvehető technológia / jelölt:** Kaspa wallet/kriptográfia, BIP32 jellegű HD kulcsok, natív kulccsal hitelesített `EconomicId`; alternatíva állapotos covenant UTXO [S1,S2,S6].

**Fejlesztendő:** Specifikáljuk a gazdasági azonosító létrejöttét, a tulajdonosi aláírást, címrotációt, több input/output, közös vagy multisig tárca, kulcscsere és tárcahelyreállítás eseményeit. Fizetésnél az egyértelmű tulajdonosi és fogadó azonosító, change output, önátvezetés és rendszerjóváírás kategóriája szükséges; ne számoljunk minden UTXO outputot gazdasági bevételnek. Vizsgáljuk a stabil nyilvános azonosító adatvédelmi árát és az igazolható, kevésbé összekapcsolható alternatívákat. Nyitott: jogosult egység definíciója és tárcaösszevonás; nem vezetünk be kötelező személyazonosítást a normál fizetéshez.

**Elvárt eredmény / elfogadási feltétel:** Rotáló cím, helyreállított kulcs, több input és visszajáró, rendszerjóváírás: azonos gazdasági történet és egyértelmű tulajdonosi jog; az ID kötése minden node-on ellenőrizhető; dokumentált adatvédelmi kompromisszum.

**Függőség:** KT01.

### KT05 — Tranzakciós és jutalékelszámolási motor (M01) (P1)

**Cél és indok:** A Kaspa meglévő input–output különbségként kezelt díja és coinbase jutalma nem azonos a később újrabányászható UCSN közösségi rendszerhasználati jutalékkal.

**Átvehető technológia / jelölt:** UTXO-validálás, mempool, bányászati sablon, protokollkészlet; saját `LevyRouter` [S1,S5].

**Fejlesztendő:** Aláírt tranzakciós célösszeg(ek), r és maximális terhelés; validáljuk T, J, K és az opcionális U-t. J protokollkészletbe, U (ha van) külön útvonalra kerül, nem automatikusan mindkettő közvetlen miner fee. Egyazon atomi átmenetben UTXO, jutalékkészlet, M02/M03 aktivitási esemény; díjmentes protokollkifizetés külön, jogosult tranzakciótípus. A bányászati mempool-kiválasztás/mass költségmodell vizsgálata különösen U nélküli modellben; normál és kedvezményes díj minden szereplőnek azonos feltételekkel. Statikus és dinamikus r szabály változat; közös jutalék nem része az elfogadott M01-nek.

**Elvárt eredmény / elfogadási feltétel:** A címzett T összeget kapja, küldő terhelése és a készletek egyeznek; teszt a díjmentes protokollműveletre, kedvezményes és emelt díjra, több outputra, díj nélküli és U-s modellre, DAG-duplikációra.

**Függőség:** KT01–KT04.

### KT06 — Gördülő forgalom, időarányos kizárás, aktivitás (M02/M03/M05) (P1)

**Cél és indok:** A globális tárcaszkennelés minden blokkban elfogadhatatlan. A jogosultak aktuális számának és az egyéni forgalomnak mégis pontosnak kell lennie.

**Átvehető technológia / jelölt:** Ritka időrekeszek, rendezett eseményindex, gördülő összegek, generációzott lejárati rekordok; saját `EligibilityEngine`.

**Fejlesztendő:** ID-nként tároljuk az első jóváírást, utolsó tulajdonosi aktivitást, be- és kimenő referenciaforgalmat, kizárás végpontját, jogosultság és kifizetési állapotot. Ha a 365 nap pontos gördülő időtartam, a peremrekeszhez részletes esemény vagy pontos kifutási index kell; napi közelítés csak jóváhagyással. M02 kategóriák (közösségi jóváírás kizárása, beérkező elsőbbsége), M03 `D=Tk/F*N` és fennmaradó idő hozzáadása; M05 30 napos inaktivitás, minimumegyenleg nélkül. Belépés/kilépés előtt a KT09 indexszel zárjuk le a régi jogosultsági intervallumot. Tartsunk pontos globális N-t lejárati eseményekkel, ne csupán lazy tárcaolvasással; közös határon aggregálható a létszámváltozás, de az egyéni időhatárok nem veszhetnek el.

**Elvárt eredmény / elfogadási feltétel:** Egyezés teljes történetet bejáró lassú referenciaalgoritmussal; tömeges, egyidejű lejáratok és reaktiváció; automatikus jóváírás nem új aktivitás; kizárás nem vesz el pénzt; N mindig pontos.

**Függőség:** KT03–KT05; KT09 interfész / interface.

### KT07 — Közösségi létfenntartási index (M04) (P1)

**Cél és indok:** A medián és a szűrt átlag ugyanazon inputhalmazon minden node-on azonos kell legyen; nagy létszámnál nem célszerű minden tranzakciónál rendezni.

**Átvehető technológia / jelölt:** Rendezett hisztogram vagy augmentált rendstatisztikai fa, darabszám és összeg; natív `IndexEngine`.

**Fejlesztendő:** Hitelesített, önkéntes, díjmentes jelentés (1/ID/30 napos ciklus), kanonikus pozitív értéktartomány és jelentési események. Cikluskori snapshot: ismétlődő értékek külön számlálva, páros elemszám mediánja racionális középérték, ±50% szűrés és átlag ellenőrzött aritmetikával, jelentésszám nyilvános. Nincs adat: utolsó érvényes index, induláskor nincs mesterséges érték; üres szűrés esete nyitott. M04 nem jogosultsági küszöb. Alternatíva egyszerű kötegelt rendezés; csak teljesítménymérés alapján cseréljük le.

**Elvárt eredmény / elfogadási feltétel:** M04 referencia példája és szélsőértékek, páros/páratlan, ismételt, hiányzó adatok és üres szűrés; azonos index és jelentésszám; a normál fizetés nem vár az indexrendezésre.

**Függőség:** KT02–KT04.

### KT08 — Három készlet és bányászati kibocsátás (M06–M10) (P1)

**Cél és indok:** A Rusty Kaspa eredeti coinbase a saját DAA-alapú támogatást és mergeset díjakat számolja; UCSN-nek két eredeti és egy megújuló készlete van. Az újrakibocsátás nem új pénz.

**Átvehető technológia / jelölt:** `consensus/src/processes/coinbase.rs`: `CoinbaseManager::calc_block_subsidy`, `expected_coinbase_transaction`, `BlockRewardData` kapcsolódási pontok [S5]; natív `IssuanceEngine` és `RenewableReserve`.

**Fejlesztendő:** M07 normál feleződés, M08 1,33-as növekvő lépcső (preferált 70/30 és alternatív 80/20, paraméterezve), első referencia majd összehasonlítás, sikeres feltételkor következő epoch; M09 eltolódás és normál kifutás utáni soron következő lépcsők, egy lépcsőnél sikeres közösségi elsőbbség. M06 30 napos begyűjtött J és megelőző ciklus összevetése; 50/50 vagy 33/67 növekedéskor, egyébként 100% miner; következő ciklus időarányos hozzáférés, kimaradt blokkok felhalmozódása, régi ciklusok arányának megőrzése. Nyomon követendő eredeti készlet, kibocsátott keret, felszabadult de még ki nem bányászott összeg, már jutalmazott mennyiség, közösségi puffer. Kanonikus jutalomesemény-azonosító, DAA/mergeset integráció, coinbase payload, bányászati sablon, elfogadás és érési szabály; meg kell különböztetni jogosultság keletkezését, jutalom elfogadását és elkölthetőségét. A normál kifutás és a blokk nélküli időszak közösségi jogosultság-hozzárendelése nyitott. Nem egyszerűen a blokkjutalom-táblát cseréljük.

**Elvárt eredmény / elfogadási feltétel:** M06–M10 szimulációs vektorok (növekedés, stagnálás, csökkenés, blokkhiány, mindkét készlet kifutása, egy maradó lépcső), párhuzamos blue/red mergeset, duplikáció és reorg; teljes készletmaradék atomi egyezése és nincs kétszeres jutalmazás.

**Függőség:** KT02, KT03, KT05.

### KT09 — Közösségi elszámolás: kumulatív index (M06/M08) (P1)

**Cél és indok:** A közösségi jogosultság blokkonként keletkezhet, de egymillió tárca × 10 BPS = 10 millió egyedi állapotírás/s. A közvetlen megvalósítás nem skálázható alapfeltevés.

**Átvehető technológia / jelölt:** Saját reward accumulator / kumulatív index és pontos racionális referencia, nem staking-súlyozás és nem külső smart contract. M06 7.5–7.7.

**Fejlesztendő:** Külön eredet szerinti C készletek, globális per-jogosult index `I += C/N` (N>0), tárca index-checkpoint, felhalmozott követelés és maradvány. Belépés/kilépésnél a korábbi állapotot zárjuk le, csak a jogosult intervallum alatt növeljük a követelést. Események sorrendjét KT03/06 adja. Az indexet fixpontos formában csak igazolt hiba- és készlethatárral használjuk; a változó N miatti törtrészek nem ruházhatók át hallgatólagosan új jogosultakra. N=0, régi kohorsz maradványa, időhatáron történő jogosultságváltás, blokkszünet alatti C és el nem költött követelés kezelését rögzíteni kell. Három azonos gazdasági jelentésű prototípus: A eltolt 30 napos, B közvetlen oracle, C kumulatív, időzített vagy igénybevételkori elszámolás. Az aktuális referencia A megmarad, C nem elfogadott algoritmus. A protokollkifizetés díjmentes; ne legyen külső kifizető kulcs.

**Elvárt eredmény / elfogadási feltétel:** B oracle és A/C összevetés változó jogosulti létszámmal, 0/1/10^6 jogosulttal és oszthatatlansággal; minden ID jogosultsági intervalluma és fedezett követelése egyezik az elfogadandó kerekítési szabály szerint; O(1) globális frissítés jutalomeseményenként, O(változások) jogosultságmunka, kifizetési terhelés mérve.

**Függőség:** KT02, KT03, KT06, KT08.

### KT10 — Párhuzamos determinisztikus végrehajtás (P2)

**Cél és indok:** BlockDAG párhuzamos blokktermelés nem jelent automatikusan párhuzamos gazdasági állapotfrissítést. Az UCSN közös készletei és forgalmi mutatói külön konfliktusforrások.

**Átvehető technológia / jelölt:** Rust/Rayon vagy meglévő upstream worker pool; Calvin statikus hozzáférési elve; Block-STM optimista verziózott olvasás/újrafuttatás; OpenCBDC terhelési minták [S7–S10].

**Fejlesztendő:** Elsőként mérjük a natív egyszálú és upstream párhuzamos validálást. A: aláírások, független UTXO-k és EconomicId read/write halmazok alapján konfliktusgráf, rendezett commit. B: Block-STM-szerű optimista engine verziózott állapottal, validáció, újrafuttatás és determinisztikus fallback. `J`, készlet és forgalmi részösszegek párhuzamos aggregációja csak asszociatív, szabály szerint összevonható szakaszokon; epochhatárok, jogosultsági count, dinamikus díj és jutalom-index függőségei sorosak maradhatnak. Ne hozzunk be Aptos VM-et, Calvin replikációt vagy OpenCBDC központi sorrendezőt. A KIP-21 lane commitment nem sharding. A sorrendet GHOSTDAG adja, a végrehajtó nem módosíthatja.

**Elvárt eredmény / elfogadási feltétel:** 1/2/4/8/16/32 worker (elérhető hardver szerint), konfliktusmentes és hot-wallet terhelés, 0–100% ütközés, ciklushatár; byte-azonos állapotgyökér az egyszálú referenciával minden futásban; mérjük a gyorsulást, újrafuttatást és memóriaigényt. Csak mért előnynél választunk összetettebb motort.

**Függőség:** KT01, KT05–KT09, KT11.

### KT11 — Hitelesített állapot, atomikus tárolás, reorg és pruning (P0/P2)

**Cél és indok:** A 365 napos és felhalmozott gazdasági állapot nem vezethető le pusztán az aktuális UTXO-ból. Egy helyi index vagy DB-snapshot nem önmagában hiteles konszenzusállapot.

**Átvehető technológia / jelölt:** Meglévő Kaspa database/indexes/pruning/IBD; RocksDB WriteBatch, snapshot és WAL; Sparse Merkle Tree / verziózott állapotgyökér; KIP-21 különálló sequencing commitment mintája [S1,S2,S6,S11].

**Fejlesztendő:** Kanonikus kódolás, kulcstartomány és domain separation: UTXO-k, gazdasági ID-k, gördülő állapot, készletek, epoch/meta, követelések és időzített események (vagy egyértelműen újraépíthető index). Javasolt külön economic_root, a konszenzus által ellenőrzött állapotkötelezettségbe kötve; header vagy más pontos kötési hely még vizsgálandó. KIP-21 sorrendi SMT-je nem helyettesíti a gazdasági állapot commitmentjét. Atomi state delta + undo/redo napló, UTXO és gazdasági állapot közös commit-protokoll; több DB esetén a WriteBatch nem elég, journal és crash-recovery kell. Meglévő pruning proof/IBD bővítése hiteles gazdasági checkpointtal, state-chunk ellenőrzéssel, referenciaperem és visszagörgetési ablak megőrzésével; előző commit-tól visszagörgetés és új mergeset újrajátszása. Teljes és pruned node azonos gazdasági eredménye. Archív adat és RPC keresőindex nem konszenzusforrás.

**Elvárt eredmény / elfogadási feltétel:** Áramkimaradás minden commit-fázisban, újraindítás, átrendeződés epoch- és jogosultsághatáron, friss node szinkronja ellenőrzött checkpointból, sérült snapshot elutasítása, teljes/pruned node egyezése; CPU/RAM/SSD és sync-idő mérés. P0: in-memory commitment; P2: perzisztencia és pruning.

**Függőség:** KT01–KT03; perzisztencia / persistence: KT05–KT09.

### KT12 — Gyors fizetés és késleltetett teljesítés (P3)

**Cél és indok:** A kereskedő gyors visszajelzést igényel, de a mempoolba vétel nem fedezetgarancia. Két külön L1-tranzakció akár lassabb és drágább lehet.

**Átvehető technológia / jelölt:** Visa/Mastercard elvi szétválasztás; TigerBeetle kétfázisú reserve/post/void/expiry; natív UTXO vagy covenant zárolás [S6,S12].

**Fejlesztendő:** Alap A: egyszerű atomi fizetés, állapotok befogadott/elfogadott/kockázati küszöböt elért; B: `reserve(T+J+U,max,expiry,recipient)`, `settle(reserve_id)`, `release/expire` kanonikus sorrendben, összeg és jutalék változása csak aláírt feltételek szerint, pontosan egyszeri teljesítés; C: kötegelt teljesítés, ha előnyös. A foglalás is konszenzuskockázattal jár; sem a befogadás, sem egy szerver nem ígérhet véglegességet. Fedezetfoglalás SF elkülönített része, a J/M02/M05 elszámolási esemény időpontja az elfogadott gazdasági szabály alapján rögzítendő (kiinduló vizsgálat: settlement). Lejárat a konszenzusórához kötött. Külön L2/payment channel csak későbbi kutatás, a díj és egyéni aktivitás megőrzésével.

**Elvárt eredmény / elfogadási feltétel:** Fedezet nem használható fel kétszer, ismételt teljesítés nem ad új jutalékot, lejárat/reorg működik; A/B/C p50/p95/p99 befogadás, foglalás, elfogadás és finality-küszöb, TPS, bájt/fizetés és költség. Csak nettó előny esetén integráljuk.

**Függőség:** KT03, KT05, KT10, KT11.

### KT13 — Tárca, API, explorer és fizetési integráció (P2)

**Cél és indok:** A felhasználónak a tényleges elkölthető egyenleget, jutalékot és megszerzett közösségi jogosultságot kell látnia, a kereskedőnek egyértelmű fizetési állapotot.

**Átvehető technológia / jelölt:** Rusty Kaspa `wallet`, `rpc`, WASM SDK, notification/indexes; saját natív RPC séma [S1,S2].

**Fejlesztendő:** Új hálózati címek, aláírt UCSN művelettípusok, díj-előnézet és atom-egység stringként (JS pontossági kockázat). RPC: economic_state/proof, quote, submit, tx_status, eligibility, accrued/payable, cycles, supply audit, optional reserve/settle, eseményfeliratkozás rollback jelzéssel. Tárca kijelzi elkölthető/foglalt/éretlen/követelés különbségét; újraépíthető explorer. POS és webshop tesztintegráció, idempotens számlahivatkozás. Protokollváltozat egyeztetése, hitelesített lekérdezések; saját kulcs megőrzése.

**Elvárt eredmény / elfogadási feltétel:** Végponttól végpontig fizetés, adomány és közösségi jóváírás; offline/visszakapcsolt tárca, reorg, nagy összeg JS-ben, protokollverzió; explorer összegei egyeznek az ellenőrzött node állapottal.

**Függőség:** KT04–KT11; opcionálisan / optionally KT12.

### KT14 — Segélyezési igazolások és hitelesített szerepkörök (P3)

**Cél és indok:** A segítségnyújtásnál ellenőrizhető felhasználás és önkéntesen hitelesített fogadó szükséges; az alapfizetésnek nem szabad központi identitásszolgáltatótól függenie.

**Átvehető technológia / jelölt:** W3C VC 2.0, aláírt igazolás és státusz/revocation; Kaspa KIP-21 sorrendi proof opcionálisan [S6,S13].

**Fejlesztendő:** Natív vagy off-chain aláírt segélyprofil, dokumentum-hash és tranzakcióhivatkozás, hitelesítők és státusz, lejárat és visszavonás, egyedi igazolás ellenőrzése. Személyes adatok nem kerülnek nyilvános főkönyvbe, csak szükséges bizonyíték. Adomány közönséges gazdasági fizetés marad a megfelelő M02 kategóriával, nincs automatikus külön díjkiváltság. Igazolás kibocsátóinak megbízhatósága külön szabály, a VC nem bizonyítja önmagában az állítás igazságát vagy egyediséget. Elkülönített alkalmazási réteg, nem előfeltétel a fizetési prototípushoz.

**Elvárt eredmény / elfogadási feltétel:** Adományozás és audit útvonal, igazolás lejárata/visszavonása, önkéntes közzététel, adományfogadó és normál tárca díjlogikai azonossága; személyes adatok nem jelennek meg az on-chain prototípusban.

**Függőség:** KT04, KT05, KT13.

### KT15 — Hálózatfenntartás, terhelési költségek és konszenzus-alternatívák (M10) (P3)

**Cél és indok:** A kibocsátás után a megújuló készletnek kell finanszírozási alapot adnia. A blokktermelés és a decentralizáció technológiai költségét külön kell mérni.

**Átvehető technológia / jelölt:** Meglévő PoW és DAA, metrics, bányászati/Stratum infrastruktúra; M10 költségmodell. CometBFT/VRF és hibrid átmenet csak külön elméleti jelölt [S1,S2,S14].

**Fejlesztendő:** Mérjük a node erőforrást és bányászati bevételt, külön közvetlen U és megújuló bányászati hányad mellett. Az M10 eredményei alapján ellenőrizzük a tényleges miner revenue, megelőző ciklus és nulla forgalom hatását; nincs automatikus ígéret önfenntartásra. PoW marad első prototípusban. Ha a későbbi hitelesítői váltás továbbra is szükséges, külön specifikáció: hitelesítői tagság, rotáció, finality, választott küszöb, új konszenzus előtti/utáni állapotfolytonosság, aktiválás és visszaállási szabály. CometBFT nem plug-in csere, nem választunk előre második konszenzust.

**Elvárt eredmény / elfogadási feltétel:** Fenntarthatósági mérési jelentés és M10 pályák költségparaméterei; üzemeltetés és bányászat elkülönítve; PoW baseline vs csak külön prototípusban vizsgált alternatív konszenzus. M10 gazdasági feltétel szükséges, nem elégséges.

**Függőség:** KT00, KT08, KT10, KT11.

### KT16 — Tesztelési, mérési és kiadási infrastruktúra (P0–P3)

**Cél és indok:** A gazdasági szimuláció és a valódi többcsomópontos hálózati futás eltérő bizonyíték. Minden módosítást a baseline-hoz és M01–M10 referenciához kell viszonyítani.

**Átvehető technológia / jelölt:** Upstream Simpa, unit/integration/nextest és bench; Proptest, cargo-fuzz/loom jelöltek, CI, metrics, reprodukálható loadgen [S1,S15].

**Fejlesztendő:** M01–M10 és SIM-013 eseménysorok exportja verziózott tesztvektorba; lassú oracle és natív Rust eredmény összevetése. Tulajdonságteszt készletmegmaradás, kerekítés, determinisztikus újrajátszás, párhuzamos végrehajtás, hibatűrés, reorg, hosszú időugrás, lejáratok és snapshot/IBD. Fuzz dekóder és állapotátmenet; eltérő CPU/OS és worker szám, CI build-lockfile, dependency/licenc ellenőrzés. Mérjük end-to-end elfogadott gazdasági TPS-t (nem nyers tx/s vagy BPS), külön p50/p95/p99, hash/commit idő, I/O, RSS, lemez, WAN, reorg, resync, kifizetési terhelés, backlog. Rögzítsük hardvert, seedet, forgalmi mixet, epoch-paramétereket, mérési időt és git SHA-t. Éles kiadáshoz külön audit és jóváhagyás, protokollaktiválási terv.

**Elvárt eredmény / elfogadási feltétel:** Mérési jelentések és géppel összehasonlítható state-root/receipt vektorok; minden kritikus invariáns igaz a tesztelt pályákon; nulla eltérés a referenciától. A teljes biztonság vagy gazdasági fenntarthatóság ettől még nem igazolt.

**Függőség:** KT00; minden csomaghoz / across all packages.

## 5. M01–M10 lefedettség és adatszerkezet

| Gazdasági kutatás | Munkacsomag |
|---|---|
| M01 – jutalék és fizetés | KT02, KT04, KT05, opcionális KT12 |
| M02 – gördülő referencia | KT03, KT04, KT06 |
| M03 – kizárási idő | KT02, KT03, KT06 |
| M04 – létfenntartási index | KT03, KT04, KT07 |
| M05 – aktivitás | KT03, KT04, KT06, KT09 |
| M06 – megújuló készlet | KT03, KT05, KT08, KT09 |
| M07 – normál kibocsátás | KT02, KT03, KT08 |
| M08 – aktivitási kibocsátás | KT03, KT08, KT09 |
| M09 – ciklusátmenet | KT03, KT08 |
| M10 – önfenntartás | KT05, KT08, KT15, KT16 |
| Valamennyi M | KT01, KT10, KT11, KT13, KT16 |

Javasolt állapottípusok (nem wire-formátum): EconomicState{schema_version, clock, reserves, levy_epochs, issuance_steps, eligible_count, reward_indices, index_state, wallets, expiry_queue}; WalletEconomicState{id, reference_start, turnover_in/out, last_owner_activity, excluded_until, eligible, reward_checkpoints, accrued_claims, next_due, fee_remainder}; EconomicEvent{canonical_position, id, type, actor, amount, consensus_time}; StateDelta{utxo_diff, economic_diff, receipts, prev_root, next_root, undo}. A konszenzusértékeket és a származtatott indexeket különítjük el; a határok és a szerializáció KT01/KT11 feladata.

### 5.1. Specifikációs döntési kapuk

- D1: pontos jogosulti egység és gazdasági azonosító; címrotáció, visszajáró és több résztvevős utalások gazdasági jelentése.
- D2: egységes jutalék vagy külön U; M01 azonnali pontos terhelés kontra 0,1 UCSN atomi felbontás. Kumulatív maradvány nem hallgatólagos megoldás. Dinamikus r képlete és a growth triggerre gyakorolt hatása.
- D3: konszenzusidő, epoch-sorrend, normál készlet kifutása, DAA/mergeset kanonikus jutalomesemény és a blokk nélküli időszak közösségi hozzárendelése.
- D4: A/B/C közösségi elszámolás, N=0, maradvány és korábbi jogosulti kör, a kifizetés rendelkezésre állása; gazdasági azonosság bizonyítása.
- D5: PoW/DAA paraméterek, pontos state commitment, pruning proof és szinkron formátum; végleges forráskódverzió és licenc.
- D6: M04 peremkezelés, M05 pontos aktivitási esemény; hitelesítés szerepe és adatvédelem.
- D7: gyors fizetés szükségessége, finality-kockázati kritérium, reserve/settle elszámolási esemény. Nem változtatunk az M01–M10-en mérések és elfogadás nélkül.

## 6. Fejlesztésindítási sorrend és mérési kapuk

| Fázis | Megvalósítási cél | Továbbhaladási feltétel |
|---|---|---|
| F0 – forrás és összehasonlítás | KT00, KT16 baseline; változatlan Kaspa + eredeti Bitcoin-jelölt összehasonlítási terv | Reprodukálható build, pontos forrástérkép, valós baseline TPS/latency/erőforrás, licencleltár. |
| F1 – tiszta referencia | KT01–04 + KT11 memóriában; döntési kapukhoz szükséges tesztvektorok | Egységes állapot, atomi készletmegmaradás, reprodukálható konszenzusidő és visszagörgetés. |
| F2 – gazdasági motor | KT05–09, teljes M01–M10 leképezés, oracle | Gazdasági eseményvektorok egyeznek; M06/A/B/C elosztás és kerekítés igazolt a kiválasztandó szabály szerint. |
| F3 – kísérleti devnet | Saját elkülönített hálózati adapter, KT11 perzisztencia/pruning, KT13 minimális tárca/RPC | Több node ugyanazt a gyökeret számolja; szinkron, reorg, restart, új node teszt sikeres. |
| F4 – optimalizálás | KT10, KT16 terhelés, KT13 kereskedői integráció; KT12 csak ha szükséges | A párhuzamos és kötegelt változat ténylegesen jobb, determinisztikus és gazdaságilag azonos; node-erőforrás a kijelölt kereten belül. |
| F5 – feltételes döntés | KT14–15; Kaspa vs alternatív architektúrák és M10 eredmények | Közös jóváhagyás, külön protokollspecifikáció, további biztonsági review; nincs automatikus mainnet indulás. |

### 6.1. Terhelési és elfogadási mátrix

Mérési lépcsők: 100, 1 000, 10 000, 50 000 gazdasági TPS célterhelés (nem vállalt kapacitás; a telítődést is mérni kell). 1, 10 és a teszthez megfelelő további node-szám; külön egygépes process-szimuláció és valódi többgépes WAN/devnet. Minden esetben baseline / egyszálú gazdasági motor / párhuzamos motor / opcionális gyors fizetés A-B-C. 10^3, 10^5, 10^6 gazdasági ID, fokozatos aktív hányad, forgalmi és kifizetési hullám; átlagos és hot-wallet tranzakció, külön 30/365 napos határ és több ciklus elmaradása. 250 bájtos elméleti tranzakciónál 10 000 tartós TPS 216 GB/nap csak nyers adat, nem tényleges UCSN tárolási becslés. Az új állapot, DAG, hálózati redundancia és DB write amplification mérendő.

Kritikus tesztkapuk: (i) nulla készleteltérés az atomi egységekben; (ii) azonos sorrendből azonos receipt és állapotgyökér 1 és több szálon, eltérő architektúrán; (iii) közösségi jogosultság és fedezet oracle-egyezés; (iv) reorg és újracsatlakozás ugyanazt az állapotot adja, mint a tiszta replay; (v) p95/p99 és erőforrásköltség dokumentálva; (vi) valódi elfogadott fizetések száma, nem nyers blokkok vagy végrehajtómotor-műveletek. A mérésekhez nem rendeltünk még kötelező TPS-, késleltetési vagy hardverhatárt, azokat a baseline után határozzuk meg.

## 7. Összevetés az első tanulmánnyal (nem módosítás)

| Filozófiai elv, hely | Besorolás | Kapcsolat |
|---|---|---|
| I/1–2 szuverenitás, szabadság; V autonómia | Megőrzés | Saját kulcs, önkéntes részvétel, nincs központi engedélyező. |
| I/3–4 egyenlőség, ellenőrizhető bizalom | Megőrzés | Azonos szabályok, független node-validáció, nincs vagyonarányos jutalmazás. |
| I/7 átláthatóság és magánélet | Kiegészítés/egyeztetendő | Hitelesített gazdasági állapot; a stabil ID adatvédelmi következménye nyitott. |
| II/8–9 önálló értékegység és véges készlet | Megőrzés/kiegészítés | Új natív hálózat és három elkülönített készlet; 180 Mrd és egy tizedesjegy csak kutatási méretezés. |
| II/10 fenntartás, külön tranzakciós díj és bizalmi átmenet | Egyeztetendő | M06/M10 megújuló készlet és U elhagyása kutatási irány, nem automatikus filozófiai módosítás. PoW folytatása az első prototípusra korlátozott választási javaslat. |
| II/11 birtoklás és megtakarítás | Megőrzés | Nincs inaktivitási vagyonelvonás, minimumegyenleg vagy tartási díj. |
| II/12–13 jutalék és önkéntes többlet | Megőrzés/kiegészítés | Natív díjválasztás és atomi elszámolás; nincs többlet közösségi jog. |
| III/14 közösségi puffer | Egyeztetendő | Az M06 bányász/közösség megújuló készlete nem azonos az eredeti kizárólag közösségi pufferrel; jóváhagyás szükséges az integrációhoz. |
| III/15 aktivitásvezérelt visszaosztás | Egyeztetendő | A 30 napos ciklus, azonnali jogosultság és késleltetett kifizetés szétválasztása technikai kutatás. |
| III/16–17 egyenlő és díjmentes részesedés | Megőrzés | Kumulatív vagy kötegelt algoritmus csak azonos gazdasági jogosultságnál fogadható el. |
| IV decentralizált segítségnyújtás | Kiegészítés | Önkéntes hitelesítés, ellenőrizhető adományút, személyes adatok védelme. |

## 8. Döntések, korlátok és indítási állapot

Felhasználói döntés: Kaspa csak elméleti alternatíva, a kutatás különálló, az eredeti tanulmányok nem módosíthatók ezzel. Egy tizedesjegyes méretezés és az arányok megőrzése vizsgálandó. A KT azonosítók, fázisok, Rust crate-nevek, tesztlépcsők és technológiai prioritások szerkesztési/tervezési javaslatok. Nincs végleges technológiai választás, új licenc, protokoll, kerekítési döntés vagy fejlesztési engedély. A visszaélési faktor gazdasági modellezése nem tartozik e kutatáshoz; az alapvető konszenzus- és számviteli helyesség tesztelése technológiai követelmény.

A nyilvános forrásokból a v2.1.0 kiadási jegyzetet, a workspace leírását, a master coinbase konkrét függvényeit és több kapcsolódó algoritmus dokumentációját ellenőriztük. A teljes v2.1.0 hívási gráf, licencek és függőségek nem kerültek auditálásra; több upstream fájl/directory lekérés nem volt elérhető. Nem történt build, kódfuttatás, gazdasági szimuláció, benchmark vagy integráció. A Windows nem szükséges a GitHub-dokumentáláshoz. A tanulmány elég részletes az F0 és F1 kutatási munka megtervezéséhez, de a döntési kapuk miatt nem kész éles implementációs specifikáció.

## 9. Források és kutatási bizonyítékok

Megtekintés: 2026. december 8. A konkrét külső könyvtárverziók és a teljes licencek lezárása a KT00 feladata.

- S1 — [Rusty Kaspa hivatalos repó, workspace és mérési dokumentáció](https://github.com/kaspanet/rusty-kaspa) — ISC upstream; Simpa, tesztek, tárca, RPC, bányászat, P2P.
- S2 — [Rusty Kaspa v2.1.0 kiadás](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.1.0) — rövid release commit 01b532e; P2P v11, darabolt IBD, Toccata utáni változások, aritmetikai szabályozás és ZK SDK.
- S3 — [KIP-14: Crescendo](https://github.com/kaspanet/kips/blob/master/kip-0014.md) — BPS-átmenet és konszenzusparaméterek.
- S4 — [PHANTOM GHOSTDAG, AFT 2021](https://doi.org/10.1145/3479722.3480990) — sorrendezési modell; az eredeti konszenzuskutatás nem bizonyítja a módosított UCSN helyességét.
- S5 — [Rusty Kaspa coinbase implementáció (master áttekintése)](https://github.com/kaspanet/rusty-kaspa/blob/master/consensus/src/processes/coinbase.rs) — megfigyelt calc_block_subsidy, expected_coinbase_transaction és mergeset-jutalombemenetek. A kiválasztott tag teljes hívási gráfja még ellenőrizendő.
- S6 — [KIP-21: partícionált sorrendi commitment](https://github.com/kaspanet/kips/blob/master/kip-0021.md) — aktív lane SMT, elfogadott tranzakciók sorrendje; nem független állapotvégrehajtás/sharding.
- S7 — [Block-STM tanulmány, 2022/PPoPP 2023](https://arxiv.org/abs/2203.06871) — determinisztikus, optimista végrehajtás előre adott sorrendben; a publikált motorbenchmark nem UCSN hálózati kapacitás.
- S8 — [Calvin kutatás, Thomson és mtsai](https://www.cs.umd.edu/~abadi/papers/calvin-sigmod12.pdf) — determinisztikus ütemezés; koncepcionális összevetés, nem közvetlen kódintegráció.
- S9 — [MIT DCI OpenCBDC tranzakciós motor](https://github.com/mit-dci/opencbdc-tx) — tranzakciófeldolgozási kutatás, nem engedélymentes konszenzushelyettesítő.
- S10 — [Rayon API és párhuzamos könyvtár](https://docs.rs/rayon/latest/rayon/) — CPU-adatpárhuzamosság, nem konszenzussorrend.
- S11 — [RocksDB alapműveletek](https://github.com/facebook/rocksdb/wiki/Basic-Operations) — tartós kulcs-érték tárolás és atomi köteg; az állapothitelesítés külön feladat.
- S12 — [TigerBeetle kétfázisú utalások](https://docs.tigerbeetle.com/coding/two-phase-transfers/) — foglalás/teljesítés/feloldás/lejárat; nincs külső TigerBeetle konszenzus.
- S13 — [W3C Verifiable Credentials Data Model v2.0](https://www.w3.org/TR/vc-data-model/) — igazolások adatformátuma, nem az állítás igazságának vagy az identitás egyediségének garanciája.
- S14 — [CometBFT](https://github.com/cometbft/cometbft) és [RFC 9381 VRF](https://www.rfc-editor.org/rfc/rfc9381) — opcionális jövőbeli konszenzuskutatás a korábbi UCSN kompatibilitási tervből, nem kiválasztott vagy teljesen értékelt megoldás.
- S15 — [Proptest dokumentáció](https://proptest-rs.github.io/proptest/) — tulajdonságtesztelés; a kiegészítő fuzz- és konkurenciatesztelő eszközök jelöltek.

Az S1–S7, S9–S13 és S15 forrásokat dokumentációs, forráskód- vagy absztraktszinten tekintettük át. Az S8 és S14 a korábbi UCSN tervből származó kutatási referencia, nem soronként auditált forrás. Több upstream almappa/tag és raw fájl lekérése nem volt elérhető, ezért nem állítjuk a teljes rögzített verzió hívási gráfjának és függőségeinek ellenőrzését. Nem történt kódklónozás, build, kódmódosítás vagy benchmark.
