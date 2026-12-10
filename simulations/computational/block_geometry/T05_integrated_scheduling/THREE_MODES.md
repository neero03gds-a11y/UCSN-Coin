# R2-P9 — 8+1+1 kommunikációs üzemmódok és blokktérkép / 8+1+1 routing modes and block map

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · R2-first integration.

## Magyar

A projektgazda kérése: a tranzakciók nyolc útvonaljelöltje, a rendszerfizetési útvonal és a blokkterjesztés önálló feladatként, külön várakozási sorral működjön. A 8+1+1 logikai megkülönböztetés, nem tíz független fizikai útvonal. Közös fizikai kapacitás; indokolt torlódás esetén dinamikus átcsoportosítás. A blokkban hordozott lokális térkép irányválasztási értékét is vizsgáljuk.

### Összehasonlított változatok
- M0: K1 kontroll, az eddigi közös nyolcjelöltes útválasztás és egy rendszerportegység.
- M1: három üzemmód, térkép nélkül.
- M2: M1, a blokkokban továbbított és hash-be kötött lokális térkép, változatlan M1 útválasztás; a térképadat többletköltségének kontrollja.
- M3: M2 + lokális, geometriai tranzakciós útkeresés, elégtelen információnál visszatérés az eredeti jelöltalgoritmushoz.

M1–M3: a rendszerfizetés saját, stabil FCC gráfon számított útvonalat használ. Érvénytelenné váláskor újraválasztás; 20 tick határon nagy torlódásnál (>2 költség/hop, legalább 25% arányelőny) a tranzakciós jelöltútvonalra válthat. A blokkterjesztés a meglévő stabil BFS terjesztési fa közvetlen éleit használja, nem futtat végpontközi tranzakciós keresést. A terjesztés nem egyetlen pont–pont út: minden forrás saját elágazó fán küld. Az I01 stabil gráfja nem veszít fizikai csomópontot ebben a kísérletben. A tranzakciók legfeljebb 8 jelöltből választanak (M3-ban a térképes első kísérlet ezt megelőzheti); e két külön üzemmód nem fogyaszt jelöltpozíciót a tranzakciós listából. Ugyanazt a fizikai élt ettől még mindhárom használhatja.

Az élenkénti három FIFO-sor közös, változatlan 2 csomag/irányított él/tick és 4 csomag/port/tick kereten verseng. Natív portkvóta: 2 tranzakciós, 1 rendszer, 1 blokk csomag/tick. A natív körök után a sorban maradt forgalom a fel nem használt kapacitást kölcsönözheti; forgó sorrend. Ez nem garantált végpontközi sávszélesség vagy független fizikai csatorna. A kvóták, költségküszöbök és 20 tick kísérleti választások; nem végleges szabályok.

### Lokális térkép
A blokk származási csomópontja és stabil szomszédai (FCC fizikai koordináta és csomópontazonosító) binárisan kódolt, 3+8*n bájtos adatrészben kerülnek a blokkhoz. Az adatot a blokkhash-be kötjük a nonce származtatásával; a teljes elfogadáskor a fogadó ellenőrzi és tanulja meg. A blokk meglévő logikai koordinátája és szülőhivatkozásai ettől különböznek. A változó torlódást, dinamikus gyorskapcsolatokat és elérhetőséget nem fagyasztjuk bele a blokkba. A térképadat valós bájtmérete növeli a modellezett blokk- és fragmentumméretet. A jelen modellben a szimulátor közös blokk-adatobjektumokat használ, nincs valódi hálózati szerializáció; a helyességi ellenőrzés kísérleti rosterre épül, nem kriptográfiailag hitelesített elosztott topológiai protokoll.

M3: a küldő a saját, elfogadott blokkokból tanult szomszédsági térképe alapján legfeljebb 12 lépéses, célhoz szigorúan közeledő, ciklusmentes útvonalat tervez. Nem olvassa más csomópontok térképtárát. Hiányos térkép vagy lokális minimum esetén az eredeti nyolcjelöltes algoritmust használja. Ez forrásoldali lokális ismereten alapuló úttervezés, nem hoponként újratervező elosztott protokoll. A célkoordináták ismert rosterből származnak. A P9 blokk-elődválasztás változatlan. Az útkeresés processzoridejét mérjük (a módok eltérő ellenőrzési kódköltséget is tartalmaznak), de ezt és a térképtanulás költségét még nem terheljük vissza a közös szimulált CPU-keretbe. A jelenlegi I05 elődválasztási CPU-díj és tranzakciófeldolgozás megmarad.

### Ellenőrzés és következő kapu
5 célzott teszt, 4 rövid integrált konfiguráció pontos ismétléssel, 36 teljes konfiguráció (3 mag, 3 profil, 4 mód). Pénzmegmaradás, azonos állapothash, lezárt foglalások, P9 egzakt audit, teljes blokkbefogadás, port/él limitek, térképes blokkhash és bájtelszámolás ellenőrzése. Mérendő: P95 fizetés és blokkterjesztés, hop-forgalom, üzemmódonkénti útvonal-CPU, kölcsönzött kapacitás, térkép-méret és fallback. Csak ténylegesen ellenőrzött futási eredmények kerülhetnek a jelentésbe.

Nem integrált: T05.3 valódi quorum/napló, M06 és teljes gazdasági motor, fizikai csomópontkiesés és decentralizált térképhitelesítés. A közös R2-P9 rendszer folyamatos integrációja a fejlesztési főirány. Első tanulmány: II/10,14–17,28–29 fenntarthatóság, egyenlő és díjmentes visszaosztás, egyszerűség/autonómia — megőrzés és technológiai kiegészítés.

## English

Compare M0 (K1), M1 (three independent modes), M2 (M1 + hash-bound local physical neighbor map in blocks, no routing change), M3 (M2 + local-map transaction path planning). Transaction candidates remain capped at eight; system payments have a separate stable FCC path, with congestion-triggered crossover, and block dissemination uses direct stable BFS tree edges. The three logical modes do not imply ten independent physical routes. Separate FIFO queues share the unchanged physical 4-port/2-edge packet budgets; native 2/1/1 port quotas and overflow borrowing with rotated class order. The block map contains producer and stable physical neighbor IDs/coordinates, 3+8*n bytes; bind to block hash and account for fragmentation, learn after acceptance. Distinguish ledger geometry from physical peers. Source-side greedy planning only uses learned local maps, known target coordinates and strictly decreasing geometric distance, bounded to 12 hops, with fallback to eight candidates. No hop-by-hop distributed replanning or live topology authentication yet. I05 shared CPU and R2-P9 exact audit retained; measure route CPU but do not yet debit it or map learning from virtual budgets. No real T05.3 quorum or M06 integration, physical node failure, or final protocol decision. Five unit tests, four reproducible short cases, 36 full cases. Preserve economics and first-study principles (§§10,14–17,28–29).


## Ellenőrzött eredmények / Verified results

[Actions futtatás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48642625216), head ec1e7bc4f610a5cba4b371c9992fbf810a5ef573. Mind a négy job sikeres: 5 célzott egységteszt, 4 rövid konfiguráció és pontos újrafuttatás, 36/36 fő konfiguráció (155 520 ismételt szintetikus kérelem, 4320/eset). A pénzügyi végállapot egyezik az adott párosított kontrollal; lezárt foglalások, P9 audit és teljes blokkbefogadás teljesül. A rövid és teljes futtatás külön állomány. [36 naplósor](three_modes_full_summary.jsonl), [4 rövid naplósor](three_modes_smoke_summary.jsonl). A CSV-k az Actions artifactokban találhatók.

| Profil | Mód | Rendszer P95 ms | Azonnali P95 ms | Minden peer P95 ms | Hop kB/kérelem | Rendszer határidős/2580 |
|---|---|---:|---:|---:|---:|---:|
| local75 | M0 | 5896,67 | 5776,67 | 8390 | 30,19 | 801 |
| local75 | M1 | 620 | 563,33 | 7320 | 22,50 | 2580 |
| local75 | M2 | 643,33 | 580 | 7610 | 23,03 | 2580 |
| local75 | M3 | 530 | 480 | 7790 | 22,97 | 2580 |
| hotspot | M0 | 6430 | 6323,33 | 7616,67 | 29,20 | 369 |
| hotspot | M1 | 2020 | 1976,67 | 8173,33 | 23,47 | 597 |
| hotspot | M2 | 1950 | 1893,33 | 8546,67 | 24,10 | 680 |
| hotspot | M3 | 1983,33 | 1933,33 | 8903,33 | 24,12 | 565 |
| corridor | M0 | 7566,67 | 7273,33 | 8306,67 | 32,04 | 298 |
| corridor | M1 | 3700 | 3606,67 | 9070 | 27,28 | 299 |
| corridor | M2 | 3930 | 3883,33 | 9590 | 28,28 | 283 |
| corridor | M3 | 4013,33 | 3920 | 10693,33 | 29,04 | 276 |

A külön üzemmódok együttes bevezetése M1-ben minden profilon rövidíti a fizetési időt és csökkenti a hop-forgalmat, de a teljes blokkeljutás hotspot és corridor alatt lassabb. Ez kombinált kezelés: útválasztás, közvetlen faélek és osztályonkénti sor/kvóta egyszerre változott; egyéni okhatás nem bizonyított. A mérés orákulumos elszámolási idő, nem véglegességi TPS. A blokkterjesztés M1-ben mind a 681 912 továbbítási üzenetnél egy fizikai hop; nincs végpontközi jelöltkeresés, de a teljes terjesztési fa több hopból áll. A rendszerútvonal 249 torlódásfüggő átirányítást mutatott az M1 kilenc esetében.

A térképes M3 kilenc futásában 122 796 felhasználói útkeresési kísérletből 94 632 sikeres geometriai út (77,06%), 28 164 fallback. A 3821 térképes blokk összesen 281 823 bájt eredeti térképadatot hordoz (73,75 B/blokk; a továbbítási költség a fragmentumokkal külön nő). M2 a térképadat önálló hatásának kontrollja; M3 normál forgalomban gyorsabb, de erősebb torlódásnál nincs általános előny. A mért felhasználói útkeresési process CPU M2: 2511,95 ms / 122 713 küldés ≈20,47 µs/küldés, M3: 4567,76 ms / 122 796 ≈37,20 µs/küldés. Az útkeresési mérés tartalmazza a validáció és mérőszámok kódköltségét, a térképtanulás és a CPU-keretbe visszacsatolás nincs benne. Nem tekinthető hardverkapacitás-mérésnek.

Mérnöki javaslat: M1 az egységes R2-P9 integráció következő reprodukciós kiindulópontja; M0 és M2/M3 megőrzött kontrollok, a lokális térkép opcionális további kutatás. A felhasználó által jóváhagyott 8+1+1 irány megmarad, de nem végleges portkvóta vagy konszenzusszabály. A blokkútvonal és a fizetés közötti kapacitásmegosztás további integrált hibafeltárási cél, különösen corridor alatt. A T05 tényleges hitelesítés és M01–M10 még nincs a modellben; további kutatásuk elsőbbséget élvez az újabb izolált optimalizálásokkal szemben. A teljes fizikai kieséses teszt, hoponkénti elosztott térképes útkeresés és a három új mód CPU-/telemetria-költségének visszacsatolása hátravan.

English: all four jobs succeeded, including five unit tests, four exact smoke repeats and 36/36 full cases (155,520 repeated requests). M1 improves payment latency and hop traffic across profiles; all-peer propagation slows under hotspot/corridor. Changes in routing and scheduling are bundled, not isolated causal evidence. M3 geometric planning succeeds on 94,632/122,796 user route attempts, with 28,164 fallbacks; 281,823 original map bytes across 3,821 blocks (~73.75 B/block). Measured user route CPU increases from ~20.47 to ~37.20 µs/message (M2 to M3); not charged in the virtual CPU budget. Keep M1 as proposed reproduction baseline for integrated defect discovery, retain M0/M2/M3 controls, preserve the map option. No production finality, full economic engine, physical outage or final quota decision. Full results above.
