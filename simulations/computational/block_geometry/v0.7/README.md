# UCSN block_geometry v0.7 — emergent, plastic communication shortcuts

2026-12-09 · EXPLORATORY / PROPOSED. User-selected research direction: retain the original 3D FCC tetrahedral–octahedral geometry and permit random candidate discovery with damped, capacity-aware communication shortcuts. No predefined star or spiral is required. This is a standalone communication-layer experiment, not an accepted ledger or consensus protocol. Economic rules remain unchanged. Reconciliation with the first philosophical study is still pending.

## Magyar összefoglaló

A v0.6 kommunikációs modelljére épülő kísérlet azt vizsgálja, hogyan szerveződhetnek önmaguktól a gyorsítókapcsolatok, az idegrendszeri plaszticitáshoz hasonló használatfüggő megerősítéssel és leépüléssel. A blokk-hash kapcsolatok változatlanok: az új élek kizárólag kétirányú P2P kommunikációt modelleznek. A v0.5 főkönyvi motorral még nincs integráció.

### Paraméterek és módszer

- 108 FCC kommunikációs peer (450 állandó alapél), maximum 48 extra kapcsolat, legfeljebb 4 extra él/peer. Az extra élek nem hoznak létre új fizikai sávszélességet. A teljes kommunikáció azonos peer-szintű ki- és bemenő portokon osztozik.
- 36 s terhelés + 12 s regenerálódás; 2 s-os topológiai ciklus, 1 s-os útvonalfrissítés. 12 peer offline 12–23 s között; ismert roster. Fázisonként 24 gyors peer, a többi negyedakkora rátával. Változó forráshotspot, minden profilban 60 háttérüzenet/s (4000 B) és 250 B-os szintetikus független tranzakciók. Azonos külső bemenetek profil/mag szerint. Nincs aláírás, blokk-gossip, PoW vagy véglegességi ACK.
- Shift: 180/620/280 tx/s, gyors peer 20 tx/s, linkhez nem, hanem peer-porthoz rendelt sávszélesség 0,6/0,3/0,6 Mbit/s. Stress: 180/780/280 tx/s, gyors peer 20/12/20 tx/s, 0,3/0,1/0,3 Mbit/s. A szimulátor közös, két másodperc késleltetésű állapotot, azonnali topológia/online ismeretet és teljes rosterből vett mintát feltételez. A telemetria, felfedezés és koordináció tényleges továbbítási költsége továbbra sem szerepel, a 2×128 B handshake szerepel. Nincs valódi elosztott felfedezés.
- A v0.7 első 30 futása: `base`, fix `random`, `adaptive_slow` (teljes jelöltlista), `adaptive_random8_slow`, `adaptive_random24_slow`. 48 rögzített kezdeményező, egy kezdeményezett él/peer, 10 s tartózkodási idő, 75% becsült javulás a váltáshoz. Az inkumbens minden véletlen mintában megmarad összehasonlítási alapnak. Az új él becsült haszna a v0.6 képletét követi. A `overlay_sim.py` és `overlay_results.csv` tartalmazza ezt a szakaszt.
- A további 18 futás (`plastic_sim.py`): minden online peer kezdeményezhet; a 48-as globális keret ideális kísérleti korlát, nem megvalósított decentralizált foglalási mechanizmus. Kezdetben nincs extra él. Véletlen sorrendben, ciklusonként 8 jelöltből + inkumbensből választ az azonos teljesítménypontszám alapján. Egy kezdeményezett él/peer, 4-es teljes extra fokszámkorlát. Új élre az üres helyű peer ciklusonként 12% valószínűséggel tesz kísérletet, a megszüntetést követő 4 s várakozással. A kiesett végpont kapcsolatát a következő topológiai ciklus eltávolítja.
- `plastic_control`: azonos növekedés és 10 s/75% csillapítás, használatfüggő védelem és kihasználatlansági törlés nélkül. `plastic`: az él erőssége S(t+2)=0,7 S(t)+0,3 min(1,B/2000), B a kétmásodperces ciklusban sikeresen kézbesített hop-bájtok száma (tx és háttérüzenet egyaránt). Nem végleges tranzakciók vagy szabad sávszélesség mérése. Kezdeti S=0. Az inkumbens lecseréléséhez a jelölt becsült értéke >1,75(1+S)×inkumbens érték. A legalább 10 s-os él megszűnhet, ha három egymást követő ciklusban S<0,12. A tényleges linkcserék pillanatnyi megszakításokat, retry-t okozhatnak.
- `plastic_need`: azonos plaszticitás, de az új él keresésének valószínűsége min(0,45;0,025A), A a helyi igény exponenciális átlaga (A(t+2)=0,5A(t)+0,5×új helyi küldési igények és kimenő továbbítási kísérletek száma). Egy művelet a forrásnál több számlálóeseményt is okozhat; ez heurisztikus aktivitásmérő, nem egyedi tx-számláló. Az első mintán nincs új él, mert nincs még forgalom. Nincs megadott geometriai gyorsítóalakzat. Minden paraméter kísérleti, nem optimalizált.

### Eredmények

48 fő futás (8 politika × 2 profil × 3, 31–33. mag). 668 160 szintetikus beérkezés összesítve (nem független ismétlések). A két megismételt shift/31 futás (`plastic_control`, `plastic_need`) mind a 21 eredménymezőben egyezett. 18 plaszticitási futás × 25 pillanatkép = 450 mért topológiai állapot. A grafikon és GIF a tényleges koordinátákból és éllistákból készül.

| Politika | Shift tx/s | Stress tx/s | Shift completion | Stress completion |
|---|---:|---:|---:|---:|
| base | 300,48 | 246,16 | 94,2% | 78,8% |
| random | 304,84 | 260,93 | 93,4% | 82,8% |
| adaptive_slow | 313,78 | 277,06 | 95,2% | 87,9% |
| adaptive_random8_slow | 314,72 | 276,89 | 94,6% | 86,2% |
| adaptive_random24_slow | 310,41 | 279,51 | 94,8% | 87,7% |
| plastic_control | 308,37 | 260,54 | 93,4% | 84,0% |
| plastic | 311,05 | 266,36 | 94,1% | 85,7% |
| plastic_need | 306,93 | 269,68 | 94,3% | 84,3% |

A tx/s a 36 s-os terhelési ablakban befejezett feldolgozások/36. A completion a 48 s-ig befejezett összes beérkezés aránya. A P95 feltételes, csak befejezett tx; az összes beérkezéshez viszonyított határidős arány külön mérőszám. A kombinált összegzés (`combined_summary.csv`) mindhárom mag átlagát és mintaszórását tartalmazza.

A `plastic_need` 0 extra kapcsolatról indul; shift esetén 8 s-nál átlagosan 44,3, 16–40 s között jellemzően 48, 48 s-nál 31 kapcsolat. Stresszben 48 s-nál 39,7 kapcsolat marad. A 8–36 s-os mintákban a kapcsolatok átlagosan 68,2% (shift), illetve 69,2% (stress) esetén érintenek legalább egy aktuális nagy kapacitású online peert. A véletlen két online végpont egyszerű referenciaértéke ~41,4% (nem egyeztetett fokszám- vagy élhossz-kontroll). Ez összhangban van a kapacitáspontszám explicit használatával, nem független felfedezése egy természeti törvénynek. Az extraélek önmagukban ritkán zárnak háromszöget: átlagosan 0,022 / 0 per mintapont (shift/stress); az FCC-alap háromszögei természetesen megmaradnak. Nem alakult ki előírt csillag vagy spirál; a minták rövid időtávú, változó kapacitásközpontok körüli hosszú összeköttetések. A plaszticitás javít a saját azonos növekedésű kontrolljához képest (+0,9%/+2,2% tx/s), de nem múlja felül a v0.7 egyszerűbb, csillapított véletlen jelöltlistás stratégiáit. Az igényvezérelt verzió stresszben 969 újraküldés/futás átlagot adott a random24 1357-éhez képest, cserébe kisebb befejezési arányt és tx/s-ot. Az 1–3 s-os határidős arányt és háttérforgalmat is ellenőrizni kell, nem csak az áteresztőképességet.

**Korlátok:** kis, fix tagságú hálózat, 48 s-os rövid megfigyelés, 3 párosított mag, idealizált közös késleltetett megfigyelés, globális keret, szabad teljes rosterből választás, nincs tényleges telemetria/felfedezési költség. Az aktuális nagy kapacitású csoport kívülről változik; nem a szimuláció termel új fizikai kapacitást. A megerősítés sikeres hop-bájtokon alapul, nem tranzakció-véglegességen. A kihasználatlan él leépülése után új keresés lehetséges; a háló teljes nyugalmi leépülése még nincs igazolva. Az FCC-hash gráf, a P2P overlay és a végleges konszenzus három külön kérdés. Sem a stabilitás, sem a statisztikai fölény, sem a termelési alkalmasság nem igazolt. Külső számítási erőforrás nem szükséges a vizsgált mérethez. Nincs gazdasági változás.

Következő: a kiválasztott kutatási irány integrálása a v0.5 blokkfolyamattal; terhelésfüggő helyi felfedezés, in-band jelentések, befejezésig megőrzött (draining) élek, kontroll azonos extra élszámmal és fizikai kapacitással; több méret, hosszabb forgalmi/nyugalmi ciklusok. Az elfogadott koncepció az FCC alap és a random, csillapított adaptív P2P kapcsolódás; a konkrét plaszticitási heurisztika még nincs elfogadva.

## English summary

The selected research direction preserves the original 3D FCC tetrahedral–octahedral base and explores random, damped, performance-sensitive bidirectional communication shortcuts. No star-tetrahedron or spiral overlay is forced. The standalone v0.6 communication simulator is extended with 8/24-candidate random discovery and three growth policies. All peers may initiate in the latter policies (subject to a modeled global 48-edge budget and per-peer four-edge cap). `plastic_control` uses 10 s dwell and 75% hysteresis; `plastic` additionally protects frequently used links using an EMA of successfully delivered hop bytes and prunes long-idle links; `plastic_need` gates new-link exploration by local recent demand. All use capacity/queue/latency scoring and the same base FCC graph, per-peer ports, exogenous workload and churn. See Hungarian details for exact formulas and thresholds. The 48 paired runs and 450 measured snapshots show adaptive clustering around high-capacity peers and partial pruning after the load falls. Plasticity modestly improves its matched growth control but does not outperform simpler damped sampled discovery. No statistically established superiority, final consensus, real decentralization, energy saving or end-to-end blockchain performance is claimed. Explicit simplifying assumptions include ideal delayed shared state, known roster, global resource budget, no discovery/report dissemination cost, independent synthetic transactions and no ledger. No changes to economic rules. Full integration and reconciliation with the original philosophical study are pending.

## Reproduction

Python 3.13, numpy 2.3.5, scipy 1.17.0; optional Pillow and DejaVu Sans for local GIF rendering. Run from this directory:

```sh
python overlay_sim.py --out .
python run_plastic.py
python run_need.py
python render_evolution.py
```

The `traces.zip` in GitHub contains the two JSON trace files; extract before rendering (the local full package already contains them inside this nested archive). `combined_summary.csv` and `evolution_metrics.csv` are derived from raw results/traces by `summarize_evolution.py`. `render_evolution.py` embeds actual measured snapshots into an offline HTML viewer and produces a GIF for shift/seed31/plastic_need. Compare deterministic rows by profile/seed/policy. A chart point is one recorded snapshot, not an interpolated new run. All files are research artifacts, not production software.
