# UCSN Coin – T03: Bitcoin-alapú technológiai alapok és fejlesztési követelmények

> **Aktuális szabályok** · [8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)
>
> Az alábbi egytizedes példák az eredeti tanulmányt őrzik. Új számításoknál 1 UCSN = 100 000 000 atom.

**T03 · v0.1 · 2026. december 8. · RESEARCHING / elméleti alternatívák, nem ACCEPTED vagy INTEGRATED**  
[English mirror](README.en.md)

## 1. Cél és hatókör

A T01 Kaspa és T02 alternatív kutatás mellett a Bitcoin eredeti forráskódjából származó, gyorsabb, bányászható, natív UCSN-hálózat technológiai megvalósíthatósága. Vizsgálat: Bitcoin Core, Bitcoin Cash Node, Nexa (beleértve a Tailstorm fejlesztést), Namecoin, DigiByte, Litecoin, eCash/Bitcoin ABC és a licenc miatt korlátozott BSV/Teranode. A Kaspa nem Bitcoin-fork; önálló összehasonlítási alap.

Nem a BTC lánc történetének kettéválasztása vagy BTC/BCH/NEXA tulajdonok átvétele, hanem új genesis-szel induló forráskód-fork vagy egyes algoritmusok önálló adaptációja. A közös forráskód nem garantál natív BTC/UCSN értékátjárhatóságot. Fiat, bridge és devizapiac gondolatkísérletei nem részei a jelen tanulmánynak. A visszaélési faktor gazdasági modellezése kívül esik; a számvitel, konszenzus és tulajdon technikai helyessége alapkövetelmény.

Belső források: [filozófia](../../docs/hu/01_FILOZOFIA.md), [eredeti technológia](../../docs/hu/05_TECHNOLOGIAI_KONCEPCIO.md), [K01–K12](../../docs/hu/06_KOMPATIBILITASI_KUTATAS.md), [M01–M10](../hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), [T01 Kaspa](../kaspa-tech/README.md), [T02 alternatív alapok](../alternative-tech/README.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md). A T01 KT00–KT16 és T02 AT00–AT04 teljes funkcionális követelmény megmarad; a T03 csak platformfüggő adaptáció és összehasonlítás. Korábbi tanulmányokat nem módosít.

## 2. Kutatási eredmény: technológiai térkép

| Jelölt | Konszenzus / névleges idő | Nyelv / licenc | Erősség | Kritikus feltétel / státusz |
|---|---|---|---|---|
| Bitcoin Core | SHA256d, lineáris UTXO, 600 s | C++ / MIT | Referencia validáció, wallet, P2P, undo | Korlátozott baseline; adapter és skálázás |
| BCHN | SHA256d, lineáris UTXO, 600 s | C++ / MIT | Aktív ABLA/ASERT, Scalenet | Rövid blokkparaméterek újramérése; elsődleges forkjelölt |
| Nexa jelenlegi | NexaPOW, lineáris UTXO, 120 s | C++ / MIT | Adaptív méret, CTOR, natív primitívek | Saját PoW; aktív baseline |
| Nexa HF2 Tailstorm | Multi-parent grove, summary chain, ~1 s preview / 120 s summary | C++ / MIT | Párhuzamos PoW, elkülönített előzetes rögzítés és settlement | HF2 aktiválása még nem igazolt, kísérleti elsődleges jelölt |
| Namecoin | SHA256d AuxPoW, 600 s | C++ / MIT | BTC parent munka, Bitcoin Core-eredet | Valós pool részvétel; Namecoin névregiszter elhagyása; AuxPoW nem híd |
| DigiByte | 5 PoW algoritmus, lineáris UTXO, 15 s | C++ / MIT | Különböző hardver és gyors lineáris lánc | Nehézség/chainwork, stale, költség; kontroll/moduljelölt |
| Litecoin | Scrypt, lineáris UTXO, 150 s + MWEB | C++ / MIT | Gyorsabb lineáris baseline, extension accounting | MWEB adat- és gazdasági elszámolás; tartalékjelölt |
| eCash / ABC | SHA256d + stake-proof Avalanche, 600 s | C++ / MIT | Aktív gyors pre-consensus | Stake-weighted quorum/nyeremény; feltételes referencia |
| BSV/Teranode | Lineáris PoW, elosztott feldolgozás | C++ / Go; hálózathoz kötött licenc | Nagy volumenű feldolgozás koncepciója | Kizárt jelenlegi forráskód-alap, engedély nélkül |
| Kaspa (T01) | PoW BlockDAG, 10 BPS | Rust / ISC | Gyors élő DAG, közös sorrend | Nem BTC-fork; önálló gazdasági state szükséges |

A fő megállapítás: az eredeti Bitcoin-fork alternatíváink közül a Nexa HF2 architektúrája közvetlenül összekapcsolja a gyors, proof-backed előzetes rögzítést és a lineáris summary settlementet. Ez a legérdekesebb új kutatási irány, **nem éles hálózaton bizonyított megoldás**. A 2026-11-23-as Nexa 2.2.0.1 kiadás és a november végi hírlevél egyértelműen nem aktiválja HF2-t; 2026-12-08-ig az áttekintett források között nem találtunk későbbi igazolt aktiválást. Az aktiváció utáni spec jelen idejű megfogalmazása feltételes, nem mainnet állapotjelentés.

### 2.1. Nexa Tailstorm és Kaspa érdemi különbsége

- Kaspa: folyamatos BlockDAG, GHOSTDAG elfogadási sorrend; a gazdasági állapot a meghatározott kanonikus elfogadási eseményekhez kötődik.
- Tailstorm: átmeneti, több szülős grove, a részblokkok korai, valószínűségi inclusion jelzést adnak, **nem változtatják meg a tartós főkönyvi állapotot**. Summary chain őrzi a főkönyvet. Ütköző subblock tranzakciók a grove-ban együtt létezhetnek; az összegző blokk kiválasztott tranzakcióhalmaza dönti el az elszámolást.
- Az eredeti Tailstorm cikk (2023) külön ösztönző-elemzést ad; Nexa eltér (multi-parent DAG, PoW summary, uncle inclusion, nincs eredeti reward discounting). Nem lehet a publikált eredményeket a Nexa forkra vagy UCSN-re bizonyítás nélkül alkalmazni.
- A gyors preview és a valódi spendable/settled állapot szétválasztása fontos. A subblock nem garantált fizetési engedély vagy fedezetfoglalás.
- A summary-level gazdasági state kezelése egyszerűbb lehet, de az egyidejű, időarányos M06/M08 követelés pontos megőrzése külön döntési kapu.

```mermaid
flowchart LR
 M["Mempool / P2P"] --> G["Átmeneti subblock grove, PoW preview"]
 G --> S["Kanonikus summary block"]
 S --> E["Natív UCSN gazdasági átmenet"]
 E --> R["UTXO + economic root + undo"]
 G --> P["Előzetes fizetési státusz"]
 R --> F["Elfogadott elszámolás / megerősítések"]
```

Javasolt B2 kísérlet; nem működő implementáció.

## 3. Munkacsomagok

P0 = alap és forrástérkép, P1 = gazdasági motor, P2 = integráció/benchmark, P3 = feltételes vagy későbbi. A BF csomagok a KT és AT csomagok kiegészítései, nem helyettesítik azokat. Az upstream forrásfájlok master/dev betekintése nem azonos a taghez kötött teljes kódaudittal. A konkrét kódszimbólumok megfigyelt forrásokból származnak; ahol pontos implementáció nem volt hozzáférhető, a feladat explicit forrástérkép-kapu.

### BF00 — Forráskód- és licencalap (P0)

**Cél és indok:** A BTC-kódrokonság nem jelent bináris, konszenzus- vagy tranzakciókompatibilitást. A teljes kódválasztást konkrét tag és build alapján kell elvégezni.

**Ellenőrzött kapcsolódási pontok / technológia:** Bitcoin Core, BCHN, Namecoin, Nexa, DigiByte-Core, Litecoin Core, Bitcoin ABC; S01–S26. MIT-licencek elsődleges jelöltek, függőségi audit még szükséges. A Nexa 2.2.0.1 (2026-11-23) a kiadási referencia; HF2 nem igazolt aktív mainnet. DigiByte régi digibyte/digibyte repó archivált, a DigiByte-Core/digibyte az irányadó.

**Fejlesztendő:** Pin teljes commit/tag, CMake/Autotools és fordítóverzió, tesztfüggőség, SBOM, COPYING és egyedi fájlfejlécek. Módosítatlan node baseline build és regtest; forrástérkép: network, headers, PoW, DAA, ConnectBlock, DisconnectBlock, tx/mempool, reward/template, chainstate, wallet, sync. Előzetesen azonosítsuk az elavult függőségeket, upstream javítások átvezethetőségét. Új UCSN genesis, hálózati magic, címek, portok, chain ID, signature domain/replay separation, seedek, nincs örökölt BTC/BCH/NEXA egyenleg, nincs mainnet kapcsolat. Egyetlen jelöltből induló branch; nem kell egymásba másolni teljes repókat.

**Elfogadási feltétel:** Reprodukálható upstream build, egyező tesztek két független környezetben, jogszerűen újrafelhasználható forrásleltár, izolált devnet. Sikertelen baseline vagy licence esetén nincs integráció.

**Függőség:** KT00, KT16; AT00, AT04.

### BF01 — Bitcoin Core láncállapot és gazdasági motor (P0)

**Cél és indok:** A lineáris elfogadási sorrend egyszerűbb kiindulópont, mint egy teljes DAG gazdasági sorrendje. A BTC UTXO az értéktulajdont kezeli, nem az M02–M05 tárcaszintű előzményeket.

**Ellenőrzött kapcsolódási pontok / technológia:** Bitcoin Core src/validation.h és .cpp: Chainstate::ConnectBlock/DisconnectBlock, MemPoolAccept, CheckInputScripts, CCoinsViewCache, GetBlockSubsidy deklaráció. A cs_main lock jelzi, hogy a teljes állapotcommit nem automatikusan párhuzamos (S01–S03).

**Fejlesztendő:** Nyelvfüggetlen AT00 oracle: `apply(previous, accepted_events, clock, rules) -> delta, receipts, root, undo`. C++ natív implementáció vagy Rust core szűk FFI-n át; elsőként FFI nélküli C++ és Rust referencia golden vector egyezése, majd FFI összevetése (nincs RPC-n át konszenzus). Adapter a blokkbeli elfogadott tranzakciókhoz, coinbase és protokoll eseményekhez. Az economic root, UTXO delta és receipts közös validálása/commit; `fJustCheck` nem ír tartós állapotot. MemPoolAccept csak szimuláció és policy, nem jogosultságszerzés. DisconnectBlock, DisconnectTip, ActivateBestChain és chainstate replay visszaállítja a teljes gazdasági állapotot. Natív aláírt T/r/max debit, azonosító és eseménytípus, change output nem bevétel; az eredeti fee=input-output különbség új útvonala. Új gazdasági protokollhoz saját header/coinbase commitment vagy más konszenzus-kötés, script csak tulajdonosi ellenőrzéshez.

**Elfogadási feltétel:** M01–M10 teljes golden vector egyezés; atom, root, receipt és undo; invalid block és fJustCheck változatlan tartós állapot; reorg és újraindítás egyezik tiszta replay-jel.

**Függőség:** KT01–KT09, KT11; AT00–AT02.

### BF02 — Időkezelés, egység és három készlet (P0)

**Cél és indok:** A sebességet nem szabad a pénzkészlet változtatásával összekeverni. A Bitcoin egyszerű felezési képlete és coinbase ellenőrzése nem támogatja a megújuló jutalékot és a feltételes lépcsőket.

**Ellenőrzött kapcsolódási pontok / technológia:** T01 KT02–KT03, KT08 és T02 AT01; Bitcoin Core GetBlockSubsidy, CAmount, consensus halving parameters. Új gazdasági óra és reserve state.

**Fejlesztendő:** Paraméteres SB=normál, SA=aktivitási, SR=megújuló készlet, SP=közösségi fedezet, SF=szabad/foglalt tulajdon. A számviteli invariáns Smax=SB+SA+SR+SP+SF; követelés és fedezet nem adódik kétszer. T01 összehasonlítási modell: 180 Mrd, 70/30 (alternatíva 80/20), 1 UCSN=10 atom, 126 M másodperc névleges felezés, 1,33-as aktivitási szorzó és 8 lépcső kutatási konfiguráció. Rögzített epochkeret; kumulatív különbségképzés, ellenőrzött int64/128 vagy pontos aritmetika; nincs float. 0,25% és 0,5% alatti tört atomi díjak: rounding/remnant finanszírozás döntési kapu, nem változtatás. Normál kifutás, M08 eltolódás, M09 egy maradó lépcső, M06 30 napos gyűjtés és újrabányászás, blokkhiány, korábbi ciklusarány megőrzése. MTP vagy más konszenzusidő, monotón kanonikus idő, 30/365 nap és határponti sorrend. A signed 32 bites height 10 BPS-nél kb. 6,8 év alatt elérné a felső határát; ha ilyen sűrű teljes blokkokat választunk, height, index, szerializáció, locktime, RPC, DAA és mining típusok 64 bites/megfelelő tartományának auditja kötelező. Tailstorm részblokkszám külön counter, nem block height.

> [A példa aktuális alapegysége · 0,00000001 UCSN](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8)

**Elfogadási feltétel:** Határérték-, hosszú idő-, epoch- és blokkszünet tesztek; nulla készleteltérés; pontos első/utolsó atom; azonos névleges kibocsátási görbe eltérő blokksebességnél a választott szabály szerint.

**Függőség:** KT02, KT03, KT05, KT08–KT09, KT15; AT01.

### BF03 — Gazdasági jogosultság és közösségi elszámolás (P1)

**Cél és indok:** Az egyenlő közösségi jutalom tömeges blokkonkénti jóváírása túlterhelheti a lineáris láncot is; a C++ validációra ugyanazok az UCSN-követelmények vonatkoznak, mint Kaspánál.

**Ellenőrzött kapcsolódási pontok / technológia:** KT04–KT09 teljes funkcionális alap, AT02; ritka lejárati index, kumulatív per-eligible reward index, exact median histogram; UTXO tulajdon és persistent EconomicId szétválasztása.

**Fejlesztendő:** 365 napos pontos be-/kimenő forgalom, M03 kizárási idő, M05 30 napos aktivitás minimumegyenleg nélkül, M04 önkéntes létfenntartási index. Aktiválás/deaktiválás és lejárat előtt checkpoint; globális N és J pontos; közösségi és bányászati jóváírás eltérő forgalmi kategória. Közvetlen payout oracle vs eltolt 30 nap vs kumulatív index; N=0, régi jogosulti maradvány, atom alatti követelés. A ledger sorrend és üzleti eseménysorrend összehangolása: különösen CTOR esetén a tx-hash szerinti lista nem szükségszerűen a szülő/gyermek tulajdonosi függőség szerinti végrehajtási sorrend. Határozzunk meg determinisztikus, konszenzus-elfogadott lineárisítást; azonos gazdasági időn belüli díj és jogosultsági hatás sorrendje nem függhet arrival-tól vagy worker-számtól. Állapot kulcsonkénti, nem egy globálisan fogyasztandó UTXO.

**Elfogadási feltétel:** M01–M06/M08 oracle-egyezés egy/millió ID, parent-child egy blokkban, több küldő azonos hash-rendezés, tömeges határ és reorg; nincs kettős kifizetés vagy vagyonelvonás.

**Függőség:** BF01–BF02; KT04–KT09.

### BF04 — Párhuzamos feldolgozás és kapacitásszabályozás (P2)

**Cél és indok:** A rövidebb blokkidő és nagyobb blokkméret két külön eszköz. Az adatbázis, konszenzussorrend, gazdasági indexek, aláírások és WAN terjedés közül a leglassabb korlátozza az end-to-end kapacitást.

**Ellenőrzött kapcsolódási pontok / technológia:** BTC CheckInputScripts/checkqueue és cached checks; BCHN script parallelism (-par limit removal in 26.1), ASERT/ABLA; Nexa adaptive size, CTOR. Calvin/Block-STM elvek, C++ worker pool vagy Rust referencia (S02,S07–S12,S17).

**Fejlesztendő:** Először upstream script/prevout parallel baseline. Külön validation/execution/commit: ellenőrzött read/write set, konfliktusgráf, rendezett állapotcommit, atomikus rollback. N/J/epoch/median/accumulator közös függőségek csak asszociatív szegmensekben aggregálhatók; per-ID konfliktus és határpont lehet soros. Mérjük a cs_main és DB flush lock idejét. Adaptív block-byte limit mellett konszenzuserőforrás: input/output, script, economic state writes, expiry queue, commitment hash, receipt/payout és szinkronköltség. Helyi policy nem helyettesíti a konszenzuslimitet. Rövid blokkidő esetén új DAA/target, stale rate és propagation; ABLA/ASERT eredeti 10 perces paraméterei nem másolhatók vakon. Ne vezessünk be Block-STM-et, ha egyszerű parallel checks + soros commit elég.

**Elfogadási feltétel:** 1/2/4/8/16/32 worker és 0–100% hot-state ütközés; gyökéregyezés oracle-lal, validált gazdasági TPS, CPU/RAM/lemez/WAN/stale/backlog; adaptív limit fel- és lefutása determinisztikus.

**Függőség:** BF01–BF03; KT10, KT16, AT03.

### BF05 — Terjesztés, hitelesített állapot, tárca és szinkron (P1/P2)

**Cél és indok:** A gyors blokkoknál a terjesztési idő és a történelmi adat újraellenőrizhetősége döntő; UTXO snapshot önmagában nem tartalmazza a gazdasági állapotot.

**Ellenőrzött kapcsolódási pontok / technológia:** BIP152 Compact Block Relay, BIP324 encrypted P2P, BTC AssumeUTXO/LevelDB és chainstate, BCHN Scalenet, Nexa compact/Xthin relay. KT11/KT13/KT14, S04–S05,S09,S13.

**Fejlesztendő:** Rögzített natív economic_root (vagy konszenzuskötött állapot) SB/SA/SR/SP/SF, ID, reference, időzítés, claim és expiry index kanonikus kódolással. Chainstate DB-vel közös commit vagy journal/undo, crash recovery; UTXO és economic snapshot azonos blokkhoz, hiteles root, ellenőrzött state chunks; 365 nap peremadat és rollback megőrzése. A BTC AssumeUTXO ismert snapshot-hash és háttérvalidáció, nem automatikus on-chain UTXO root vagy teljes trustless új snapshot; UCSN kiterjesztés kell. P2P compact relay, mempool sync és megfelelő wire-version/peer negotiation; BIP324 nem önmagában kompatibilis minden fork hálózatával. RPC státusz received/accepted/executed/confirmations és külön quorum/preview, elérhető/foglalt/éretlen/követelés; fee quote és 0,1 UCSN/JS string atom; díjmentes protokollpayout és önkéntes segélyezési igazolás KT14 szerint. Tranzakciós teljesítés nem központi indexből.

**Elfogadási feltétel:** Fresh/pruned/archive node és tiszta replay egyezése, restart/reorg határ, hibás snapshot elutasítása, compact relay WAN késleltetés, wallet fizetés/adomány és payout státusz.

**Függőség:** BF01–BF04; KT11–KT14.

### BF06 — Nexa – jelenlegi lineáris alap (P0/P2)

**Cél és indok:** Bitcoin Cash eredetű natív C++/UTXO fizetési alap, 120 s célblokkidővel, adaptív blokkmérettel, CTOR-ral és saját PoW-val. A Tailstorm nélküli baseline külön szükséges a fejlesztés előnyének méréséhez.

**Ellenőrzött kapcsolódási pontok / technológia:** Nexa official spec (S13–S17): NexaPOW elliptikus görbe művelet + SHA256; adaptív median-window blocksize, tx hash szerinti CTOR, group tokenization, tranzakció- és script primitivek, release 2.2.0.1. A teljes GitLab source tree nem volt kinyerhető.

**Fejlesztendő:** Nexa saját UTXO és azonosító-szerkezetét, coinbase/amount/max money/fee, adaptive size és DAA hívási gráfját rögzítsük tag alapján. BF01–BF05 M01–M10 adapter, natív UCSN coin, ne group tokenként adjuk ki, ne kelljen Ralph/EVM vagy más VM. Proof of Work algoritmus és bányászpool kompatibilitás külön vizsgálat; NexaPOW nem BTC SHA256d, nem alkalmas közvetlen Namecoin AuxPoW átvételre. A tokenizáció és script templates nem szükségesek a gazdasági motorhoz; csak tulajdonosi/foglalási funkció, ha előny igazolt. Meglévő 120 s blokkok, adaptív méret és mért TPS a kontroll.

**Elfogadási feltétel:** Változatlan release reprodukció Tailstorm inaktív konfigurációval, natív gazdasági oracle, kapacitás és erőforrásprofil; azonos protokollállapot a későbbi BF07 összevetéshez.

**Függőség:** BF00–BF05; AT00–AT04.

### BF07 — Nexa Tailstorm – kétlépcsős PoW-főkönyv (P2)

**Cél és indok:** A több szülős subblock DAG (grove) előzetes, számítási munkával alátámasztott inclusion jelzést ad, a lineáris summary chain marad a tartós főkönyv. Az UCSN szempontjából fontos a gyors fizetési státusz és az egyszerűbb végleges gazdasági állapot együttese.

**Ellenőrzött kapcsolódási pontok / technológia:** S18–S22: k=120, ~1 s subblock, 120 s summary, final subblock saját PoW és k−1 hivatkozott proof, uncles, átmeneti memória-only grove, két szintű reorg, minerData v1/v2, get_dag és k*100 kB minimum summary cap (k=120 → 12 MB). 2026-11-23-i kiadás és novemberi hírlevél szerint HF2 gated; éles működés nem igazolt. Az eredeti 2023-as Tailstorm cikk fa-alapú jutalom-diszkontálását Nexa nem alkalmazza, ezért a paper eredményei nem vihetők át automatikusan.

**Fejlesztendő:** A: summary-only economic commitment. Subblock validáció csak előzetes receipt/preview, nem végleges T/J/N/claim és nem garantált fedezet. A summary tényleges elfogadott tx-k egyenként egyszer kerülnek M01–M05-be, eldobott/ütköző részblokk tx nem. A summary blokk kanonikus sorrendje és gazdasági idő, 30/365 határesemény pontosítása. Ha szükséges a subblock-szintű gazdasági jogosultságszerzés, B: summary-ban kriptográfiailag kötött, reprodukálható elfogadott eseményidő/sorrend és jutalom proof/receipt; nem támaszkodhatunk memóriából már eldobott grove-adatra. Ha A nem őrzi az elfogadott M06/M08 időarányosságot, B vagy új gazdasági jóváhagyás szükséges. Egyetlen SB/SA/SR keret per epoch; az összegző blokk és subblock proofok díjazása a rendelkezésre álló keretből, nem k+1 teljes jutalom. Uncles és discarded work besorolása, reward maturity és arány a pontos implementáció alapján; külön megőrzött consensus reward-event ID. Fedezetfoglalás csak hitelesített állapotváltással (native reserve/settle opcionális), subblock confirmation probabilisztikus. Rögzítsük fork choice és DAG regeneration függőségeit, reorg/restart esetén preview invalidation és canonical rollback; baseline-hoz képest több k, összegző blokkidő és summary/subblock méret, nem változtatjuk előre a 120/120 s paramétert. HF2 egyéb script/sigcheck változásai nem automatikus UCSN-elfogadás; új gazdasági erőforráslimitek.

**Elfogadási feltétel:** HF2 regtest/stormtest build; A/B egyezés oracle-lal, 0/1/120 subblock, competing grove és summary reorg, uncle és duplikált proof, parent-child, eldobott tx, epochhatár, új node summary history-only replay; p95/p99 preview, summary settlement és risk threshold külön; node RSS és stale/propagation/accepted TPS. Nincs garantált 1 mp-es véglegesség.

**Függőség:** BF06, BF02–BF05; KT08–KT12; AT01–AT04.

### BF08 — Bitcoin Cash Node – ABLA és ASERT (P0/P2)

**Cél és indok:** Az aktív blokkméret-szabályozás és gyorsabban alkalmazkodó DAA egyszerűbb Bitcoin-alapú kapacitásfejlesztést ad a DAG nélkül.

**Ellenőrzött kapcsolódási pontok / technológia:** S06–S10: BCHN 27.0.0, ABLA aktiválás 2024-05-15; commit 286ca4e… a release notes-ban; src/chainparams.cpp ASERT anchor és abla::Config; 32 MB default, Scalenet 256 MB, 600 s target; ASERT aserti3-2d egészszámos megközelítés, 172800 s mainnet half-life. A Scalenet konfiguráció nem igazolt TPS-benchmark.

**Fejlesztendő:** BCHN mint közvetlen forkjelölt: pin aktuális stabil tag, BF01–BF05 native adapter; ABLA állapotot gazdasági byte/cost limit mellett megőrizni, state update és undo. ASERT paraméter és genesis anchor új lánchoz; 600/150/60/30/15 s kísérleti target külön, új retarget half-life és propagation/stale/reorg mérés. A több állapotművelet számítási költségét ne csak a tx byte limit vezérelje. Meglévő CashTokens és fejlett Script nem alapkövetelmény, ne az UCSN natív készlet helyett használjuk. Az ABLA és ASERT portolása Namecoin/Bitcoin Core-ba külön patch és teszt; egy közös C++ ős nem teszi az API-kat automatikusan kompatibilissé. BIP152 és alternatív relay útvonalak, Scalenet-szerű stresszteszt, fee/levy megkülönböztetés. Szabványos nyelvfüggetlen golden vectors az új fork aktiválási magasságától függetlenül.

**Elfogadási feltétel:** ASERT known vectors és hash-rate step/ pause, ABLA fill/empty/ reorg; valódi accepted economic TPS 32/64/128/256MB terhelési lépcsőn és külön blokkidőknél, méret nem előre elfogadott limit. Node erőforrás és decentralizációs költségprofil.

**Függőség:** BF00–BF05.

### BF09 — Namecoin – AuxPoW közös bányászat (P0/P2)

**Cél és indok:** A BTC SHA256d bányászok meglévő erőforrását bevonhatja a gyermeklánc biztosításába, miközben az UCSN saját állapotot és fizetőeszközt használ. Nem automatikus BTC hash-rate, nem Bitcoin-eszközhíd.

**Ellenőrzött kapcsolódási pontok / technológia:** S23–S24 Namecoin Core (MIT), src/auxpow.cpp CAuxPow::check: chain ID, parent coinbase Merkle bizonyíték, child chain Merkle branch. Namecoin FAQ: merge-mined sidechain; az aux proof a gyermek targetnek megfelelő parent munkát igazolja, nem követeli meg, hogy minden parent share BTC mainnet blokk legyen.

**Fejlesztendő:** A: Namecoin Core közvetlen fork, name-registry konszenzusrész eltávolításának függőségi auditja, BF01–BF05 UCSN motor. B: BCHN/Bitcoin Core + AuxPoW patch; egyedi chain ID, native/aux header és target validation, chainwork és reorg, merkle commitment, getauxblock/createauxblock/submitauxblock (aktuális tagban ellenőrzendő), mining template/pool/Stratum adapter és tesztvektor. C: tiszta natív SHA256d baseline aux nélkül. Rövidebb gyermek blokkidő és BTC mining job-frissítés/parent share találati ütem, stale/race, pool overhead és bányász részvétel modellezése; a poolnak gyakrabban új gyermek commitmentet kell számolnia, BTC blokkidő nem az UCSN blokkidejének alsó korlátja. Ne tervezzünk egy algoritmus vagy parent share többszörös UCSN-kibocsátásával. A Namecoin névregiszter nem gazdasági tárcaazonosító vagy személyhitelesítés; nincs kötelező névregisztráció.

**Elfogadási feltétel:** Ismert AuxPoW proof, helytelen chain ID/commitment/target elutasítása, natív vs aux chainwork és reorg; 600/60/15 s gyermek target és valós pool protokoll labor, tényleges résztvevő hash-rate forgatókönyv. A BTC security öröklése nem automatikus.

**Függőség:** BF00–BF05, BF08 opcionálisan / optionally; KT15, AT04.

### BF10 — DigiByte – többalgoritmusos PoW (P2/P3)

**Cél és indok:** Öt bányászati algoritmus eltérő hardvereket és külön nehézséget enged egy lineáris láncon. A 15 s célblokkidő gyorsabb lineáris kontroll, nem 5 párhuzamos főkönyv.

**Ellenőrzött kapcsolódási pontok / technológia:** S25–S26: DigiByte-Core/digibyte (MIT; régi repó archivált). SHA256d, Scrypt, Skein, Qubit, Odocrypt, ~20% célrészarány/algo, összesen 15 s (75 s/algo), MultiShield/DigiShield, eltérő reward reduction. Jelenlegi repó README 8.26.2 release és 9.26.0 development címkével.

**Fejlesztendő:** Pin stabil tag, map chainparams, pow, algo header encoding, difficulty, normalized chainwork, mining and subsidy; a pontos master pow.cpp lekérés sikertelen, tag audit kötelező. A: 15 s egységes PoW BCHN/Core baseline; B: eredeti DGB multi-algo baseline; C: UCSN multi-algo saját 3 reserve és epoch, teljes J miner hányad nem ötszörözhető, jutalom a kiválasztott elfogadott blokkért. Hash-algoritmusonként target és work normalizáció, részarány eltérése, egyik algoritmus kiesése, új hardver/pool, reorg. Nem kombináljuk előre AuxPoW-val; SHA256d ág aux-kompatibilitása önálló konszenzusprojekt. DGB saját 1% havi jutalomcsökkentés helyett UCSN felezés. A bányászati diverzitás és energia-/hash költség M10 input, nem automatikus decentralizációs garancia.

**Elfogadási feltétel:** 1 vs 5 algoritmus kontroll, per-algo target/chainwork egyezés, leállás és visszatérés, epochkészlet, 15 s valós WAN TPS/stale, költség; csak igazolt előnynél teljes alap vagy modul.

**Függőség:** BF00–BF05; KT15–KT16, AT04.

### BF11 — Litecoin – Scrypt és extension block (P3)

**Cél és indok:** 150 s lineáris blokkidő, Scrypt és Bitcoin-eredetű tulajdonosi infrastruktúra hasznos kontroll, de az MWEB confidential amount és extension state az M02–M05 számára plusz fejlesztést igényel.

**Ellenőrzött kapcsolódási pontok / technológia:** S27–S29: Litecoin Core src/chainparams.cpp 2.5*60 target, 3.5 nap retarget window, Taproot/MWEB aktiválási paraméterek; src/mweb/mweb_node.cpp HogEx pegin/pegout/fee/supply accounting és undo, 0.21.5.5 konszenzus-hardening dokumentált. MIT upstream.

**Fejlesztendő:** 150 s single-PoW kontroll, Scrypt mining és wallet/relay. MWEB alapértelmezésben nem szükséges és az UCSN devnetben csak explicit új genesis rules alapján, teljes függőségi audit után hagyható ki; confidential amount/history és cut-through nem biztosít automatikus egyéni M01/M02/M05 elszámolást. A HogEx atomi base/extension state ellenőrzéséből, fee/supply egyeztetéséből és rollbackből tanulhatunk, de saját economic state commitmentet használunk. Ha extension layer később indokolt, egyéni gazdasági események ellenőrizhető megőrzése és díj/jogosultság/fedezet összhangja szükséges; nem átvett MWEB protokoll. Scrypt nem SHA256d AuxPoW-kompatibilis közvetlenül.

**Elfogadási feltétel:** 150s baseline versus equivalent Core/BCHN, MWEB függőségtérkép, nincs megkerülhető gazdasági állapot; saját fork előnye igazolt vagy csak referencia.

**Függőség:** BF00–BF05; KT11, KT15.

### BF12 — eCash – előkonszenzus és fizetési státusz (P3)

**Cél és indok:** Az Avalanche előkonszenzus tranzakciókról egyeztet a blokk előtt, gyors kereskedelmi visszajelzést biztosíthat. A stake-proof szavazási réteg és staking reward nem vehető át változatlanul.

**Ellenőrzött kapcsolódási pontok / technológia:** S30–S33: Bitcoin ABC MIT, 0.32.0 kiadás, 2025-11-15 activation, Avalanche roadmap és FAQ: 100M XEC stake proof, 2016 blokk maturity, stake-weighted voting/reward. ~3 s a projekt közlése szerinti finalization; 600 s PoW blokkcadence nem nő automatikusan. FAQ különbséget tesz PoW blokktermelés és stake-weighted finalization között.

**Fejlesztendő:** Reprodukáljuk az eredeti stake/quorum pre/post-consensus kontrollt izolált környezetben; taghez kötött processor, proof, voting, mining policy és reward call graph, forrásletöltés akadálya miatt külön BF00 feladat. UCSN A: csak PoW és BF01–BF05; B: proof-backed subblock vagy natív reserve/settle; C: új előkonszenzus hitelesítői jogosultság és quorum csak külön filozófiai/konszenzus kutatás után (nem stake proof 1:1 csere). Az előkonszenzushoz kapcsolt mempool prioritás, visszajelzés és üzenetfolyam tanulságai hasznosíthatók. Közösségi jutalék és aktivitás csak jóváhagyott kanonikus gazdasági eseményben, nem minden szavazatnál. Nincs kötelező stake vagy automatikus stake-reward. Bizalmi/quorum feltételek hiányában status visszaesik, nem garantált véglegesség. Visszaváltás, fiat/hidak a jelen kutatáson kívül.

**Elfogadási feltétel:** Eredeti voting és mined commit külön benchmark, státusz/quorum függőség, saját A/B/C oracle-egyezés és erőforrás; C nem mehet tovább tagsági és biztonsági specifikáció nélkül.

**Függőség:** BF00–BF05; KT12, KT15; AT04.

### BF13 — BSV és Teranode – licenc (KIZÁRÁSI KAPU / EXCLUSION GATE)

**Cél és indok:** A jelenlegi BSV és Teranode licencek a kódot és származékait a BSV blokkláncra korlátozzák. A gyors feldolgozás nem írhatja felül az önálló UCSN licencjogait.

**Ellenőrzött kapcsolódási pontok / technológia:** S34–S35 Open BSV License Version 5 és Teranode licensing conditions. Algoritmikus, nyilvános architekturális ötletek önálló megvalósítása külön jogi/forrásproveniencia kérdés.

**Fejlesztendő:** Jelenlegi kód ne kerüljön UCSN repóba, buildbe vagy származékba. Csak általánosan ismert párhuzamos pipeline, UTXO shard/cache, queue és microservice/DB separation koncepciót vizsgáljuk független licencű forrásból (KT10/AT03), nem konkrét Teranode kódátvételt. Esetleges régebbi MIT-licencű forrás pontos verziója és szerzői jogi folytonossága külön, előzetes ellenőrzés, nem automatikus engedély. A vendor közölt throughput nem UCSN benchmark.

**Elfogadási feltétel:** Licencleltár: nincs tiltott származék; BSV/Teranode jelenleg kizárt teljes kódalap. Külön engedély vagy jogilag igazolt más forrás esetén csak új döntéssel.

**Függőség:** BF00, AT04.

### BF14 — Normalizált benchmark és hálózatfenntartás (P2/P3)

**Cél és indok:** A blokkidő, a részblokk befogadás, az elfogadott teljesítés, a véglegesítési kockázat és a valós TPS külön mérőszám. A 10 BPS nem 10 TPS, a projekt által közölt maximum nem mért UCSN.

**Ellenőrzött kapcsolódási pontok / technológia:** T01 KT16, T02 AT03/AT04, natív regtest, devnet, loadgen; azonos M01–M10 oracle és SIM-013 eseménysor.

**Fejlesztendő:** Azonos hardver, CPU core, RAM/SSD, build flags, WAN késleltetés/loss/bandwidth; 1,3,10 node és többgépes WAN külön; 100/1k/10k/50k offered economic TPS telítődésig, 10^3/10^5/10^6 aktív ID, hot-wallet, több output és díjtípus, 30/365 határ, jutalom és blokkhiány. Minden jelölt: upstream, natív egyszálú, teljes motor, optimalizált executor; mérjük submitted/accepted/settled TPS, p50/95/99 receive/preview/order/execute/spendability/risk threshold, bytes/tx, CPU/RSS/disk write amp, sync, reorg/stale és payout backlog. Nyers költségmodell: 250 B × 10k TPS × 86400 = 216 GB/nap, nem tényleges láncméret. 32 MB/600s/250B≈213 TPS; 32 MB/15s≈8533 TPS; elméleti byte ceiling overhead nélkül, nem konfigurációs javaslat. Tailstorm summary limitet osztjuk a summary idővel, nem a teljes summary maxot minden 1 s subblockra. M10: megújuló J, miner share 50/50 vagy 33/67, growth nélkül 100% miner; tényleges node/miner költség és részvétel, üres ciklus, külön U modell. A gazdasági visszaélési faktort nem modellezzük; konszenzus és számvitel technikai helyessége kötelező.

**Elfogadási feltétel:** Reprodukálható CSV/JSON, commit/seed/hardver/tartam, azonos workload és állapotgyökér, külön security/finality feltétel; nincs előre elfogadott TPS- vagy költséghatár. M10 szükséges, nem elégséges feltétel.

**Függőség:** BF00–BF13; KT16, AT03–AT04.

### BF15 — Kompatibilitási és kiválasztási kapu (P3)

**Cél és indok:** A Bitcoin-forkok közös őse nem teszi a konszenzusmodulokat csereszabatossá. Csak mérhetően megfelelő, önállóan működő UCSN-alap választható.

**Ellenőrzött kapcsolódási pontok / technológia:** AT04 mandatory gates, KT01–KT16 and BF00–BF14; közös native economic engine, moduláris adapter, dokumentált interface.

**Fejlesztendő:** Prioritásjavaslat: B1 stabil Nexa, B2 HF2 Tailstorm kísérleti, B3 BCHN+natív motor, B4 Namecoin vagy BCHN+AuxPoW/ASERT/ABLA (csak külön B3/B4 kompatibilitási mérés után). Bitcoin Core referencia és DigiByte 15 s multi-algo kontroll. Litecoin/eCash feltételes technológiai referencia; BSV licence kizáró kapu. T01 Kaspa és T02 Nervos/Alephium/Conflux összevetés ugyanazon benchmarkon. G1 független node-validáció és natív érték, G2 M01–M10 invariáns és filozófia, G3 konszenzusidő, commit és reorg, G4 valódi throughput/költség, G5 license/build/maintenance, G6 finality/PoW/aux/quorum önálló modellje. Nincs előre súlyozott összpontszám; kritikus kapu bukását magas TPS nem kompenzálja. A kiválasztott technológia protokollspecifikációja és éles fejlesztése külön jóváhagyás.

**Elfogadási feltétel:** Közös értékelési jegyzőkönyv, bizonyíték vagy BLOCKED státusz minden kapura; sem Kaspa, sem Nexa, sem BTC-fork nincs véglegesen kiválasztva.

**Függőség:** BF00–BF14; T01/T02.

## 4. A gazdasági motor lefedettsége és döntési kapuk

| M követelmény | Közös fejlesztés | Platformfüggő |
|---|---|---|
| M01 – jutalék és fizetés | BF01–BF03 | BF06–BF12 fee/coinbase/event order |
| M02/M03/M05 – gördülő referencia, kizárás, aktivitás | BF03, BF05 | BF07 summary időrend, BF08 CTOR, BF11 MWEB |
| M04 – létfenntartási index | BF03 | BF04 executor, BF07 summary boundary |
| M06 – megújuló bányászható készlet | BF02–BF03 | BF07–BF12 reward adapters |
| M07–M09 – két eredeti készlet és ciklusátmenet | BF02 | BF07–BF12 epoch/reward/PoW |
| M10 – fenntarthatóság | BF14 | BF09 pool részvétel, BF10 algo, BF12 quorum |
| Minden M, állapot és replay | BF01–BF05 | BF06–BF12 platform adapter |

A 180 Mrd / 0,1 UCSN / 70–30% kutatási referencia minden összehasonlításban egységes. Nem állítjuk, hogy a készlet végleges, és nem azonos névleges blokkjutalmat kényszerítünk a jelöltekre. Névleges 126 M másodperces felezési periódusnál a 600 s BTC/BCHN/Namecoin/eCash 210 000; 150 s Litecoin 840 000; 120 s Nexa summary 1 050 000; 15 s DigiByte 8 400 000; 10 BPS Kaspa 1 260 000 000 elméleti blokkot jelent. Tailstorm ~1 s subblockok száma nem a felezési blokkcount. Ezek névleges arányosítások, nem konszenzusparaméter-választások. A normál/aktivitási hosszú ciklust és a megújuló 30 napot külön kezeljük.

Nyitott: T01 D1–D7 (gazdasági ID, exact fee/atom, U, clock, payout, consensus root, segélyezés és fizetési státusz) változatlan; Tailstorm subblock gazdasági jelentése, összegző blokk gazdasági ideje és proof-jutalmazása; ABLA/ASERT rövidebb target és economic mass; AuxPoW és gyors gyermekblokkok tényleges pool-költsége; C++/Rust referencia nyelvi egyezése; 64 bites height szükségessége nagy blokksebességnél. A megújuló készletből származó bányászati bevétel nem garantál elegendő bányászatot.

## 5. Javasolt fejlesztésindítási sorrend és összehasonlítás

| Fázis | Munka | Továbbhaladási feltétel |
|---|---|---|
| F0 | BF00: BTC, BCHN, Namecoin, stabil Nexa és HF2 regtest forrástérkép; DGB/LTC/ABC dokumentációs kontroll; licencszűrés | Reprodukálható pinned build, MIT/függőség és eredeti hálózat teszt; HF2 státusz frissítése |
| F1 | BF01–BF03: natív C++ gazdasági core + független oracle, közös eseményséma | M01–M10 invariáns, atom, idő, reorg; golden vectors egyezése |
| F2 | B1 Nexa baseline és B3 BCHN, BF05 állapot, wallet, sync; B2 Tailstorm adapter külön | Validált native állapot, új node, summary és grove státusz, nincs kétszeres jutalom |
| F3 | BF04/BF14 párhuzamosítás, adaptív kapacitás, B4 AuxPoW és DGB kontroll | Mérhető accepted TPS, p95/p99, erőforrás és biztonsági modell; gazdasági oracle egyezése |
| F4 | KT/AT/BF kötelező kapuk alapján T01, T02, T03 közös mérési eredmény | Jóváhagyott technológiai döntés; csak utána végleges protokollspecifikáció |

A B1/B2/B3/B4 négy külön kísérleti ág, nem négy egyidejű fejlesztési kötelezettség. Elsőként a változatlan Nexa és BCHN baseline, HF2 teszthálózati reprodukció és AuxPoW forrás/kompatibilitási kapu; a legegyszerűbb működő M01–M10 referencia után bővíteni. A teljes állapotmotor és közös oracle a későbbi választástól függetlenül értékes. Nem kombinálunk egyszerre Tailstorm + AuxPoW + MultiAlgo + Avalanche konszenzust.

## 6. Összevetés az eredeti filozófiai tanulmánnyal

| Fejezet | Besorolás | Kapcsolat |
|---|---|---|
| I/1–2, V szuverenitás, szabadság | Megőrzés | Új önálló genesis, saját kulcs, nincs központi bank/engedélyező, nincs örökölt tulajdon |
| I/3–4 egyenlőség és ellenőrizhető bizalom | Megőrzés/egyeztetendő | Független teljes node, stake kiváltság nincs automatikusan; eCash feltételes |
| I/7 átláthatóság és magánélet | Kiegészítés/egyeztetendő | Hitelesített gazdasági ID, proof és root; MWEB/confidential state külön kutatás |
| II/8–9 önálló és véges értékegység | Megőrzés | UCSN natív coin, három reserve, nincs örökölt token, nincs k új teljes jutalom |
| II/10 fenntartás és későbbi hitelesítők | Egyeztetendő | AuxPoW/multi-algo/PoW és M06 megújuló díjkészlet jelöltek, a külön U és későbbi hitelesítői út nyitott |
| II/11 szabad megtakarítás | Megőrzés | Nincs minimumegyenleg vagy inaktivitási vagyonelvonás |
| II/12–13 jutalék és önkéntes többlet | Megőrzés | Natív sender-paid M01, nincs többlet közösségi privilégium |
| III/14–15 puffer, gazdasági aktivitás | Egyeztetendő | M06 megújuló miner/community és 30 napos ciklus kutatási irány, nem automatikus filozófiai módosítás |
| III/16–17 egyenlő, díjmentes közösségi részesedés | Megőrzés | Summary/kumulatív elszámolás csak oracle-egyezés mellett |
| IV decentralizált segítségnyújtás | Kiegészítés | Nyilvánosan ellenőrizhető adományút, önkéntes credential, személyes adatok védelme |

## 7. Bizonyítéki szint és korlátok

A kutatás elsődleges forrásokat használt: konkrét Bitcoin Core, Namecoin, BCHN chainparams, Litecoin chainparams/MWEB kódrészletek, eredeti dokumentáció, release notes, protokollspecifikáció, projekt FAQ és az eredeti Tailstorm publikáció absztraktja. A Nexa GitLab licencmetaadat és repóoldal elérhető, a release fájl tartalma és teljes source tree nem; több BCHN, Namecoin, DGB, ABC forrásfájl lekérése is sikertelen volt. Ezért az itt megnevezett adapterek és pontos integrációs helyek egy része BF00 során ellenőrizendő. Forráskódot nem klónoztunk, buildet, kísérleti hálózatot, szimulációt vagy benchmarkot nem futtattunk. Publikált kapacitás és névleges idő nem mért UCSN érték. Az adatok 2026-12-08-i forrásállapotot tükröznek; későbbi kiadás és licencek újraellenőrizendők. A BF azonosítók, prioritások, kísérleti változatok és idő/terhelés-paraméterek tervezési javaslatok. Semmi nem módosítja az eredeti tanulmányokat és nem jelent végleges technológiai döntést.

## 8. Források

Megtekintés 2026-12-08, dokumentációs, forráskód- vagy absztraktszinten; S14 csak licencmetaadat. A taghez rögzített teljes forrás-, licenc- és függőségi audit BF00 feladata.

- S01 — [Bitcoin Core MIT licenc](https://github.com/bitcoin/bitcoin/blob/master/COPYING)
- S02 — [Bitcoin Core validációs forrás](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
- S03 — [Bitcoin Core validációs deklarációk](https://github.com/bitcoin/bitcoin/blob/master/src/validation.h)
- S04 — [Bitcoin Core AssumeUTXO tervezés](https://github.com/bitcoin/bitcoin/blob/master/doc/design/assumeutxo.md)
- S05 — [Végleges Bitcoin BIP-ek, köztük 152 és 324](https://bips.dev/status/final/)
- S06 — [Bitcoin Cash Node hivatalos dokumentáció és licenc](https://docs.bitcoincashnode.org/)
- S07 — [BCHN 27.0.0 ABLA implementáció](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-27.0.0/)
- S08 — [BCHN chainparams és ABLA konfiguráció](https://github.com/bitcoin-cash-node/bitcoin-cash-node/blob/master/src/chainparams.cpp)
- S09 — [BCHN teszthálózatok, Scalenet](https://docs.bitcoincashnode.org/doc/test-networks/)
- S10 — [BCH ASERT protokollspecifikáció](https://documentation.cash/protocol/blockchain/proof-of-work/difficulty-adjustment-algorithm.html)
- S11 — [BCHN 26.1.0 párhuzamos ellenőrzés release notes](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-26.1.0/)
- S12 — [BCHN 27.1.0 ABLA aktiválás és implementáció](https://docs.bitcoincashnode.org/doc/release-notes/release-notes-27.1.0/)
- S13 — [Nexa hivatalos forrásrepó](https://gitlab.com/nexa/nexa)
- S14 — [Nexa COPYING (licencmetaadat, fájltartalom nem elérhető)](https://gitlab.com/nexa/nexa/-/blob/dev/COPYING)
- S15 — [Nexa PoW és kétperces célidő](https://nexa.gitlab.io/specification/mining/proof-of-work/)
- S16 — [Nexa adaptív blokkméret](https://nexa.gitlab.io/specification/blocks/adaptive-blocksize/)
- S17 — [Nexa kanonikus tranzakciós sorrend](https://spec.nexa.org/blocks/transaction-ordering/)
- S18 — [Nexa Tailstorm részletes protokollspecifikáció](https://spec.nexa.org/blocks/tailstorm/)
- S19 — [Nexa HF2 protokollváltozások](https://spec.nexa.org/upgrades/hard-fork-2/)
- S20 — [Nexa 2.2.0.1 kiadás, 2026-11-23 (HF2 inaktív)](https://forum.nexa.org/t/nexa-full-node-2-2-0-1-network-layer-reinforced/1788)
- S21 — [Nexa 2026. novemberi hírlevél, HF2 még gated](https://forum.nexa.org/t/nexa-monthly-newsletter-november-2026-the-full-stack/1795)
- S22 — [Tailstorm eredeti tanulmány absztrakt, Keller és mtsai 2023](https://arxiv.org/abs/2306.12206)
- S23 — [Namecoin Core forrás és MIT licenc](https://github.com/namecoin/namecoin-core)
- S24 — [Namecoin CAuxPow::check forrás](https://github.com/namecoin/namecoin-core/blob/master/src/auxpow.cpp)
- S25 — [Aktuális DigiByte Core repó és paraméterek](https://github.com/DigiByte-Core/digibyte)
- S26 — [Archivált DigiByte repó és áthelyezési közlemény](https://github.com/digibyte/digibyte)
- S27 — [Litecoin Core forrásrepó](https://github.com/litecoin-project/litecoin)
- S28 — [Litecoin chainparams](https://github.com/litecoin-project/litecoin/blob/master/src/chainparams.cpp)
- S29 — [Litecoin MWEB node validáció és elszámolás](https://github.com/litecoin-project/litecoin/blob/master/src/mweb/mweb_node.cpp)
- S30 — [Bitcoin ABC release forrástükör és MIT licenc](https://github.com/Bitcoin-ABC/bitcoin-abc)
- S31 — [Bitcoin ABC 0.32.0 aktiválási kiadás](https://www.bitcoinabc.org/doc/release-notes/release-notes-0.32.0.html)
- S32 — [eCash Avalanche roadmap](https://avalanche.cash/)
- S33 — [eCash Avalanche FAQ, stake-proof quorum és jutalom](https://e.cash/blog/avalanche-faq)
- S34 — [Open BSV License 5](https://github.com/bitcoin-sv/bitcoin-sv/blob/master/LICENSE)
- S35 — [Teranode BSV-hálózatra korlátozott licenc](https://bsv-blockchain.github.io/teranode/references/licenseInformation/)
- S36 — [Namecoin FAQ, merge-mined és pegged sidechain különbsége](https://www.namecoin.org/docs/faq/)
- S37 — [Litecoin 0.21.5.5 MWEB konszenzus hardening](https://github.com/litecoin-project/litecoin/blob/master/doc/litecoin-release-notes/release-notes-0.21.5.5.md)
- S38 — [Nexa Tailstorm hardening előrehaladás, 2026-10-13](https://forum.nexa.org/t/tailstorm-hardening-the-protocol/1763)
- S39 — [eCash aktiválási közlemény, 2025-11-15](https://e.cash/blog/recap-nov-2025)
