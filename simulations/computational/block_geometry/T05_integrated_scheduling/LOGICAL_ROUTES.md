# R2-P9 — átszervezhető rendszerútvonal és dinamikus fizetési utak / Reconfigurable system route and dynamic payment routes

2026-12-10 · KÍSÉRLETI / EXPLORATORY · R2-first integration.

## Magyar

A projektgazda által elfogadott kutatási irány: egy fix szerepű, kizárólag rendszerfizetési logikai útvonal, mellette 1 vagy 2 dinamikus útvonal, a többi felhasználói forgalomé. A fizikai leképezés átszervezhető. Az útvonalak forrás–cél páronként, irányítottan értelmezettek, nem három globális vezeték. Minden csomag az I05 közös port-/él-/CPU-keretén verseng; nincs új sávszélesség. Blokkterjesztés a nem rendszerfizetési osztályban marad. Ez nem végleges konszenzus- vagy gazdasági szabály.

### Összehasonlítás
- K0: eredeti vegyes útválasztás, 0 fenntartott portegység.
- K1: korábbi egy fenntartott portegység, logikai útvonalszerep nélkül.
- A: K1 + egy kizárólagos rendszerútvonal, nulla dinamikus út.
- B: K1 + egy kizárólagos rendszerútvonal, egy dinamikus út.
- C: K1 + egy kizárólagos rendszerútvonal, két dinamikus út.

A/B/C esetén egy felhasználói útvonalat mindig meghagyunk, ha legalább két jelölt van. Kevesebb jelöltnél a dinamikus utak száma csökken; egyetlen jelöltnél dokumentált közös szükségüzem, nem garantált kizárólagosság. Az útvonal-diverzitás nem következik önmagában a 3D geometriából. A dinamikus útjelöltek kiválasztása az átfedés minimalizálását és a becsült költséget figyeli; a közös él/port nem független erőforrás.

A rendszerútvonal 20 tickenként újraértékelhető, ha becsült költsége >1,5-szeres és legalább 2 költségegységgel nagyobb a legjobbnál, vagy azonnal ha eltűnik a jelöltlistából. A dinamikus út szerepe az előző aktív mérési ablak rendszercsomag-arányától függ (20%/60% kísérleti küszöb); útváltozáskor a már úton lévő csomagok eredeti útja a T03.2 motor szerint kiürül. Az algoritmus késleltetett torlódási becslést használ; nincs valódi, decentralizált útvonaljelzés vagy csomópontkiesési protokoll. A route-kiválasztás többlet processzorideje nem kerül külön beterhelésre; a korábbi I05 blokkelődválasztás és tranzakciófeldolgozás erőforrásmodellje változatlan. A 20 tick, 20/60%, 1,5× és 2 küszöb szerkesztési/kísérleti döntés.

### Vizsgálat
A run_logical_routes.py a meglévő I01/I05/T04.1 forrásokat ideiglenes másolatban futtatja, P9 egzakt audit, adaptív kommunikáció, többes foglalás, blokképítés, teljes terjesztés, vegyes fizetési szándékok közös erőforrásokon. Fókusztesztek: kizárólagosság, dinamikus osztályváltás, torlódás miatti és érvénytelen jelölt miatti remap, csökkentett diverzitás. A GitHub Actions smoke 5 konfiguráció + pontos ismétlés (seed 401, hotspot, 30 tick), a fő mátrix 45 konfiguráció (3 mag, 3 profil, 5 változat, 180 tick). A megőrzött kontroll kódja és korábbi eredménye változatlan. Az eredményeket a tényleges futtatás naplójából kell archiválni, nem előzetesen becsülni.

### Következő integrációs kötelezettség
Az útvonal-kísérlet után az addig megépített rendszer közös R2-P9 motorba szervezése és integrált hibafeltáró szimulációja következik. A jelen modellben a T05.3 bizonyítékalapú teljesítés, tartós többségi napló és M06 gazdasági motor még nincs bekötve; az elszámolás orákulumos. A következő kapu az orákulum lecserélése tényleges üzenet- és állapotátmenetekre, megőrizve a T04.1 többes foglalást, az újrafuttathatóságot és az eredeti tranzakciók pénzügyi jelentését. T06–T09 és M01–M10 fokozatos integráció, minden új funkció után közös teszt és hibajavítás; DAG-2 portolás és teljes összehasonlítás csak utána. A hiányzó modulok nem tekinthetők késznek. Első tanulmány: II/10 fenntarthatóság, 14–17 egyenlő és díjmentes visszaosztás, 28–29 egyszerűség/autonómia — megőrzés és technológiai kiegészítés.

## English

The approved R2-first direction tests one exclusive logical system-payment route per directed source/destination pair, one or two dynamically shared routes, and remaining user routes. Keep at least one ordinary user route when possible; reduce shared lanes if insufficient candidates, explicitly report single-route degraded shared mode. Shared physical ports, links and CPUs do not gain bandwidth. Block dissemination uses the ordinary non-system class. K0: no reservations/roles; K1: one existing port reservation, no roles; A/B/C: K1 with exclusive system route and zero/one/two dynamic routes. Reconfigure fixed route immediately when invalid, or at 20-tick evaluation when estimated cost exceeds 1.5x and by at least 2 units. Dynamic classes use previous active-window system demand fractions (20/60% thresholds); prefer lower edge overlap. Existing in-flight paths drain through T03.2. These are exploratory policy parameters, not finalized. Route-control processing cost is not separately charged; no actual node-failure or distributed signaling protocol. Use inherited I05/P9 and T04.1 oracle engine, shared traffic/blocks, unit tests, five short configurations with exact repeats, 45 full configurations over three seeds/profiles. Archive actual logs. Next mandatory task: assemble accumulated system and run integrated defect-finding simulations; replace oracle with T05 certificate, durable quorum decisions and shared message accounting, then add T06–T09 and M01–M10 progressively with regression and repairs. Full DAG-2 port/comparison follows completed R2-P9. Preserve economics and first-study sustainability/equal fee-free distribution/simplicity/autonomy (§§10,14–17,28–29).

## Ellenőrzött első eredmények / Verified first results

Actions: https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48626583940 (smoke job 149438860166). 4/4 célzott teszt, 5/5 konfiguráció és pontos reprodukció sikeres; 720 kérelem/futás (300 ms beérkezés + kiürítés). 650 sikeres elszámolás, azonos állapothash mindegyik karban. Mért, nem becsült eredmények: [logical_smoke_summary.jsonl](logical_smoke_summary.jsonl).

| Kar | Rendszer P95 ms | Azonnali P95 ms | Minden peer P95 ms | Hop kB/kérelem |
|---|---:|---:|---:|---:|
| K0 | 630 | 330 | 1770 | 27,7722 |
| K1 | 320 | 250 | 1750 | 26,8361 |
| A | 900 | 410 | 2110 | 47,4444 |
| B | 1020 | 490 | 2030 | 46,5028 |
| C | 770 | 580 | 2140 | 47,6403 |

A/B/C esetén a rendszerútvonalat 37/51/43 alkalommal szerveztük át torlódási feltétel miatt; B/C esetén 91/271 dinamikus osztályváltás. Az egyetlen elérhető jelölt miatti szükségüzem 6/10/8 üzenet. Az érvénytelen jelölt miatti remap csak célzott tesztben jelent meg, nem ebben a hálózati futásban. C-ben 132/135 rendszerfizetés határidős, a többi karban 135/135. A kizárólagos szerep minden többjelöltes küldésnél ellenőrzött; a fizikai függetlenség nem garantált. A feltárt hiba/szűk keresztmetszet: minden párnál fenntartott jelölt korlátozza az útvonalakat rendszerforgalom nélkül is, a blokkterjesztésre kiterjedő tiltás pedig jelentős hop-többlettel járhat. Ez okhipotézis, nem izolált bizonyítás. A K1 a rövid mérésben jobb minden késleltetési és forgalmi mutató szerint. Nem választunk végleges útvonalpolitikát. A következő integrált motorban vizsgálandó a csak aktív rendszerforgalomnál foglalt, átszervezhető szerepkör és a blokk/hitelesítési vezérlőforgalom kiszorításának elkerülése. A teljes 45-es mérés az első ellenőrzéskor még futott.

English: 4/4 unit tests, five short configurations and five exact repeats passed; equal financial state. Exclusive roles raised hop traffic and settlement latency compared with K1. B/C recorded 91/271 dynamic role changes. The potential cause is unnecessary exclusive routing on pairs without system traffic and its impact on block propagation; this is a hypothesis, not a proven causal attribution. Invalid-path remap was verified in unit tests only; full network outage not tested. No final selection. Preserve K1 as control and investigate active-demand reservation in the common engine.
