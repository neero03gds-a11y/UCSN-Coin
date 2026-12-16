# Q19 · Két bányász közös v2-munkán / Two miners sharing a v2 job

2026-12-16 · R2-P9 v2 · [Q17 célérték](Q17_RESTART.md#v2) · [English](#english)

A próba három blokkot épít a meglévő közvetlen SHA-256d munkabizonyítékkal. A pool a v2-től kapott munkafeladatot adja ki két bányásznak. Az első a páros, a második a páratlan nonce-okat keresi. Mindkét bányász az eredeti blokkfejlécet hash-eli. A pool ugyanezt a hash-t a blokknál könnyebb célértékkel is ellenőrzi. A próbában ez a blokkcél 16-szorosa, legfeljebb a 256 bites maximum. A blokkot a meglévő v2-ellenőrzés fogadja el.

A pool SQLite-ban tárolja a kiadott fejlécet és a hozzá tartozó két célértéket. A feladatazonosító a fejléc SHA-256 lenyomata. Egy feladat és egy nonce együtt pontosan egy jóváírható részteljesítményt azonosít. Az első blokkértékű találat kiválasztása és a részteljesítmény rögzítése egy tranzakció. A kiválasztott bizonyíték újraindítás után ismét elküldhető. Másik érvényes nonce ugyanahhoz a blokkjelölthöz további munkaként beszámítható. A két bányász beadási sorrendjét a próba szabályozza, így mindketten adnak be első blokkértékű találatot.

| Feladat | 1. bányász elfogadott munkái | 2. bányász elfogadott munkái | Alap-blokkjutalom |
|---|---:|---:|---:|
| 1. | 2 | 1 | 50 UCSN |
| 2., a késői beadásokkal együtt | 2 | 3 | 50 UCSN |
| 3., megváltozott célértékkel | 2 | 1 | 50 UCSN |
| Összesen | 6 | 5 | 150 UCSN |

A folyamatos kontroll mellett a második blokk után kiléptünk a poolból és a v2 futtatóból. A következő folyamat ugyanazokat az adatbázisokat nyitotta meg. Az újraindítás előtt és után is újra beadtuk a második feladat egyik részteljesítményét és nyertes bizonyítékát. A pool mindkettőt ismétlésként azonosította. Két eddig be nem adott régi nonce érvényes volt: egy szokásos részteljesítmény és a másik bányász blokkértékű találata ugyanarra a jelöltre. Mindkettő egy munkát ért. A csak az új, könnyebb küszöböt teljesítő régi nonce elutasítást kapott. Az eredeti blokk újbóli kézbesítése ismétlésnek minősült mindhárom szavazónál.

A teszt feladatazonosító, nonce és bányász szerint összeveti az összes tartós bejegyzést a keresési tartományok találataival. Ellenőrzi a három blokkjutalmat, a pool termelői címének záróegyenlegét az aktivitási jóváírásokkal együtt, valamint a három replika és a két naplóból felépített negyedik csomópont egyezését. A kontroll és az újraindított futás minden lezárási bejegyzése bájtra egyezett. Külön párhuzamos próba két külön blokkszintű nonce és mindkettő ismétlése esetén is két jóváírást és egyetlen kiválasztott bizonyítékot adott.

**[Q19-döntés](../../docs/prototype/QUESTIONS.md#q19) · 2026-12-16.** A v2 az elfogadott blokk jutalmát egyszer írja jóvá a termelő címére. A pool maga választja meg, hogyan osztja fel ezt a jutalmat a bányászai között. Egy poolon belül azonos elszámolási feltételek mellett egyenlő igazolt munkáért egyenlő díjazás jár. A táblázatban szereplő 6 és 5 bejegyzés a részteljesítmények darabszáma. A célváltás miatt a munkamennyiség összevetéséhez minden bejegyzésnél a kiadáskor érvényes részteljesítmény-célértéket kell figyelembe venni.

<a id="nyugta"></a>
### Elveszett nyugta és újracsatlakozás célváltás után

Két bányász helyi TCP-kapcsolaton kérte le a v2 munkafeladatát, és ezen adta be a találatait. A pool előbb SQLite-tranzakcióban rögzítette a találatot. A próba eltette az elkészült válasz bájtjait összehasonlításhoz, majd a nyugta elküldése előtt lezárta a kapcsolatot. A bányász üres választ kapott. A Q17 célváltása és az új feladat kiadása után a bányász új kapcsolaton kétszer beadta az eredeti feladatazonosítót és nonce-ot.

Mind a nyolc futásban mindkét ismétlés bájtra az eredeti nyugtát adta vissza. A nyugta tartalmazza a bányászt, a feladatot, a nonce-ot, a feladat eredeti blokk- és részmunka-célértékét, az elszámolt munkát és azt, hogy a pool ezt a bizonyítékot választotta-e a blokkhoz. Az ismétlések után az eredeti feladat bejegyzéseinek száma és munkasúlya változatlan volt. Mindkét bányász szerepelt az elveszett nyugta címzettjeként. Külön próbáltuk a rendes részteljesítmény és a blokkhoz kiválasztott találat nyugtáját. Mind a négy esetet folyamatos poolfolyamattal és újraindított TCP-kiszolgálóval is lefuttattuk. A párosított futások utolsó v2-lezárása egyezett.

| Eredeti részmunka-célérték | Különálló találatok | Egy találat súlya | Összes igazolt munka |
|---|---:|---:|---:|
| 2²⁴⁷ − 1 | 1 | 512 | 512 |
| 2²⁴⁸ − 1 | 2 | 256 | 512 |

A munkaegység a küszöb eléréséhez várható hash-próbálkozások számát fejezi ki. Egy `S` célértékű részteljesítmény súlya pontosan `2^256 / (S + 1)`, mivel a küszöbbel egyenlő hash is érvényes. A pool ezt törtként összegzi a kiadáskor rögzített célértékből. A két kerek súlyt a próbához választottuk. Külön teszt ellenőrzi a korábbi adatszerkezetből visszaolvasott találat nem egész súlyát is. Az UCSN-ben fizetendő összeget továbbra is az adott pool szabálya határozza meg.

<a id="kliens"></a>
### Két külön bányászkliens, az első leáll a nyugta előtt

A [referencia-bányászkliens](q19_client.py) önálló Python-folyamat. TCP-n kér munkát, a saját nonce-tartományában keres, és minden beadandó találatot a saját SQLite-fájljába ír, mielőtt elküldené. Induláskor ebből a fájlból automatikusan újraküldi a függő beadásokat. Az eredeti feladathoz, nonce-hoz, bányászhoz és munkasúlyhoz illő nyugtát eltárolja, és ezzel ugyanabban a tranzakcióban lezárja a beadást.

A [folyamatmegszakítási próba](test_q19_client.py) két klienspéldányt és külön poolkiszolgálót indít helyi TCP-n. Az első kliens találatát a pool már könyvelte, amikor a válasz küldését megállítottuk. Ellenőriztük, hogy a kliens lemezén a találat még függőben van, majd kézi mentés nélkül leállítottuk a folyamatot. A második kliens ugyanazzal a folyamatazonosítóval a kiesés alatt is dolgozott. Még az első újraindítása előtt a következő Q17-célértékkel kiadott feladatra is beadott egy blokkértékű megoldást.

| Az első kliens függő találata | Induláskori pótlás | Nyugta és elszámolás a megszakítás nélküli kontrollhoz képest |
|---|---:|---|
| Közönséges részteljesítmény | 1 | Azonos |
| Blokkot igazoló találat | 1 | Azonos |

Az új folyamat csak a bányász azonosítóját, a saját adatfájljának helyét és a pool elérhetőségét kapta meg. A pótlás után a fájljában bájtra az eredeti nyugta szerepelt. A pool bejegyzései és az eredeti nehézséggel elszámolt munkasúlyok változatlanok maradtak. A második pótlás már nulla függő beadást talált. Mindkét futáspárban pontosan egyezett az öt részteljesítmény (kettő az első, három a második bányásztól), a kiválasztott bizonyítékok, mindkét kliens nyugtái, valamint a három replika és a naplókból újraépített csomópont három lezárása és egyenlegei. Egy külön próba ellenőrizte a küldést közvetlenül megelőző tartós mentést és azt is, hogy hibás munkasúlyú nyugta után a beadás függőben marad.

## English

The pool assigned the even and odd nonce lanes of each direct SHA-256d job to two miners. It verified each nonce on the original v2 header using the block target and a pool share target of 16 times the block target, capped at the 256-bit maximum. SQLite stores immutable job thresholds, one receipt per job and nonce, and at most one selected block proof per job. Selecting the proof and crediting the share are atomic. Retrying delivery reads back the same proof.

The uninterrupted control and a fresh process started after the second block recorded identical share sets and byte-identical checkpoint records. After retargeting, a previously unseen old share and an alternative block solution on the old job each earned one receipt. An old nonce meeting only the new share threshold was rejected. Duplicate shares, a repeated winning nonce, and redelivery of the block produced no additional credit. Three replicas and a fourth node rebuilt from two journals recorded three base subsidies of 50 UCSN each. The two workers contributed six and five distinct shares. The test verifies the producer balance including separate activity credits.

**[Q19 decision](../../docs/prototype/QUESTIONS.en.md#q19) · 2026-12-16.** Each pool chooses how to distribute its block rewards. Equal amounts of verified work within a pool earn equal pay under the same settlement terms. The six and five receipts in this trial are counts. To compare contributions across the retarget, weight each receipt using the share target at issuance.

<a id="receipt"></a>
### Lost acknowledgement and reconnect after a retarget

Two miners fetched v2 jobs and submitted nonces over local TCP. After committing the share, the listener captured the original response bytes and closed the connection before sending them. The miner received EOF. After the Q17 target changed and a new assignment was issued, the miner reconnected and retried the old job and nonce twice. Both replies matched the original bytes in all eight runs. Both miners took turns losing either an ordinary or a winning receipt, with the listener kept running or restarted in a fresh process. Paired runs restored the same final v2 checkpoint.

Each receipt carries the original job, worker, nonce, block and share targets, selected-proof flag and exact work weight. A receipt at share target `S` represents `2^256 / (S + 1)` expected hashes. The ledger sums these weights as exact fractions. One original receipt at target 2^247 − 1 and two distinct receipts at target 2^248 − 1 each totalled 512 work units. Retrying preserved both the row counts and the original weights. A separate test checks a non-integral weight on a pre-existing share. Worker payouts remain pool-defined.

<a id="clients"></a>
### Mining clients with durable pending submissions

Two separate [reference miner processes](q19_client.py) use local TCP and individual SQLite files. Each persists a find before submission and saves its matching receipt atomically with completion. Startup retries pending work from disk before mining. In two paired trials the first process was killed after the pool committed its ordinary share or its block solution, while the original receipt was withheld. The second process kept mining and submitted a solution to a new Q17 job before the first restarted. The new process received only the endpoint, worker number and state path. It replayed one submission, stored the original receipt byte for byte and subsequently found nothing pending. All five shares, both clients' receipts, exact per-worker weights, selected proofs and all three ledger checkpoints and balances matched the uninterrupted controls, including on the rebuilt node. A separate check verifies persistence before transmission and refusal to complete pending work on an incorrect receipt. [Process and replay checks](test_q19_client.py).

Each client accepts the commands `share` (find one share), `block` (search for a block solution) and `retry` on standard input. For example, with a running Q19 lab listener and its assigned port:

```sh
python experiments/mining/q19_client.py --miner 0 --state miner0.db --port PORT
python experiments/mining/q19_client.py --miner 1 --state miner1.db --port PORT
```

[Pool](q19_pool.py) · [V2 trial](q19_trial.py) · [Reward and restart checks](test_q19_pool.py) · [TCP receipt and weight checks](test_q19_link.py)

```sh
python -B -m unittest discover -s experiments/mining -p 'test_q19*.py' -v
```

<a id="active48"></a>
## Háromágú v2-pool és elveszett nyugta

A `q15-active48-v2-lab-v1` profilhoz a Q19 pool egyetlen tranzakcióban ad ki BTC-AuxPoW, KAWPOW és RandomX feladatot ugyanahhoz az aláírt blokkjelölthöz. Minden feladathoz tartósan rögzíti az algoritmust, a blokk célértékét, a részmunka küszöbét és az ellenőrzéshez szükséges bemenetet. A kliens az eredeti blokkfeladaton keres megoldást. A könnyebb részmunkaküszöb csak az elkészült hash értékelését változtatja meg. A pool a beadott bizonyítékot önállóan újraszámolja.

Egy blokkjelölthöz az első teljes, ellenőrzött bizonyítékot menti és továbbítja a v2-nek. A másik ágon később megtalált teljes megoldás is egy igazolt munkabeadás. Azonos munka újraküldésekor a rendszer az eredeti nyugtát adja vissza. A Q19 áganként tartja nyilván az igazolt munkát. Egy ágon belül azonos részmunkaküszöb azonos munkajóváírást ad bármelyik bányásznak. Az ágak közötti átváltást és a kifizetési szabályokat a pool választja meg.

**Páros próba.** A v2 node és a pool TCP-kiszolgálója külön folyamatban fut. A két helyi kliens saját lemezes naplót használ. Egy harmadik, BTC-AuxPoW-t végző kliens a harmadik blokk idejére csatlakozik, beadja a szülőbizonyítékot, majd kilép. A helyi kliensek a belépés előtt, alatt és a kiesés után is dolgoznak. A BTC-ág helyi szintetikus szülőblokkot épít, a KAWPOW a CPU-referenciaimplementációt, a RandomX a natív light módot használja. A próba rögzített találati sorrenddel vizsgálja a könyvelést. A 9× BTC-kapacitás blokkidőre és részesedésre gyakorolt hatását a [48 blokkos mérés](Q15_WINDOWS.md#v2) tartalmazza.

A hibás kézbesítésű futásban a pool már elmentette a CPU-kliens RandomX-részteljesítményét, amikor a kliens a válasz előtt leáll. A másik folyamat KAWPOW-részmunkát és a célváltáshoz szükséges következő RandomX-blokkot is beadja. Az új CPU-folyamat a saját adatbázisából olvassa ki a régi feladatazonosítót, nonce-ot és teljes bizonyítékot. A régi és az új célérték eltér, a nyugta és a jóváírt munka byte-ra egyezik az eredetivel. A próba összeveti a két futás minden nyugtáját, kiválasztott bizonyítékát, v2-naplósorát és záróegyenlegét, továbbá mindhárom replikát és a helyreállított node-ot.

| Ág | Elfogadott egyedi beadás, a blokkértékűeket is beleértve | Kiválasztott v2-blokk | Alapjutalom |
|---|---:|---:|---:|
| RandomX | 8 | 3 | 150 UCSN |
| KAWPOW | 5 | 1 | 50 UCSN |
| BTC-AuxPoW | 3 | 1 | 50 UCSN |
| Összesen | 16 | 5 | 250 UCSN |

A kontroll ötödik lezárása `01b9d122f17ec7f214b83e182d39acd8771baad137c8c690b240237075396b76`. A záró RandomX-blokkhoz később egy teljes AuxPoW-bizonyíték is beérkezett. Ennek munkajóváírása szerepel a BTC-ág három beadásában, a blokk alapjutalma egyszer járt. Mindhárom algoritmusnál külön próba ellenőrizte a küszöb fölötti hash és a módosított bizonyíték elutasítását.

**Futtatás.** A [natív könyvtárak összeállítása](Q15_MULTI.md) és az `UCSN_Q15_NATIVE` beállítása után a repó gyökeréből:

```sh
python -B -m unittest discover -s experiments/mining -p test_q19_multi.py -v
```

A kézi futtatásnál a v2 producer `UCSN_Q19_POOL_DB` környezeti változója és a `q19_link.py --db` kapcsoló ugyanarra az SQLite-fájlra mutat. A listener az indításkor kiírja a helyi TCP-portot. A kliens az előző példák szerinti paramétereket kapja. Az aktív48 profilban a 0, 1 és 2 azonosító külön nonce-tartományt jár be. A `share randomx`, `block kawpow` és `block aux` parancs az adott algoritmus legutóbbi feladatát kéri le. A `retry` újraküldi a függő tételeket. A régebbi, közvetlen SHA-256d profil továbbra is olvassa a meglévő adatbázisokat és az első verziójú nyugtákat.

### English · active48 pool

The optional active48 producer publishes all three jobs for one signed candidate, each with its own immutable block and share targets. Native RandomX light and the KAWPOW CPU reference verify the algorithm-specific work. The BTC worker builds a synthetic Bitcoin parent and its coinbase commitment against the assigned child job. The pool persists the first full proof across lanes, credits each distinct submission once and returns the original receipt on retry. Credit is tracked per algorithm. Each pool chooses its payout policy. The paired process test compares the control with a miner killed after share commit and before acknowledgement, then restarted from disk after a real RandomX target change. The BTC worker joins and leaves on a fixed schedule. [Pool and client test](test_q19_multi.py) · [48-block capacity experiment](Q15_WINDOWS.md#v2)

<a id="regtest"></a>
## Q19 és Bitcoin Core regtest

A v2 producer és a Q19 listener ugyanazt a pool-adatbázist használja. Az `UCSN_Q15_REGTEST_DIR` mindkét folyamatban a helyi Bitcoin Core regtest adatkönyvtárára mutat. A pool a BTC-feladat kérésekor az üres mempoolhoz kapott `getblocktemplate` válaszból rögzíti a szülő előző blokkját, magasságát, verzióját, idejét, bits mezőjét és célértékét. A munkafeladat része az UCSN-elkötelezést tartalmazó coinbase. A régi találat újrabeadásakor az eredetileg kiadott feladat lemezen tárolt sablonja az irányadó. A három küszöböt az eredeti feladat szerint ellenőrizzük. A regtest-ág részmunkaküszöbe legalább a BTC-célérték, így a Bitcoin-blokknak megfelelő találat az UCSN nehezebb időszakában is beadható.

**Bitcoin Core 28.1, kontroll és megszakított futás.** A v2 mindkét futásban ugyanazt a tíz előzetes blokkot dolgozta fel. A kilenc nehézségállítás után az UCSN-cél `eac0c6e7dd24392ed02d75b3706e54fac4faace043b7f91c17d8d1e8ca31871f` lett. A Bitcoin Core regtest a saját `207fffff` bits értékét használta. Ez szigorúbb volt az UCSN-célnál, így a három eset valódi hash-ekkel külön vizsgálható.

| Beadás | Egyedi pool-jóváírás | Új UCSN-alapjutalom | Új blokk a regtestláncon |
|---|---:|---:|---:|
| Csak a részmunkaküszöböt éri el | 1 | 0 | 0 |
| Az UCSN-célt is eléri | 1 | 50 UCSN | 0 |
| Mindkét lánc célját eléri | 1 | 50 UCSN | 1 |

A kettős találat beadásakor a pool egy SQLite-tranzakcióban menti a részmunkát, az UCSN-bizonyítékot, az összeállított teljes BTC-blokkot és a továbbításhoz szükséges állapotot. A hibapróbában közvetlenül ezután leállítottuk a pool folyamatát. A BTC-blokk lemezen várt, a Bitcoin Core még 0 magasságon állt, mindhárom UCSN-replika a 11. lezárásnál maradt. Az újraindított listener kiadta az elmentett UCSN-bizonyítékot és beadta a szülőt a Core-nak. Ezután másodszor is leállítottuk: a Core már elfogadta a blokkot, a pool adatbázisában még függő volt. A következő indítás a már ismert BTC-blokk minden bájtját visszaolvasta és ellenőrizte. Mindkét lánc feldolgozása már a bányász ismételt beadása előtt befejeződött. Az ismételt beadás az eredeti nyugtát adta vissza.

A két futás azonos Bitcoin-blokkot eredményezett az 1. magasságon, azonosítója `2784e240e2063fec2cc6e6f1da653bbac142beaec732c4df6e1ed1e7f74b8232`. Az UCSN 12. lezárásának azonosítója `5d07c1d73fd08a5bbffef20bd552355cca36da50315dc410333d7c7fa43238f0`. A kettős találat a 11. lezáráshoz képest pontosan egy további, 50 UCSN-es alapjutalmat eredményezett. A három replika és a leállított szolgáltatások mellett két naplóból felépített csomópont minden naplósora és záróegyenlege egyezett.

**Futtatás.** A `BITCOIND` és `BITCOIN_CLI` változóban megadható a két Core-program teljes útvonala. A próba saját ideiglenes regtestláncot indít. A repó gyökeréből:

```sh
python -B -m unittest discover -s experiments/mining -p test_q19_regtest.py -v
```

**English.** The Q19 pool uses a pinned Bitcoin Core regtest template and independently checks the share, child and parent targets. The share-only, child-only and dual hits yielded respectively 0, 1 and 1 new UCSN subsidies and 0, 0 and 1 Bitcoin blocks. The pool was killed after the dual proof and the complete parent were durably committed, before either chain received them. A second stop after Core accepted the parent exercised duplicate delivery. The uninterrupted control, all three voters and a two-journal rebuild matched, including exactly one 50 UCSN subsidy for the dual hit. [Process and replay test](test_q19_regtest.py)

<a id="core-outage"></a>
## Folyamatos UCSN-bányászat a Bitcoin Core kiesése alatt

Regtest módban a v2 producer az aláírt jelöltből azonnal kiadja a KAWPOW- és a RandomX-feladatot. A BTC-ág bemenetét ugyanebben a tranzakcióban tárolja. Bitcoin-sablont csak BTC-feladat kérésekor kérünk. Ha a Core elérhetetlen, a BTC-kliens vár és újrapróbálkozik. Sikeres RPC után a pool még egyszer ellenőrzi, hogy ugyanaz-e az UCSN blokkjelölt. A korábban kiadott feladatok és nyugták a saját eredeti sablonjukkal ellenőrizhetők. A régi SQLite-séma frissítését már elszámolt találattal is teszteltük.

**Valós folyamatleállítás, Bitcoin Core 28.1.** A három bányászkliens, a pool és a v2 futtató külön folyamatban működött. Kilenc előkészítő UCSN-blokk után a BTC-kliens kettős találatot adott be. A következő jelölthöz még élő Core mellett kértünk BTC-sablont, majd a regtestláncot egy külön blokkal előreléptettük. A Core-t leállítottuk, megvártuk a folyamat kilépését, és RPC-vel is ellenőriztük a kiesést. Az ekkor már korábbi szülőre mutató feladat helyett a BTC-kliens várakozó választ kapott.

| Szakasz | UCSN-lezárás | Nyertes ág | Alapjutalom |
|---|---:|---|---:|
| A Core leállítása előtt | 10 | BTC-AuxPoW | 50 UCSN |
| A Core leállítva | 11 | KAWPOW | 50 UCSN |
| A Core leállítva | 12 | RandomX | 50 UCSN |
| A Core visszaindítása után | 13 | BTC-AuxPoW | 50 UCSN |

A 11. és 12. lezárást még a Core visszaindítása előtt kiolvastuk a naplóból. A regtest ugyanabból az adatkönyvtárból, ugyanazon a porton indult újra. A már várakozó BTC-kliens új feladata a 2. magasságú `71a61ae689735decdd633fef7b05cbf869e8db9b7952ec8fd9072cfdf55b7612` szülőre mutatott. A Bitcoin Core a 3. magasságon a `4ef48d9bda41130816adcccd8c885411c4ce2628322c750ffab0d4f259e45c8e` blokkot fogadta el. A pool és az UCSN-node végig ugyanaz a folyamat maradt. A KAWPOW-munkát a natív CPU-referencia, a RandomX-munkát a light mód számította.

A kiesés előtti nyertes találatot a Core leállása alatt és a visszatérése után is újraküldtük. Mindkétszer az eredeti nyugta érkezett vissza, egy munkajóváírással az adott találathoz. A négy mért blokk összesen 200 UCSN alapjutalmat eredményezett. A három replika és a két naplóból külön felépített csomópont minden naplósora, így a blokkonkénti célérték, jutalom és a záróegyenleg is egyezett. A 13. lezárás azonosítója `479f9e43243b9cdffd76eac2ddd347841d4d362a342c89286b09369ae98117a3`.

**English.** While Bitcoin Core was stopped, a live KAWPOW reference client and a RandomX client each produced an accepted UCSN block. The waiting BTC client resumed against the updated regtest tip without restarting the pool or the UCSN node. Retrying the pre-outage winning proof during and after the outage returned the original receipt without additional credit. Three voters and an independent two-journal rebuild agreed on targets, subsidies and balances.

With the native Q15 libraries and Core executables configured, run from the repository root:

```sh
python -B -m unittest discover -s experiments/mining -p test_q19_core_outage.py -v
```
