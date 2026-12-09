# UCSN block_geometry v0.11 — integrated block construction and communication comparison

2026-12-09 · EXPLORATORY / PROPOSED. User-selected continuation: v0.5 block engine + v0.7 eight-candidate damped connections; v0.10 equal-hop routing optional. No new ledger consensus, economics, connection memory or utility learning. No production architecture decision. Reconciliation with the first philosophical study remains pending.

## Magyar összefoglaló

A kísérlet célja az eddigi eredményes elemek integrációja, majd a 3D FCC blokkgráf és a szabad DAG-6 összevetése azonos kommunikációs és erőforrás-feltételekkel. A korábbi v0.6–v0.10 önálló kommunikációs modellekkel szemben a blokkok, tranzakciók, állapotjelentések és teljes blokkleltárak ugyanazon közös portokat terhelik. A történeti blokk-hash kapcsolatok különböznek a változtatható P2P kapcsolatoktól. A szabad DAG-6 is ugyanazt az FCC kommunikációs overlayt és shortcut szabályt kapja: nem a kommunikációs grafikon előnyét rendeljük kizárólag a 3D főkönyvhöz.

### Módszer, reprodukciós alap

- A v0.5 öt eredeti Python-fájlja byte-azonos a GitHub-verzióval. A v0.7 eredeti `overlay_sim.py` és a v0.10 `equal_routes.py` referenciája szintén byte-azonos; e két fájlt a csomag referencianéven tartalmazza. A `build_integrated.py` ellenőrzött, egyszeri forrásszöveg-helyettesítésekkel generálja az `integrated_sim.py`-t a v0.5 `selfreg_sim.py` fájlból. Az új kommunikációs segéd: `integrated_links.py`.
- 16 ismert peer, 80 bootstrap blokk, 40 tx/blokk felső határ, 250 B/tx, az eredeti v0.5 Poisson blokkajánlati ütemezés, források és churn. 36 s beérkezés + 12 s blokképítési/retry ablak + üzenetsor-kiürítés. A fázisokban változó kapacitás; a blokképítés nem teremt extra ajánlati lehetőségeket. Mindkét modell és minden kar az adott profil/mag szerint ugyanazt a bemenetet kapja.
- A fizikai overlay a 16 első kompakt FCC koordinátájú pontból (a v0.5/v0.3 `overlay(n,'3D')` segéd alapján) áll: 48 alapél. A résztvevők mindkét modellben azonosak. A v0.7 48/108 shortcut-keretének arányos kicsinyítése: hét rögzített, magonként mintázott kezdeményező, egy kezdeményezett él/peer, legfeljebb 4 extra él/peer. Legfeljebb nyolc véletlen jelölt + inkumbens, 2 s adaptációs ciklus, 10 s minimális aktív idő, 75% becsült javulás a leváltáshoz. A fizikai kiesés feloldja a kapcsolatot. Nincs memória, negatív hasznossági pruning vagy idegháló-tanulás.
- A v0.7 pontszám `(BASEH[i,j]-1)*max(0.1,r/(1+q_seconds))/(1+10*lat[i,j])` megmarad, de a ráta itt relatív blokkajánlati ráta, a sor pedig a v0.5 forrásoldali becslésből számolt `q/(r*40)` másodperc. Nincs közös pillanatnyi távoli sorállapot: késleltetett, in-band jelentéseket használunk. Az aktuális logikai topológia, roster, jelölt online állapota és kétoldalú fokszám-foglalás viszont továbbra is idealizáltan elérhető. A v0.7 egyszerűsített két 128 B-os handshake költsége portterhelésként szerepel, a foglalás azonnal megtörténik. A kapcsolat felfedezésének teljes protokollköltsége nincs modellezve. Új él esetén valódi szomszédos leltárcsere indul.
- Egy peer összes kimenő éle ugyanazon kimenő portot, minden bejövő éle ugyanazon bejövő portot használja. Egy átvitel mindkét portot azonos időablakra foglalja; a kisebb elérhetőséghez igazodik. A névleges portsebesség a v0.5 négy szomszédos ring linkjének aggregált elméleti kapacitását követve az eredeti linksebesség négyszerese, minden karban. Új él nem ad többlet sávszélességet. A soros foglalás a jövőbeli kezdésig más átviteleket is visszatarthat, nem valós work-conserving NIC-scheduler. Késleltetés minden rendezett párra előre mintázott, 50–150 ms; nem geometriai távolság. Kiesés vagy él megszüntetése a korábbi generációhoz tartozó csomagot érvénytelenítheti. A v0.5 retry és full inventory/gossip marad.

| Profil | Fázisonként tx/s | Fázisonként névleges ajánlat/s | Peer-port Mbit/s / irány |
|---|---|---|---|
| shift | 100 / 420 / 220 | 18 / 18 / 13 | 8 / 4 / 8 |
| stress | 100 / 500 / 220 | 18 / 12 / 20 | 4 / 1.4 / 4 |

A churn az eredeti 16-os menetrend: 14/15 későn csatlakozik, 1/5/9/13 offline 12–23 s között, 3/11 offline 29–34 s között. Az alap FCC gráf az alkalmazott kieséseknél összefüggő marad. A 36–48 s-os ablak utolsó fázisú kapacitással dolgozik. Az integrált portmodell és az FCC kommunikációs gráf a v0.5 ring/per-link modelltől eltér; a korábbi verziók abszolút TPS-értékei nem közvetlen kontrollok.

### Négy kar

- `fixed`: v0.5 fix40 blokkvezérlés, FCC P2P, statikus cél-/útvonalbecslés, nincs shortcut vagy telemetria.
- `base`: v0.5 `self` csillapított vezérlés és célválasztás, FCC P2P, nincs shortcut.
- `adaptive8`: `base` + v0.7 nyolcjelöltes csillapított shortcut.
- `equal_load`: `adaptive8` + v0.10-szerű, forrásonkénti, egy másodperces tervezett portmunka alapján a legkevésbé terhelt azonos hop-számú alternatíva. Az eredeti v0.5 időfüggő Dijkstra út a referencia; csak ha legalább két hop és maga is minimális hop-számú, legfeljebb nyolc út, 120% becsült időkorlát, az eredeti mindig megmarad. A célpont és a helyi blokképítés nem változik. A dispatch és retry egyetlen teljes tx-üzenetet továbbít; nincs duplikált multipath. Nem aktiváltuk a v0.10 nem igazolt helyi split vagy közös oracle változatait. A blokkok/telemetria gossipja és a közvetlen leltárcserék nem kapnak multipath útvonaltervezést; a költségük teljesen beleszámít.

### Pilot és közös transport-korrekció

80-as pilot mag, 16 futás az örökölt teljes leltárral; ugyanaz a 16 futás egy egyszerű közös transport-korrekcióval. Egy adott irányított él és kapcsolati generáció esetén, ha ugyanannak a blokknak már ütemezett, még folyamatban lévő átvitele van, nem foglalunk le egy másik azonos átvitelt. Ez nem távoli blokkállapot-oracle: kizárólag saját ütemezett csomagnyilvántartás, a várható/ütemezett kézbesítési időig. A kapcsolati generáció változásakor újraküldés lehetséges. A kézbesítés után újabb azonos kérés továbbra is átvihet duplikátumot. Nem header-first vagy dedikált inventory optimalizáció.

A fő futásokban a korrekció mindegyik karban be van kapcsolva (`--dedup`). A választást a pilot alapján, a fő új magok előtt rögzítettük. A 80-as seed pilotnál a 3D/adaptive8 blokk-bájtmennyiség shiftben 768.5→339.8 MB, stresszben 846.4→341.6 MB; a kiürítési idő shiftben 517.4→144.6 s, stresszben 1244.3→315.9 s. A korrekció nem bizonyít éles hálózati költségmegtakarítást, és az áteresztőképesség javulása sem minden karban egyforma. Az eredeti pilot és a korrigált pilot adatai külön megmaradnak.

### Fő eredmények

48 fő futás: 2 főkönyv × 2 profil × 4 kar × 3 új mag (81–83). 449 280 szintetikus független beérkezési eseményből 325 480 került a 48 s-ig előállított, utólag elfogadott blokkokba (összesített, nem független események). 2352 másodpercenkénti helyi sor/online/boost pillanatkép. A 32 pilot és a reprodukciók nem szerepelnek a fő átlagban.

| Profil | Főkönyv | Kar | tx/s | 48 s teljesítés | P95 inclusion (s) | kB/egyedi tx | Megtartott blokkok / előállított |
|---|---|---|---:|---:|---:|---:|---:|
| shift | 3D | fixed | 120.03 | 66.76% | 26.49 | 40.18 | 91.15% |
| shift | 3D | base | 134.37 | 66.58% | 20.47 | 49.63 | 69.15% |
| shift | 3D | adaptive8 | 133.58 | 66.67% | 22.09 | 58.01 | 67.78% |
| shift | 3D | equal_load | 132.85 | 66.02% | 22.00 | 58.35 | 67.38% |
| shift | DAG-6 | fixed | 130.00 | 70.68% | 25.07 | 38.02 | 100% |
| shift | DAG-6 | base | 191.69 | 92.91% | 16.36 | 33.75 | 100% |
| shift | DAG-6 | adaptive8 | 191.40 | 92.84% | 16.52 | 38.60 | 100% |
| shift | DAG-6 | equal_load | 191.40 | 92.86% | 16.53 | 38.60 | 100% |
| stress | 3D | fixed | 85.57 | 47.33% | 30.21 | 55.38 | 63.32% |
| stress | 3D | base | 101.17 | 48.68% | 25.63 | 67.26 | 47.75% |
| stress | 3D | adaptive8 | 106.79 | 48.05% | 25.09 | 74.84 | 49.71% |
| stress | 3D | equal_load | 106.70 | 48.15% | 25.01 | 74.68 | 49.77% |
| stress | DAG-6 | fixed | 121.08 | 69.18% | 29.02 | 37.01 | 100% |
| stress | DAG-6 | base | 215.44 | 95.06% | 20.31 | 29.93 | 100% |
| stress | DAG-6 | adaptive8 | 217.98 | 95.40% | 19.48 | 33.96 | 100% |
| stress | DAG-6 | equal_load | 217.98 | 95.41% | 19.46 | 33.95 | 100% |

A 3D adaptive8 stresszben átlagosan 498 előállított új blokkból 118.7 koordinátaütközéses és 132.0 függőségi elutasítás; az elfogadott hányad 49.71%. A DAG-6 kontroll a függőségileg érvényes blokkokat megtartja, nincs geometriai helyütközés. Ez egyszerűsített kontroll, nem azonos biztonságú konszenzus. A 3D veszteség az adott egy-pozíció-egy-blokk és elutasított előd leszármazott-elutasítás szabályához tartozik, nem bizonyított általános geometriai hátrány. Az adaptive8 stress/3D ~5.6% tx/s előnyt ad a base-hez képest, de -0.63 százalékpont teljesítés és ~11.3% nagyobb kB/tx. Shiftben tx/s nem javul. A DAG adaptive8 is csak kis tx/s változást ad, nagyobb bájtköltséggel. Az alternatív route-választás 234451 kérésből mindössze 181 esetben változtatta meg az útvonalat (0.077%); 28744 kérésnél több megfelelő út volt. Mindegyik futásban az összes tervezett hop száma egyezett az eredetivel, a kiválasztott utak hurokmentesek. A compact 16-peer háló és a közös portok mellett nincs érdemi előny.

A blokkcsomagok adják a fő karok átlagos továbbított bájtjainak ~91–94%-át, ebbe a tényleges ismételt blokkküldés is beleszámít. A 3D/adaptive8 post-cutoff drain 137.0 / 308.6 s (shift/stress); DAG-6/adaptive8 125.0 / 279.4 s. Mind a 48 fő futásban minden peer ismeri az összes előállított blokkot a sorok tényleges kiürülése után, azonos determinisztikus elfogadott halmazzal. Nem történt kényszerített állapotszinkron. A hosszú drain fontos negatív eredmény, nem online konszenzus vagy elfogadható véglegességi idő.

### Következtetés és korlátok

A jelenlegi integrált motorban a szabad DAG-6 jelentősen jobb teljesítményt ad a 3D blokkgráfnál. Az egyszerű v0.7 kommunikációs shortcut nem ellensúlyozza a koordináta- és függőségi veszteségeket. Nem igazolt az extra kapcsolatok nettó előnye a teljes blokkforgalom mellett; a v0.10 helyi equal-load marad opcionális. Nem indokolt új memória/tanulás/topológia hozzáadása. Következő összehasonlítás előtt érdemes közös, egyszerű blokkterjesztési protokollt (azonos blokkazonosító bejelentése és hiányzó blokk egyszeri lekérése) vizsgálni mindkét főkönyvön, majd ugyanazon méréssel újra összevetni a blokkelfogadási veszteségeket. Nem implementáltuk ezt a következő javaslatot. A teljes blokkgráf végleges kiválasztására még nincs biztonság-/finality-egyenértékű mérés.

Korlátok: 16 fix ismert peer, kicsinyített shortcut-keret, három új mag, rövid futás; a v0.7 részleges átvétele helyi report-hoz igazított értékbecslés, nem változatlan 108-peer benchmark. A v0.10 adaptáció csak tx unicast, időfüggő v0.5 költséggel. Idealizált globális linkállapot/felfedezés, a handshake és in-band jelentések modellezve, de nincs valós discovery, aláírás, PoW, teljes gazdasági modell, online konszenzus vagy fizikai CPU/memória/energia-mérés. A portfoglalás jövőre előre lefoglalhat, túlbecsülheti a torlódást. A teljes leltár és ismétlődő gossip költsége nagy. Nem production benchmarking. A `tx_per_s` utólag elfogadott egyedi tx az első 36 s blokk-létrehozási időpontjai alapján /36; `completion` az összes beérkezőhöz mér; a P95 csak megtartott tx, `within3` az összes beérkezőt használja. A `bytes_per_unique` az összes átvitel (handshake, tx, telemetry, inventory, block) becsült bájtja, sikertelenül indított csomagokkal. A drain az utolsó esemény END-hez képest, nem véglegesség. Az elfogadott blokkok különböző szabályai miatt nem biztonság-egyenértékű eredmény. A geometria nem ad új fizikai kapacitást. Nincs gazdasági vagy konszenzus döntés.

## English summary

Integrated experiment: unchanged v0.5 ledger helpers and controller, v0.7 sampled (up to eight) damped shortcut selection adapted to in-band local rate/queue estimates, optional v0.10-style equal-hop low-load unicast routing. Both the constrained FCC block graph and free DAG-6 control use the SAME 16-peer compact FCC communication graph, shared ingress/egress ports (4× v0.5 nominal per-link rate), identical exogenous arrivals, proposals and churn. Seven sampled shortcut initiators; 10 s dwell, 75% replacement threshold, max four extra links/peer. No memory or utility pruning. The v0.5 block flood, reports, and inventory are charged to the same ports; duplicate concurrent sends of an identical block over one connection generation are suppressed in all main arms after a paired 32-run pilot. This is a common transport control, not a fully efficient block propagation protocol. No global current remote queues are used in scoring, but current topology/membership and slot availability are idealized; discovery cost is incomplete. Port reservations can exaggerate queueing. New links cannot increase physical bandwidth. Alternative routing keeps the same destination and hop count, only affects unicast transaction dispatch/retry, and leaves block flood unchanged.

48 main paired runs (seeds 81–83), 449,280 synthetic arrivals and 325,480 included by the 48 s mining cutoff; 2352 samples. Under identical adaptive8 conditions, 3D vs free DAG-6 achieves 133.58 vs 191.40 tx/s in shift and 106.79 vs 217.98 in stress. Stress completion 48.05% vs 95.40%; 3D rejects about half produced blocks under its coordinate conflict/descendant rule. DAG-6 is an idealized dependency-valid-retention control, not security-equivalent. Block messages dominate modeled traffic and draining can take hundreds of simulated seconds. Neither adaptive shortcuts nor optional equal-hop selection consistently improves full ledger throughput/service cost. Only 181 of 234,451 equal-load dispatches change route; all preserve reference hop count. All 48 runs actually converge after drain, not online finality. Earlier 108-peer standalone results are not directly comparable; no real PoW, signed/dependent transactions, finalized TPS, energy or production validity. Do not select additional algorithms or a final consensus from these results. See Hungarian details and CSVs. Economic rules unchanged.

## Reproduction

Python 3.13, standard library only for integrated motor. Reference v0.7/v0.10 files are archived for source comparison, not imported by the integrated engine. `raw_results.zip` contains integrated results/history, both seed-80 pilots, and two original v0.5 reference rows for verification. Run from this directory:

```sh
python build_integrated.py
python experiment.py --seeds 81 82 83 --dedup --workers 4 --out reproduced
python summarize.py reproduced --out reproduced_summary
# Optional pilot controls:
python experiment.py --seeds 80 --workers 4 --out pilot_reproduced
python experiment.py --seeds 80 --dedup --workers 4 --out pilot_dedup_reproduced
# Extract integrated_results.csv and reference_v05_results.csv from raw_results.zip first:
python verify.py
```

Compare rows by model/profile/seed/arm, not order. Two v0.5 archival rows reproduce all 52 deterministic fields and two v0.11 rows all 69 deterministic fields; CPU runtime excluded. The summary generation was reproduced byte-for-byte on the recorded batches. Every main row passes proposal accounting, unique-coordinate/triangle invariants for 3D, equal-hop totals, and complete post-drain state agreement. All prior source versions preserved. No external compute used.
