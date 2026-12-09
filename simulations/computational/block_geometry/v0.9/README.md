# UCSN block_geometry v0.9 — utility-based connection learning

2026-12-09 · EXPLORATORY / PROPOSED. Research extension of v0.8, not an accepted network protocol. The original 3D FCC geometry remains unchanged. No ledger, consensus or economic rules changed. Research ID: `block_geometry/v0.9` (provisional). Full reconciliation with the original philosophical study remains pending.

## Magyar összefoglaló

Kutatási kérdés: javítja-e a kapcsolatok kiválasztását a hasznossági memória (a puszta sikeres átvitt bájt helyett), illetve érdemes-e negatív nettó becslés esetén aktívan megszüntetni egy már működő összeköttetést? A v0.8 kommunikációs modelljét használjuk; a blokképítés és konszenzus nincs integrálva. Az FCC-alap 108 csomópont, 450 állandó él; legfeljebb 48 új él, 4 extra él/peer. Az új él nem ad többlet fizikai sávszélességet. A teljes korábbi v0.8-as módszer a szomszédos verzió README.md fájljában olvasható.

### Hasznosság mérése és memória

Minden karban a szimulátor azonos, két másodperccel késleltetett kapacitás- és soradatokat használ. A teljes útvonalakat 1 s-onként újraszámolja; a hasznossági referencia külön, csak a 450 alapélre számolt irányított Floyd–Warshall legrövidebb út, csomagméretenként (250 B tx és 4000 B háttérüzenet). Az alapél súlya a fizikai késleltetés + csomag soros átviteli ideje a két végpont kisebb portkapacitásán + a forrás becsült, 0,25 s-ban maximált kimenő várakozása. A gyorsél elküldésekor eltárolt referencia b és az adott hop tényleges várakozását, soros átvitelét és terjedését tartalmazó idő a. Sikeres hop nyers jutalma b−a. Sikertelen, elindított hop esetén a veszteség −a; kapcsolatfelépítéskor a két 128 B handshake ténylegesen lefoglalt átviteli idejét levonjuk. A jutalom egysége másodperc, a háttér- és tranzakcióhopokat együtt számoljuk. Nem mért teljes végponti ellenpélda, hanem lokális referencia-proxy: az alapút becslése a tényleges hálózati futás késleltetett sorállapotából származik, nem külön, gyorsélek nélküli ellenpontból. Ebből nem következik összesített falióra- vagy tranzakciós időmegtakarítás.

Minden 2 s-os adaptációs ciklusban `R=clip((sum(b−a)−sum(failed elapsed)−handshake airtime)/(sum(reference times of observed hops)+0.1),−1,1)`; `M_new=0.7*M_old+0.3*R`. Ha nincs megfigyelés és költség, `M_new=0.7*M_old`. Ciklusonként összegzett normalizált nyereség, nem egyetlen hop jutalma. Az él születési idejével elkülönítjük a megszűnt és újraépült élek megfigyeléseit. Megszüntetéskor a függőben lévő hopok már eltelt várakozása külön, becsült leépítési büntetést ad az archiválandó M-hez. A később mért tényleges veszteség a globális proxyban szerepel, nem írja vissza a már archivált értéket. Az el nem indított hopok, az időhorizonton túli befejezések és a teljes útvonalat érintő újraküldések teljes hatása nincs a lokális proxyban. A teljes feldolgozási arány és retry külön mérőszám.

Archívum: legfeljebb nyolc partner/kezdeményező. Leépítéskor akkor tároljuk a pozitív M-et, ha M>0,05, és legalább három megfigyelt hop volt. Három mintával mért nem pozitív/elégtelen M esetén korábbi emlék törölhető. A v0.8-hoz hasonló 60 s felezési idő, régi/jelenlegi becsült partnerkapacitás aránya (kisebb/nagyobb), további min(1,n/8) mintaszám-súly. Legfeljebb két emlék a nyolc új jelöltből, 0,05 minimális emlékértékkel; a rangsor 1+0,35×emlék szorzót kap. A jelenlegi haszon alapképlete és az 1,75-szörös váltási küszöb a v0.8-ból változatlan. Az aktív öntanulás a legalább három hopmintát kapott inkumbens byte-erőssége helyett a max(0,M) értékkel védi a kapcsolatot; az érett él M<−0,10 esetén leépülhet. Az örökölt 10 s minimális aktív idő, 4 s újrakeresési szünet, használatfüggő inaktivitási leépülés és véletlenszerű jelöltválasztás megmarad. A negatív érték nem tiltja meg az újabb kísérletet.

### Párosított kísérlet

- `forget`: v0.8 aktív plaszticitás, tárolt emlék használata nélkül.
- `recall_bias`: v0.8 használatfüggő, bájtcsúcs-alapú emlékezet + preferencia, változatlan.
- `utility_recall`: csak az emlék képzése, jelöltlistás kiválasztása és rangsor-bónusza változik a hasznosságra; aktív élek védelme és leépítése v0.8 szerint.
- `utility_full`: hasznossági emlék és aktív hasznossági védelem / negatív él leépítése együttesen. A két aktív módosítás hatása külön nem izolált.

Azonos bemenetek profil/mag/minta szerint. Mindegyik kar gyűjti a byte- és hasznossági megfigyeléseket; emlékezés és új aktív szabály csak a 60. s-tól használható. Így a bevezetés előtti tanulási és kommunikációs előtörténet kontrollált. Három 12 s-os burst (0,30,60 s kezdettel), közöttük 18 s új beérkezés nélkül; 90 s végső horizont. `repeat` A→B→A, `novel` A→B→C; 440/650 tx/s, 400/180 kbit/s peer-port, 60/s háttérüzenet a burst alatt, 24 gyors és 84 negyedakkora rátájú peer, 20/16 tx/s a gyors peer profil szerint. Nincs churn, nincs új peer; a seed alapján változik a hotspot és a kapacitáseloszlás. A v0.8 útvonal-, kapacitás- és megbízhatósági modell változatlan; ismert roster, globális késleltetett állapot és idealizált élkeret. A telemetria, útvonal-összehasonlítás, memória és felfedezés fizikai többletköltsége nincs teljesen modellezve, a handshake benne van.

80 fő futás: 2 profil × 2 minta × 4 politika × 5 új mag (61–65); 1 569 600 szintetikus érkezés, 1 541 531 feldolgozott esemény a 90 s-os horizontig; ismételt, nem független események. 3680 topológiai/számláló pillanatkép. A 300 profil/mag/időpont csoportban a 60 s előtti számlálók egyeznek (nem teljes gráfazonossági bizonyítás). A pilot (60-as mag) kizárva; a végső kóddal két `utility_full` futás (61, repeat, mindkét profil) mind a 67 mezőben reprodukálható. Négy eredeti v0.8 kontrollfutás (61, repeat, mindkét profil, forget/recall_bias) mind az 53 örökölt mezőben egyezett.

### Eredmények — harmadik terhelési szakasz (5 mag átlaga)

| Profil/minta | Politika | 3 s-on belül | Teljesítés 90 s-ig | P95 (s) | Összes retry, 90 s | Negatív él miatti leépítés |
|---|---|---:|---:|---:|---:|---:|
| shift/repeat | forget | 62.16% | 98.30% | 11.05 | 21.8 | 0 |
| shift/repeat | recall_bias | 62.45% | 98.30% | 11.88 | 21.8 | 0 |
| shift/repeat | utility_recall | 61.98% | 98.30% | 11.45 | 23.0 | 0 |
| shift/repeat | utility_full | 61.98% | 98.30% | 11.45 | 23.6 | 0.2 |
| shift/novel | forget | 63.69% | 98.66% | 13.13 | 21.4 | 0 |
| shift/novel | recall_bias | 64.21% | 98.78% | 13.10 | 22.0 | 0 |
| shift/novel | utility_recall | 64.31% | 98.78% | 12.56 | 21.4 | 0 |
| shift/novel | utility_full | 64.47% | 98.78% | 12.56 | 29.8 | 1.2 |
| stress/repeat | forget | 27.72% | 93.45% | 18.07 | 1241.0 | 0 |
| stress/repeat | recall_bias | 27.46% | 92.61% | 18.25 | 1118.2 | 0 |
| stress/repeat | utility_recall | 27.72% | 93.46% | 18.08 | 1218.8 | 0 |
| stress/repeat | utility_full | 27.08% | 91.04% | 18.40 | 1586.6 | 56.0 |
| stress/novel | forget | 28.90% | 92.72% | 17.97 | 1010.4 | 0 |
| stress/novel | recall_bias | 29.67% | 93.88% | 17.97 | 1156.6 | 0 |
| stress/novel | utility_recall | 29.21% | 93.01% | 18.01 | 1109.4 | 0 |
| stress/novel | utility_full | 27.30% | 89.51% | 18.03 | 1641.8 | 55.8 |

A hasznossági memória a normál ismétlődő mintában 4,2 alkalommal választott visszahívott jelöltet, míg a v0.8 bájtalapú emlék által kiválasztott visszahívott jelöltek száma 15,8 (nyers CSV alapján). Eltérő archívumfeltételek, nem azonos memória-populáció. A 60 s előtt elmentett pozitív hasznosságú párok száma 38,8 (shift), 4,2 (stress). Túlterhelésben a becsült alapháló-kerülőút és a tényleges sorban állás különbsége negatívra válhat; a proxy nem képes elkülöníteni a globális torlódást egy él belső hatékonyságától. A negatív él aktív leépítése a visszatérő stresszben átlagosan 2,41 százalékponttal, az új mintában 3,22 százalékponttal csökkentette a végső teljesítési arányt a forget kontrollhoz képest. Az újraküldés 1241→1587 (+27,9%) és 1010→1642 (+62,5%) a teljes 90 s alatt. A negatív miatti leépítések átlagosan ~56/futás (stressz), de az okozati szerepet az aktív védelem módosításától nem izoláltuk. Az archívum önálló módosítása kevés különbséget ad. A novel/shift utility_recall átlagos P95 ~4,3%-kal javult, de a párosított P95-eltérés −1,94 és +0,21 s közötti; a 3 s-os arány különbsége −2,97 és +3,58 százalékpont között. Nem igazolt következetes fölény.

**Következtetés:** a túlterheléskor mért lassúság nem feltétlenül egy adott összeköttetés hibája. A használati emlékezet hasznossági proxyval történő cseréje nem bizonyult általánosan jobb megoldásnak, az aktív negatív leépítési szabály pedig e modellben kedvezőtlen stressz alatt. A v0.9 kísérleti ág marad, nem aktiválandó alapértelmezésként. Megtartandó az egyszerűbb, véletlen jelöltválasztású csillapított kapcsolódás. Következő: a teljes útvonal sikeres kézbesítése és célba érési ideje, a terhelési környezet normalizálása, kapcsolat kiváltása csak mért tartós relatív előny alapján, kiürítési fázis és újraküldések minimalizálása; később valódi in-band telemetria és v0.5 főkönyvi integráció. A javítás külön új hipotézis, itt még nincs mérve.

Mérőszámok: a P95 csak a befejezett tranzakciók feltételes percentilise, futásonként számítva és átlagolva; a határidős és teljesítési arány az összes adott burstben érkezett tranzakcióhoz viszonyít. `recall_links` az örökölt bájtarchívum alapján mér; `utility_selected` a hasznossági emlékként jelölt és ténylegesen kiválasztott partnerek száma, `utility_reactivations` minden, hasznossági archívumban szereplő partner újraépítése a tesztben. `net_proxy_seconds_test` a 60 s-tól elindult és a 90 s-ig megfigyelt shortcut-hopok nyers nyereségének, veszteségének és handshake-költségének összege; a párhuzamos hopok másodpercösszege NEM falióra-idő. A későbbi vagy el sem indult hopok hiányoznak, a becsült alappálya nem tényleges ellenpélda. Az aktív életkor és költségküszöb kísérleti választás. A változatlan v0.8 fizikai linkmegszüntetési modell megszakíthatja a folyamatban lévő csomagokat. A modell nincs összekapcsolva valós blokkokkal, aláírásokkal, PoW-val, konszenzussal, energiával vagy gazdasági elszámolással. Öt mag, rövid futások; nincs általánosítási/statisztikai bizonyítás. Nem mértünk valós CPU/memóriaigényt. Külső gép nem szükséges.

## English summary

v0.9 tests whether a signed utility memory improves the v0.8 demand-driven FCC shortcut network. Same 108 peers, 450 base links, up to 48 shortcuts, shared per-peer ports, 90-second A–B–A or A–B–C bursts, two traffic profiles and five fresh seeds. Four paired arms: no recall, unchanged byte-peak memory with bias, utility recall with the old active-link rules, and utility recall plus active-link retention/pruning based on utility. All arms collect both memories; the new selection/active rules apply only after 60 s. Observed successful shortcut-hop time is compared with a size-specific estimated base-only route computed from the same delayed state. The signed, normalized reward includes observed failed-hop time and handshake serialization; an EMA (0.7 old + 0.3 reward) and age/capacity/confidence-discounted archive guide recall. Pending-hop elapsed cost is penalized on retirement. The reference is not an observed no-shortcut counterfactual. Aggregated hop seconds do not measure end-to-end wall-clock savings. The positive utility archive is sparse under stress (4.2 vs 38.8 entries before the test). The 80 main runs produce no consistent benefit from utility recall, and active utility retirement worsens severe-load completion and retries: repeat/novel completion 91.04%/89.51% versus 93.45%/92.72% without recall. The active arm jointly changes incumbent protection and negative pruning; causality is not isolated. Two exact reruns (67 fields) and four original v0.8 control comparisons (53 inherited fields) succeeded. The proposal remains optional research, not a protocol decision. Future tests should distinguish congestion from link quality, use end-to-end outcomes and drain a connection before switching; no integrated ledger, finality, real mining, power, actual distributed discovery or telemetry-cost validation. Hungarian methods and table above provide details. Economic rules unchanged.

## Reproduction

Python 3, NumPy 2.3.5, SciPy 1.17.0. From this directory:

```sh
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python utility_sim.py --seeds 61 62 63 64 65 --workers 4 --out reproduced
python summarize_utility.py reproduced --out reproduced_summary
```

Compare by profile/scenario/seed/policy. `raw_results.zip`: all 80 result rows (67 fields) and 3680 history observations. `summary.csv` reports mean/sample SD; `paired_deltas.csv` reports within-seed mean/min/max differences vs forget. `verification.csv` records the successful comparisons. No external compute used.
