# UCSN geometric BlockDAG v0.5 — decentralized self-regulation with churn

**2026-12-09 · EXPLORATORY / PROPOSED.** Kísérleti kutatás, nem elfogadott UCSN-protokoll. / Research experiment, not an approved UCSN protocol. Provisional ID: `block_geometry/v0.5`. Economic rules unchanged; reconciliation with the original philosophical study remains pending.

## Magyar összefoglaló

A v0.4 kísérleti motorjára épülő új eseményvezérelt modell (`selfreg_sim.py`) a helyi visszacsatolás, az üzemmódváltás csillapítása, a csomópontok átmeneti kiesése, a tranzakciók újraküldése és a blokkok utólagos szinkronizálása együttes hatását vizsgálja. A `3D` FCC-rács mellett a szabad `dag6` azonos erőforrásokkal működő, egyszerűsített kontroll. A 3D blokk a már ismert, egymással hash-kapcsolatban álló közvetlen szomszédokkal legalább egy háromszöget zár le. A geometriai hely és a fizikai kommunikációs gráf külön réteg.

### Vizsgálati feltételek

- 48 fő futás: 2 topológia × 2 terhelési profil × 4 vezérlés × 3 új mag (11, 12, 13). Egy 4 futásos pilot (10-es mag) és két reprodukció nincs benne a fő adatokban. A két reprodukált `3D/self/seed11` esetben mind az 52 determinisztikus mező egyezett; a szimulátor CPU-ideje természetesen változhat.
- 16 ismert azonosítójú virtuális csomópont, ±1/±2 ring overlay, irányonként 50–150 ms terjedési késleltetés, 80 közösen ismert előzetes blokk, 40 tx/blokk felső korlát, 250 B/tx. A korábbi szimulátorok becsült blokkméret-modellje változatlan.
- Beérkezési időablak: 36 s (3×12 s). Új beérkezés nélkül további 12 s blokkajánlati és újraküldési időablak, majd üzenetsor-kiürítés (nincs új blokképítés). A modell nem generál többlet bányászati kapacitást a szabályozó kedvéért.
- Csomópontok 14 és 15 induláskor offline, 7 s-nál csatlakoznak (előzetesen csak a 80 közös blokkot ismerik). 1, 5, 9, 13: kiesés 12 s-nál, visszatérés 23 s-nál. 3, 11: kiesés 29 s-nál, visszatérés 34 s-nál. A visszatérő gép megőrzi a korábban ismert blokkjait, tranzakcióit és küldési nyilvántartását. Kihagyott Poisson ajánlat nem kerül másik bányászhoz. A kapacitáseloszlás fázisonként megváltozik (a négy gyorsabb peer négyszeres relatív ajánlati súllyal rendelkezik).
- Azonos profil/mag mellett a bemeneti tranzakciók, források, blokkajánlati lehetőségek, késleltetések, sávszélesség és kiesési időpontok azonosak minden vezérlés és topológia között.

| Profil | Fázis | Beérkező tx/s | Névleges összes ajánlat/s | Link Mbit/s |
|---|---:|---:|---:|---:|
| shift | 0 | 100 | 18 | 2 |
| shift | 1 | 420 | 18 | 1 |
| shift | 2 | 220 | 13 | 2 |
| stress | 0 | 100 | 18 | 1 |
| stress | 1 | 500 | 12 | 0,35 |
| stress | 2 | 220 | 20 | 1 |

A 36–48 s-os kiürítési ablakban az utolsó fázis névleges bányászati és kommunikációs kapacitása megmarad. A középső stresszfázisban még kiesés nélkül is csak 12×40=480 tx/s a névleges blokk-kapacitás (a Poisson-ráta várható értéke alapján), az 500 tx/s terhelésnél kevesebb.

### Négy összehasonlított szabály

- `fixed40`: fix 40-es felső határ; minden aktív blokkajánlat felhasználása; statikus útvonal-költség (lokálisan ismert közvetlen kiesés figyelembevételével), induló kapacitással súlyozott kimenő sor; állandó koordináta-hash preferencia, fallback. Nincs telemetria.
- `full1`: v0.4-jellegű rögzített 1 s célidő, dinamikus 8–40-es batch, üres/kicsi friss sor esetén ajánlatkihagyás, késleltetett állapotjelentésekből dinamikus célpont/útvonal és súlyozott koordináta-preferencia. 1 s állapotjelentési periódus. Nem a változatlan v0.4 kód: az új megbízhatósági réteg (kiesés, újraküldés, blokkállomány-szinkron) itt is működik.
- `self`: három üzemmód, csillapított helyi visszacsatolás, automatikusan változó célidő, 0,5 s szabályozási ciklus. Eco: legfeljebb 20 tx/blokk, 2 s állapotjelentés. Normal: rugalmas 8–40-es batch, 1 s jelentés. Boost: legfeljebb 40 elérhető tx/blokk, 0,5 s jelentés, nem üres sor esetén nem marad ki ajánlat. Minden mód mellőzheti az üres blokkokat. Ezek a tx-feldolgozás kísérleti szabályai, nem a PoW biztonságát fenntartó üres blokkok termelésének előírásai.
- `reactive`: hasonló dinamikus batch, célidő és jelentés, de csillapítás, hiszterézis és minimális tartózkodási idő nélkül (más, egyetlen küszöbpárral). A két üzemmód-szabály eltérései együttesen mérhetők, nem egyenként.

Minden csomópont saját helyi sorhosszából és saját beállított ajánlati rátájából becsüli a várakozási nyomást: `local_wait = q/(rate×40)`. A szomszédoktól megkapott friss állapotjelentések ugyanilyen normalizált sorértékeinek átlaga 30%-os súlyt kap, a helyi érték 70%-ot. Ez **becsült várakozási nyomás másodpercben**, nem a teljes hálózat pontos kihasználtsága. Az `self` exponenciálisan simít (`x_new = 0.72*x_old + 0.28*raw`); normálból boost `x>0.85`, vissza `x<0.45`; normálból eco `x<0.08`, vissza `x>0.18`. Minimum 2 s tartózkodási idő. A `reactive` azonnal vált 0.12 és 0.65 határoknál. Puha célidő `clip(1.35/(0.55+x), 0.45, 2.5)` s, a csillapított modellben újabb 0.75/0.25 átlagolással. A batch az aktuális helyi sor, a legrégebbi várakozása, a célidő és a helyi ajánlati ráta alapján változik. Kísérleti paraméterek, nem optimalizált vagy elfogadott protokollértékek.

A késleltetett telemetria tartalmazza a helyi sort, a konfigurált saját rátát, a kimenő linkek szabadulási idejét és bitrátáját, a közvetlen szomszéd elérhetőségét és a jelentési intervallumot. A frissesség lejártával a távoli kapacitásbecslés csökken. Útvonalválasztás Dijkstra-szerű érkezési idő minimalizálással, a küldéskor rögzített útvonallal; becsült kiszolgálási időt és saját függőben lévő kiküldéseket is figyelembe vevő feldolgozó-választás. A geometriai helypreferencia a becsült kapacitással súlyozott, kvantált koordináta-hash bucket, szükség esetén fallback. Nincs központi kiosztó vagy teljes globális állapotot ismerő szabályozó. A modell helyi fizikai kapcsolatállapota ideális és azonnal ismert; a konfigurált saját kapacitás nem valódi mérés.

A fizikai kiesés az érintett közvetlen küldéseket és a korábbi kapcsolati generációhoz tartozó csomagokat megszakítja. A küldő a saját lokális, utólag módosulható elfogadott blokkállományában keres inclusiont, nem véglegességi ACK-t. Ha tranzakciója nincs ebben az állapotban, újraküldi a növekvő (3–9 s plusz determinisztikus jitter) várakozási idő leteltével, lehetőleg más feldolgozónak. Minden vezérlés azonos retry-szabályt kap. Az állapotjelentések és a blokkállomány-leltárak ugyanazokat a sávszélesség-korlátos sorokat használják. A teljes ismert blokkazonosító-lista 4 s-onként és visszatéréskor kerül a szomszédokhoz (32 B/azonosító + 32 B), a hiányzó blokkokat a szomszéd továbbítja. A blokk- és állapotjelentés-gossip továbbítás minden új azonosítónál fut. Ez a teljes leltáros eljárás költséges, csak kísérleti szinkronizálási módszer. A futás vége után nincs mesterséges teljes nézetre állítás.

### Fő eredmények (3 mag átlaga)

| Profil | Modell | Vezérlés | tx/s (36 s) | P95 inclusion (s) | 3 s-on belül | 48 s-ig inclusion | Üzemmódváltás / hálózat |
|---|---|---|---:|---:|---:|---:|---:|
| shift | 3D | fixed40 | 213.49 | 13.15 | 46.0% | 100% | – |
| shift | 3D | full1 | 231.12 | 6.34 | 69.1% | 100% | – |
| shift | 3D | self | 230.80 | 5.53 | 71.9% | 100% | 81.3 |
| shift | 3D | reactive | 229.31 | 5.33 | 69.7% | 100% | 204.3 |
| shift | DAG-6 | self | 230.97 | 5.12 | 75.8% | 100% | 81.3 |
| stress | 3D | fixed40 | 203.60 | 20.25 | 28.1% | 95.8% | – |
| stress | 3D | full1 | 190.61 | 20.00 | 28.2% | 93.0% | – |
| stress | 3D | self | 189.75 | 19.51 | 26.6% | 93.6% | 57.3 |
| stress | 3D | reactive | 190.79 | 20.07 | 27.4% | 92.7% | 144.7 |
| stress | DAG-6 | self | 221.69 | 15.67 | 31.2% | 99.5% | 61.7 |

Mind a 48 fő futásban az üzenetsorok kiürülése után minden peer az összes előállított blokkot ismerte, és a determinisztikus elszámolás azonos blokkhalmazt eredményezett. 449 280 szintetikus független beérkezési eseményből 439 988 szerepelt az utólag elfogadott blokkokban a 48 s-os építési időhatárig (összesített, nem független ismétlések). A shift profil mind a 24 futásában 100% volt ez a részarány. Ez nem igazol valós idejű konszenzust vagy véglegességet.

A shift/3D/self modellben 60,2%-kal kevesebb üzemmódváltás történt, mint reactive esetén, és a terhelési ablakban elszámolt tx/s lényegében azonos maradt. Ez az üzemmód-ingadozás mérséklésére szolgáló első mérési eredmény, nem matematikai stabilitási bizonyítás. A full1-hez viszonyítva a P95 12,8%-kal rövidebb, a 3 s-on belül feldolgozott beérkezések aránya 2,8 százalékponttal nagyobb. Az önszabályozó modell ~38%-kal kevesebb blokkot hozott létre, mint fixed40, de az adatforgalom/egyedi elszámolt tx ~10%-kal nagyobb (19.30 vs 17.52 kB). Fizikai energia-megtakarítás nem igazolt.

A stress/3D/self a fixed40-hez képest 6,8%-kal kevesebb tx/s-t adott, és a 48 s-os építési időablakban kevesebb beérkezést számolt el. 580,7 előállított új blokkból 447,3 maradt meg; átlagosan 82,7 pozícióütközéses és 50,7 függőségi elutasítás. A teljes becsült adatforgalom 44,36 kB/egyedi elszámolt tx, míg fixed40 esetén 28,34 kB. A dinamikus helypreferencia, a telemetria, a retry és a torlódás hatása nem izolált; ezek ok-okozati hozzájárulását külön kell mérni. A szabad DAG-6 az egyszerűsített elfogadási szabályával stress/self esetén 221,69 tx/s-t ért el (a 3D-nél 16,8%-kal több). A 3D előnye nem igazolt. A 3D/self aktív mempoolokban számolt várakozó példányok átlaga 36 s-nál 442,7 (shift), illetve 2201,3 (stress), 48 s-nál 0, illetve 740. A másolatokat és újraküldéseket is tartalmazó lokális sor nem globális egyedi backlog.

### Mérési jelentés és következő lépés

`tx_per_s`: az első 36 s-ban készült, később megtartott blokkokban egyedileg elszámolt tx/36 s. `throughput_with_recovery`: a 48 s-ig készült elfogadott blokkokban elszámolt tx/48 s. `completion`: az utóbbi / összes beérkező tx. `inclusion_p95`: a megtartott tranzakciók release→blokk-létrehozás idejének futásonkénti P95-e; az átlaga nem tartalmazza a kimaradókat. `within1`, `within3`: az összes beérkező tranzakcióhoz viszonyít, így a kimaradók nem teljesítik a célt. `mode_switches`: összes helyi módváltás, nem váltás/peer; `*_fraction`: aktív szabályozási minták aránya. A történeti CSV másodpercenkénti online peer-, aktív lokális mempool-példány- és boost-peer-szám. A becsült adatforgalom összes elküldött csomagot számol (block, tx, telemetry, inventory), a megszakított, de már elindított átvitelek teljes névleges méretével; az el sem indított küldésnek nincs forgalma. Nem mért wire format. A `cpu_s` csak a szimulátor CPU-ideje. Az egyedi tx/s nem finalized TPS.

Korlátok: rögzített, ismert 16-os peer-roster, egyetlen előre definiált churn-menetrend, statikus fizikai overlay, ismert saját relatív ráta, azonnali közvetlen linkállapot, független aláírás nélküli tranzakciók, egyszerűsített utólagos determinisztikus elszámolás. Nincs általános UTXO-függőség, online konszenzus, tényleges PoW, fizikai memória- vagy energia-modell, teljesen nyílt tagság, ellenséges viselkedés, gazdasági integráció. A stresszreakció nem bizonyíték az egyes komponensek okozati hatására. A 3 mag és a rövid időablak nem igazol statisztikai vagy szabályozáselméleti stabilitást; kiesés nélküli kontroll és nagyobb, független holdout később szükséges. A futás utáni állapotegyezés nem online véglegesség. A végleges konszenzus, kibocsátás, jutalom, bányászati nehézség változtatása nem része a szabályozónak.

Következő kutatási lépcső: torlódásfüggő jelentés-ritkítás és összegzés, inkrementális blokkállomány-szinkron, visszafogott retry és kapacitássúlyok lassabb stabilizálása; egyenkénti abláció az erős torlódás alatti pozícióütközések és függőségi veszteségek csökkentéséhez. Ezt követően hosszabb, változatosabb churn, függő tranzakciók és valódi konszenzusmodell. A 3D továbbra is kutatási jelölt, a szabad DAG kontroll megtartandó.

## English — methods and reproduction

The new event-driven `selfreg_sim.py` uses the unchanged v0.4 geometry/network/planning/adaptive helpers. It compares a fixed-cap baseline (`fixed40`), a v0.4-like controller with a fixed one-second soft target (`full1`), a smoothed three-mode controller (`self`), and an immediate-threshold variant (`reactive`) on FCC and free DAG-6. All share the same 40-transaction cap, exogenous opportunity schedule, physical overlay, churn and retry rules. No policy creates extra mining power. The 16 known identities include two late arrivals; four peers temporarily disconnect at 12–23 s and two at 29–34 s. Returnees keep local state and use periodic full-inventory exchanges to request missing blocks. Directed links serialize all messages including telemetry and inventory; disconnected transmissions may be lost. Senders retry transactions absent from their current local accepted view (not a finality acknowledgment), with increasing timeouts and a different destination when reachable. Retried transactions may be duplicated across mempools; post-drain settlement counts independent input IDs once. The network is allowed to drain after the 48-second mining/retry cutoff; no artificial forced synchronization.

Controller samples local queue pressure and delayed reports at 0.5 s intervals. It uses a normalized queue/rate estimate, not the true global load. `self` applies exponential smoothing, hysteresis, minimum dwell and a smoothly varying soft latency target, adjusting batch size, skipping small/empty proposals and changing the report interval. Dynamic route and destination selection use local link state and delayed estimates; stale reports reduce the inferred capacity. A capacity-weighted coordinate hash preference has a nonexclusive fallback. `reactive` changes modes without smoothing or dwell. The Hungarian methods above give exact thresholds, profiles, metrics and results.

48 main runs (paired seeds 11–13), 449,280 synthetic arrivals, 439,988 unique per-run inclusions by the mining cutoff. Two selected main runs reproduced all 52 deterministic result fields exactly; pilot excluded. Every main run converged after actual message drainage. Under shift the smoothed controller reduced mode switching ~60% relative to reactive and improved P95 relative to full1, at similar included throughput. Under severe stress 3D self did worse than the fixed baseline on included throughput and completion, and worse than the free DAG-6 self control. More geometric conflicts, rejected dependencies and byte cost were observed; individual causal contributions are not isolated. Full inventories and telemetry are explicit modeled costs. No claims of finality, physical energy efficiency, formal stability, statistical significance, permissionless consensus or production readiness. Churn is a fixed known-roster scenario, not arbitrary peer discovery. No economic rules or final consensus decisions were changed. See limitations and proposed next experiments above.

### Reproduction

Python 3, standard library only. Run from this directory:

```sh
python selfreg_sim.py --churn yes --seeds 3 --seed-start 11 --workers 4 \
  --csv reproduced_results.csv --history reproduced_history.csv
```

Optional `--profiles shift stress`, `--models 3D dag6`, `--policies fixed40 full1 self reactive`, `--churn no` (additional not measured in v0.5). Compare by profile/model/policy/seed. `selfreg_results.csv` contains the 48 main rows, `selfreg_history.csv` 49 samples per row, and `summary.csv` grouped mean/sample SD. The main measurement was run in batches due runtime limits; the command reproduces the same configurations. All four original v0.4 dependency files remain byte-identical.
