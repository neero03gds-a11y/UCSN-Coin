# N-SN OPEN — Three modes without fixed route or connection counts
# Három kommunikációs üzemmód rögzített útvonal- és kapcsolatszám nélkül

2026-12-10 · EXPERIMENTAL, owner-requested research alternative. Preserve previous controls.

## Magyar

A projektgazda kérése: az N-SN legyen mentes a 8+1+1 útvonalszám-korlátozás alól, miközben a három kommunikációs funkció külön megmarad. A 8+1+1 R2-P9/DAG2 és korábbi NSN kontrollt nem töröljük. Az eredeti stabil hálózatot és meglévő 16 gyorsélt megőrizzük; a három osztály külön sorai, 2/1/1 dinamikusan kölcsönözhető kvótája, azonos 4 packet/node/tick és 2 packet/edge/tick irányonkénti fizikai kerete és közös CPU-ja változatlan. Az új kapcsolat nem ad új portkapacitást.

### Új változatok

| Jelölt | Útvonal | Új kapcsolatok |
|---|---|---|
| R2, DAG2 | Meglévő M1, max8 user jelölt, stabil system és block | Korábbi GrowthGate, +8, max1/végpont |
| NSN_CLOSED | NSN neurális parent + user MLP; M1 | Lokális tanuló growth +8, max1/végpont |
| NSN_OPEN_ROUTES | NSN parent + user MLP, minden elérhető első-hop jelölt mindhárom osztályban | Ugyanaz a korlátozott lokális growth |
| NSN_OPEN | NSN_OPEN_ROUTES | Rögzített össz- és végpontonkénti darabszámkorlát nélkül |

Az OpenPaths minden elérhető első szomszédhoz egy hurokmentes, legrövidebb suffixet képez a topológia aktuális változatán. Nincs max8 vagy shortest+2 levágás. Ez nem minden egyszerű út exponenciális felsorolása: az első-hop jelöltek száma a tényleges gráf foka szerint változik. A topológiai útvonaltábla a szimulátor közös gráfjából készül, lusta cache; valódi peer discovery, helyi útvonal-felfedezés és telemetria továbbra is fejlesztendő. A felhasználói osztály meglévő lokális MLP-rangsora megmarad. A rendszerfizetési osztály minden csomagnál megengedett útvonalköltség alapján választ, külön sor és kvóta mellett. A block osztály változatlan logikai BFS terjesztési fát használ (egy célzott fogadó minden ágon); az ág fizikai továbbítása a direkt él helyett más megengedett útra térhet, ha a becsült haszon legalább 1,25-ös költségarány. Ez nem redundáns teljes blokk újraküldése minden lehetséges úton. A block és system policy nem külön neurális modell, hanem adaptív determinisztikus routing; a felhasználói MLP tanulása változatlan.

Az OpenGrowthGate pontosan ugyanazt a helyi forrás–cél páros súlymegerősítést, epoch-kvalifikációt, pozitív haszon- és fizikai porttartalék-feltételt használja, mint a korábbi LocalGrowthGate, de nem ellenőrzi a +8 capet és az egy új él/végpont korlátot. Eredeti élt soha nem távolít el. Egyidejűleg egy setup engedélyezett, 3 tick setup és előzetes arbiter CPU-job; ez átmeneti megvalósítási ütemezés, nem a teljes kapcsolatszám felső határa. A véges egyszerű gráf fizikai maximuma természetesen a csomópontszámtól függ. A 60 tickes beérkezési horizont miatt legfeljebb egy aktiválás fér bele a két epoch-kvalifikáció után; a +8 cap feloldásának terhelt hatása ezért nem igazolható ebből a rövid tesztből. A célzott unit test 10 új élt épít ugyanarra a végpontra, igazolja a numerikus korlátozás eltávolítását; nem tekintendő terhelt hálózati mérésnek.

### Erőforrás és mérés

Minden karnál (R2/DAG2/NSN) azonos három osztály, port/él/CPU keret, T04.1, T05 Q1/P1, H0/H2, MIT licenc. A user, system és block útvonaltervezés külön mért és külön terhelt CPU-job a forrás közös sorában; a parent selector, SGD és growth-arbiter saját kalibrált CPU-költsége is megmarad. Az open jelölt cache-létrehozása a route választáskor részben a mért időben van; a helper és egyéb táblafelépítés, fizikai setup/keepalive forgalom, extra kapcsolatfenntartás/memória és teljes node recovery még nincs teljesen terhelve. 3 profil × H0/H2 × 5 kar × 2 fázis, 60 konfiguráció, seed401 kalibráció, seed402 független értékelés, 60 tick. Ellenőrzés: azonos input hash, pénzügyi hash, lezárt tartós posting/ACK/foglalás, P9 audit, eredeti élek, minden osztály CPU/hop accounting, egyedi blokklogikai célok teljesülése. Mérés: P95, CPU, hop kB, max jelöltszám, >8 jelöltet használható döntések száma, block detour, degree, új él és tényleges felhasználás. [Actions 48672619985](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48672619985). Négy célzott unit test: 15 elérhető első-hop jelölt, mindhárom mód adaptív választása, >8 új él és egy végpont több új éle, telített port elutasítása.

### Korlátok és visszatérés

TUNE: első-hop útválasztás vs teljes dinamikus shortest path, valódi lokális telemetria, cache építés és invalidálás, route CPU és memória skálázása, blokkelágazások terhelési küszöbe, growth exact-pair vs régiós aggregáció, hosszú horizont, fenntartási és kapcsolategyeztetési költség, új él visszabontás/hiszterézis, változó kapacitás. A nyílt kapcsolatszám nem enged korlátlan fizikai átvitelt. BLOCKER: tartós vagy rekonstruálható neurális állapot és determinisztikus fallback, H3–H5, tényleges node kiesés, T06–T09, teljes gazdasági motor közös integrációja. A rövid teszt és a unit test nem igazolja a teljes önszerveződést. Gazdasági és konszenzus-szabályok változatlanok. Nem választunk végleges protokollt, megőrizzük az eredeti kontrollokat.

## English

Owner-requested experimental N-SN exemption from fixed 8+1+1 path counts while retaining the three separate traffic classes and shared physical budgets. OpenPaths considers one simple shortest suffix for every reachable first hop, without the 8 or shortest+2 cutoff; not every simple path. User neural ranking retained, system dynamically chooses each packet's path, logical block dissemination tree retained but branch transport may detour on measured congestion. System/block routing are adaptive deterministic policies, not additional neural models. OpenGrowthGate removes total +8 and per-endpoint +1 caps, preserving observed qualification, port spare and original links. One setup at a time remains. The 60-tick arrival horizon cannot demonstrate >8 integrated new links; positive unit test can demonstrate numerical caps are gone. Compare capped R2/DAG2/NSN, open paths with capped growth, open paths plus uncapped growth. All arms charge user/system/block planning, selector, growth and applicable SGD on the shared CPU; calibrate each separately on seed401, evaluate seed402. Actual setup/maintenance packets, memory, telemetry and full recovery costs remain open. No financial or consensus rule change. Keep previous controls and update tuning register after verified results.


## Ellenőrzött H0 mérés / Verified H0 comparison

[Actions 48672619985](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48672619985), [30 nyers sor](neural_open_h0_verified.jsonl). 4/4 célzott teszt és 30/30 H0 kalibrációs/értékelési konfiguráció sikeres, 43200 ismételt kérelem, azonos input és pénzügyi hash párosított csoportonként. Seed402, független CPU-kalibrációval:

| Profil | Mutató | R2 | DAG2 | NSN_CLOSED | NSN_OPEN_ROUTES | NSN_OPEN |
|---|---|---:|---:|---:|---:|---:|
| local75 | Rendszer P95 ms | 2780 | 2780 | 2820 | 2860 | 2920 |
| local75 | Hop kB/kérelem | 41,311 | 41,710 | 41,708 | 45,574 | 44,857 |
| local75 | Összes CPU egység | 28216,042 | 28147,024 | 28813,739 | 29433,668 | 29474,553 |
| hotspot | Rendszer P95 ms | 5720 | 5690 | 5690 | 5730 | 5880 |
| hotspot | Hop kB/kérelem | 43,141 | 43,565 | 43,744 | 45,395 | 46,394 |
| hotspot | Összes CPU egység | 28316,110 | 28210,482 | 29030,048 | 29761,452 | 29821,001 |
| corridor | Rendszer P95 ms | 6270 | 6150 | 6230 | 5640 | 5620 |
| corridor | Hop kB/kérelem | 49,542 | 49,217 | 49,664 | 50,457 | 50,065 |
| corridor | Összes CPU egység | 28331,066 | 28224,698 | 29045,686 | 29631,240 | 29665,380 |

NSN_OPEN vs NSN_CLOSED rendszer P95 local75 +3,55%, hotspot +3,34%, corridor -9,79%. Max13 jelölt minden osztályban, három held-out futásban user 23189, system 6100, block 76143 választásnál >8 jelölt elérhető. Ez nem jelenti azt, hogy az összes >8. útvonalat használtuk, vagy hogy azok függetlenek. Block detour 4072/2785/2490 a 33075/35343/35280 logikai block message közül. Minden új lokális gyorsél aktiválása 0, ezért nincs bizonyíték az uncapped growth terhelt előnyére; a +8 cap feloldása és az egy végponthoz 10 új kapcsolat csak célzott tesztben igazolt. Az NSN_OPEN_ROUTES is javítja a corridor P95-öt, így a nyitott útvonalválasztás hatása vizsgálandó, nem az új kapcsolatok létrehozásának tulajdonítandó. Külön kalibrációs charge miatt két growth politika nullás aktiválás mellett is eltérő CPU/eredményt adhat. A H2 csoportok az első ellenőrzéskor futnak. / H0 verified, mixed latency gains, additional network/CPU costs, no integrated growth activations. Full H2 pending at this check. All three traffic classes actually saw up to 13 admissible candidates.
