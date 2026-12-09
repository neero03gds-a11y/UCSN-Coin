# UCSN block_geometry v0.6/A-B — geometric and adaptive communication shortcuts

2026-12-09 · EXPLORATORY / PROPOSED. Independent extension of v0.5 research; not a new ledger protocol. No changes to economic rules. Full reconciliation with the original philosophical study remains pending. Research ID: `block_geometry/v0.6` (provisional).

## Magyar összefoglaló

Két kérdés: (A) a meglévő FCC geometrián kialakított csillag-tetraéder és spirál kommunikációs gyorskapcsolatok önálló előnye; (B) a változó kapacitásnak megfelelő adaptív gyorskapcsolatok előnye. A v0.5 blokk-, pozíció- és konszenzusmodellt ez a különálló kísérlet NEM futtatja: először izolálja a kommunikációs és feldolgozási réteget. A gyorskapcsolat kétirányú P2P kapcsolat, nem történelmi blokkok módosítása. A v0.6/C teljes integrált szimuláció még nincs kész.

### Geometria

108 csomópont: a (0..5)^3 egész koordinátájú pontok páros koordinátaösszeggel. 450 alapél, négyzetes távolság 2. A szabályos csillag-tetraéder két, a kocka váltakozó csúcsain álló tetraéder: 8 csúcs, 6 valódi élmetszéspont, 24 élrész. A metszéspontok az egybeeső élfelezőpontok. s=1-nél az összes élrész már FCC-alapél; s=2-nél 24 új, 2√2 hosszúságú élrész. Két s=2 motívum középpontjai (2,2,2), (3,3,2), közös csomópont nélkül. Mind a 48 él új. A spirál 3 fordulatú, táguló térbeli helix (t=0..1, θ=6πt, r=0,4×6,25^t, z=0,25+4,5t) 49 mintája a legközelebbi, még nem használt, az előzőhöz nem alapéllel kapcsolódó rácspontra illesztve. Ez diszkrét spirálközelítés, nem tökéletes geometriai aranyspirál. A kényszerített illesztés alakja nem optimális.

A kontrollok: FCC-alap; két csillag; egy spirál; 48 véletlen extra él; külön a csillag és a spirál teljes négyzetes élhossz-hisztogramját megőrző véletlen kontroll. Legfeljebb 4 extra él csomópontonként (a spirál 2-re korlátozódik saját útstruktúrája miatt). Azonos élszám nem azonos fokszámeloszlás: a véletlen kontrollok ezt nem egyeztetik pontosan. A geometriai hossz nem fizikai linkkésleltetés. Az összes rendezetlen pontpár (5778) legrövidebb útja Floyd–Warshall algoritmussal mérve. Öt mag (21–25); determinisztikus geometriák ismétlései nem független mérések.

| Modell | Átlagos lépésszám | Átmérő (átlag) | Extra élhossz (átlag) |
|---|---:|---:|---:|
| base | 3.336 | 7.0 | — |
| star | 2.907 | 6.0 | 2.828 |
| spiral | 3.021 | 6.0 | 2.395 |
| random | 2.710 | 5.0 | 4.145 |
| random_star | 2.891 | 6.0 | 2.828 |
| random_spiral | 3.003 | 6.2 | 2.395 |

A csillag és a spirál rövidítik az utat az alaphoz képest, de nem igazolható geometriai fölény a hasonló élhosszú véletlen kontrollal szemben. A hosszabb véletlen élek még jobban rövidítenek. A geometriai előretervezés esetleges koordinációs előnye külön vizsgálandó.

### Eseményvezérelt kísérlet

100 fő futás (10 szabály × 2 profil × 5 mag). 1 392 000 szintetikus független beérkezés, 1 181 330 befejezett feldolgozás a 48 s időhatárig, összesített ismételt adatok. Két kiválasztott futás (shift/star/21, stress/adaptive_slow/25) mind a 21 mezőjében pontosan egyezett az újrafuttatással. Pilot (20. mag) kizárva.

36 s terhelési ablak, 12 s regenerálódási ablak. 3 fázis, 12 s/fázis. Fázisonként eltolódó 24 gyors peer, a többiek negyedakkora feldolgozási rátával. 12 peer offline 12–23 s között, visszatéréskor a megszakadt műveletek elveszhetnek. Fix ismert roster, magonként azonos kiesés és források. A források 70%-a 18, fázisonként eltolódó térbeli hotspot csomópontból. Minden profilban 60/s véletlen forrás–cél háttérüzenet (4000 B), nincs háttér-retry. Tranzakciók 250 B; aláírás/UTXO nélkül. Fizikai linkkésleltetés a geometriai hossztól független, magonként párosított, szimmetrikus 25–75 ms közötti egyenletes értékek átlagából.

| Profil | Tranzakció/s fázisonként | Gyors peer feldolgozás/s | Peer sávszélesség Mbit/s |
|---|---|---|---|
| shift | 180/620/280 | 20/20/20 | .6/.3/.6 |
| stress | 180/780/280 | 20/12/20 | .3/.1/.3 |

Minden kimenő él azonos peer-szintű kimenő porton, minden bejövő él azonos bejövő porton osztozik, küldéskor mindkettőt lefoglalja; a kisebb sávszélesség korlátoz. Nincs éllel együtt kapott új fizikai sávszélesség. A fogadó feldolgozó soros szerver, szolgáltatási idő 1/rate. A fázisváltás az új szolgáltatásokra és átviteli kezdésekre hat, a már ütemezetteket nem méretezi át. A stressz középső fázisában a névleges feldolgozó kapacitás is kisebb lehet, mint a beérkezési igény. Offline forrás újrapróbál 0,6 s múlva, megszakadt átvitel/feldolgozás max. 3 elküldési próbálkozás, ideális azonnali hibajelzéssel. A dinamikus él megszüntetése megszakíthat folyamatban lévő vagy előre tervezett utat. Nincs blokk-gossip és nincs véglegességi ACK.

Minden politika azonos célpontválasztást és útvonalkeresést használ: 1 s-onként újraszámolt súlyozott összes-pár útvonal, 2 s késleltetésű közös sor- és rátaállapot; a topológia/online állapot és linkkapacitás a szimulátornak azonnal ismert. Útsúly: fizikai késleltetés + 250 B átviteli ideje + max. 0,25 s-ra korlátozott becsült kimenő sor; célpont: út + becsült feldolgozási sor + 1/rate. A forrás a saját új küldéseit nem adja a késleltetett becsléshez, ezért átmeneti együttválasztás és torlódás lehetséges. Ez közös késleltetett információs modell, NEM teljesen decentralizált útvonal- vagy állapotjelentési protokoll.

Dinamikus overlay: 48, magonként rögzített véletlen kezdeményező, egy kezdeményezett él/peer, legfeljebb 4 extra él/peer, 48 összesen; hibrid: 24 fix csillagél + 24 adaptív kezdeményező. 2 s-onként helyi jelöltpontszám: (alapgráf lépésszám−1) × max(0,1, becsült ráta/(1+becsült várakozási idő másodpercben)) / (1+10×fizikai késleltetés másodpercben). A pontszám kísérleti heurisztika, nem optimum. Soros kétoldalú elfogadás a szabad élhely alapján, teljes roster ismert, aktuális online állapot idealizált. `adaptive`, `hybrid`: 4 s minimális idő, 25% javulási küszöb; `_slow`: 10 s, 75%. Kiesés feloldja a kapcsolatot; az új él 2×128 B handshake a két porton, az állapotjelentések terjesztése/felfedezése nincs modellezve vagy felszámítva. Nincs központi optimalizáló az élválasztásban, de a közös állapot elérhetősége idealizált. Kapcsolatszám a lefoglalt extra élek száma, nem feltétlenül minden online.

### Eredmények (5 mag átlaga)

| Modell | shift tx/s | stress tx/s | shift P95 s | stress P95 s | shift befejezés | stress befejezés |
|---|---:|---:|---:|---:|---:|---:|
| base | 290.04 | 231.28 | 17.60 | 23.37 | 90.9% | 74.4% |
| star | 296.67 | 230.20 | 17.16 | 23.52 | 91.9% | 74.3% |
| spiral | 296.19 | 242.46 | 17.17 | 23.04 | 91.7% | 77.0% |
| random | 303.57 | 246.81 | 16.51 | 23.24 | 92.2% | 79.1% |
| random_star | 295.18 | 235.23 | 16.67 | 23.11 | 91.1% | 75.2% |
| random_spiral | 295.26 | 228.69 | 18.35 | 23.68 | 92.5% | 73.0% |
| adaptive | 311.42 | 251.07 | 14.92 | 23.64 | 93.0% | 83.0% |
| hybrid | 308.21 | 250.71 | 16.30 | 23.36 | 93.3% | 81.3% |
| adaptive_slow | 313.19 | 261.47 | 14.91 | 23.24 | 93.4% | 84.3% |
| hybrid_slow | 308.17 | 253.92 | 15.50 | 23.43 | 93.0% | 82.4% |

Az adaptív lassú szabály az alaphoz képest +8,0% / +13,1% terhelési ablakban befejezett tx/s (shift/stress); a véletlen kontrollhoz képest +3,2% / +5,9%. A stresszben a 3 s-on belüli arány nem javult (33,0% vs alap 34,4%), és P95 közel azonos. A dinamikus kapcsolatok megszakítása sok retry-t eredményezett: shift 423,6→75,2, stress 1771,6→1616,0 gyors vs lassú adaptáció. Kapcsolat hozzáadások+eltávolítások: shift 464,4→292,4, stress 404,4→304,8. A lassú adaptáció csökkentette a váltásokat. A háttérforgalom stresszben a véletlen kontrollnál jobban teljesít (1904/2160), mint lassú adaptációnál (1557/2160), vagyis az extra tx-teljesítmény nem minden forgalom javulása. A becsült összes továbbított bájt/befejezett tx stresszben 2505→1814 az alaphoz képest, de ebben a háttérforgalom is szerepel, valamint nem tartalmazza a telemetria terjesztését. Nem azonos szolgáltatási minőség vagy teljes költség. Az önszabályozó kapcsolatok előnye itt átviteli/feldolgozási eredmény, nem igazolt 3D főkönyvi előny.

Mérőszámok: tx_per_s = 36 s-on belüli befejezések/36; completion = 48 s-ig befejezett/összes érkezés; P95 feltételes, csak befejezett tx, futásonként számítva és átlagolva; within1/within3 az összes érkezést használja. tx_hops = összes elindított tx-átviteli hop / érkezés (retry is); bytes_per_completed = összes elindított tx és háttérüzenet hop bájt + handshake / befejezett tx. A már lefoglalt átviteli bájt megszakításkor is számít. Nem valódi wire format. A linkváltás az összes hozzáadás+eltávolítás, a kezdeti létrehozásokat is számolja.

Következő v0.6/C: v0.5 blokkfolyamattal integrálni, valós in-band állapotjelentés, fokszám/kapcsolatfelfedezési költség kontroll, él eltávolítása folyamatban lévő csomagok kiürítése után, átirányítás helyben, nagyobb hálózatméret és független holdout magok. A geometriai alakzat kiválasztása továbbra is nyitott. Nincs új konszenzus- vagy gazdasági döntés.

## English summary

This standalone communication-layer experiment separates FCC topology effects from adaptive shortcuts, prior to integration into the v0.5 ledger simulator. A true star tetrahedron has eight exterior vertices, six spatial edge crossings, and 24 subdivided edges; at unit scale all are FCC base edges. Two scaled motifs provide 48 real extra links on a 108-peer, 450-edge FCC graph. A discretized expanding helix and random controls (including exact squared-length-histogram matching) use the same shortcut budget. In matched static graphs, the motifs did not beat random links on mean shortest path. All event simulations share identical per-peer ingress/egress bandwidth and service rates, exogenous arrivals, background traffic and churn; no extra capacity is created by links. Adaptive initiators choose using a stale-rate/queue heuristic, sequential slot acceptance, hysteresis and dwell. A fixed star plus half the adaptive slots forms the hybrid. All policies use a common delayed snapshot and ideal immediate membership/topology knowledge; real in-band telemetry/discovery costs are NOT included, only link handshakes. Thus this is not a fully decentralized protocol or an equal end-to-end service-cost proof. Under both workloads slow adaptation gave the highest transaction completion rate in the offered-load window, but frequent retries and poorer background completion than random shortcuts under stress remain important drawbacks. No ledger, actual mining, transaction signatures, finality or physical energy is modeled. See Hungarian details and CSVs for exact metrics and assumptions.

## Reproduction

Python 3 with numpy and scipy (tested numpy 2.3.5, scipy 1.17.0). Run `python overlay_sim.py --out reproduced` for all 100 runs; individual `--seeds`, `--profiles`, `--policies` supported. Compare by profile/seed/policy. Source and CSVs are included. Five paired seeds are not statistical significance or proof of generalization; the slow threshold was explored on the same seeds. `summary.csv` reports mean and sample SD. No external compute used.
