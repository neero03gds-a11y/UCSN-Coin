# UCSN — Integrációs hangolási nyilvántartás / Integration tuning register

2026-12-10 · OPEN / NYITOTT · a projektgazda kérése szerint minden lépcső után kötelezően frissítendő.

## Szabály / Rule

A teljes R2-P9 rendszer összeállítása elsőbbséget élvez. Minden korábbi és új kutatási lépcsőnél megjelöljük a mérendő/hangolandó elemeket, a megfigyelt problémát, a visszatérés feltételét és az állapotot. **BLOCKER:** működési helyességet, pénzmegmaradást, helyreállíthatóságot vagy a következő lépcső érvényességét veszélyeztető hiányosság; az érintett kapu előtt kezelendő. **TUNE:** teljesítmény/erőforrás hangolás, halasztható a működő integrált rendszerig. **DEPENDENCY:** megvalósítandó funkció vagy gazdasági kutatási döntés, nem hangolás. **CONTROL:** megőrzött kontroll/kutatási változat. A mérést nem írjuk felül; minden javítás új eredmény, azonos kontrollal. A táblázat kutatási nyilvántartás, nem új elfogadott protokollparaméter.

Build the unified R2-P9 system first. Track every completed/new stage, observed issue, tuning variable, trigger and status. BLOCKER = correctness/recovery/dependency must be resolved at the relevant gate; TUNE = defer performance tuning until integrated system; DEPENDENCY = missing function or research decision; CONTROL = archived comparison. Preserve raw results; no new finalized parameters.

| ID / Stage | Típus / Type | Később vizsgálandó / Tuning or missing function | Visszatérés / Gate |
|---|---|---|---|
| R2 / Térszerkezet | TUNE | Geometriai sugár, temporális ablak, koordináták és tényleges kommunikációs gráf különválasztása / geometric radius, temporal window, ledger vs overlay | T10 skálázás |
| T01 | TUNE | 8 jelölt, max +2 hop, torlódási súly, útvonalfelhasználás és vezérlési forgalom / candidate count, detour and stale-cost weights, telemetry | T05–T09 után |
| T02 | TUNE | Számítási feladatmegosztás, előfeldolgozás költsége, átvitel vs helyi CPU / offload cost, CPU fairness | Integrált terhelés |
| T03 | TUNE | Regionális állapot-elhelyezés, forgalmi lokalitás, tulajdonosok terhelése / state placement and owner load | T07–T09 |
| T03.1–T03.2 | TUNE | Tanuló EWMA, torlódási küszöb, epoch, dwell, setup, átrendezési gyakoriság, visszatérés; vezérlés költsége / adaptive gate and return, control cost | T10 és tartós terhelés |
| T03 growth | TUNE | +4/+8 keret, végpontkorlát, porttartalék, új él fenntartása/visszabontása, hosszabb horizont; 36 eset: 74 használt új él, corridor régi határnál -22,59% függő kérelem D vs B / add-only growth and maintenance | T05 integrációs változatban megőrizni; T10 hangolás |
| T04–T04.1 | TUNE + BLOCKER | Foglalásszám, párhuzamosság, TTL 400/1000 ms, per-wallet függőségek; tartós döntés után nincs önálló lejárat / holds, order, lease; never expire irrevocable decision | Tartós T05 és T06 előtt helyesség |
| I01 | CONTROL + TUNE | Közös CPU/port/élkeret, azonos kontrollok, teljes blokkreplikáció költsége / matched budgets and replication | T10 |
| I02–I04.1 | TUNE | P9 egzakt rangsorolás, bitmap memória, cache, lokális indexek; szabályazonosság regresszió / exact selection, memory and cache | Nagy hálózat, T10 |
| I05–I05.1 | TUNE | CPU-kalibráció, 400/800/1600 ms blokkflush, blokk/tx, all-peer késés, CPU és I/O tényleges költsége / batching and actual costs | T05–T09 után |
| Logikai utak | CONTROL | Kizárólagos útvonal regresszió, kölcsönözhető 1+1/1+2 nem általános előny / archived exclusive and borrowable variants | Csak új indokolt mérésnél |
| M1 kommunikáció | TUNE | 8+1+1 elfogadott integrációs alap; 2/1/1 portkvóta, külön várakozási sor, átlépési küszöb, blokkeljutás hotspot/corridor alatt lassabb / quotas and dissemination contention | T05–T09 teljes integráció után |
| M2/M3 térkép | CONTROL + TUNE | 73,75 B/blokk, 77,06% sikeres lokális útkeresés, 37,20 vs 20,47 µs; térkép hitelesítése, fallback, blokkbytes, CPU / optional map cost and utility | Nagy hálózat / optional |
| T05.1 | CONTROL | Tartós 2PC, koordinátorfüggőség / standalone durable 2PC baseline | T05 recovery comparison |
| T05 Q1/Q2 | BLOCKER + TUNE | Tulajdonos által engedélyezett szavazatok, nem replikált állapot; tartós wallet/hold/döntés, replay, átvétel, üzenetvesztés és kisebbség. Teljes corridor P95 30,22 s (Q1); 551 függő az eredeti határnál; szakaszfüggőség, kötegelt bizonyíték/ACK, blokkflush, CPU/IO, időköltség / durable owner state, independent validation, recovery; latency | Helyesség T05 előtt, gyorsítás később |
| T06 | DEPENDENCY | Nettó rendezés, eredeti díj-, forgalmi- és aktivitási események megőrzése; bruttó/nettó egyezés / net settlement correctness | T05 után |
| T07–T09 | DEPENDENCY | Hitelesített állapot, időszinkron, tárolás, replikáció, helyreállítás; skálázási mérőszámok / proofs, clock, storage | Integrált implementáció |
| M01–M10 gazdasági motor | DEPENDENCY + TUNE | Elfogadott szabályok és nyitott kibocsátási, díj-, jogosultsági és elosztási kérdések külön; atomi egység, 30/365 nap, 21M/9M arány és skálázás; teljes gazdasági integráció / preserve accepted rules, research unresolved parameters | Gazdasági integráció, T10 |
| T10 | DEPENDENCY | R2-P9 / DAG-2 egyező feltételek, tartós terhelés, kiesés, helyreállás, CPU/IO/energia / matched final comparison | Teljes R2 után |

Források / Evidence: [fejlesztési sorrend](DEVELOPMENT_SEQUENCE.md), [I05.1](I05_1_capacity_and_batch/README.md), [DAG méretezés](DAG_ECONOMIC_SCALING.md), [M1](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/THREE_MODES.md), [T05 Q1/Q2](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/QUORUM_INTEGRATION.md), [growth](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/ADD_ONLY_GROWTH.md).

Következő kötelező frissítés: minden új integrált kísérlet után add hozzá az új mérési bizonyítékot, nyitott hibát, hangolható paramétert, kezelés időzítését és a korábbi kontrollt. A teljes rendszer összeállításának sorrendje változatlan. / Update after every integration gate.


## T05 tartós tulajdonosi állapot / T05 durable owner state (2026-12-10)

| ID | Típus / Type | Eredmény, nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| T05-P1/P2 | VERIFIED PILOT | 3 rövid integrált konfiguráció és pontos újrafuttatás, 4 egységteszt; 1291 sikeres fizetés, 2582 helyi posting, P2-ben 138 rollback + 138 commit utáni replay, 276 DB-újranyitás. Azonos egyenleg, block/selection hash, forgalom és szimulált idő. / Atomic local persistence and idempotent replay verified in smoke. | Megőrzött kontroll |
| T05-P1/P2 | TUNE | SQLite fsync és I/O, tartós foglalás/állapotprojekció, outbox sor és replay költsége: a jelenlegi hostmérésben van, virtuális CPU/IO/tickben nincs; valós kalibráció, íráskötegelés, tárolási igény, nyugtázási és blokkolási késleltetés. / Calibrate durable I/O, batching, replay and storage overhead. | Integrált T05–T09 után; erőforrás-korlát érvényességéhez T10 előtt |
| T05-P2 | BLOCKER | A DB-kapcsolat újranyitása és azonos művelet replay nem teljes node restart: a memóriabeli quorumgyűjtés és üzenetsor megmarad. Tartós állapotból való rekonstrukció, outbox dispatcher, üzenetvesztés és időzített kiesés, koordinátorátvétel, replikált állapotellenőrzés továbbra is hiányzik. / Full node recovery, durable dispatcher, loss/outage, takeover and replicated validation still missing. | T05 funkcionális kapu |
| T05-P0 | CONTROL | A korábbi Q1 + add-only max +8 összehasonlító változat; +8 nem végleges paraméter. / Prior Q1/growth baseline. | Minden további P-kísérlet |
 
Forrás / evidence: [tartós állapot kísérlet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DURABLE_OWNER.md), [Actions 48652738984](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48652738984). A 9 hosszú eset eredménye az első rövid ellenőrzéskor még nem végleges. / Full matrix pending at initial smoke verification.

### T05-P teljes mérés / Full verified matrix

9/9 teljes konfiguráció lezárult a kibővített diagnosztikai keretben; 38 880 kérelem, azonos párosított pénzügyi, blokk- és hálózati végállapotok. P2 három futás: 11 346 sikeres tranzakció, 22 692 tartós posting/outbox, 1064 rollback + 1064 postcommit replay, 2128 DB újranyitás. A corridor régi határán 289 függő kérelem, rendszer P95 27 690 ms, változatlan. A T05-P1/P2 funkcionális pilot sikeres; a teljes recovery BLOCKER és az I/O/idő kalibráció TUNE változatlan. / Nine full cases passed within the extended window. Durable local posting verified, full recovery still open, no simulated performance improvement. [Full report](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DURABLE_OWNER.md).


## H1–H5 helyreállítás és teljesítményalapú koordináció / Recovery and performance-ranked coordination (2026-12-10)

| ID | Típus / Type | Eredmény, nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| H1/H2 | VERIFIED SMOKE + BLOCKER | 3 rövid integrált eset, 4 célzott teszt, pontos ismétlés; H2 66 adat- és 63 nyugtavesztés, 8 offline kézbesítés, 137 retry, 9520/9520 tartós nyugta, azonos pénzügyi hash. A teljes actor folyamat restart, inbox/handler és outbox/transport crash-atomicitás, fizikai node kiesése még nyitott. / Local cache recovery only; full process/physical node and crash atomicity open. | T05 |
| H1/H2 | TUNE | H0/H1/H2 rövid rendszer P95 2520/2980/4970 ms; 43,64/57,70/59,48 hop kB/kérelem. Egyedi vs kötegelt nyugta, backoff, timeout, retry keret, I/O/restart idő. A 9 hosszú eset az első ellenőrzéskor futott. / Batch ACK, retry, real resource calibration. | Integrált T05–T09 után |
| H3–H5 | FOCUSED VERIFIED + BLOCKER | 45 célzott konfiguráció és pontos ismétlés, 1080 certifikált döntés, 54/54 korábbi érték megőrzése, 54/54 kisebbség blokkolása, H5 45 lemezrekonstrukció, 135 suffix. Nem integrált M1: soros regionális pilot, szimulátor-ballot, megbízható catch-up. Tartós választás, replikált állapot, kétoldali függőségek, checkpoint és log valós átvitele, teljes közös regresszió szükséges. | T05–T09 funkcionális kapuk |
| H4 | CONTROL + TUNE | Párhuzamos koordináció: 11141 vs H3 7018 üzenet a 15-15 célzott futásban; késleltetett tartalék, dedup és batch vizsgálandó. / Preserve eager parallel control. | Teljes motor után |
| H3-Rank | FOCUSED VERIFIED + TUNE | Projektgazda: elsődleges koordinátor legjobb mért, rendelkezésre álló teljesítményű jogosult csomópont; lassabb csak helyettesítéskor, szavazati súly változatlan. 24 célzott eset, 576 döntés, pontos ismétlés. Fix (kezdetben lassú) vs rangsorolt P95 stabil 78/35, shift 77,33/39,33, outage 77,67/114, loss 132,33/187,33 absztrakt tick. Átlag és teljes idő javul, hibás esetek tail késése nő. Gyors fix kontroll, timeout/hibafelismerés, teljesítménymérési ablak, EWMA, hiszterézis, váltási/telemetria/IO költség, P99. / Performance ranking not voting weight; calibrate failure tail and compare fastest-fixed. | Integrált H3 és későbbi T10 |
| H5 | TUNE | Checkpoint gyakoriság, méret, delta/suffix, log kompaktálás és hitelesített adatátvitel. | T07–T09 után |

[H0–H5 és rangsor kutatási jelentés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/RECOVERY_H0_H5.md). A rangsorolás kutatási követelmény, nem végleges protokollparaméter. / Performance ranking is a research requirement, not a finalized election parameter.


## Párhuzamos integráció és térszerkezeti/tanuló kutatás / Parallel integration and geometry/learning research

2026-12-10 · ACCEPTED workflow: R2-P9 és DAG-2 párhuzamos integrációja visszaállítva. A korábbi R2-first kezelési kapukat a kétadapteres közös kapu váltja fel; a régi mérési bizonyítékok változatlanok. / All earlier R2-first gate descriptions are superseded by matched two-ledger integration gates; archival evidence unchanged.

| ID | Típus / Type | Eredmény, nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| H1/H2-full | VERIFIED + BLOCKER + TUNE | 9/9 teljes eset lezárult a kibővített keretben; H2 168528/168528 tartós üzenet nyugtázva, 2263 első adat/nyugtavesztés, 123 offline kézbesítés, 2395 retry. Corridor H0/H1/H2 P95 27690/29700/38840 ms, régi határnál 289/527/1201 függő kérelem. Nem teljes fizikai node restart. / Recovery cost and outstanding full-node recovery. | Mindkét adapter, T05 |
| GEO-01 | DEPENDENCY + CONTROL | R2-P9/FCC, DAG-2/FCC, R2-P9/free, DAG-2/free faktoriális kontroll; azonos erőforrás és azonos funkció, külön kalibrált selector CPU-költség és skálázási mérés; döntés a geometria igazolt értékéről. / Factor ledger and overlay independently; no presumed superiority. | Minden integrációs kapu |
| GEO-02 | TUNE / PROPOSED | Virtuális koordináták, kisvilág gyorskapcsolatok és hiperbolikus navigáció szabad gráf mellett; lokális információ, route stretch, elakadás, fallback, memória/CPU/telemetria. / Optional geometric routing, independent of ledger. | T05–T09 után, mindkét adapter |
| N-01 | TUNE / PROPOSED | EWMA kontroll vs lokális Q-routing, kapcsolatsúly, strukturális plaszticitás csak a dinamikus gyorskapcsolatokra; stabil alap, hiszterézis, port- és CPU-korlát. / Learning limited to execution topology and routing. | Funkcionális kapuk után |
| N-02 | TUNE / PROPOSED | GNN késleltetés/torlódás-előrejelzés, csak javasolt művelet; először shadow mode, tanítási és teszt workload/seed/topológia szétválasztva; inference/telemetria költség, fallback. / Predictive model, no consensus or financial authority. | Közös motor és mért baseline után |

A tanuló mechanizmusok kutatási javaslatok, nem elfogadott implementációs szabályok. A konszenzus és gazdasági állapotátmenet determinisztikus marad. / Learning proposals are not finalized policies. Preserve deterministic consensus/economics.


## Háromirányú integráció / Three competing integrated architectures

2026-12-10 · OWNER-REQUESTED third direction. [N-SN v0.1 proposal](NEURAL_SELF_ORGANIZING_NETWORK.md). A neurális öntanuló/önszabályozó változat önálló jelölt, nem csak R2-P9 gyorsító. Funkcionális paritás után háromirányú integrációs kapu, addig a meglévő R2-P9/DAG-2 folyamatos kontroll. / Independent neural candidate; expand to three-way gates at functional parity.

| ID | Típus / Type | Nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| GEO-01 | VERIFIED SMOKE + TUNE | [Actions 48660892308](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48660892308), 8/8 H0/H2 × R2/DAG-2 × FCC/free eset lezárult, 1440 kérelem/eset, 1291 siker és azonos pénzügyi hash. H2 rendszer P95 FCC mindkét főkönyvnél 9280 ms, free 13150 ms; azonos virtuális selector CPU-díj mellett. Valós selector CPU, hosszú és heterogén terhelés, teljes véglegességi feltétel továbbra is nyitott. / First matched smoke, not final superiority. | Közös T05–T10 |
| NSN-0 | DEPENDENCY | Közös főkönyv/kommunikáció adapter, stabil fallback, azonos gazdasági és funkcionális paritás; neurális jelölt még nincs implementálva. | N0–N2 |
| NSN-1 | TUNE / PROPOSED | Lokális jel és reward, kapcsolatsúly, learning rate, topology budget, hiszterézis, koordinátorjelölt rangsor, mért overhead. | N1–N4 |
| NSN-2 | BLOCKER | Adaptív elődjavaslat explicit determinisztikus érvényességi szabály, közös T05–T09 állapotbizonyítás és véglegesség; AI nem dönthet pénzről. | N2–N5 |
| NSN-3 | TUNE / CONTROL | MLP/GNN, shadow mode, tanítás/teszt szétválasztás, tanulás kikapcsolt ablation, CPU/IO/memória és telemetria bekerül a keretbe. | N3–N5/T10 |

Minden korábbi hangolási és helyreállítási hiányosság megmarad. N-SN munkanév, v0.1 javaslat; eredmény és előny még nem igazolt. / Existing blockers remain; no measured neural advantage or implementation claimed.


## N-SN v0.2 nyílt technológiai alap és első neurális prototípus / Open foundation and first neural prototype

| ID | Típus / Type | Nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| NSN-PHIL | DEPENDENCY | A filozófiai tanulmány I–VI pontjainak leképezése műszaki invariánsokra; M01–M10 későbbi szintézis díj/visszaosztási alternatívái nem olvadnak össze; tulajdonosi aláírás, egyenlő díjmentes visszaosztás, véges készlet, privacy. / Explicit philosophy mapping; full economics not integrated. | M01–M10, T05–T10 |
| NSN-OPEN | DEPENDENCY | Nyílt jelöltek: libp2p MIT, QUIC RFC9000, libsodium ISC, SQLite public domain core, CometBFT Apache2, NetworkX BSD3, PyTorch/ONNX. Konkrét release SBOM, függőségi licencek, verziók, NOTICE, reprodukció. Repo root LICENSE nem igazolt, nem választunk önállóan licencet. / Verify pinned license and dependencies. | Többgépes prototípus és terjesztés |
| NSN-MLP | IMPLEMENTED EXPERIMENT + TUNE | 37 paraméter/node, lokális 4→6→1 MLP, max16 új minta és 16 jelölt/proposal, két előd; cél 200 ticknél vágott helyi delay; 0,08 SGD és súlykorlát. Mérendő proxy minősége, tanulási ráta, feature, reward/coverage, candidate budget, convergence, CPU/IO, tanulás nélküli kontroll. / Local model, not learned validity. | N1–N5 |
| NSN-REG | DEPENDENCY | [24 konfigurációs első közös mérés](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48665165431): R2, DAG2, NSN_OFF, NSN × 3 profil × H0/H2, 60 tick, egy mag, FCC. Azonos 0,5 ms virtuális selection-charge; külön tényleges selector CPU, később kalibrált költség. / Results pending at initial registration. | N2 funkcionális regresszió |
| NSN-NEXT | BLOCKER | Adaptív elődválasztás nem konszenzus; örökölt DAG2 validáció, T05/H3–H5, full node failure, gazdasági motor, valódi aláírás, modellvesztés és determinisztikus fallback. Lokális tanuló útválasztás/kapcsolatvezérlés/koordináció még hiányzik. / No complete independent protocol yet. | Háromirányú funkcionális paritás |

[Filozófiai és nyílt technológiai koncepció v0.2](NEURAL_SELF_ORGANIZING_NETWORK.md). A 24 eset eredménye csak ellenőrzött futás után értékelhető. / Do not claim superiority before comparable evidence.


### NSN első teljes mérés / Verified first neural comparison

24/24 konfiguráció, 34560 ismételt kérelem, azonos párosított pénzügyi végállapot; 38337 SGD-frissítés, 2691 neural proposal. A NSN oksági elérhetősége 6/6 esetben felülmúlta a DAG2-t, 5/6 esetben a kikapcsolt tanulású NSN-t, 1/6 esetben az R2-P9-et. A nagyobb terhelésű négy esetben a mért neural selector CPU 0,801–0,921 ms/blokk, meghaladva a közös 0,5 ms virtuális díjat. TUNE: CPU-kalibráció azonos hardveren, frissítési minta- és jelöltkeret (83221 kihagyott minta), predikciós cél és konvergencia, tanulás kikapcsolt kontroll, hosszabb/többmagos mérés, tényleges tanuló overlay/koordináció. BLOCKER: változatlan közös T05/H3–H5, fizikai kiesés, tartós modell/fallback, determinisztikus konszenzus és teljes gazdasági motor. / All 24 completed, causal reach gains but cost-adjusted speed not established. See [verified v0.2 report](NEURAL_SELF_ORGANIZING_NETWORK.md#első-ellenőrzött-háromirányú-eredmények--first-verified-three-way-results).


## Háromrendszeres paritási kapu / Three-system functional parity gate

2026-12-10 · OWNER-REQUESTED workflow. Az összehasonlítást mindig azonos ténylegesen integrált funkciók mellett végezzük; a jelenlegi közös cél H2 (T04.1 + Q1/P1 + M1 + growth + H1/H2). A H3–H5, T06–T09, teljes M01–M10 és éles finalitás mindhárom jelöltnél nyitott. Az N-SN v0.2 tanuló elődválasztás, nem teljesen önálló validáció és neurális overlay. A két főkönyvi kontroll és a tanulás nélküli NSN_OFF megmarad.

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item | Kapu / Gate |
|---|---|---|---|
| PARITY-01 | IMPLEMENTED TEST GATE | Közös runner, azonos input hash, pénzügyi hash, teljes posting/foglalás/ACK és CPU/port/él elszámolás. 72 konfiguráció (9 profil/recovery csoport × 4 kalibráció + 4 független értékelés). Seed401 kalibráció, seed402 mérés, azonos runneren; selector saját mért CPU-költsége a közös sorba terhelve. / Matched feature and resource parity with held-out measured selector charges. | Minden integrációs lépcső |
| PARITY-02 | TUNE | A kalibrált átlag nem worst-case; tényleges CPU/charge arány, P95/P99, hosszabb horizont és több mag, azonos és változó topológia, memória/I/O/telemetria/kapcsolatépítés/validáció költsége. / Real cost calibration beyond selector. | T05–T10 |
| PARITY-03 | BLOCKER | H3–H5 replikált állapot és koordinátorátvétel közös integrációja; tényleges fizikai kiesés, T06–T09, gazdasági motor, közös véglegességi feltétel; NSN lokális tanuló overlay/koordináció és fallback. / Full consensus, recovery and economic parity not yet established. | Következő funkcionális kapuk |
| NSN-OPEN | RESOLVED PROJECT LICENSE / TUNE | MIT gyökérlicenc a main és aktív kutatási ágon. Külső függőségek pontos release-licence/SBOM ellenőrzése továbbra is nyitott. / Project license resolved, pinned dependency review pending. | Többgépes prototípus |

[Paritási szerződés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) · [72 konfigurációs futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48668096380). A futás kezdeti rögzítésekor az eredmény még nyitott. / Results pending at initial registration. A korábbi fix-charge eredmények megmaradnak, az új kalibráció nem írja felül azokat.


## N-SN lokális útvonal- és kapcsolatvezérlés / Local learned overlay

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item | Kapu / Gate |
|---|---|---|---|
| NSN-ROUTE | IMPLEMENTED EXPERIMENT + TUNE | Saját 37 paraméteres MLP/node, első-hop sorbanállási megfigyelés, 1/16 mintavétel, max8 érvényes jelölt, korlátozott neurális büntetés. User route, SGD közös CPU-sorban. Mérendő end-to-end reward, tanítási ráta, változtatási arány, mintakeret, tényleges/kalibrált CPU, tartós modell és fallback. / Local MLP routing, charge planning and training; tune target and overhead. | N1–N5 |
| NSN-GROWTH | IMPLEMENTED EXPERIMENT + TUNE | Forrás–cél párok helyi első-hop tapasztalatának megerősítése, 2 epoch, eredeti 268 él megmarad, max8 új él, max1 új él/végpont; közös arbiter és portkeret. A setup aktiválása a CPU-job után. Paraméter, hosszabb horizont, fenntartás, visszabontás, endpoint negotiation, telemetria mérendő. / Local reinforced growth, not MLP, centralized simulator arbiter remains. | N4–N5 |
| NSN-OVERLAY-COST | TUNE + CONTROL | 5 kar (R2/DAG2/NSN_PARENT/NSN_ROUTE/NSN_FULL), 60 konfiguráció; seed401 kalibráció, seed402 független mérés, három profil × H0/H2. Mindegyik kar user-route és growth-arbiter munkája, neurális karok SGD-je terhelt. System/block routing, telemetria, valós I/O és setup költsége továbbra sem teljesen beárazott. / Calibration, ablation and cost limits. | Háromrendszeres paritás |
| NSN-SELFREG | BLOCKER | Neurális koordináció, tartós modell/fallback, elosztott helyi éljavaslat-egyeztetés, dinamikus extra él visszabontás; teljes H3–H5, fizikai kiesés, T06–T09 és M01–M10 mindhárom jelöltnél. / Complete self-regulation, recovery and economic parity not yet established. | Következő integrációs kapuk |

[Neurális overlay dokumentáció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NEURAL_OVERLAY.md) · [Futtatás 48670664205](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48670664205). A teljes mérési eredmény kezdetben nyitott; az NSN_FULL az adott három mechanizmus kísérleti együttese, nem teljes N-SN. / Results initially pending; NSN_FULL denotes only the three experimental mechanisms.


### Lokális neurális overlay első ellenőrzött eredményei / First verified local neural overlay results

[30 H0 eset](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/neural_overlay_h0_verified.jsonl), négy célzott egységteszt sikeres, egyező bemeneti és pénzügyi hash. NSN_FULL seed402: 2763 route SGD-frissítés, 165/45682 (0,36%) eltérő útvonalválasztás. R2/DAG2/NSN_FULL rendszer P95 local75 2510/2540/2580 ms, hotspot 5320/5260/5240 ms, corridor 5870/5870/5750 ms. Mindhárom profilban 0 új lokális gyorsél: az exact endpoint-pair két epoch küszöböt nem érte el egy jelölt sem. Nem igazolt terhelt hálózati aktiválás; a pozitív egységteszt nem helyettesíti. NSN-GROWTH TUNE: hosszabb horizont, exact pár vs helyi célrégió-aggregáció, mintasűrűség és end-to-end feedback; eredeti élek és változatlan fizikai keret, külön kontroll. NSN-ROUTE TUNE: a 0,36%-os döntésmódosítás mellett a teljes CPU DAG2-höz képest +2,73–4,60%; a tanulás hasznát nem tekintjük bizonyítottnak. H2 overlay mérése még folyamatban az ellenőrzéskor. Korábbi paritási kapu 64/72 konfiguráció sikeres, mindhárom H2 csoport ellenőrzött; hotspot/H1 még fut. / H0 overlay cases passed, actual route learning and changes, no integrated growth activation; remaining H2 and one prior H1 group not yet verified. No final ranking.


## N-SN OPEN: három mód, rögzített útvonal- és kapcsolatszám nélkül / Open three-mode alternative

2026-12-10 · OWNER-REQUESTED experimental alternative. A három külön M1 forgalmi osztály és azonos fizikai CPU/port/él keret megmarad, R2/DAG2 és NSN_CLOSED változatlan kontroll. Nincs végleges új protokollparaméter.

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item | Kapu / Gate |
|---|---|---|---|
| PARITY-01 | VERIFIED | 72/72 korábbi közös H0/H1/H2 eset, 103680 ismételt kérelem, azonos input/pénzügyi hash; teljes H2 közös alap, nem végleges konszenzus. | Minden közös lépcső |
| NSN-OVERLAY-COST | VERIFIED + TUNE | 60/60 korábbi overlay eset, 86400 ismételt kérelem; 0 új lokális gyorsél mind a hat held-out NSN_FULL esetben. | N1–N5 |
| NSN-OPEN-ROUTE | VERIFIED H0 + TUNE | Minden elérhető első hop, nincs max8/shortest+2; system dinamikus, block logikai fa fizikai detourral. H0 30/30, max13 jelölt minden osztályban, closed/open P95 2820/2920, 5690/5880, 6230/5620 ms; többlet CPU/forgalom, block detour, route cache és telemetria mérendő. | Közös H2 és későbbi T10 |
| NSN-OPEN-GROWTH | UNIT VERIFIED + TUNE | Nincs +8 vagy +1/végpont cap, fizikai porttartalék és eredeti élek megmaradnak. 4 unit test: 15 jelölt, 3 mód, 10 új él ugyanazon végponton, telített port elutasítása. H0 held-out integrált 0 új él; 60 tick túl rövid a +8 cap terhelt vizsgálatához. Hosszabb horizon, exact-pair/régió aggregáció, setup/keepalive és memória, visszabontás. | N4–N5 |
| NSN-OPEN-COST | TUNE + BLOCKER | Minden arm mindhárom route class CPU-ját kalibrálva fizeti; helper/cache, fizikai kapcsolatfenntartás és telemetria még nem teljesen beárazott; H3–H5, full node failure, model recovery és deterministic fallback közös kapuk. | Funkcionális paritás és T10 |

[NSN OPEN jelentés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NEURAL_OPEN_MODES.md) · [Actions 48672619985](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48672619985). H0 ellenőrzéskor H2 még fut; nem állítunk végleges előnyt.


## Lokális változó térszerkezet / Local adaptive geometry (2026-12-11)

OWNER direction: az NSN három külön kommunikációs üzemmódja, rögzített útvonal-/kapcsolatszám nélkül, költségfigyeléssel. A projektgazda új hipotézise szerint a hálózat csak a szükséges csomópontok körül variálja a 2D/3D/4D logikai struktúrát, és szükség esetén távoli pontokat köt össze. [G0–G6 kutatási terv](NEURAL_ADAPTIVE_GEOMETRY.md) — PROPOSED, nincs még megvalósítás vagy mért előny. / Local mixed-dimensional topology and long-range links are research hypotheses, not a finalized protocol.

| ID | Típus / Type | Nyitott feladat / Open item | Kapu / Gate |
|---|---|---|---|
| NSN-GEO-01 | PROPOSED + TUNE | Rögzített 2/3/4D vs lokálisan változó geometry vs free graph, külön embedding és adjacency ablation; eltérő lokális koordináták közös node ID-n keresztül, no loop/fallback. | N4–N5 |
| NSN-GEO-02 | PROPOSED + TUNE | Költségnormalizált távoli élépítés és csak extra él drain/retirement; RTT, setup, keepalive, CPU, memória, telemetria, port contention, energia; két végpont jóváhagyása és kapacitása; helyi változtatás és hiszterézis. | Hosszú integrált terhelés |
| NSN-GEO-03 | CONTROL + BLOCKER | Azonos szabadságfokú determinisztikus költségalapú kontroll vs tanulás; eredeti stabil élek, M1 három osztály, fizikai keret, gazdasági és konszenzus-szabályok változatlanok. Teljes lokális peer negotiation/fallback, H3–H5 és gazdasági paritás továbbra is nyitott. | Háromrendszeres paritás |


### 4D fogalmi pontosítás / 4D definition clarification (2026-12-11)

OWNER CLARIFICATION: 4D = három térbeli koordináta + azonos blokk-létrehozási időablak (x,y,z,k), nem extra térbeli vagy forgalmi tengely. Az előző geometriai leírás ilyen értelmezése felülírva. Azonos k időréteg, nem kötelező kauzális él vagy véglegesség. A korábbi R2 gördülő 30 s-os távoli előd kontroll külön marad; diszkrét közös ablak, konszenzusidő, clock skew, késői blokkok, index/összefoglaló és költség vizsgálata T07–T09/N4–N5. Az időréteg-alapú távoli előd és overlay gyorskapcsolat külön ablation; csak érvényes korábbi előd, nem visszaírás/ciklus, fizikai költség megmarad. / 4D is spatial 3D plus a shared block-creation time window, not a fourth spatial/traffic coordinate. Window membership is not causality or finality. Time semantics and window size unresolved; no implementation or performance claim. [Updated research plan](NEURAL_ADAPTIVE_GEOMETRY.md).


## N-SN költség–teljesítési idő optimalizálás / Cost–completion-time objective (2026-12-11)

OWNER direction: térbeli, azonos időablakú és kommunikációs döntéseket a működési költség és teljesítési idő kompromisszuma szerint tanuljuk, determinisztikus pénzügyi motor mellett.

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item | Kapu / Gate |
|---|---|---|---|
| NSN-OPEN-ROUTE | VERIFIED | 60/60 open-mode konfiguráció sikeres, 86400 ismételt kérelem, azonos pénzügyi végállapot. H2 closed/open P95 local75 5330/6070, hotspot 9860/9730, corridor 11880/11600 ms. NSN_OPEN új lokális gyorsél 0; a több útvonal előnye nem általános. | Kontroll |
| NSN-CT-01 | IMPLEMENTED EXPERIMENT + TUNE | Két cél C/T; J=(1-w)C+wT, w .2/.5/.8. Két determinisztikusan érvényes explicit előd, 2D/3D/4D/free lokális proposal-policy, közös szimulátor tick 40 tickes ablak, coverage/lag proxy; nem fizikai geometry rebuild vagy consensus clock. | N4–N5/T07–T09 |
| NSN-CT-02 | IMPLEMENTED EXPERIMENT + TUNE | Mindhárom kommunikációs osztály egyszerű vs kereső út, lokális contextual feedback a valódi modellezett packet completion és hop költség alapján; user MLP, hysteresis/exploration; observer CPU átlagkalibráció. Cél: valódi payment completion feedback, cache/telemetria/IO költség. | N4–N5 |
| NSN-CT-03 | IMPLEMENTED EXPERIMENT + TUNE | Forrás–régió aktivitás, konkrét távoli cél megtakarítása, setup és edge-tick maintenance proxy, no fixed edge cap, extra él 3 üres epoch és reservation/queue drain után visszabontható. Eredeti élek megmaradnak. Valódi peer negotiation, kétoldali költség, fizikai RTT, setup/keepalive csomagok és mért negatív nettóhaszon még nyitott. | N4–N5 |
| NSN-CT-04 | TEST GATE | 7 kar × 3 profil × H0/H2 × 2 fázis = 84 eset, 60 tick kalibráció, 120 tick held-out. Normalizált proxy packet-hop+CPU+setup+edge-tick; P95 és költség külön, azonos pénzügyi/input hash. Öt unit test sikeres; első integráció duplicate patch anchor hibán megállt, javított futás elindult. | Közös H2 |
| NSN-CT-05 | BLOCKER | H3–H5, physical node loss, T06–T09/M01–M10, aláírás/finalitás mindhárom jelöltnél; NSN koordinációs tanulás, valódi lokális overlay-geometria, model recovery/fallback és full peer negotiation. Nincs éles fizetési rendszer vagy igazolt általános fölény. | Következő közös kapuk |

[Költség/idő kutatás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NEURAL_COST_TIME.md) · [Javított futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677712415). Az új eredmények az ellenőrzés után értékelhetők. A régi kontrollok és a filozófiai/gazdasági szabályok érintetlenek.


## N-SN költség–teljesítési idő szerinti hat egymásra épülő kapu / Sequential cost-time gates (2026-12-11)

OWNER direction: költség kontra teljesítési idő optimalizálás minden megengedett végrehajtási döntésben, pénzügyi motor determinisztikus. Kisebb egymást követő tesztelt lépcsők, előző kontrollok változatlanok. [Hatkapus dokumentáció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NSN_COST_TIME_SEQUENCE.md).

| ID | Típus / Type | Eredmény, nyitott feladat / Evidence, open item | Kapu / Gate |
|---|---|---|---|
| NSN-OPEN | VERIFIED | 60/60 H0/H2 konfiguráció lezárult, azonos párosított állapot; H2 closed/open P95 local75 5330/6070, hotspot 9860/9730, corridor 11880/11600 ms. Új lokális gyorsél 0, költség még részleges. / Preserve archived controls. | N4–N5 |
| CT1 | UNIT VERIFIED + TUNE | [4 teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677434832), költségkomponensek, súlyozás és Pareto. Az árkoefficiensek hipotézisek, normalizált költség nem UCSN vagy pénz; energia/I/O/telemetria/valós memória mérés nyitott. | Minden kapu |
| CT2 | UNIT VERIFIED + TUNE | [4 teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677758348), helyi célrégió aggregáció, pozitív várható haszon, port guard, eredeti élek, in-flight drain-safe retirement. Kétoldali valós egyeztetés, hop-proxy, epoch/dwell, megtakarítás-vs-tényleges költség, link lifetime és setup. | Integrált N4 |
| CT3 | UNIT VERIFIED + BLOCKER/TUNE | [3 teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677942718), 2D/3D/4D(azonos blokkidőablak)/free parent javaslat, 2 explicit elfogadott előd; producer logikai koordináta. Ablak, clock skew, késői blokkok, kauzalitás, coverage-proxy, candidate CPU; tényleges lokális overlay-geometria átszervezése és konszenzusidő nyitott. | T07–T09/N4 |
| CT4 | UNIT VERIFIED + TUNE | [3 teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678171010), 300 összevetés egzakt kereséssel, bizonyítható alsókorlátos pruning, három osztály, nincs fix next-hop cap. Route cost proxy, cache, pruning arány, weight és valódi hálózat. | N4–N5 |
| CT5 | UNIT VERIFIED + BLOCKER/TUNE | [4 teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678397786), 8/16/32/64 mintavétel, helyi route model snapshot/hash/fallback, jogosult koordinátorrangsor és pre-processing placement. Teljes tartós modell/metric counter replay, tényleges H3 quorum-választás, model/peer recovery nyitott. | N4/H3–H5 |
| CT6 | IMPLEMENTED TEST GATE | [Integrált smoke → hosszabb teszt](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678789531), R2/DAG2/NSN_OPEN/NSN_COST_OFF/NSN_COST, közös H2 és azonos input/fizikai keret, kalibrált selector/3 route/SGD/growth/helper CPU, edge lifetime + setup + memória proxy, sikeres fizetési P95 és Pareto. Eredmény csak ellenőrzés után. | Háromrendszeres paritás |
| CT-FULL | BLOCKER | H3–H5, full node failure, T06–T09, teljes M01–M10, konszenzusidő, tényleges lokális overlay geometry, elosztott egyeztetés, modell helyreállítás; háromrendszeres funkcionális paritás és valódi költségkalibráció. / No production readiness claim. | T05–T10/N4–N5 |

A hat egységteszt-csomag és integráció elkülönített, az első öt célzott kapu sikeres. Nincs végleges protokollparaméter vagy gazdasági szabály változtatva. / No economic rule changes or production protocol selection.


### CT6 ellenőrzött integrált smoke / Verified integrated cost-time smoke

[10 nyers sor](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/cost_time_smoke_verified.jsonl), 18/18 unit + 10/10 integrált konfiguráció sikeres, egyező input/pénzügyi hash; hotspot/H0 seed402 R2/DAG2/NSN_OPEN/NSN_COST_OFF/NSN_COST sikeres fizetés P95 4950/5010/5250/5150/5260 ms, normalizált költség/kérelem 62.117/62.283/65.548/64.692/64.791. NSN_COST 389 proposal: 161/148/64/16 (2D/3D/4D/free); 202574/489331 jelölt (41.40%) pruning, 1449 route SGD update. NSN_COST_OFF jobb mindkét tengelyen a tanuló változatnál ebben a mérésben; CT1/CT3/CT4/CT5 TUNE: objektív súly, proxy-k és keresési költség, mintavétel, neural benefit vs deterministic. CT2: 0 integrált új él/retirement a smoke-ban; hosszú mérések és változó célrégiók szükségesek, célzott teszt nem teljes hálózat. A költség az ismert modellezett hop/CPU/edge lifetime/setup/metadata alapján, nem teljes fizikai energia/I/O/telemetria/valós memória. A hosszabb 5 csoport (50 konfiguráció) csak a sikeres smoke után indult, legfeljebb 2 párhuzamos job. Utolsó ellenőrzéskor 2 fut, 3 sorban áll. / Smoke verified, longer groups running/queued; no final ranking or complete self-organizing system claim.


## NSN szelektív aktiválás / Selective activation (2026-12-11)

OWNER follow-up: az N-SN nyitott szerkezetét megőrizzük; ne legyen szükségtelen neurális munka a jól működő helyi útvonalakon. [Kísérleti terv](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NSN_SELECTIVE_ACTIVATION.md).

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item |
|---|---|---|
| CT6-LONG | VERIFIED/PARTIAL | 50/60 teljes kohorszban, további 8 részleges sor a megszakított corridor/H2 csoportból. A négy teljes hosszú értékelési NSN_COST kar 13 használt, majd biztonságosan visszabontott új élt épített. Az R2-hez képest corridor/H0/w.25: -4.64% modellezett cost, -19.58% sikeres P95; helyi/H2 drágább és lassabb. Nem igazolt általános neural benefit. |
| NSN-SELECT-01 | IMPLEMENTED EXPERIMENT | ALWAYS/OFF/REMOTE/ADAPTIVE: kizárólag USER route MLP aktiválás eltérő; mind a négy kar azonos tanuló parent policy, nyitott overlay, cost growth/retirement, H2 pénzügyi motor. OFF nem a teljes CT6 ablation. |
| NSN-SELECT-02 | TUNE/CONTROL | Forrás lokális region flag + queue pressure, megfigyelt csomag transit/hop és inference-work proxy EWMA, 3% loss margin, periódikus exploration; közös instrumentation, feedback CPU charge. Nem valódi delivery ACK és nem teljes payment time, a route CPU queue wait nincs a feedback célban. Kísérleti paraméter, causal inference korlátozott. |
| NSN-SELECT-03 | TEST GATE | 3 unit + 40 integrált konfiguráció; 60 tick local75/H0 smoke, utána 120 tickes csoportok sorban (max-parallel 1); seed401 kalibráció, seed402 held-out, pénzügyi hash és erőforrás invariánsok. [Actions 48754483827](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48754483827). Eredmény csak ellenőrzés után. |
| NSN-SELECT-04 | BLOCKER | Parent model selective activation, valódi lokális overlay-geometria, teljes model recovery, H3–H5, T06–T09 és teljes M01–M10. A hiányzó CT6 corridor/H2 külön lezárandó; a szelektív kísérlet nem helyettesíti. |



## Blokkpolitika × régióközi kapcsolatszervezés / Structural factorial (2026-12-11)

OWNER direction: az adaptív régióközi kapcsolás és a szabadon választható blokképítés önálló és együttes előnyét kell elkülöníteni a teljes eddig integrált R2-P9/DAG2-höz képest; a puszta route-MLP aktiválás nem elegendő. [Faktoriális terv](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/STRUCTURAL_FACTORIAL.md).

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item |
|---|---|---|
| NSN-STRUCT-01 | IMPLEMENTED TEST GATE | 3×2: R2/DAG2/ST választható blokk-előd, eredeti add-only vs adaptív cost-growth/retire. Mind a hat karban eredeti M1 és azonos helper policy; változatlan pénzügyi motor, fizikai keret, T04.1/Q1/P1/H0–H2. A cost-growth megfigyelésalapú determinisztikus, nem önálló MLP. |
| NSN-STRUCT-02 | CONTROL | ST+cost-growth mellett nyitott routing USER MLP nélkül, majd régióközi MLP-vel; külön parent MLP-off. Külön growth, blokkpolitika, kölcsönhatás, nyitott routing, MLP hatások. A helper változatlan; nem pontos CT6 NSN_COST reprodukció. |
| NSN-STRUCT-03 | TEST GATE | 9 kar × 2 fázis × 6 kohorsz, 108 tervezett konfiguráció. Corridor/H0 60 tick smoke, majd 180 tickes csoportok sorban (max-parallel 1); seed401 60 tick CPU kalibráció, seed402/403 held-out. [Actions 48757288101](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48757288101). Csak teljes egyező input/pénzügyi hash kohorsz értékelhető. |
| NSN-STRUCT-04 | TUNE/BLOCKER | Fizikai RTT/telemetria/IO/energia/actual memory/setup-keepalive, rövid kalibráció vs hosszú tényleges CPU, valódi lokális overlay-geometria és konszenzusidő, H3–H5/T06–T09/M01–M10. Költség proxy, oksági elérhetőség nem finality; külön mért hatások nem statisztikai szignifikancia. |



## Közös determinisztikus hálózatszervezés / Shared deterministic network organization (2026-12-11)

OWNER-approved direction: R2-P9 és DAG-2 elsődleges párhuzamos fejlesztése, az N-SN kutatási mellékág. Az N-SN-ből a költség–idő alapú gyorskapcsolat-életciklus és a nyitott, alsókorlátos pruninggal egyszerűsített determinisztikus routing átvehető; a saját blokképítési szabályok és a pénzügyi motor nem változnak.

| ID | Típus / Type | Követelmény, nyitott feladat / Requirement, open item |
|---|---|---|
| DNET-01 | IMPLEMENTED TEST GATE | Hat kar: R2/DAG2 eredeti, cost-growth, cost-growth+open OFF. Eredeti P9 és DAG2 selector, M1 három osztály, közös H2/fizikai kapacitás; nulla neurális inference/SGD, pénzügyi/input hash és teljes invariánsok. A kilenckaros korábbi builder változatlan, külön runner. |
| DNET-02 | TUNE/CONTROL | Első corridor/H0 60 tick, 12 konfiguráció, [Actions 48777839726](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48777839726). Csak lezárt smoke után külön hosszabb futás. Az OFF observer és modellobjektumok még jelen vannak; ezek költségét mérni, később egyszerűsíteni. A helyi és hibainjektálásos teljesítmény, setup/keepalive/IO/energia/telemetria/valós heap továbbra is nyitott. |
| DNET-03 | BLOCKER | H3–H5, T06–T09, teljes M01–M10 és éles véglegességi paritás mindkét fő architektúránál. Nem választunk protokollt egyetlen smoke alapján. |

[Dokumentáció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DETERMINISTIC_NETWORK.md). A korábbi N-SN adatok és a kontrollok megmaradnak; jelenleg egyetlen új integrációs ellenőrző futás.
