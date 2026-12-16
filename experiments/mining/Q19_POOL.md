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
