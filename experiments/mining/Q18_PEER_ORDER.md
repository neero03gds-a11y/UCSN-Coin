# Q18 · Két blokk egy koordinátán

A v2 fogadó a blokkot a saját hashével tárolja. Ha Anna és Béla külön érvényes blokkja ugyanazon a koordinátán ugyanazt az igazolt utalást tartalmazza, mindkét blokk megmarad. A fogadó az utalást a tranzakcióazonosító alapján keresi vissza, és összeveti a hitelesített kérés és a jóváírás hivatkozását is. A második példány így nem hoz létre új pénzügyi bejegyzést. A blokkban lévő további, önálló utalások feldolgozása folytatódik.

| Beérkezési sorrend | Tárolt blokkok | Az utalás első helyi előfordulása | Rögzített utalások |
|---|---|---|---:|
| Anna, Béla | Anna és Béla | Anna blokkja | 1 |
| Béla, Anna | Anna és Béla | Béla blokkja | 1 |

A próba hét blokkpárt adott be mindkét sorrendben, külön SQLite-adatbázisokra. Az ellenőrzés kiterjedt az azonos sorszámra, eltérő fizetésekre, egy közös és egy új fizetést tartalmazó blokkra, ismételt beadásra és újranyitásra. A 64 szimulált fogadónak közvetlenül beadott blokktöredékek próbájában 32 fogadónál Anna, 32-nél Béla blokkja állt össze előbb. A közös aláírt kérés 10 UCSN összeget és 0,05 UCSN jutalékot tartalmazott. A szülőre váró blokk a megfelelő hashű szülő beérkezésekor vált elfogadhatóvá.

A fogadói próba már teljesült L2-utalás blokkba foglalását vizsgálja. A külön könyvelési próba elfogadott blokkpárra ellenőrzi a két ütemezett blokkjutalmat és az egyszeri fizetést. A helyi beérkezési sorrend nem határozza meg a díj hálózati elosztását. A véglegesítési próbában az A→B, a fele-fele és a B→A sorrend ugyanazt a naplógyökeret adta. A három könyvelő replika és a naplóból helyreállított példány mindkét blokkot megőrizte. Mindkét bányász 50 UCSN normál blokkjutalmat kapott a próba ütemezése szerint. A küldő egyszeri terhelése 10,05 UCSN, ebből 0,05 UCSN jutalék. A címzett fizetési jóváírása 10 UCSN. A teszt a bányászok további, külön jogcímen járó jóváírásait is figyelembe veszi a tárcák összevetésekor.

A v2 minden szavazója a saját adatbázisából olvassa ki a lezárásig befogadott blokkokat. Az elsődleges blokkot a hashe alapján olvassa vissza. A különböző érvényes blokkhashek a lezáráson belül sorszám, majd hash szerinti sorrendben kapják az ütemezett jutalmat.

### A szavazás határán érkező blokk

| Béla blokkjának érkezése | Anna jutalma | Béla jutalma | Kriszti utalása a helyreállított naplóban |
|---|---|---|---|
| Mind a 64 fogadónál az első lezárás után | 50 UCSN az első lezárásban | 50 UCSN a másodikban | 1 × 10 UCSN és 1 × 0,05 UCSN jutalék |
| 32 fogadónál az első szavazás előtt | 50 UCSN az első lezárásban | 50 UCSN az első lezárásban, az újraszavazás után | 1 × 10 UCSN és 1 × 0,05 UCSN jutalék |

A késői blokk kérés- és jóváírás-hivatkozásait a lezárt naplóval is összevetjük. A rendszer a már kifizetett blokkhash ismételt jutalmazását elutasítja. Ha a három szavazó blokklistája eltér, a szavazók megosztják az aláírt listákat, átveszik és helyben ellenőrzik a hiányzó blokkokat. Közös listára szavaznak újra, majd a pénzügyi naplót véglegesítik. A vizsgált 32–32-es eloszlásnál két külön listáról indultak, a második körben mindhárman ugyanarra szavaztak.

Mindkét próbában összevetettük a három újranyitott könyvelő naplóját és egy két naplóból újraépített példányt. A 64 külön újranyitott blokktárban mindkét blokk megmaradt. Az egészében késői blokkot új fizetés nélküli következő lezárással is ellenőriztük. A szimulációban a három szavazó elérte egymást. [Késleltetési próba](q18_late_blocks.py) · [Véglegesítési tesztek](test_q18_finalization.py)

[Próbakód](q18_peer_order.py) · [Mind a 14 eredmény](q18_peer_order.json) · [Fogadói és adatbázis-migrációs tesztek](test_q18_peers.py) · [Könyvelési próba](q18_shared_coordinate.py) · [Módosítás előtti eredmények](https://github.com/neero03gds-a11y/UCSN-Coin/blob/f03b594050f62849b1df4edf84d5b5b894fa99dd/experiments/mining/Q18_PEER_ORDER.md)

### Egy szavazó kapcsolata megszakad

A v2 minden szavazónál tartósan rögzíti a függő lezárás előző naplógyökerét, magasságát, elsődleges blokkhashét, a kötegtanúsítvány lenyomatát és a helyi blokklistát. Újraszavazás előtt a közös listát is elmenti. Hiányos üzenetváltásnál a véglegesítő megőrzi az ellenőrzött szavazatokat, és növekvő várakozási idővel megismétli az üzenetváltást. A próbában a várakozás 1 szimulált időrésről indul, legfeljebb 64-re nő. A függő bejegyzést a végleges napló és az egyenlegek sikeres könyvelésével egy SQLite-tranzakcióban törli.

| A kiesés helye | Kiesett üzenetváltások | Automatikus újrapróbálások | Végleges lezárások |
|---|---:|---:|---:|
| Első blokklista-egyeztetés | 1 / 3 | 1 / 3 | Futásonként 1 |
| Szavazás a közös listára | 1 / 3 | 1 / 3 | Futásonként 1 |

A 64 csomópontos próbában egy szavazó be- és kimenő listaüzenetei vesztek el. Kiesés közben mindhárom adatbázist független kapcsolaton is megnyitottuk: függő lezárás volt bennük, végleges tétel még nem. A megszakított könyvelés visszagörgetése megőrizte a függő bejegyzést. Az újranyitott három napló és a két naplóból külön újjáépített főkönyv a hibamentes futás naplógyökerét adta. Anna és Béla külön-külön 50 UCSN normál blokkjutalmat kapott. Kriszti 10 UCSN utalásához egy 0,05 UCSN díj tartozott. [Megszakításos próba](q18_voter_reconnect.py)

### Felzárkózás új folyamatból

A v2 a szavazók blokktárait, a lefoglalt lezárás kötegtanúsítványát és az elutasított tranzakciók bizonyítékait is lemezre menti. Új indításkor két egyező társnapló esetén ellenőrzi a naplóláncot és az aláírásokat, majd újraszámolja a tranzakciókat, a jutalmakat és az állapotlenyomatot. A lemaradt példány csak ezután könyvel. Ha még nincs két egyező lezárás, a szavazók a mentett blokklistát és az igazolt köteget használják fel az egyeztetéshez és a véglegesítéshez.

| A szavazófolyamat leállítása | Indítás előtti naplómagasságok | Új folyamat eredménye |
|---|---|---|
| A közös lista mentése után, a szavazat elküldése előtt | 0, 0, 0 | Egy újraszavazás, egy végleges lezárás |
| A két társ könyvelése után, a harmadik könyvelése előtt | 1, 1, 0 | Ellenőrzött átvétel, nulla újraszavazás |

Mindkét esetben ugyanazt a két blokkot és ugyanazokat az egyenlegeket kaptuk vissza, mint a megszakítás nélküli futásban. Anna és Béla egyenként 50 UCSN normál blokkjutalmat kapott. Kriszti 10 UCSN utalásához egyetlen 0,05 UCSN díj tartozott. A második indítás már csak ellenőrizte a lezárt naplót.

A meglévő futási könyvtár a szokásos `python ucsn.py run --out <könyvtár>` paranccsal is megnyitható. A `python ucsn.py resume <v2-könyvtár>` közvetlenül a mentett lezárások felzárkóztatását futtatja. A próba külön operációsrendszer-folyamatot állít le és friss folyamatot indít. A három szavazó hálózata szimulált. [Leállításos próba](q18_cold_start.py)

### Új fizetés a felzárkózás után

A hibamentes kétszakaszos futásban Kriszti ugyanannak a címzettnek küldött 10, majd 1 UCSN-t (azonosítók: 0 és 3). A három tárolt napló, a tárcák egyenlege, az egyszeri 0,05 és 0,005 UCSN díj, valamint a három különböző blokk egyenként 50 UCSN normál jutalma egyezett az elvárással.

A korábbi indító az első lezárás ellenőrzése után kilépett. A javított v2 futtató a három ellenőrzött napló végéről folytatja a munkát. A következő köteget a hitelesített sorrendhez fűzi, és az ellenőrzött blokkokból állítja vissza a szülőválasztást. Az új futások első naplóbejegyzése a genezishez kötődik, így később új fizetés adható be a lezárt előzmény átírása nélkül.

| A leállítás helye | Az új 1 UCSN-es fizetés beadása | Eredmény |
|---|---|---|
| A harmadik szavazat előtt | Felzárkózás után, illetve előre megadott második szakaszban | Mindhárom teljes napló bájtra egyezett a hibamentes futással |
| A második társ lezárása után | Felzárkózás után, illetve előre megadott második szakaszban | Mindhárom teljes napló bájtra egyezett a hibamentes futással |

Mind a négy változatban a két díj összege 0,055 UCSN volt. Kriszti 20 UCSN induló egyenlegéből 8,945 UCSN maradt. Anna két külön blokkért, Béla egyért kapott blokkonként 50 UCSN normál jutalmat. Egy további indítás mindegyik változatban változatlanul hagyta a naplókat és az egyenlegeket. A régebbi futásokból hiányzó szimulációs időrés pontos értéke utólag nem rekonstruálható. Az új futások a szavazásnál ezt is mentik. [Felzárkózás utáni fizetés próbája](q18_next_payment.py)

### Melyik blokk az első a közös könyvelésben?

2026-12-16 · R2-P9 v2. A [mérőprogram](q18_order_clock.py) két érvényes blokkot ad át ugyanazon azonosított utalással, koordinátával és sorszámmal. A helyi első előfordulást mind a 64 fogadó adatbázisából olvassa. A közös sorrendet a három végleges napló blokkjutalom-bejegyzéseiből ellenőrzi, és összeveti a visszajátszással újraépített naplóval. A mérésben a két blokk beadási sorrendje és Béla javaslati időrése változik. A szimulátor egy időrése 10 ms.

| Anna / Béla javaslati időrése | A jelenlegi könyvelésben első (32–32) | Első lenne javaslati idő szerint, egyezéskor a meglévő sorrenddel |
|---|---|---|
| 130 / 129 | Béla | Béla |
| 130 / 130 | Béla | Béla |
| 130 / 131, 132 vagy 133 | Béla | Anna |

Mind az öt blokkpárnál a 64–0, 32–32 és 0–64 beérkezési eloszlás ugyanazt a lezárási lenyomatot adta az adott páron belül. A három replika és a helyreállított napló mind a 15 futásban bájtra egyezett. A 130/131 pár 32–32-es futásának lenyomata `8b497f0e2648eb4f1deeacf766871775a269a5e72d7b464536accd83da552bb2`. Az idő szerinti oszlop a véglegesített blokkadatokból számolt összehasonlítás. A mérésben a pénzügyi motor a meglévő elszámolást futtatta.

A különböző lezárások sorrendjét a napló magassága adja. Azonos lezárásban a [könyvelési sorrendet](../../simulations/computational/system_lab/checkpoint.py) a blokk sorszáma, majd a hashe határozza meg. A 64 fogadó első észleléseiről nincs többségi szavazás. Ha a szavazók halmazai eltérnek, [egyesítik a blokklistákat és újraszavaznak](../../simulations/computational/system_lab/checkpoint_lists.py). A külön késleltetési próbában az első lezáráskor csak 32 fogadónál jelen lévő második blokk így ugyanabba a lezárásba került. Amikor minden fogadóhoz későn érkezett, a második lezárás könyvelte, új utalás nélkül is. A helyreállított naplóban az eredeti utalás egyszer szerepelt.

A [blokk előállítója](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_serialized_stage.py) a javaslat összeállításának szimulációs időrését írja a blokkba a munkabizonyíték előállítása előtt. A blokk `t` mezője ugyanaz az időpont másodpercben. Az [ellenőrző](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py) vizsgálja a két mező egyezését és az időhöz kötött bizonyítékokat. Sem a bányászat időtartamáról, sem a hálózat első fizikai észleléséről nincs független időigazolás. A 2026-12-16-i Q18 döntés szerint a többletegység a végleges könyvelési sorrendben első blokk előállítóját illeti. A kapcsolódó [kifizetési próba](#q18-fees) a tényleges egyenlegeket ellenőrzi. A vizsgálat szimulált v2 hálózaton futott.

<a id="q18-fees"></a>
### A bányászdíj kifizetése a v2 főkönyvben

2026-12-16. A próbában egy aláírt utalás 1000 legkisebb egységet küldött, 5 egység közösségi jutalékkal (J) és 5 egység üzemeltetési díjjal (U). A küldő terhelése 1010, a fogadó utalási jóváírása 1000. A bányászok közötti felezés alapja az U. A J a közösségi jutalék rendes elszámolásába kerül. Az U a v2 forgatókönyvében a fizetési sor opcionális hatodik egész száma, az ötelemű formában nulla. A labor a megadott díjat használja. Az összeg dinamikus meghatározása külön feladat.

| Az azonos koordinátán ugyanazt az igazolt utalást tartalmazó két blokk | A díjrész egyenlegre könyvelése |
|---|---|
| Ugyanabban a végleges lezárásban | Az első 3-at, a második 2-t kap a közös könyvelési sorrend szerint. |
| Anna az első, Béla a következő lezárásban | Anna az első lezáráskor 3-at kap. A fennmaradó 2 az utaláshoz foglalt összeg, a következő lezárásban Béláé. |
| A következő lezárás üres, Béla még később érkezik | Anna már az üres lezárásban megkapja a fennmaradó 2-t. Béla később megkapja saját blokkjutalmát. |

A két lezárás között a teszt kilépett és új folyamatot indított a szokásos futtatóval. A késői blokkot egy szavazó többször kapta meg. A blokk bekerült a végleges naplóba, majd a szimulált fogadók a hiányzó példányokat a blokkcsatornán megkapták. Három replika és a két naplóból újraépített főkönyv azonos naplót és egyenlegeket adott. Egy külön próbában a harmadik replika írása megszakadt a második lezáráskor. Újraindítás és ismételt visszaellenőrzés után a teljes állapot bájtra egyezett a megszakítás nélküli kontroll naplójával, az egyenlegek is egyeztek. Az azonos lezárás próbája 1, 4 és 5 egységes díjat mért 64–0, 32–32 és 0–64 beérkezéssel. A fedezetlen díjat tartalmazó utalásból nem keletkezett jóváírás.

[Ismételhető könyvelési próba](test_q18_fees.py) · [Könyvelési kód](../../simulations/computational/system_lab/model.py)

## English

The v2 receiver keeps each distinct, valid block by hash. Each receiver records the first valid inclusion of a transaction ID and verifies the certified request and credit references on later inclusions. Identical payments in sibling blocks have one inclusion record while both blocks survive.

Seven block pairs were replayed in both arrival orders on independent stores. Cases cover the same numeric slot, separate payments, mixed shared and fresh payments, duplicate delivery, and restart. In the 64-receiver frame-injection test, half received Anna’s complete block first and half received Béla’s. Both blocks contain the same certified 10 UCSN request and its 0.05 UCSN commission. A child waiting on a specific sibling is released only when that parent hash arrives. The tests also exercise migration from the earlier one-block-per-index store.

Receiver tests cover local inclusion of a previously settled L2 payment. The separate accounting fixture checks both scheduled subsidies for an accepted pair. The checkpoint regression repeats all-A-first, evenly mixed and all-B-first delivery on 64 simulated receivers. The three voting journals and quorum recovery retain both hashes, pay the scheduled 50 UCSN normal subsidy per block and post one 10 UCSN transfer with one 0.05 UCSN commission. All three runs produce the same checkpoint hash. The separate late-delivery trial recovers both scheduled subsidies when all receivers get the sibling after checkpoint one, and when half start with it. In the first case the second checkpoint pays the late producer, even without a new payment. In the split case the three reachable voters exchange signed inventories, fetch missing blocks, and revote on the union before financial posting. In both cases each journal and the independently rebuilt ledger agree on one transfer and one fee.

The reconnect trial drops a voter's traffic during either the initial inventory exchange or the union revote. Pending lists are durable before transmission. The finalizer retains valid replies and automatically retries an incomplete round. The pending entry is cleared atomically with the financial commit. One and three interrupted exchanges in either phase produced the same recovered checkpoint as the uninterrupted control.

Cold startup now revalidates and adopts a checkpoint from two independent matching peer journals, or resumes the saved vote and verifies the financial transition before committing. Both OS-process cuts produce the same journal as the uninterrupted reference. Running startup a second time verifies the committed prefix without posting again.

With the next payment, both process cuts reproduced all three uninterrupted journals byte for byte, whether the 1 UCSN request was submitted after recovery or planned in advance. IDs 0 and 3 settled once each with fees of 0.05 and 0.005 UCSN. The sender retained 8.945 UCSN. Anna received two normal block subsidies and Béla one, each 50 UCSN for a distinct block. Launching the completed run again left every entry and balance unchanged. New v2 runs also save the simulation scheduler at the vote boundary for repeatable block timing.

### First block in the common ledger

On 2026-12-16 the [v2 ordering probe](q18_order_clock.py) delivered two valid blocks sharing one certified payment, coordinate and index. Across 15 runs, local first inclusions in the databases of 64 receivers split 64–0, 32–32 or 0–64. Within each fixed pair all three arrival patterns produced the same checkpoint hash. All three journals and the rebuilt journal matched byte for byte in every run. Anna proposed at tick 130. At Béla's ticks 129, 130, 131, 132 and 133 the committed reward order put Béla first for these particular hashes. Ranking the committed inputs by proposal tick with the existing order as the tiebreaker would put Béla first at 129 and 130, and Anna first at 131 through 133. The latter ranking was computed for comparison. No fee payout was exercised.

The existing financial order is checkpoint height, then block index and hash within a checkpoint. The 64 receivers do not vote on first arrival. If the three voters see different sets, they reconcile and revote on the union. A separate half-visible sibling case settled both blocks in the first checkpoint. A sibling delivered to all receivers after that checkpoint settled in the second, even without a new payment. Recovery retained one payment. In this lab the signed tick marks proposal assembly before sealing the work, with 10 ms per tick. The seconds field encodes the same instant. Neither field measures mining duration or independently attests global arrival time. The Q18 decision of 2026-12-16 awards the extra unit to the producer of the first block in committed ledger order. The [fee trial](#q18-fees-en) verifies the resulting balances.

<a id="q18-fees-en"></a>
### Operating fee postings in the v2 ledger

2026-12-16. A signed 1000-unit transfer with a 5-unit community levy J and a 5-unit operating fee U debited 1010 once and credited 1000 to the recipient. The ledger split U between producers and booked J through the existing levy ledger. U is the optional sixth integer of a v2 scenario payment row and defaults to zero. The test supplies U explicitly. Dynamic fee pricing remains separate.

For a pair in the same checkpoint the postings were 3 and 2, using finalized order. With Anna in the first checkpoint and Béla in the next, Anna received 3 immediately and 2 remained reserved until Béla received it. If the next checkpoint contained no sibling, Anna received the remaining 2 there, even in an empty checkpoint. A sibling accepted later still earned its own subsidy.

The tests restarted through the CLI between checkpoints, resubmitted the sibling before and after commitment, and compared the three journals and actual account balances with a two-journal rebuild. A separate interrupted write at the third replica recovered the same journals and balances as an uninterrupted control, including on a second startup. Same-checkpoint trials covered fees of 1, 4 and 5 at 64–0, 32–32 and 0–64 arrival splits. An unaffordable fee produced no payout. Run a single v2 scenario with `python ucsn.py run --v2 --scenario INPUT.json --out NEW_DIRECTORY`.

```sh
python -m unittest discover -s experiments/mining -p test_q18_fees.py -v
python experiments/mining/q18_order_clock.py
python experiments/mining/q18_cold_start.py
python experiments/mining/q18_next_payment.py
python experiments/mining/q18_voter_reconnect.py
python experiments/mining/q18_peer_order.py
python -m unittest discover -s experiments/mining -p test_q18_peers.py
python experiments/mining/q18_shared_coordinate.py
python experiments/mining/q18_late_blocks.py
python -m unittest discover -s experiments/mining -p test_q18_finalization.py
```
