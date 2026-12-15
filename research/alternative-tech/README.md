# UCSN Coin – T02: alternatív technológiai alapok és fejlesztési követelmények

> **Aktuális szabályok** · [8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)
>
> Az alábbi egytizedes példák az eredeti tanulmányt őrzik. Új számításoknál 1 UCSN = 100 000 000 atom.

**T02 v0.1 · 2026. december 8. · RESEARCHING / elméleti alternatívák, nem ACCEPTED vagy INTEGRATED**  
[English](README.en.md)

## 1. Hatókör

A Kaspa Tech T01 mellett más, függetlenül működő nyílt forrású hálózati alapok célzott kutatása. Nem meglévő tokenbe történő befektetés, nem más hálózat tokenjének átvétele, nem végleges kiválasztás. A cél a teljes natív M01–M10 gazdasági motor beilleszthetősége, bányászható önálló fizetőhálózat, magas forgalom, független ellenőrizhetőség, gyors visszaigazolás, többrétegű kibocsátás és hosszú távú fenntartás. A jelen tanulmány különálló, a korábbiakat nem módosítja.

Belső források: [T01 Kaspa Tech – KT00–KT16](../kaspa-tech/README.md), [M01–M10](../hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), [filozófia](../../docs/hu/01_FILOZOFIA.md), [technológiai alap](../../docs/hu/05_TECHNOLOGIAI_KONCEPCIO.md), [K01–K12](../../docs/hu/06_KOMPATIBILITASI_KUTATAS.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). A T01 17 munkacsomagja funkcionális referencia; az alábbi AT/NC/AL/CF/EC munkacsomagok annak platformonkénti adaptációját adják, nem 17 redundáns gazdasági újraimplementálási tervet.

## 2. Szűrés és összevetés

| Hálózat | Konszenzus és állapot | Kód / licenc | Erősség | Kritikus eltérés és státusz |
|---|---|---|---|---|
| Kaspa | PoW GHOSTDAG, UTXO, 10 BPS | Rust / ISC | Gyors párhuzamos blokkok, közös sorrend | T01 referencia; gazdasági állapot teljesen saját |
| Nervos CKB | PoW NC-MAX, Cell/UTXO, változó blokkidő | Rust / MIT | Natív több jutalomforrás, epochkeret, proposal/commit | Másodlagos infláció, capacity/rent, L1 kapacitás; elsődleges alternatíva |
| Alephium | PoW/PoLW, BlockFlow, stateful UTXO; 16 lánc | Scala / LGPL-3.0 | Megosztott állapot, cross-group token utalás | Közös gazdasági sorrend/cut, burn, uncapped emission, JVM; elsődleges alternatíva |
| Conflux | GHAST Tree-Graph, account, PoW + PoS finality | Rust / GPL-3.0 | Konszenzus és halasztott végrehajtás elkülönítése, implicit reward | Stake finality, EVM, infláció/burn, licenc; feltételes alternatíva |
| eCash / Bitcoin ABC | SHA256 PoW + stake-proof Avalanche szavazás, UTXO | C++ / MIT | Bányászat előtti tranzakció-egyeztetés | Stake-alapú quorum és lineáris blokktermelés; feltételes fizetési referencia |
| BCHN | SHA256 PoW, lineáris UTXO, ABLA/ASERT | C++ / MIT | Egyszerű, ismert könyvelés, dinamikus blokkméret | Eredeti K01/K03 kutatási ág; változatlan baseline-ként megmarad |
| Nexa | PoW, Bitcoin Cash eredetű UTXO | C++ / MIT | Natív pénzügyi primitívek, párhuzamos validálás | 2 perc névleges blokkidő, egységes lánc; másodlagos tartalékjelölt |
| Kadena Chainweb | Több összekapcsolt PoW lánc | Külön licencvizsgálat szükséges | Cross-chain topológia | Eredeti szervezet megszüntette működését, eredeti GitHub archivált; közösségi folytatást külön kell igazolni. Csak algoritmikus referencia jelenleg |
| Taraxa és PoS-only Aptos/Solana/Sui | Nem natív PoW | Külön vizsgálandó | Párhuzamosság, finality | Kezdő bányászat megőrzése miatt nem teljes alapjelöltek; algoritmikus referencia |

A Kaspa, CKB és Alephium az elsődleges összehasonlító kör javaslatai, nem végleges rangsor. Conflux és eCash feltételes, mert a stake-réteg kiváltása vagy újraértelmezése külön konszenzuskutatás. A BCHN és Nexa egyszerűbb lineáris UTXO ellenpróba lehet. Az eredeti Bitcoin/Namecoin/AuxPoW ág változatlan. Nem választunk második konszenzust csak azért, hogy a fizetési réteg gyorsabbnak tűnjön.

### 2.1. A sebességadatok jelentése

Kaspa: a hivatalos leírás 10 BPS élő hálózatot ad meg. Alephium Danube: 8 s/lánc, 16 lánc, 2 BPS aggregált; a 20 000+ TPS a projekt kapacitásállítása, nincs itt függetlenül reprodukálva. CKB: a hivatalos bányászati oldal ~100–200 TPS-t közöl, az NC-MAX kutatási cikk eltérő terhelésű összehasonlítást vizsgál. Conflux: az eredeti USENIX ATC 2020 kutatás ~3480 TPS-ig mért vegyes terhelésben, nem a jelenlegi hálózat és nem az UCSN benchmarkja. A dokumentált halasztott végrehajtás 5 epoch, a véglegesítés a mai rendszerben külön PoS függőség. eCash: a 2025.11.15-i release aktiválta pre-consensust, de a gyors quorum-egyeztetés nem tartós on-chain TPS; a 10 perc névleges blokkidő megmarad. Egyik publikált érték sem garantált UCSN-kapacitás. A mérendő egység: egyedi, sikeresen elszámolt gazdasági fizetés/s és annak tényleges node költsége.

## 3. Közös megvalósítási mag és mérési infrastruktúra

A platformfüggő réteg adja az elfogadott események sorrendjét, tulajdonosi állapotot, konszenzusidőt és rollbacket. A natív UCSN motor a gazdasági szabályokat érvényesíti, nem egy távoli szerver. A meglévő Kaspa Tech KT00–KT16 követelményei azonos gazdasági jelentéssel mindegyik alternatívához alkalmazandók. Az AT csomagok biztosítják az összehasonlíthatóságot.

```mermaid
flowchart TD
 K["Kaspa adapter"] --> E["Kanonikus gazdasági esemény és idő"]
 N["CKB adapter"] --> E
 A["Alephium adapter"] --> E
 C["Conflux adapter"] --> E
 X["eCash feltételes adapter"] --> E
 E --> M["M01–M10 natív determinisztikus motor"]
 M --> R["Delta, receipt, gazdasági gyökér"]
 R --> S["Platformfüggő konszenzuscommitment és atomi tárolás"]
 R --> T["Közös oracle és benchmark"]
```

Ez logikai interfész, nem egyetlen futó többblokkláncos rendszer; nincs bridge és közös központi adatbázis.

### AT00 — Közös gazdasági oracle és adapter

**Cél és indok:** Az eltérő alapok összehasonlításához ugyanazt az M01–M10 működést kell mérni.

**Átvétel és fejlesztendő:** Konszenzustól független, tiszta állapotátmenet: előző állapot + kanonikus rendezett elfogadott események + gazdasági idő + verziózott szabályok → delta, receipt, state root. Rust referencia, nyelvfüggetlen kanonikus kódolás és golden vectors a Scala/C++ ághoz. Minden node azonos állapotból azonos eredményt számít; nem hálózati hívás. A közös oracle nem külső szolgáltatás. A platform adapternek a tényleges konszenzushelyes eseménysorrendet és a rollbacket kell adnia; a shared core nem oldja meg önmagában a konszenzust. A KT01–KT09 gazdasági szabályok teljes lefedettsége; közös előre rögzített atom, díj, kerekítési szabály és jogosultsági időrend.

**Elfogadási feltétel:** M01–M10/SIM-013 eseménysorok tesztje; azonos logikai sorrendből azonos gazdasági root; architektúra-specifikus native root külön.

**Függőség:** KT01–KT09, KT16.

### AT01 — Normalizált kibocsátási és időmodell

**Cél és indok:** A nyers BPS és a blokkonkénti jutalom összehasonlítása félrevezető. A több alap eltérő epoch/cut/chain/finality rendszere miatt nem skálázhatjuk a kínálatot egyszerűen blokkszámmal.

**Átvétel és fejlesztendő:** Közös kutatási konfiguráció 180 Mrd UCSN, 70/30, 0,1 UCSN, azonos névleges 126 M másodperc felezési idő, 1,33 és nyolc aktivitási lépcső, 30/365 nap; 80/20 és többi M01–M10 paraméter külön. SB/SA epoch budget és pontos kumulatív aritmetika; ne a 50 UCSN minden blokkon legyen kötelező a többi alapnál. M06 30 napos J growth és M08 hosszú epoch külön kezelése. 10 BPS Kaspa, 2 BPS Alephium és CKB változó BPS csak kiinduló hálózati paraméter. Konszenzusidő és blokkszünet/jutalom esemény pontosítása platformonként; az azonos gazdasági idő és keret nem garantál azonos blokkjutalmat.

> [A példa aktuális alapegysége · 0,00000001 UCSN](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8)

**Elfogadási feltétel:** Azonos időarányos kumulált keret és oracle; nulla készleteltérés; a blokkparaméter változása nem változtatja meg automatikusan a készletet.

**Függőség:** KT02, KT03, KT08.

### AT02 — Közös állapotkezelés és invariánsok

**Cél és indok:** A főkönyvi tulajdon és a gazdasági jogosultság külön állapot, de együtt kell érvényesülnie.

**Átvétel és fejlesztendő:** KT04–KT09: gazdasági ID és tulajdonosi események, 365 nap rolling exact expiry, exclusion end, 30 nap aktivitás és payout, M04 exact median/filter/mean, J/renewable cycles, cumulative reward index. A/B/C közösségi elszámolás oracle; változó N, N=0, régi maradvány, pontos atomi aritmetika, korábbi követelés fedezete. KT11: natív konszenzus commitment, reorg/undo/redo, pruning hiteles snapshot, atomi adatbázisfrissítés. State root tartalmazza vagy bizonyíthatóan meghatározza a készleteket, jogosultsági és eseményhatárokat. RocksDB/meglevő DB, SMT, event indexes jelöltek; a tároló nem konszenzus.

**Elfogadási feltétel:** Millió ID mellett payout, azonos root egy/több szálon, friss node/reorg/restart egyezés; nulla atomi eltérés és nincs kettős elszámolás.

**Függőség:** KT04–KT11.

### AT03 — Összehasonlító mérési rendszer

**Cél és indok:** A publikált TPS-ek eltérő körülményekből származnak; csak reprodukálható, teljes UCSN-terhelésű eredmények alapján dönthetünk.

**Átvétel és fejlesztendő:** Ugyanazon hardver (a Windows vagy Linux devnet később választható), rögzített CPU core/RAM/SSD és WAN profil, azonos seed/forgalmi mix, méret/ID count, economic events; baseline upstream, natív oracle, teljes gazdasági motor, optimalizált executor. Mérjük 100/1k/10k/50k offered TPS-t telítődésig; 1,3,10 node és külön többgépes WAN; 10^3/10^5/10^6 ID; forgalmi hullám, cross-group és hot-state, 30/365 határ, blokktermelési szünet, reorg/restart/új node. Minden candidate: accepted valid economic TPS, dropped/backlog, p50/p95/p99 receive/order/execute/spendable/confirmation, bytes per payment, root/write/IO, RSS/CPU/SSD growth, sync és payout latency; külön kockázati feltételhez tartozó confirmation, nem pusztán első block. Hardver, tag, epoch, mérési idő, seed, hibák és gazdasági megmaradás jelentése. A stake/hibrid és tiszta PoW véglegesítése nem azonos biztonsági modell; csak külön feltételekkel értékelhető.

**Elfogadási feltétel:** Mérési CSV/JSON és reprodukciós útmutató, azonos terhelési profil; nincs előre rögzített győztes vagy garantált TPS. F0 baseline után közösen meghatározott erőforrás és késleltetési határ.

**Függőség:** KT10–KT16.

### AT04 — Kiválasztási és kizárási kapuk

**Cél és indok:** Gyorsabb alap sem alkalmas, ha a natív gazdasági motor vagy az alapelvek nem őrizhetők meg.

**Átvétel és fejlesztendő:** Kötelező G1: nyílt, önálló natív hálózat és független teljes node validáció; G2: véges eredeti készlet, újrabányászható J és M01–M10 pontosan, nincs automatikus burn/secondary inflation, stake privilégium vagy tárolási vagyonelvonás; G3: meghatározott kanonikus idő/sorrend, atomi state, reorg, hiteles sync; G4: valódi erőforrás és end-to-end kapacitás; G5: licenc, reprodukált build, karbantarthatóság; G6: fizetési és bányászati véglegesítés biztonsági modellje. G1–G3 és G5–G6 nem kompenzálható magas TPS-sel. A G4 küszöböket mérések után határozzuk meg. Értékelés megőrizhető/adaptálandó/saját fejlesztés/kritikus nyitott; új konszenzus vagy jelentős licencváltás külön döntés.

**Elfogadási feltétel:** Aláírt kutatási értékelőlap és bizonyítékok; nem teljesült kötelező kapu esetén csak technológiai referencia; végleges választás közös jóváhagyással.

**Függőség:** AT00–AT03, KT15–KT16.


## 4. Platform-specifikus fejlesztési munkacsomagok

A következő csomagokhoz rögzítettük a cél/indok, átvehető alap, fejlesztendő rész, ellenőrizhető elfogadási feltétel és KT-függőség mezőket. A felsorolt upstream könyvtárnevek a megtekintett gyökérszerkezetből vagy hivatalos design dokumentációból származnak; a taghez kötött pontos módosítandó fájlok és hívási gráf még indítási feladat.

### NC01 — Nervos / forrás és hálózat

**Cél és indok:** A PoW, NC-MAX és Cell alap független natív hálózathoz megtartható jelölt; Rust és MIT a közös gazdasági könyvtár integrációját megkönnyítheti.

**Átvétel és fejlesztendő:** A develop repó gyökere ellenőrizve: spec, chain, verification, script, tx-pool, miner, network, sync, db, store, rpc, util, test. A pontos stabil release/tag és hívási gráf az indítási feladat. Pin commit/toolchain/Cargo.lock, licenc/SBOM, reprodukált változatlan tesztek; saját genesis és izolált hálózati paraméterek. A CKB-VM kezdetben csak a szükséges tulajdonosi validációhoz maradjon; ne váljon általános okosszerződés-függéssé.

**Elfogadási feltétel:** Módosítatlan baseline és legalább két izolált csomópont azonos állapota; dokumentált build és licencek.

**Függőség:** KT00, KT01, KT16.

### NC02 — Nervos / három készlet és epoch

**Cél és indok:** CKB elsődleges és másodlagos kibocsátása, valamint proposal/commit jutalma már elkülönített natív szerkezet. Az eredeti másodlagos kibocsátás infláció, nem UCSN körforgás.

**Átvétel és fejlesztendő:** A spec/chain/util és cellbase jutalomszámítás call graphját tárjuk fel. Az epochonkénti rögzített keret és változó blokkszám elvét használjuk; saját SB/SA véges készlet, M07 felezés, M08 1,33 lépcső, M09 eltolódás és M06 megújuló 30 napos reserve. Távolítsuk el a végtelen secondary issuance-t, a DAO- és treasury-kiutalást, az inflációalapú state rentet; a proposal/commit díjmegosztás nem lehet második jutalék. Ha megtartjuk ezt a miner munkamegosztást, csak a már meghatározott bányászati hányadon belül és gazdasági jóváhagyással. A cellbase célblokk, késleltetés, maturity, uncle és epochhossz minden összegét az UCSN megmaradási szabállyal ellenőrizzük. A négyórás CKB epoch nem automatikusan a 30 napos UCSN ciklus.

**Elfogadási feltétel:** M06–M10 vektorok egyezése, normál kifutás után sincs új eredeti kibocsátás, epochhatár/uncle/reorg mellett egyszeri jutalom, nulla atomeltérés.

**Függőség:** KT02, KT03, KT05, KT08, KT15.

### NC03 — Nervos / Cell és pénzegység

**Cél és indok:** A cell capacity egyszerre érték és tárolható méret fedezete; a 0,1 UCSN egység és minimumtranzakció nélküli modell ezért nem egyszerű tizedesjegycsere.

**Átvétel és fejlesztendő:** A Cell immutábilis, lock/type/data/capacity szerkezetét vizsgáljuk. A: natív módosított Cell, külön értékmező és bájt/ciklus erőforráskvóta; B: native amount + gazdasági metadata side state. Kötelező storage-capacity minimumot és CKB DAO adatait nem örököljük változtatás nélkül. Tartsuk meg tulajdonosi lock ellenőrzést és egyszeri fogyasztást; vizsgáljuk a meglévő szerializáció/VM syscall/fee/occupied_capacity függőségeket, címeket, RPC-t és gazdasági ID-t. Egyetlen globális gazdasági Cell helyett elkülönített ID-állapot és konszenzus-root; ne igényeljen minden átutalás közös Cell fogyasztását. Kifizetés díjmentes protokoll esemény, nem felhasználói DAO lock.

**Elfogadási feltétel:** 0,1 UCSN fizetés és összetett change/ID-rotáció, tulajdonosi validáció, könyvelés és gazdasági állapotgyökér oracle-egyezése; a tárolási költség nem jelent hallgatólagos új díjat.

**Függőség:** KT02, KT04–KT07, KT09, KT11, KT13.

### NC04 — Nervos / propose–commit fizetési csővezeték

**Cél és indok:** NC-MAX eleve különválasztja a rövid tx-azonosító előzetes javaslatát a tényleges láncbeli commit-tól. Ez jobb terjesztést szolgál, nem konszenzusfedezet-foglalás.

**Átvétel és fejlesztendő:** A proposal window, tx-pool, kompakt blokk, commit és reorg működését tartsuk meg baseline-nak. Az UCSN J, forgalom és aktivitás esemény kizárólag érvényes commit-kor keletkezzen az első tesztben. RPC státusz pending/proposed/committed/confirmation-threshold; valódi foglalás opcionális, külön Cell lock/reservation expiry és settle/void esemény. Hasonlítsuk össze a normál kétlépéses hálózati feldolgozást az extra konszenzusfoglalással. Rövid tx-id nem teljes tranzakció vagy véglegességi igazolás.

**Elfogadási feltétel:** Proposal visszavonása, újrajavaslat, commit-sorrend, expiry, egy fizetés egyszer számolva, p95/p99 terjesztés és commit ideje, nem ígért azonnali véglegesség.

**Függőség:** KT05, KT10, KT12, KT13.

### NC05 — Nervos / teljesítmény és tárolás

**Cél és indok:** A Cell-validáció párhuzamosítható, de egy teljes node kapacitása és a közös UCSN állapot lehet szűk keresztmetszet. CKB L2-orientált; az L1 célunkhoz ezt mérni kell.

**Átvétel és fejlesztendő:** Független lock/type validáció és native gazdasági konfliktusgráf, rendezett commit; VM-cycles mellett új gazdasági állapotírás/expiry/commitment erőforráslimit. CKB store/db/freezer/sync bővítése state-root, undo, 365 napos gördülő perem és snapshot ellenőrzéssel. Egy szál és több szál összevetése; block bytes/cycles, proposal window, epoch/DAA és WAN érzékenység. Ne növeljünk blokkparamétert mérés nélkül. Később L2 csak akkor, ha megőrzi M01–M05 eseményszintű követelményeit és M06 fedezetét.

**Elfogadási feltétel:** Azonos gyökér és payout minden worker-számon, friss/szinkronizált node és replay egyezése, tényleges elfogadott TPS, node CPU/RAM/lemez/hálózat és telítődési pont.

**Függőség:** KT06, KT09–KT11, KT15–KT16.

### AL01 — Alephium / BlockFlow alap és hálózat

**Cél és indok:** A PoW-alapú, több irányított láncot összekötő BlockFlow megoszthatja a fizetési állapotot. Az eredeti Scala/JVM és natív Ralph VM eltér a Kaspa/Nervos Rust alapjától.

**Átvétel és fejlesztendő:** Ellenőrzött repógyökerek: protocol/src, flow/src, conf, crypto, io, serde, wallet, rpc, benchmark, integration. Rögzítsük a Danube utáni stabil taget, JDK/SBT/build.sbt, LGPL-3.0 és függőségi kötelezettségek. Reprodukált változatlan build, izolált genesis/network ID, PoW paraméter és saját címek. A kezdeti 4 csoport/16 lánc a baseline, nem kötelező UCSN-paraméter. A production node egy broker; a korábbi multi-broker kísérlet nem kész megosztott node-üzemeltetési megoldás. A VM nem szükséges minden fizetéshez, natív szabályok előnyben.

**Elfogadási feltétel:** Build, teszt és mind a 16 lánc állapotát ellenőrző többcsomópontos devnet; forrástérkép, JVM baseline erőforrás és licencleltár.

**Függőség:** KT00, KT01, KT16.

### AL02 — Alephium / megosztott gazdasági állapot

**Cél és indok:** Az UCSN N jogosultja, J jutaléka és C készlete globális. Az Alephium tokenek csoportközi atomikussága nem ad automatikusan általános csoportközi state atomikusságot.

**Átvétel és fejlesztendő:** A: determinisztikus közös gazdasági sorrend és egyetlen root az elfogadott BlockFlow cut alapján (teljes node, egyszerű oracle). B: shard-local per-ID state, hitelesített részösszegek (J_g,N_g, készlet és event root), determinisztikus közös gazdasági checkpoint. Előre rögzített, függőség-zárt cut és rendezési kulcs, nincs helyi óra vagy központi aggregátor. Cross-group T, J és mindkét ID esemény egyszeri, atomi elszámolás; fogadóoldali duplikáció kizárása. A jutalom-index epoch előtt/után és a jogosultsági határok sorrendje kritikus; egyszerű 30 napos kötegelés nem lehet az azonnali egyenlő jogosultság észrevétlen megváltoztatása. A shard-local indexelés csak oracle-egyezésnél választandó; közös root szinkronizálása mérendő. Ha nem definiálható függetlenül validálható cut, B elvetendő.

**Elfogadási feltétel:** Ugyanaz a cut minden node-on azonos gazdasági állapotot eredményez; csoportközi/reorg és eltérő érkezési sorrend mellett nincs hiány vagy kettős könyvelés; A/B gazdaságilag egyezik.

**Függőség:** KT01, KT03–KT06, KT09–KT11.

### AL03 — Alephium / kibocsátás, PoLW és díjak

**Cél és indok:** Danube óta az ALPH kibocsátás nem véges, díjai elégethetők; PoLW égésre is épülhet. Ezek eltérnek a rögzített készlettől és megújuló jutalékoktól.

**Átvétel és fejlesztendő:** A protocol/flow coinbase, emission, reward lock, PoLW és fee path pontos forrástérképe. UCSN SB/SA/SR/SP, M06–M10 és 0,1 atom, minden lánc jutalma közös előre rögzített epochkeretből; egyetlen reward event ID, láncszám változásakor sem nőhet a keret. Minden eredeti díjégetést és tail emissiont cserélni; PoLW belső költségét/égetését első prototípusban nem alkalmazzuk, külön mérés igazolja, ha később kiváltás szükséges. A PoLW feltételes égetési ága eltávolítása konszenzusmódosítás, új validáció és bányászati teszt kell. Az emission scaling, target, maturity és cross-chain függőségek nem szabad paraméterek. Nettó miner és közösségi jutalom egyezik M06 arányaival.

**Elfogadási feltétel:** Teljes készletmegmaradás mind a 16 láncon, megszakadt lánc, eltérő chain rate és epochhatár, késleltetett lépcső és kifutás; nincs burn/új pénz a megújuló reserve-ből.

**Függőség:** KT02, KT03, KT05, KT08, KT15.

### AL04 — Alephium / párhuzamos végrehajtás és közösségi index

**Cél és indok:** A BlockFlow csak akkor jelent UCSN kapacitáselőnyt, ha a közös gazdasági szabályok nem tesznek minden fizetést sorossá.

**Átvétel és fejlesztendő:** Meglévő optimistic BlockFlow execution baseline, független csoportok local state delta és read/write set; determinisztikus commit, konfliktusgráf vagy Block-STM elv csak méréssel. KT09 kumulatív index közös cut-on, ID belépés/kilépés előtti checkpoint, 365 napos sparse expiry index; N_g és J_g részösszeg kizárólag megfelelő időrendi határon aggregálható. M04 medián: hist/count/sum részösszegek pontos merge, nem a shard-mediánok átlaga. A Scala implementáció ugyanazt a kanonikus eseménysémát használja, mint a Rust oracle; FFI helyett először külön implementáció és golden vectors, JVM GC ne befolyásolja az eredményt.

**Elfogadási feltétel:** 1/4/16 lánc jellegű terhelési minták, 0/50/100% csoportközi mix, egyetlen hot group, millió ID; gyökér, jogosultság és payout egyezik oracle-lal, globális aggregáció költsége külön mérve.

**Függőség:** KT06, KT07, KT09–KT11, KT16.

### AL05 — Alephium / szinkron, fizetés és tárca

**Cél és indok:** A több lánc függőség-zárt állapotát és gazdasági checkpointját az új node-nak igazolhatóan kell megkapnia; fizetési visszaigazolás nem egyetlen lánc blokkszámának függvénye.

**Átvétel és fejlesztendő:** Sync Protocol V2 baseline; új economic root/cut commitment, hitelesített snapshot, undo/redo és több lánc reorg, referenciaablak megőrzése. Wallet/RPC: csoport-ID kötés, címmigráció szabálya, normál fizetés és cross-group állapot, one-decimal és fee quote, foglalt/elkölthető/követelés. A sima tokenátutalás az alap; külön reserve/settle csak akkor, ha egyértelmű tulajdonosi Cell/UTXO zárolás, függőségi és lejárati sorrend biztosítható. Követhető adomány és opcionális VC 2.0 alkalmazási réteg, nem shard-központ.

**Elfogadási feltétel:** Új és archív node egyezik több lánc változása után; helyi/cross-group fizetés p95/p99, visszaigazolási és véglegességi kritérium dokumentált; nincs központi elszámoló.

**Függőség:** KT04, KT11–KT14, KT16.

### CF01 — Conflux / natív hálózat és licenc

**Cél és indok:** Tree-Graph/GHAST és a Rust motor érdemi blokkpárhuzamossági alternatíva; a mai Conflux PoW mellett stake-alapú véglegesítést és két execution space-t használ.

**Átvétel és fejlesztendő:** Ellenőrzött repógyökér: crates, bins, internal_contract, integration_tests, tests, tools, Cargo.lock. A konszenzus design dokumentuma azonosítja ConsensusGraph, ConsensusExecutor, BlockDataManager elemeket; pontos útvonal/tag ellenőrzése szükséges. Pin stabil release, Cargo.lock és Rust toolchain, GPL-3.0 és függőségek (a terjesztett származék GPL-kötelezettségeit vállalni kell, nem automatikus licencválasztás). Izolált genesis, hálózat, natív execution space. A: jelenlegi hibrid baseline; B: tiszta PoW kísérleti fork csak akkor, ha a PoS-véglegesítési, checkpoint, force-confirm és reward-függőségek új konszenzusspecifikációval kiválthatók. PoS kihúzása nem konfigurációs egyszerűsítés.

**Elfogadási feltétel:** Reproduced current baseline, complete hybrid dependency map, proof obligations and license gate; pure-PoW branch only after independent validation of modified consensus assumptions.

**Függőség:** KT00, KT01, KT15, KT16.

### CF02 — Conflux / sorrend és halasztott végrehajtás

**Cél és indok:** A pivot chain/epoch sorrend és az aszinkron ExecutionTask már elkülöníti a befogadást a gazdasági végrehajtástól. A rögzítés nem garantálja az érvényes terhelést.

**Átvétel és fejlesztendő:** A ConsensusExecutor::enqueue_epoch, process_epoch_transactions és wait_for_result dokumentált kapcsolódási pontjain a natív M01–M10 adaptert vizsgáljuk. Csak az eredményesen végrehajtott gazdasági események lépnek be J/forgalom/aktivitás számításba; hibás/no-op vagy ismételt tranzakciók és VM gas nem hozhatnak létre nem specifikált UCSN levonást. Rögzítsük pivot epoch, transaction index, event index; egyidejű UTXO/account és economic state, receipt és undo; az execution lag nem a gazdasági óra. A deferred state root és checkpoint ellenőrzése. UI külön included/executed/confirmed/finalized (utóbbi csak igazolt véglegesítési mechanizmussal).

**Elfogadási feltétel:** Azonos pivot orderből azonos receipt és root; pivotváltás a defer időben és végrehajtás után, restart és backlog; egyszeri gazdasági hatás, p95/p99 inclusion/execution/confirmation külön.

**Függőség:** KT01, KT03, KT05, KT10–KT13.

### CF03 — Conflux / account állapot és natív pénzügy

**Cél és indok:** Az account modell stabil gazdasági azonosítót és egyenleget könnyebben kapcsolhat össze, de eltér a Kaspa UTXO-alapjától. EVM/Core/eSpace és storage/gas gazdasága nem az UCSN modellje.

**Átvétel és fejlesztendő:** A: egyszerű natív account transfer state machine (nonce, tulajdonosi aláírás, available/reserved, receipt), B: UTXO szerű natív értékállapot a meglévő executor alatt. Közös golden vectors mindkettőre; egyetlen natív coin, nincs kettős space közötti értékmozgatás vagy külső ERC-20. M01 sender-paid T+J(+U), one decimal, KT04 ID rotáció, M02–M05 rolling/index, KT09 accrued claim. EVM általános végrehajtás és storage collateral/burn eltávolítása csak a teljes függőségi audit után, ne legyen párhuzamos másik pénzrendszer. A natív account shared state hot-account ütközéseit mérjük; díjmentes protokollkifizetés korlátozott művelettípus.

**Elfogadási feltétel:** A/B azonos gazdasági jelentésű eseménysor, nincs nonce-újrajátszás, atomi megmaradás, azonos jogosultság és fee quote; csak a kiválasztott állapottípus kerül prototípusba.

**Függőség:** KT02, KT04–KT07, KT09, KT11.

### CF04 — Conflux / implicit reward és véges készlet

**Cél és indok:** Conflux implicit blokkjutalmai a végrehajtómotorban keletkeznek; anticone súlyozás és késleltetett reward epoch része az eredeti szabálynak.

**Átvétel és fejlesztendő:** Vizsgáljuk a get_reward_execution_info és get_reward_execution_info_from_index dokumentált útvonalat. M06–M10 SB/SA/SR/SP és kanonikus reward ID, minden elfogadott reward epoch saját felső korlátja; anticone/penalty, részben érvénytelen blokkok és el nem osztott reward kezelése külön. Távolítsuk el az eredeti PoS-kamatot, végtelen PoW-kibocsátást, base-fee/storage burn-t és gazdasági paraméterek vagyonarányos DAO-döntését a kísérleti UCSN ágban; ezekhez kötődő konszenzushelyesség újratesztelendő. A késleltetett reward időpontját és közösségi jogosult kohorszát nem az RPC-visszaigazolás határozza meg.

**Elfogadási feltétel:** M06–M10 oracle, pivot reorg és reward epoch/era határ, érvénytelen blokk, ellátmánykifutás; nincs elvesző vagy duplikált atom; pontosan dokumentált penalty-maradvány.

**Függőség:** KT02, KT03, KT05, KT08, KT09, KT15.

### CF05 — Conflux / pipeline, teljesítmény és fizetési véglegesítés

**Cél és indok:** A pipeline párhuzamosíthatja a konszenzust és végrehajtást, de az epochok egyenkénti végrehajtása nem feltétlenül több szálú gazdasági motor.

**Átvétel és fejlesztendő:** A natív executor egyszálú oracle + Rayon/conflict graph vagy Block-STM read/write validálás. Mérés: ordering queue, execution lag, state I/O, reward és eligibility határok; M04 exact median, KT09 globális index. Külön reserve/settle összevetése a meglévő halasztott pipeline-nal; foglalás az érvényes state transition után, nem az inclusion pillanatában. Hibrid A finality külön mérése, B PoW risk-threshold csak specifikált modell szerint. A stake-alapú finality nem megengedett automatikus UCSN-kiváltság, új hitelesítői szabály külön jóváhagyás. Wallet/RPC/aid proof és pruning/snapshot az új native root-ra épül.

**Elfogadási feltétel:** Tényleges validált TPS és végrehajtási sorhossz, p50/95/99 állapotok, root-egyezés, reorg/fresh node, szükséges quorum hiánya esetén korrekt fizetési státusz.

**Függőség:** KT06, KT07, KT09–KT16.

### EC01 — eCash / PoW + Avalanche előkonszenzus

**Cél és indok:** Bitcoin ABC 2025.11.15-én aktiválta a tranzakciós előkonszenzust; a bányászat előtt történő egyeztetés gyors fizetési referencia. A stake proof alapú szavazás nem illeszkedik változtatás nélkül az egyenlőség elvéhez.

**Átvétel és fejlesztendő:** C++/MIT Bitcoin ABC, src/rpc/mining.cpp és avalanche/processor.h dokumentált nyomvonal, release 0.32.0 mint aktiválási referencia; stabil tag, build, teljes consensus/policy/miner/stake proof call graph később. Saját izolált network/genesis. Működő eredeti pre/post-consensus baseline; vizsgáljuk az Avalanche csak referencia célú, a tiszta PoW gazdasági motor és esetleges új közösségi hitelesítői modell változatait. Ne tekintsük a stake proof megváltoztatását kis adapternek: quorum és szavazási garancia új konszenzuskutatás. Külön fejlesztői döntés, nem első prototípus feltétele.

**Elfogadási feltétel:** Eredeti elő- és utókonszenzus reprodukciója, stake/coinbase/PoW függőségek térképe; önálló új tagsági konszenzus nélkül nem fogadható el teljes UCSN alapnak.

**Függőség:** KT00, KT01, KT12, KT15, KT16.

### EC02 — eCash / natív gazdasági motor és teljesítmény

**Cél és indok:** A Bitcoin-szerű lineáris UTXO megkönnyíti az elszámolási sorrendet, de az előkonszenzus nem növeli automatikusan a főkönyv tartós TPS-ét; a bányászat átlagos blokkideje továbbra is 10 perc.

**Átvétel és fejlesztendő:** C++ native state machine azonos nyelvfüggetlen golden vectors alapján; M01–M10, 0,1 UCSN, három készlet és economic_root, 30/365 napos indexek, kumulatív claim; coinbase eredeti staking/egyéb earmark reward helyett M06/M08, nincs hallgatólagos stake jutalom. A szavazás csak pending/előegyeztetett státusz; kezdeti gazdasági elszámolás kanonikus mined commit-kor. Mempool/mass/block limits, relay, UTXO-validálás párhuzamosítása és batch; mérjük a tényleges blokkbefogadás és voting queue kapacitását külön. Opcionális reserve/settle és merchant RPC; másik alapba csak az állapotmodell és üzenetfolyam tanulságai kerülhetnek át, nem bizonyítatlan konszenzusmodul.

**Elfogadási feltétel:** Oracle-egyezés, tartós validált TPS és külön preconsensus késleltetés, quorum nélküli státusz, commit/reorg/snapshot teszt; egyenlőségi kapu nélkül referenciaág marad.

**Függőség:** KT02–KT16.


## 5. M01–M10 funkcionális lefedettség

| Funkció | Közös | CKB | Alephium | Conflux | eCash |
|---|---|---|---|---|---|
| M01 – levy, natív fizetés | AT00, AT02 | NC03, NC04 | AL02, AL03, AL05 | CF02, CF03 | EC02 |
| M02/M03/M05 – referencia, kizárás, aktivitás | AT00, AT02 | NC03, NC05 | AL02, AL04 | CF03, CF05 | EC02 |
| M04 – létfenntartási index | AT02 | NC03, NC05 | AL04 | CF03, CF05 | EC02 |
| M06 – megújuló reserve | AT01, AT02 | NC02 | AL02, AL03, AL04 | CF04, CF05 | EC02 |
| M07–M09 – kibocsátás/ciklus | AT01 | NC02 | AL03 | CF04 | EC02 |
| M10 – fenntarthatóság | AT03, AT04 | NC02, NC05 | AL03, AL04, AL05 | CF01, CF04, CF05 | EC01, EC02 |
| Tárca, segélyezés, szinkron, reorg, gyors fizetés | AT02–AT04, KT11–KT16 | NC01, NC03–NC05 | AL01, AL02, AL05 | CF01, CF02, CF05 | EC01, EC02 |

## 6. Fejlesztésindítási sorrend

| Fázis | Feladat | Továbbhaladás |
|---|---|---|
| F0 | AT00, AT01 paraméterek, közös vektorok; változatlan Kaspa/CKB/Alephium baseline; Conflux/eCash függőségi áttekintés; BCHN kontroll | Pin commitok és függőségek; reproducible build; mérhető upstream kapacitás; licencek |
| F1 | Közös gazdasági oracle, AT02, Kaspa/CKB/Alephium adapter in-memory; Conflux/eCash döntési kapuk | M01–M10 oracle, atom, determinisztikus sorrend/óra, reorg; eltérő nyelvű implementáció egyezése |
| F2 | Korlátozott izolált devnet jelöltenként, natív state commitment és három reserve, teljes gazdasági motor | Új node és replay egyezése, nincs új infláció vagy díjégetés; közös state skálázási mérése |
| F3 | AT03 egyenlő terhelés és optimalizálás; payment pipeline és optional reserve/settle | Azonos számviteli eredmények, valódi L1 TPS és p95/p99, költség; mért előny |
| F4 | AT04 kapuk; Kaspa vs CKB vs Alephium és feltételes ágak; gazdasági M10 eredmények | Közös végleges technológiai döntés; csak utána implementációs specifikáció, protokoll és mainnet terv |

Első lépés nem négy fork párhuzamos fejlesztése. F0 a dokumentumok, referenciaimplementációk és kompatibilitási kapuk szűrése. A feltételes ágakból akár egyetlen algoritmust hasznosíthatunk, ha a teljes alap nem felel meg. A Conflux executor csővezeték és az NC-MAX proposal/commit külön is vizsgálható Kaspa mellett, de nem beépíthető plug-in bizonyított kompatibilitás nélkül.

## 7. Összevetés az első tanulmánnyal

| Filozófiai fejezet | Besorolás | Következmény |
|---|---|---|
| I/1–2, V szuverenitás, szabadság, önrendelkezés | Megőrzés | Natív önálló hálózat, saját kulcs, nincs központi elszámoló |
| I/3–4 egyenlőség, ellenőrizhető bizalom | Megőrzés / egyeztetendő | Stake-arányos szavazás és jutalmazás nem automatikusan elfogadható; Conflux/eCash feltételes |
| I/7 átláthatóság és magánélet | Kiegészítés | Gazdasági commitment, bizonyíték és privacy-aware ID; PII nem on-chain |
| II/8–9 önálló pénzegység, véges készlet | Megőrzés | M06–M10 saját reserve; CKB secondary inflation, ALPH tail emission és CFX interest nem örökölhető |
| II/10 fenntartás | Egyeztetendő | M06 megújuló készlet és U változat; PoW utáni közösségi hitelesítés külön kutatási kérdés |
| II/11 szabad megtakarítás | Megőrzés | Nincs kötelező storage rent, inaktivitási vagyonelvonás vagy állami kiváltság |
| II/12–13 jutalék/önkéntes többlet | Megőrzés | Egységes natív M01; nincs automatikus gas/burn vagy többletjog |
| III/14–15 puffer, gazdasági aktivitás | Egyeztetendő | M06 közös készlet és 30 napos időalap még integrációs jóváhagyást igényel |
| III/16–17 egyenlő, díjmentes közösségi részesedés | Megőrzés | Reward accumulator vagy shard-local megoldás csak oracle-egyezéssel |
| IV decentralizált segítségnyújtás | Kiegészítés | KT14 önkéntes igazolások, követhető tranzakció és adomány, nem központi függőség |

## 8. Nyitott döntési kérdések és korlátok

- M01 pontos díj és 0,1 UCSN atom maradványkezelése, M04 edge case, M05 gazdasági ID, N=0 és közösségi maradvány: T01 D1–D7 továbbra is nyitott.
- CKB: a Cell érték/tárolókapacitás szétválasztásának munkamennyisége, NC-MAX L1 végső teljesítménye, epoch/cellbase reward szabály. A meglévő proposal/commit nem fedezetgarancia.
- Alephium: függőség-zárt közös cut és azonnali egyenlő jogosultság, PoLW/burn eltávolításának konszenzuskövetkezménye, Scala/JVM és Rust oracle ekvivalencia. 16 lánc nem 16 egymástól függetlenül működő teljes gazdaság.
- Conflux: PoS checkpoint/finality függőségek, account kontra UTXO, GPL-3.0 licenckövetelmények; nincs jóváhagyott tiszta PoW kiváltás. A halasztott execution nem garantált előzetes pénzügyi jóváhagyás.
- eCash: stake proof és quorum újragondolása nélkül a gyors előkonszenzus csak feltételes referencia. Nem állítunk garantált másodperces fizetési véglegességet.
- A benchmark-kapacitás, valódi bányászati és node-költség, valamint fejlesztési munkaigény még nem ismert. A gazdasági visszaélési faktor nem része a gazdasági modellnek; technológiai invariánsok és konszenzushelyesség ellenőrzése szükséges.

Az alternatívák, prioritás, munkacsomag-azonosítók, fázisok és közös tesztkonfiguráció tervezési javaslatok. A Kaspa marad független T01 ág; T02 sem módosítja a kanonikus tanulmányokat. A dokumentum forrás-, protokoll- és architektúraszintű kutatás: a repógyökerek, hivatalos README-k, konszenzusdokumentációk és egyes dokumentált függvények ellenőrizve; több almappa mélyebb lekérése sikertelen, taghez kötött teljes forrásaudit, licencek teljes függőségi auditja, build, benchmark, futtatás vagy kódintegráció nem történt. A jelen fázisban kizárólag dokumentáció készül.

## 9. Források és bizonyítékok

Megtekintés: 2026. december 8. S01–S34 dokumentációs/repó szintű áttekintés; S35–S37 a T01 technológiai referenciái, nem újonnan integrált komponensek. A licencek előzetes besorolások, a rögzített verzió teljes függőségi auditja szükséges.

- S01 — [Kaspa hálózat](https://kaspa.org/lore)
- S02 — [Rusty Kaspa repó](https://github.com/kaspanet/rusty-kaspa)
- S03 — [CKB referenciaimplementáció és MIT licenc](https://github.com/nervosnetwork/ckb)
- S04 — [CKB konszenzus RFC 0020; epoch és proposal paraméterek](https://github.com/nervosnetwork/rfcs/blob/master/rfcs/0020-ckb-consensus-protocol/0020-ckb-consensus-protocol.md)
- S05 — [NC-Max lektorált kutatás, NDSS 2022](https://www.ndss-symposium.org/ndss-paper/auto-draft-255/)
- S06 — [CKB bányászati jutalmak és proposal/commit díjak](https://docs.nervos.org/docs/mining/rewards)
- S07 — [CKB Cell modell és párhuzamos script-validáció](https://docs.nervos.org/docs/ckb-fundamentals/cell-model)
- S08 — [CKB capacity/lock/type/data mezők](https://docs.nervos.org/docs/tech-explanation/cell)
- S09 — [CKB tokenomics, másodlagos kibocsátás és state rent](https://docs.nervos.org/docs/assets-token-standards/economics)
- S10 — [CKB felezés és epochkeret](https://docs.nervos.org/docs/mining/halving)
- S11 — [CKB proposal ablak](https://docs.nervos.org/docs/tech-explanation/proposals)
- S12 — [CKB projekt kapacitásleírás](https://www.nervos.org/en/mining)
- S13 — [Alephium referenciaimplementáció, build, egy broker](https://github.com/alephium/alephium)
- S14 — [Alephium Danube fejlesztés](https://github.com/alephium/alephium/blob/master/docs/danube-upgrade.md)
- S15 — [Alephium áttekintés, kibocsátás és közölt kapacitás](https://docs.alephium.org/)
- S16 — [Alephium GYIK, csoportközi utalás, megosztott állapot határa](https://docs.alephium.org/frequently-asked-questions/)
- S17 — [Conflux Rust repó, GPL-3.0](https://github.com/Conflux-Chain/conflux-rust)
- S18 — [Conflux Tree-Graph/GHAST](https://doc.confluxnetwork.org/docs/general/conflux-basics/consensus-mechanisms/proof-of-work/tree-graph/)
- S19 — [Conflux konszenzus implementációterv, executor és jutalmak](https://doc.confluxnetwork.org/docs/general/build/node-development/consensus-design/)
- S20 — [Conflux tranzakciós életciklus és PoS véglegesítés](https://doc.confluxnetwork.org/docs/core/core-space-basics/transactions/lifecycle/)
- S21 — [Conflux gazdasági modell, kamat és burn](https://doc.confluxnetwork.org/docs/general/conflux-basics/economics/)
- S22 — [Conflux történelmi benchmark, USENIX ATC 2020](https://www.usenix.org/conference/atc20/presentation/li-chenxing)
- S23 — [Bitcoin ABC forráskód-tükör, MIT](https://github.com/Bitcoin-ABC/bitcoin-abc)
- S24 — [Bitcoin ABC 0.32.0 aktiválási kiadás](https://www.bitcoinabc.org/doc/release-notes/release-notes-0.32.0.html)
- S25 — [eCash Avalanche elő-/utókonszenzus és stake proof GYIK](https://e.cash/blog/avalanche-faq)
- S26 — [eCash bányászati követelmények, 10 perces névleges blokkidő](https://www.e.cash/mining)
- S27 — [Bitcoin ABC mining RPC forrás](https://github.com/Bitcoin-ABC/bitcoin-abc/blob/master/src/rpc/mining.cpp)
- S28 — [BCHN hivatalos dokumentáció, MIT licenc](https://docs.bitcoincashnode.org/)
- S29 — [BCHN teszthálózatok és ABLA/ASERT](https://docs.bitcoincashnode.org/doc/test-networks/)
- S30 — [Nexa forrás és MIT licenc](https://gitlab.com/nexa/nexa)
- S31 — [Nexa protokollspecifikáció](https://nexa.gitlab.io/specification/)
- S32 — [Kadena eredeti archivált szervezeti státusz](https://github.com/kadena-io)
- S33 — [Taraxa L1 architektúra](https://taraxa.gitbook.io/taraxa-network/faq/layer-1-tech)
- S34 — [Alephium repó licencbesorolás](https://github.com/alephium)
- S35 — [Block-STM determinisztikus végrehajtás tanulmány](https://arxiv.org/abs/2203.06871)
- S36 — [TigerBeetle kétfázisú utalás](https://docs.tigerbeetle.com/coding/two-phase-transfers/)
- S37 — [W3C VC 2.0](https://www.w3.org/TR/vc-data-model/)
