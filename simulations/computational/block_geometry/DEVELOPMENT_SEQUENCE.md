# UCSN — Fejlesztési sorrend / Development sequence

2026-12-10 · Elfogadott kutatási irány / Approved research direction

## Magyar

A funkcionalitás, pénzügyi konzisztencia és hálózati élőképesség elsőbbséget élvez a további általános sebességoptimalizálással szemben. Az R2-P9 és a szabad DAG-2 párhuzamos integrált kutatási jelöltek. Minden új közös funkciót mindkét főkönyvi adapter alatt ellenőrzünk, nem várunk T10-ig a DAG-2 integrációjával. A közös modulokat főkönyvi adapter mögött, újrafelhasználhatóan kell kialakítani. Ez nem végleges protokollválasztás.

### Sorrend

1. A meglévő T01–T04.1 és I01–I05.1 eredmények megőrzése.
2. T05: régióközi atomi teljesítés, elosztott foglalás és commit/abort, hibakezelés.
3. T06: nettósított állapotfrissítés, az eredeti tranzakciók, jutalékok és aktivitás megőrzésével.
4. T07–T09: hitelesített állapotbizonyítás, időkapcsolati szinkronizáció, elosztott tárolás és helyreállítás. A T05–T06 után a gazdasági motor fejlesztése ezekkel párhuzamosan is megkezdhető.
5. A teljes UCSN gazdasági motor integrálása az elfogadott gazdasági szabályok és a még nyitott gazdasági kutatási kérdések figyelembevételével. Kibocsátás, jutalék, visszaosztás, referenciaforgalom, aktivitás, jogosultság és üzemeltetési díj.
6. T10: végső integrált R2-P9 / DAG-2 összehasonlítás, teljes gazdasági terhelés, azonos konszenzus- és rendelkezésreállási feltételek, azonos erőforráskeretek; tartós üzem, kiesések, helyreállás és skálázás.
7. Célzott optimalizálás a mért szűk keresztmetszetek alapján: CPU, memória, hálózati forgalom, tárhely, késleltetés és energiaigény.

### Menet közben felmerülő kérdések

Minden új hibát, ötletet vagy szűk keresztmetszetet értékelni kell, majd külön dönteni a kezelés időzítéséről. A helyes működést vagy a következő lépés érvényességét akadályozó hibákat előbb kezeljük. A pusztán teljesítményt javító, nem blokkoló változtatásokat indokolt esetben dokumentáljuk és elhalasztjuk az integrált mérések utánra. Új kutatási hipotézis nem válik automatikusan elfogadott protokoll- vagy gazdasági szabállyá. A korábbi mérési állományok változatlanok, az összehasonlító kontrollok megmaradnak.

Következő lépés: T05. A jelen dokumentum nem állítja, hogy a T05 vagy a teljes gazdasági integráció elkészült.

## English

Prioritize functionality, financial consistency and network liveness over further general performance tuning. Integrate R2-P9 and free DAG-2 in parallel through reusable ledger adapters; verify every new shared function under both ledgers rather than deferring DAG-2 until T10. This is not a production protocol decision.

Complete T05 (atomic cross-region settlement and distributed reservation/commit/abort), T06 (net state updates retaining original transaction and fee records), and T07–T09 (authenticated state proofs, temporal synchronization, distributed storage and recovery). Economic engine development may proceed in parallel with T07–T09 after T05–T06. Integrate the complete UCSN economic engine before T10, then compare both systems under matched resources, settlement and availability assumptions, sustained workloads, failure/recovery and scaling tests. Optimize measured CPU, memory, network, storage, latency and energy bottlenecks afterwards.

Evaluate emerging issues individually and decide when to address them. Fix correctness or dependency blockers before relying on affected results; document and defer non-blocking performance work where appropriate. New hypotheses are not automatically adopted rules. Preserve earlier experiments and controls. T05 is next, not yet completed.

## Kapcsolódó kutatás / Related research

- [R2 kiválasztása / R2 selection](R2_SELECTION.md)
- [I01 összehasonlítás / comparison decision](I01_R2_DAG2_integrated/COMPARISON_DECISION.md)
- [T04.1 többes foglalás / multiple reservations](T04_1_multiple_reservations/README.md)
- [I04.1 P9 optimalizálás / exact optimization](I04_1_exact_P9/README.md)
- [I05.1 CPU és blokk-összevonás / CPU and batching](I05_1_capacity_and_batch/README.md)

- [DAG kibocsátási méretezés és oszthatóság / DAG emission scaling and divisibility](DAG_ECONOMIC_SCALING.md) — PROPOSED research dependency: T07–T09 consensus clock and emission units; parameter comparison before economic integration; no change to T05–T06 order or existing accepted economic rules.


## Integrált regressziós követelmény / Integrated regression requirement (2026-12-10)

A projektgazda kérése szerint az új mechanizmus célzott ellenőrzése után minden további fejlesztési szakaszban kötelező az addig megvalósított teljes technológiai rendszer közös szimulációja. A T05–T10 sorrend változatlan. A közös motor minden új integrációs lépcsőjében R2-P9 és DAG-2 azonos tranzakciókat, fizetési szándékokat és erőforráskereteket kap. A kommunikáció, adaptív útvonalvezérlés, regionális feldolgozás, fedezetfoglalás, hitelesítés, blokképítés és terjesztés közös CPU/port/élkapacitásból fogyaszt; csak az aktuálisan valóban implementált modulok számítanak integráltnak. A különálló pilotok egység- és hibakeresési tesztként megmaradnak, de nem igazolják a teljes rendszer teljesítményét. Az orákulumos elszámolás kontroll, nem végleges protokoll vagy hitelesített véglegesség. A rendszerfizetési kapacitás 0/1/2 egységes, megosztott és használaton kívül kölcsönözhető változatai, valamint az útvonal-diverzitás külön összehasonlítandók; ez nem végleges erőforrás-foglalási vagy gazdasági jogosultsági szabály.

Following the project owner's request, each new mechanism must be tested both locally and within the accumulated implemented technology. Keep the T05–T10 sequence. Develop and continuously test both ledger adapters in the common engine; at every integration gate and T10 both receive matched workloads and resource budgets; communication, adaptive routing, regional processing, holds, verification, block construction and dissemination share CPU/link/port capacity. Isolated pilots remain diagnostic tests, not whole-system evidence. Oracle settlement is a control, not finality. Compare borrowable 0/1/2-unit system-payment capacity reservations and route diversity, without changing economic entitlements or finalizing a resource policy.

Kísérleti ág / experimental branch: [integrált ütemezés és regressziós kapuk / integrated scheduling and regression gates](https://github.com/neero03gds-a11y/UCSN-Coin/tree/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling). Az ág kísérleti, nincs a main-be egyesítve / not merged into main.

## Korábbi R2-P9 elsődleges integráció és logikai fizetési útvonalak / Historical R2-P9 first integration and logical payment routes (2026-12-10)

Történeti döntés: a főkönyvi fejlesztési sorrendet az alábbi párhuzamos integrációs felülvizsgálat felülírja; az útvonalkutatás eredményei érvényesek saját kísérleti feltételeik mellett. / Historical decision: the ledger development order is superseded by the parallel integration revision below; routing evidence remains intact.

Projektgazda által jóváhagyott fejlesztési irány: a meglévő modulokat egy közös, futtatható R2-P9 rendszerbe kell szervezni. A következő útvonalkísérletben forrás–cél páronként egy stabil szerepkörű, kizárólag rendszerfizetési logikai útvonalat (jutalék, közösségi kiosztás, önfenntartás), egy vagy két dinamikusan közösen használható útvonalat, valamint az összes többi jelöltet felhasználói tranzakciók számára kell vizsgálni. A rendszerútvonal szerepköre fix, fizikai leképezése torlódás, topológiaváltás vagy kiesés esetén átszervezhető. Az útvonalak és fizikai kapacitások nem azonos fogalmak: közös port-/él-/CPU-keret, nincs mesterséges többletkapacitás. A blokkok és hitelesítési üzenetek továbbítása nem maradhat kiszorítva. Külön mérendő a kizárólagos rendszerútvonal, a dinamikus osztályváltás, az útvonalátfedés, a helyreállás és a hiányos útvonal-diverzitás; a konkrét küszöbök és 1/2 dinamikus útvonal kiválasztása kutatási paraméter. Az útvonalszerep nem ad új gazdasági jogosultságot.

Az útvonalkísérlet után a következő kötelező munkafolyamat a teljes eddig megépített rendszer összeállítása és ismételt integrált szimulációja, a hibák feltárása, javítása, regressziója; T05–T09 hiányzó funkciók és M01–M10 fokozatos beépítése ugyanebbe a motorba. Nem tekintjük késznek a nem implementált funkciókat. Az izolált egységtesztek csak diagnosztikai célt szolgálnak. A DAG-2 teljes portolása és azonos feltételű összevetése csak ezután következik. A korábbi mérési állományok változatlanok. Első filozófiai tanulmány: II/10 önfenntartás, 14–17 egyenlő és díjmentes visszaosztás, 28–29 egyszerűség/autonómia — megőrzés és technológiai kiegészítés.

Approved development direction: assemble existing modules into one runnable R2-P9 system. Test one exclusively system-payment logical route per source/destination pair, one or two dynamically shared routes, and remaining candidates for user transactions. System role is fixed but its physical mapping may change with congestion, topology changes or outages. Routes do not create extra capacity: share existing port/link/CPU budgets; block and verification traffic must not be starved. Measure exclusivity, dynamic class changes, overlap, recovery and insufficient route diversity. Thresholds and one/two shared routes are experimental. After routing tests, assemble the accumulated system, run integrated simulations to expose defects, repair and regress, and progressively integrate missing T05–T09 functions and M01–M10 in the same engine. Port shared modules to DAG-2 only after this and compare under matched conditions. Preserve archived results. No economic entitlement or final protocol parameter is changed. Reconciliation: preserve sustainability, equal fee-free distribution, simplicity and autonomy (first study §§10, 14–17, 28–29).


## Elkülönített 8+1+1 kommunikációs üzemmód / Separate 8+1+1 communication modes (2026-12-10)

A projektgazda által jóváhagyott új kutatási irány a tranzakciók, rendszerfizetések és blokkterjesztés külön útválasztási és várakozási üzemmódja, közös fizikai port-/él-/CPU-kapacitással. A rendszerútvonal és az elágazó blokkterjesztés nem fogyaszt pozíciót a tranzakciós algoritmus legfeljebb nyolc jelöltjéből. Terhelés esetén dinamikus átjárhatóság és kapacitásmegosztás vizsgálandó. Ez kiegészíti a korábbi logikai útvonalkutatást; nem tíz független fizikai útvonal előírása. A blokkokban továbbított lokális térképadat és a geometriai irányválasztás külön kutatási változatként marad.

A 36 konfigurációs integrált mérésben az elkülönített, térkép nélküli M1 változat mindhárom forgalmi profilon javította az orákulumos fizetési késleltetést és csökkentette az adatforgalmat, de a teljes blokkeljutás két profilon lassult. A térképes változatok nem adtak általános előnyt. M1 javasolt reprodukciós integrációs alap (mérnöki választás, nem végleges protokoll vagy gazdasági szabály); M0/M2/M3 kontrollok. A T05–T10 sorrend és a teljes közös rendszer összeállításának kötelezettsége változatlan. Az új üzemmódok vezérlési és hitelesítési költsége, blokkterjesztési szűk keresztmetszet, fizikai kiesés, tartós döntések és M01–M10 integráció továbbra is nyitott. Első tanulmány: II/10,14–17,28–29 megőrzés és technológiai kiegészítés.

Approved research direction: separate transaction, system-payment and dissemination routing/queues, sharing physical resource budgets and allowing load-triggered crossover. System and dissemination do not consume the eight transaction candidate positions; this is not a requirement for ten independent physical paths. Compare block-carried local maps and geometric routing separately. The verified 36-case experiment finds lower oracle payment latency and hop traffic for M1, with slower all-peer propagation in two profiles; maps show no general advantage. M1 is a proposed reproducibility baseline, not a finalized protocol. Preserve the controls and T05–T10 sequence; actual verification, durable settlement, failures and the economic engine remain open.

[8+1+1 kutatás és mérési eredmények / 8+1+1 research and results](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/THREE_MODES.md) · [Actions](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48642625216).

## M1 integrációs alap jóváhagyása / M1 integration baseline approval

Az M1 elfogadása megmarad, alkalmazása mindkét főkönyvi adapterre kiterjed. / M1 approval remains; apply to both ledger adapters.

2026-12-10 · ACCEPTED research baseline. A projektgazda jóváhagyta az M1 (elkülönített 8+1+1 kommunikációs üzemmód, kötelező blokktérkép nélkül) használatát a közös R2-P9 rendszer további integrációjához. M0/M2/M3 változatlan összehasonlító kontroll; a térképes irányválasztás opcionális kutatás. A következő fejlesztési kapu a T05 hitelesített fedezeti és tartós döntési mechanizmusának beillesztése a közös erőforrásmodellbe, majd integrált hibafeltárás és regresszió. A portkvóták, útvonalparaméterek és végleges protokoll nem lezártak; gazdasági szabály nem változik. A korábbi mérések megmaradnak.

The project owner approved M1 as the R2-P9 integration research baseline, without mandatory block maps. Preserve M0/M2/M3 and optional map research. Next gate: integrate T05 authenticated funding and durable decisions into the shared-resource engine, followed by integrated defect discovery and regression. No final quota, routing, consensus or economic rule is adopted; archived measurements remain unchanged.


## Kötelező hangolási nyilvántartás / Mandatory tuning register

2026-12-10 · ACCEPTED workflow. A projektgazda kérése szerint minden korábbi és új lépcsőnél rögzíteni kell a későbbi hangolási igényt, mérési bizonyítékot, kezelési időpontot és a megőrzött kontrollt. A [TUNING_REGISTER.md](TUNING_REGISTER.md) a közös nyilvántartás. A helyességi/függőségi akadályokat (BLOCKER) az érintett kapu előtt kezeljük; a nem blokkoló teljesítményhangolást (TUNE) a közös integrált rendszer összeállítása után végezzük, kivéve azokat a célzott összehasonlításokat, amelyek a geometriai irány folytatásáról döntenek. A hiányzó funkciók (DEPENDENCY) nem tekinthetők hangolásnak. Az add-only kapcsolatépítés a további integrációban megőrzött kísérleti változat, nem végleges kapcsolatszám vagy kapacitásszabály. A meglévő 36-es növekedési mátrix és kontrollok változatlanok.

Record tuning needs, evidence, treatment gate and archived controls after every stage in the [TUNING_REGISTER.md](TUNING_REGISTER.md). Resolve correctness/dependency blockers at their gate; defer nonblocking performance tuning until the common integrated system, except targeted comparisons necessary to decide whether geometry is worth pursuing. Missing functions are dependencies, not tuning. Preserve add-only connection growth as an experimental integration variant; no final growth cap or resource rule is adopted. Preserve all prior measurements.

## Párhuzamos integráció visszaállítása / Restore parallel integration (2026-12-10)

ACCEPTED — projektgazda döntése. A geometriai irány nem öncél: minden T05–T10 és gazdasági integrációs kapunál mindkét főkönyvi adapter azonos funkciókat, workloadot, hibatrace-t és erőforráskorlátokat kap. A korábbi R2-first döntés fejlesztési sorrendje felülírva; M1, add-only kutatási változat, T05 funkcionális BLOCKER-ek és a hangolási nyilvántartás változatlan. A T05 H3–H5 célzott eredményei nem tekinthetők egyik teljes rendszerbe integráltnak. Külön kezelendő a főkönyvi DAG és a kommunikációs overlay. Javasolt faktoriális mérés: R2-P9/FCC, DAG-2/FCC, R2-P9/szabad overlay, DAG-2/szabad overlay; azonos csomópont-, él-, port-, CPU-, I/O-, hibamodell, gazdasági és véglegességi feltételek; mérni a geometriai többletköltséget, teljesítményt, állapotbizonyítási és helyreállítási értéket. A négyes mátrix kutatási módszer, nem új elfogadott konszenzusszabály. Ha a geometria nem igazol mérhető vagy funkcionális előnyt, egyszerűsíteni vagy elhagyni kell; az elfogadott közös gazdasági modell megmarad. A nyers korábbi eredmények érintetlenek.

ACCEPTED owner decision: restore parallel ledger integration now. Use shared modules and compare matched R2-P9 and DAG-2 at every T05–T10/economic gate; do not assume geometry superior. Distinguish ledger graph from communication overlay. Proposed factorial control: R2-P9/FCC, DAG-2/FCC, R2-P9/free overlay, DAG-2/free overlay with matched resources, faults and correctness/finality conditions. Preserve M1, growth experiments, tuning and functional blockers. H3–H5 focused results are not integrated evidence. Retain prior records. Simplify or drop geometry if it cannot demonstrate meaningful benefit. No new economic rule.


## Harmadik párhuzamos kutatási irány / Third parallel research direction (2026-12-10)

ACCEPTED owner research requirement: R2-P9, DAG-2 and an independently designed neural self-learning/self-regulating architecture are three competing integrated research directions. The earlier two-ledger gate remains a control, now expanded to a three-candidate gate once the neural adapter reaches functional parity. The third architecture must inherit the existing UCSN requirements and demonstrate competitiveness, not presumed superiority. [N-SN v0.1 architecture proposal](NEURAL_SELF_ORGANIZING_NETWORK.md) specifies the provisional design, N0–N5 research sequence and matched comparison contract. Learning is limited to admissible proposal and execution choices; deterministic financial validity and consensus safety remain mandatory. No production protocol, economic rule, neural architecture or name is finalized. Preserve all prior evidence and factorial controls; record new blockers and tuning requirements in the tuning register.

A projektgazda kérése szerint három egyenrangú kutatási irány: R2-P9, DAG-2 és önálló neurális öntanuló/önszabályozó rendszer. A kétadapteres integráció és a faktoriális kontroll megmarad; a harmadik változat funkcionális paritásának elérésekor minden kapu háromirányú összehasonlítássá bővül. A [neurális architektúra v0.1 javaslata](NEURAL_SELF_ORGANIZING_NETWORK.md) tartalmazza a tervezési elveket, N0–N5 kutatási sorrendet, mérési szerződést. A tanulás csak megengedett végrehajtási és javaslati döntéseket befolyásolhat, a gazdasági és konszenzus-érvényesség determinisztikus. A harmadik modell még nem implementált; fölénye nem igazolt. Az N-SN munkanév, nem végleges protokoll vagy gazdasági döntés.


## Kötelező háromrendszeres paritási kapu / Mandatory three-system parity gate

ACCEPTED owner instruction (2026-12-10): minden lépcsőben előbb azonos tényleges funkcionális állapot és azonos input/erőforrás/finalitási feltétel, utána teljesítmény-összehasonlítás. A jelenlegi közös H2 szint M1, regionális munkamegosztás, add-only, T04.1 foglalás, T05 Q1/P1 és H1/H2 actor-helyreállítás; H3–H5, T06–T09 és teljes gazdasági motor még egyik jelöltnél sem integrált. N-SN jelenleg tanuló parent policy a közös DAG2 validátorral, nem teljes neurális rendszer. A [háromrendszeres paritási szerződés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) meghatározza a közös runner és költségkalibráció ellenőrzéseit. Az N-SN tanulás nélküli kontroll és az R2/DAG2 overlay faktoriális kontroll megmarad. A 72 konfigurációs mérés indulása nem igazolt végeredmény. Következő közös kapu a H3–H5 integrálása, az N-SN saját adaptív mechanizmusainak külön fejlesztésével; csak egyenlő képesség mellett értelmezünk rangsort. Minden eltérést és hangolási igényt a TUNING_REGISTER.md tartalmazzon.

Apply matched functional parity at every gate before comparative performance claims. Common H2 capabilities and limitations are explicit; H3–H5, T06–T09 and full economics remain open for all. NSN is a learned parent policy on the shared DAG2 validator, not yet full neural architecture. Calibrate selector CPU on independent workloads; preserve deterministic and learned-off controls, record all gaps and tuning requirements. No production protocol selection.


## N-SN egymást követő költség–idő kapuk / Sequential N-SN cost-time gates (2026-12-11)

OWNER direction: az N-SN teljes megengedett végrehajtási terében a költség és teljesítési idő optimalizálása, térben 2D/3D és 4D=3D+azonos blokk-létrehozási időablak, hosszú gyorskapcsolatok, egyszerűsített kommunikáció és önszabályozás. A három kommunikációs üzemmód marad, rögzített útvonal-/kapcsolatszám nélkül. A gazdasági és konszenzus-érvényességi szabályok nem tanulhatók. Hat egymásra épülő kapu: költségmodell, gyorsélek, tér-idő előd, kommunikáció, önszabályozás, közös integráció. Az első öt célzott kapu sikeresen futott; a [hatkapus kutatási jelentés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NSN_COST_TIME_SEQUENCE.md) a tényleges megvalósítást és korlátokat rögzíti. A hatodik integrált smoke sikerét követheti hosszabb H0/H2 vizsgálat. Korábbi R2/DAG2/NSN_OPEN és tanulás nélküli kontroll megmarad. H3–H5, T06–T09 és teljes M01–M10 mindhárom jelölt közös funkcionális kapui; nincs éles protokoll vagy teljes önszerveződés igazolva.

Sequential cost-time optimization gates approved: normalized objective, cost-aware long-range links, spatial/temporal parent proposal, routing simplification, self-regulation, matched integration. First five targeted tests completed; smoke gates longer integrated evaluation. Preserve all prior controls, deterministic finance/validity and unresolved shared functionality. No production protocol selection.


## Visszatérés a két fő architektúrához / Return to the two primary architectures (2026-12-11)

OWNER direction: az R2-P9 és az integrált DAG-2 marad a két elsődleges párhuzamos fejlesztési irány. Az N-SN kutatási mellékág; korábbi eredményei és kontrolljai megmaradnak, teljes megvalósítása nem feltétele a fő T05–T10 sorozatnak. A projektgazda az N-SN-ből származó determinisztikus hálózatszervezés hasznosítását jóváhagyta: költség–idő alapú régióközi gyorsél-építés, csak új extra élek drain-safe visszabontása, nyitott és egzakt pruninggal egyszerűsített routing, neurális inference/SGD nélkül. Eredeti M1 három osztály, fizikai CPU/port/él keret, R2-P9 és DAG2 saját parent szabály, közös pénzügyi motor és érvényességi feltétel változatlan. Az új mechanizmus még ellenőrzendő az eredeti két blokkpolitikán. [Hatkaros közös integráció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DETERMINISTIC_NETWORK.md), [első smoke](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48777839726). Egy mérési csoport, ellenőrzés és dokumentálás, majd csak utána új lépcső. H3–H5, T06–T09, teljes M01–M10 és véglegességi paritás továbbra is közös kapuk. Nincs végleges protokollparaméter vagy éles hálózat kijelölve.

Owner-approved primary development is R2-P9 versus integrated DAG2. N-SN is retained as a research side branch, not a prerequisite. Reuse its deterministic cost-aware regional link lifecycle and open pruned routing on both original ledger policies. Validate sequentially under shared H2 and physical resource budgets; no neural inference/training or financial-rule changes. Preserve all prior evidence and controls, and return to shared T05–T10/economic integration after evaluating this step.
