# UCSN geometric block-DAG v0.3 — position planning and routing

**2026-12-09 · EXPLORATORY / PROPOSED.** Not an approved protocol or a final consensus mechanism. Independent extension of v0.2; no economic rules changed. Research identifier: `block_geometry/v0.3` (provisional). Full reconciliation with the original philosophical study remains pending.

## Magyar összefoglaló

A kísérlet három kérdést különít el: az építési koordináták matematikai kiosztását, a geometriai blokkháló legrövidebb útvonalát és a ténylegesen kommunikáló P2P-csomópontok közötti tranzakciótovábbítást. A v0.2 geometriai és eseményvezérelt elszámolási motorját új tranzakciókézbesítéssel, kiosztási stratégiákkal és útvonalkereséssel bővíti. Az új kód a `planning_sim.py`. A `network_sim.py` és `ucsn_geometry_sim.py` a v0.2 változatból átvett változatlan függőségek.

246 rögzített eseményvezérelt futás (108 pozíció, 54 routing, 30 tranzakciókiosztás, 18 kombinált, 12 helyi adaptív, 24 torlódásos) és 3000 geometriai blokkpár vizsgálata. Az azonos feltételű ismétlések nem független bizonyítékok. Három véletlenmag (0–2) minden paraméterkombinációhoz. Három kiválasztott korábbi futást az új kódverzióval megismételtünk: az összes determinisztikus mező egyezett (futási és tervkészítési falióra kivételével).

### Pozíciókiosztás

48 bányász, 600 építési lehetőség, három mag, 3D FCC rács; közös tranzakció-mempool feltételezése a pozíciókiosztás izolálása érdekében. Százalékok: megmaradó új blokkok / összes lehetőség.

| Módszer | 2 induló blokk | 150 induló blokk |
|---|---:|---:|
| Véletlen | 75,89% | 89,17% |
| Koordináta-hash preferencia, fallback | 84,94% | 97,78% |
| Kizárólagos koordináta-hash | 64,00% | 91,17% |
| Közös 0,5 s terv, kizárólagos | 50,17% | 89,94% |
| Közös 2 s terv, kizárólagos | 41,17% | 91,17% |

A preferencia 150 induló blokknál 2D-ben 64,67%-ot, 3D-ben 97,78%-ot ért el. A kizárólagos helyi tulajdonos-szabály minden vizsgált esetben nulla közvetlen pozícióütközést adott, de csökkent az építési lehetőségek kihasználása. A közös terv megvalósítása közös, már ismert állapotot igényel, ezt a szimulátor ideális módon számítja ki; nem valódi elosztott checkpoint-protokoll. A kiosztások fix, ismert tagság mellett működnek.

### Tranzakciók továbbítása

24 virtuális csomópont, 360 blokkajánlat, aggregált 20 ajánlat/s, 300 beérkező tx/s, 20 tx/blokk, 1 Mbit/s irányított linkenként, 150 ms átlagos alap link-késleltetés (egyenletes [75,225] ms); ring P2P overlay. 3D blokkstruktúra, helyi pozíciópreferencia. Három futás átlaga.

| Útvonal | Egyedi elszámolt tx/s | Átlagos futásonkénti P95 kézbesítés (s) | Csak tranzakciós adatforgalom (MB) |
|---|---:|---:|---:|
| Flood | 240,46 | 2,495 | 100,947 |
| Minimális lépés | 246,81 | 1,081 | 4,496 |
| Minimális statikus késleltetés | 246,71 | 1,015 | 4,611 |
| Globális torlódásfigyelés (oracle) | 246,89 | 1,011 | 4,611 |

A célzott továbbítás ~95,43%-kal kevesebb tranzakciós adatforgalmat, a blokkok terjedésével együtt ~60,15%-kal alacsonyabb bájt/elszámolt egyedi tranzakció értéket adott. A kézbesítési P95 az elsődleges kijelölt feldolgozóhoz történő megérkezést méri, nem a teljes hálózat kézbesítését vagy tranzakció-véglegességet. Flood minden peerhez, célzott routing egy elsődleges peerhez (külön backup tesztben kettőhöz) küldi a tranzakciót; az eltérő redundancia és rendelkezésre állás miatt nem azonos szolgáltatási garanciát mérünk. A szabad DAG-6 kontroll ugyanebben a ring overlayben szintén hasonló routing-előnyt kapott: ez nem a blokkgeometria egyedi előnye.

### Terheléselosztás

24 peer, a bányászok negyede 4x relatív blokkajánlati rátával. Statikus, késleltetés szerinti célzott routing, 3D pozíciópreferencia, 3 mag:

| Kiosztás | Egyedi elszámolt tx/s | P95 inclusion (s) |
|---|---:|---:|
| Egyenletes hash | 202,49 | 9,134 |
| Kapacitással súlyozott | 252,44 | 6,201 |
| Forrásoldali adaptív | 266,69 | 5,928 |
| Globális adaptív (oracle) | 268,42 | 5,074 |
| Forrásoldali adaptív + backup | 267,84 | 4,278 |

A helyi adaptív algoritmus az adott küldő saját kiküldött tranzakcióit és az általa már megkapott blokkokat ismeri. Egy tranzakciót becsült feldolgozási sorából akkor töröl, amikor egy beérkező blokk azt tartalmazza (nem végleges elfogadás). A négyes relatív kapacitássúlyok előre ismertek; a nyílt, változó hálózatban ezek becslése és frissítése további feladat. A backup növeli a redundanciát, adatforgalmat és a tranzakciók ismétlődéseit. Az itt használt tranzakciók függetlenek, nem valós aláírt, egymástól függő UTXO-k.

### Geometria és hálózat

1000 blokk, 1500 véletlen blokkpár/topológia. Az irányítatlan legrövidebb út átlagosan 16,584 (2D), 7,068 (3D), az ideális rácstávolság-képlet minden vizsgált párnál egyezett a BFS eredményével. A későbbi blokktól a korábbi felé vezető tényleges hash-hivatkozásos út csak a párok 28,20%-ánál (2D) és 22,33%-ánál (3D) létezett. Nem szabad az irányítatlan geometriát az oksági függőségi gráffal azonosítani.

A külön fizikai overlay tesztben 24 peer mellett a ring 48, a 2D rács 54, a 3D rács 76 irányítatlan kommunikációs éllel rendelkezett. A statikus késleltetés szerinti útválasztás elsődleges kézbesítési P95 ideje ~1,015 / 0,746 / 0,505 s. A több kapcsolat miatt több blokk-gossip adatforgalom is keletkezett: ~21,1 / 23,9 / 35,1 kB összes adat/egyedi elszámolt tx. Ez nem fokszám-kontrollált összehasonlítás. A 3D blokkstruktúra nem követeli meg a 3D P2P overlayt.

### Torlódás és kombinált teszt

1 Mbit/s linksebességnél a statikus késleltetés és a torlódásfigyelő módszerek között minimális különbség volt. 0,25 Mbit/s-nál a minimum-lépés 14,30 s, a statikus minimum-késleltetés 15,98 s, a csak forrásoldali sorfigyelés 16,06 s, a globális sorfigyelés 13,26 s P95 kézbesítést adott. Egyedi elszámolt tx/s ~162–164; a hálózat telített. Az oracle nem kész decentralizált megoldás. A legrövidebb statikus késleltetés nem mindig a leggyorsabb tényleges út.

Kombinált teszt: 150 induló blokk, 24 peer, heterogén kapacitás; hash-preferencia és flood mellett 98,70% megmaradó blokk, 253,51 tx/s; hash-preferencia és célzott, súlyozott + backup routing mellett 98,89%, 266,31 tx/s. A közös terv + célzott routing 95,56%, 263,26 tx/s. Különböző tranzakcióredundancia, nem azonos szolgáltatási garancia.

### Következtetés és korlátok

A jelenlegi kísérleti adatok a helyi, rugalmas koordináta-preferenciát, a terhelésarányos vagy helyi adaptív tranzakciókiosztást és a célzott útválasztást indokolják további vizsgálatra. A 3D geometriai rácstávolság pontos és rövid utakat tesz lehetővé a tömör, szekvenciálisan épített rácson, de a geometriai megkötés önálló előnye egy tetszőleges, azonos fokszámú hálózattal szemben nem igazolt. A v0.3 nem igazol valós idejű konszenzust, véglegességet, nyílt tagságot, valós PoW-t, aláírt/függő tranzakciókat, energiahatékonyságot vagy éles hálózati alkalmasságot. A modell megbízható kézbesítést, fix kapcsolatokat és ismert résztvevőket feltételez; nincs hálózati churn vagy üzemzavar. A blokk- és tranzakcióméret becsült, nem wire format. A block-DAG elfogadás utólagos, teljes kézbesítés utáni, determinisztikus rendezés, nem véglegességi protokoll. Az időablakon belül készült, utólag megtartott egyedi tx/s nem finalized TPS. A geometriai rács és a fizikai overlay különválasztott. A gazdasági modell nem módosult. A következő kutatási lépcső a konszenzus és függő tranzakciók kezelése, változó tagság és kiesések, egyenlő erőforrású overlay-kontroll, majd valódi többgépes teszthálózat.

## English — methods and reproduction

- `position`: 12 peers/240 proposals and 48 peers/600 proposals, 2 bootstrap blocks; additionally 48 peers/600 proposals with 150 bootstrap blocks. For each of 2D and 3D, six policies, three seeds. `uniform`: local eligible set sampled uniformly. `bucket`: preferred coordinates where H(coord) mod n = miner ID, otherwise any eligible local coordinate. `exclusive`: same ownership without fallback. H uses first 64 bits of SHA-256 of the Python tuple representation, experimental only. `plan` and `plan_fallback`: sort eligible positions from a common snapshot by H(seed, epoch, coord, tag), round-robin assign with epoch offset, require current local eligibility, optionally fallback; 0.5 or 2 s epochs. The common snapshot is an ideal observer's intersection of all peer receipt times at the epoch boundary, not a decentralized checkpoint algorithm. Shared transaction arrivals isolate position policy. All accepted geometric blocks close at least one hash-linked triangle; first two bootstrap blocks exempt. All neighbors known in the selected local view are referenced. One site per accepted block; simultaneous blocks may not reference unreceived blocks.
- `routing`: 24 peers/360 proposals, 3 seeds, ring overlay with ±1/±2 edges, all three block models (2D, 3D, idealized free DAG-6) × four delivery policies. Additional 2D and 3D physical overlays for 3D block model, three direct routing policies. Transaction sources independent uniform RNG. Flood disseminates every tx, with assigned-owner preference in block construction. Direct routes go only to selected peer; optional second destination. All block messages flood on the same per-direction serialization queues as transactions. Dijkstra minimizes hop count, static sum of latency + transmission time, or arrival time with snapshot queue availability. `queue` assumes full link-queue visibility (oracle); `local_queue` knows only source outgoing queues. Routes fixed at injection, later queues can change. Physical overlays have different numbers of edges; do not infer geometry advantage without degree/traffic controls.
- `assignment`: uniform hash to fixed roster, weighted hash using configured relative block proposal rates, balanced deterministic minimum cumulative assignment/weight, adaptive minimum outstanding assigned minus uniquely locally proposed primary transactions divided by weight (oracle), optional backup. `local`: each source's own outstanding dispatch count/weight, reduced on local block receipt including the transfer (not finality). Same three seeds and 24 peers; heterogeneous weights = 4 for first quarter of peers, 1 otherwise. Backup adds a distinct hash-selected peer unconditionally; no retry timeout or dynamic membership.
- `joint`: 150 shared bootstrap blocks, heterogeneous peer weights, 3D only, bucket/plan/plan_fallback with flooding vs static latency routing to weighted owner + backup; three seeds. `stress`: 1 Mbit/s and 250 kbit/s link bandwidth, heterogeneous weights and weighted assignment, hop/static latency/source-local queue/full-queue oracle, three seeds each. Base delay uniform 75–225 ms, per-directed-link 250 B tx and custom model block size inherited from v0.2; block cap 20 tx, proposal rate 20/s, arrival rate 300 tx/s. Reliable deliveries, no churn. Same seed and configuration give same external proposal times and source sequence across policies. Each run asserts eventual peer block-set convergence, unique coordinate occupancy, parent triangle rule, transaction availability, proposal accounting, and delivery to every primary destination where transaction propagation is simulated.
- `geometry`: regular compact sequential 1,000-block triangular and FCC lattices; 500 sampled unordered pairs per seed/model, oriented from newer to older for causal-path BFS. Infinite lattice distances: 2D max(|dq|, |dr|, |dq+dr|); 3D FCC max(max(|dx|,|dy|,|dz|), (|dx|+|dy|+|dz|)/2). Use BFS over actual undirected hash links and separately directed parent links. Infinite-lattice metric is a lower bound for incomplete graphs; equality in sampled compact graphs does not prove equality under arbitrary growth.

**Metrics:** acceptance = retained new blocks / proposal opportunities, including skipped opportunities; owner delivery P95 = primary receiver arrival minus transaction release; inclusion P95 = retained block creation minus release (not finality); unique tx/s = distinct pre-funded independent input IDs settled after drain / proposal horizon; bytes include all forwarded messages, not just unique packets; no production protocol overhead. Runtime columns are simulator wall-clock measurements, not node performance. P95 columns in summaries are averages of per-run percentiles. Seeds are limited; repeated conditions not independent. No energy measurement. Fixed membership, oracle checkpoints/queue state only as labelled. No changes to economic rules; full consensus/UTXO integration and reconciliation with original philosophical study pending.

### Run

Python 3, standard library only. From this directory (the full download includes all three source files; in GitHub v0.3 the dependencies are also kept alongside the new code):

```sh
for kind in position routing assignment joint local stress geometry; do
  python planning_sim.py "$kind" --workers 4 --csv "${kind}_results.csv"
done
```

`--offset` and `--limit` allow deterministic batches; `--workers 1` is the default. `geometry` ignores batch/worker flags. CSV output contains every recorded run and pair. `summary.csv` provides grouped means. In the repository, `raw_results.zip` contains the seven original result CSVs; the full chat download also includes the source and documentation. No external runtime resources needed for reproduction at this scale.
