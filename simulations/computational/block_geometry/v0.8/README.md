# UCSN block_geometry v0.8 — dormant-link memory

2026-12-09 · EXPLORATORY / PROPOSED. Independent extension of v0.7 `plastic_need`; FCC base retained. No modification of block hashes, consensus, issuance or economic rules. Full reconciliation with the original philosophical study remains pending. Research ID: `block_geometry/v0.8` (provisional).

## Magyar összefoglaló

Kutatási kérdés: a használat után leépült P2P gyorskapcsolatok emlékének megőrzése segít-e visszatérő terhelésnél, és mennyire akadályozza az új helyzethez való alkalmazkodást? Ez nem neurális háló tanítása, hanem helyi kapcsolati heurisztika.

### Modell és mérési terv

A v0.7 igényvezérelt plaszticitási kommunikációs modelljének származtatott változata. 108 FCC kommunikációs peer, 450 állandó alapél, legfeljebb 48 extra kétirányú kapcsolat, extra fokszám legfeljebb 4/peer, legfeljebb egy kezdeményezett él/peer. Minden peer kezdeményezhet. A csomópontok fizikai portkapacitása nem nő az új élekkel. A fix roster, az ideális globális élkeret és a közös késleltetett megfigyelés örökölt egyszerűsítés.

Három 12 s-os terhelési ablak (0–12, 30–42, 60–72 s), mindegyiket 18 s új beérkezés nélküli szakasz követi. Megfigyelés 90 s-ig. Nincs csomópontkiesés ebben az izolált memóriakísérletben. Minden fázisban 24 gyors peer, a többi negyedakkora feldolgozási rátájú. A gyors csoport és a forráshotspot a minta szerint változik. A 70%-ban a 18-as hotspotból választott forráseloszlás az A/B/A esetben visszatér az elsőhöz; az A/B/C esetben a harmadik gyors csoport és hotspot új. A három csoport tagsága egymástól elkülönül. A véletlen forrásminták nem pontosan az első forgalom ismétlései. A háttérforgalom aktív ablakonként 60 db 4000 B üzenet/s; tranzakció 250 B. A hálózati késleltetés a geometriai hossztól független, a v0.7 szerint szimmetrizált véletlen 25–75 ms alapértékekből.

| Profil | Tranzakció/s az aktív ablakban | Gyors peer feldolgozás/s | Peer-port sávszélesség |
|---|---:|---:|---:|
| shift | 440 | 20 | 400 kbit/s |
| stress | 650 | 16 | 180 kbit/s |

A két profil külön terhelési környezet; minden azonos profil/mag/minta mellett a három politika azonos beérkezéseket, kapacitást, fizikai portot és késleltetést kap. A stressz névleges feldolgozási kapacitása 24×16+84×4=720/s, de a kommunikációs költség és az egyenlőtlen eloszlás ennél alacsonyabb eredményt adhat. Nem garantált szolgáltatási cél. 60 fő futás: 2 profil × 2 minta × 3 politika × 5 új mag (42–46). Hat pilot futás (41, shift) kizárva; a két kiválasztott reprodukció (42, repeat, recall_bias, mindkét profil) mind az 53 eredménymezőben egyezett. A fő futásokban 1 177 200 szintetikus beérkezés összesítve, 2760 számláló-pillanatkép. A 300 profil/mag/időpont csoport mindegyikében a 60 s előtti rögzített számlálók azonosak (nem teljes gráfazonossági bizonyítás).

### Kapcsolati emlékezet

Az örökölt plaszticitás minden karban működik: 2 s-os adaptációs ciklus, 8 új jelölt + inkumbens, 10 s minimális aktív idő, 4 s újrakeresési szünet, 75%-os váltási előnyküszöb az inkumbens használatfüggő védelmével. S(t+2)=0,7S(t)+0,3 min(1,B/2000), B a sikeres hop-bájtok száma. A három egymást követő, 0,12 alatti erősségű ciklus után a megfelelő korú él leépíthető. Igényvezérelt keresési valószínűség min(0,45;0,025A), A a helyi kimenő aktivitás exponenciális átlaga. Az örökölt globális állapot 2 s késleltetésű; az útvonalfrissítés 1 s-os. Dijkstra helyett Floyd–Warshall számol súlyozott összes-pár utat. A forgalom portonként soros, a célpontválasztás és útvonaltervezés minden karban azonos. A fizikai kapcsolat eltávolítása megszakíthat átvitelt. A 2×128 B handshake költsége benne van, a telemetria/felfedezés teljes költsége nincs.

Új szabály: megszűnéskor a kezdeményező archiválja a partner azonosítóját, az él életében elért legnagyobb S értéket (ha legalább 0,3), az utolsó sikeres használat idejét és a csúcsértéknél becsült partnerkapacitást. Legfeljebb 8 emlék/kezdeményező; túllépésnél a legkisebb életkorral diszkontált érték törlődik. A memória aktív fizikai kapcsolatot nem igényel. Emlékpontszám:

`M_ij(t) = S_peak * 2^(-(t-t_last)/60) * min(c_old,c_now)/max(c_old,c_now)`.

A 60 s felezési idő, 0,15 küszöb, 8 tárolt emlék, legfeljebb 2 visszahívott jelölt és a 0,35-ös bónusz kísérleti értékek. Az emlék az aktuális becsült kapacitással súlyozott; a kód nem használ mintaazonosítót, jövőbeli kapacitást vagy terhelést a visszahíváshoz. A célpont tényleges becsült haszna a v0.7 képlete: `(BASEH-1)*max(0.1,stale_cap/(1+stale_q))/(1+10*lat)`. A meglévő kapcsolat leváltási küszöbét a memória nem írhatja felül.

- `forget`: az archívumot ugyanúgy gyűjti a méréshez, de a kiválasztásban egyáltalán nem használja. Az aktív plaszticitás megmarad.
- `recall`: 60 s-tól a nyolc új jelöltből legfeljebb kettőt a megfelelő (M≥0,15) emlékek közül választ, M szerint; a többi véletlen. Az inkumbens a nyolcon felül marad. A kiválasztás az aktuális becsült haszon alapján történik.
- `recall_bias`: ugyanaz, de az új jelölt rangsora `score*(1+0.35*M)`; az inkumbens és a váltás tényleges 75%-os plusz küszöbe változatlan.

A memória használata csak a harmadik tesztszakasz kezdetén engedélyezett, hogy az előtörténet párosított legyen. Ez kísérleti kapcsoló, nem üzemi szabály. A teszt közben is frissülhet az archívum. A `recall_links` az egész 60–90 s időablakban archivált partner újraválasztásainak száma (újonnan tanult vagy ismételten újraépített kapcsolat is szerepelhet), nem kizárólag az első A-ból visszatérő egyedi élek száma. A `memory_selected` az emlékből a jelöltlistába emelt, ténylegesen kiválasztott kapcsolatok száma. `recall_edges` a tesztben valamikor archivált partnerként újjáépített és a mintavételkor aktív irányítatlan élek száma. A 60 s előtti `archive_before_test` az archívumban tárolt kezdeményező–partner párok száma.

### Eredmények (5 új mag átlaga)

| Profil/minta | Politika | Archivált újralétesítés | 3 s-on belül, 3. burst | 12 s-ig, 3. burst | Teljesítés 90 s-ig, 3. burst | P95 (s) |
|---|---|---:|---:|---:|---:|---:|
| shift/repeat | forget | 1.6 | 62.20% | 72.38% | 99.53% | 12.37 |
| shift/repeat | recall | 14.4 | 61.94% | 71.67% | 99.45% | 12.06 |
| shift/repeat | recall_bias | 16.8 | 62.40% | 72.39% | 99.56% | 11.60 |
| shift/novel | forget | 0.0 | 63.59% | 72.09% | 98.96% | 11.97 |
| shift/novel | recall | 2.0 | 63.58% | 71.67% | 98.96% | 12.20 |
| shift/novel | recall_bias | 2.2 | 63.09% | 71.64% | 98.96% | 12.23 |
| stress/repeat | forget | 2.0 | 27.28% | 46.22% | 92.19% | 18.18 |
| stress/repeat | recall | 13.8 | 27.28% | 46.44% | 93.53% | 18.61 |
| stress/repeat | recall_bias | 16.2 | 27.03% | 46.32% | 93.34% | 18.47 |
| stress/novel | forget | 0.4 | 29.46% | 47.43% | 93.35% | 17.55 |
| stress/novel | recall | 2.2 | 30.12% | 47.39% | 92.78% | 17.92 |
| stress/novel | recall_bias | 2.0 | 30.03% | 47.37% | 92.51% | 17.86 |

Normál repeat: 68 s-nál mindhárom kar átlagosan 48 gyorskapcsolattal rendelkezik, de az archiváltként újraépített aktív élek száma 1,0 / 12,6 / 14,2. A háló tehát nem feltétlenül épül fel gyorsabban, hanem más összetételben. A preferált memória P95 átlag 6,2%-kal alacsonyabb, de a 3 s-os arány különbsége csak +0,19 százalékpont, az egyes magok eltérése -1,55 és +2,73 százalékpont. Stressz repeat recall: +1,34 százalékpont végső teljesítés, de +0,43 s feltételes P95. Novel stress recall_bias: -0,84 százalékpont végső teljesítés. Az előny nem következetes, és öt mag nem bizonyít statisztikai fölényt. A teljes hálózat 90 s-os összegezett újraküldései shift repeat esetén 10,2 / 4,6 / 4,0; nem kizárólag a harmadik szakasz újraküldései. Ezek a konkrét futások mérései, nem garantált csökkentési arányok.

**Következtetés:** a kapacitással kompatibilis kapcsolati emlékezet a visszatérő mintában jelentősen megváltoztatja az élválasztást. A hálózati teljesítmény egyértelmű javulását nem igazoltuk. Érdemes megtartani opcionális kísérleti funkcióként, nem kötelező protokollszabályként. Következő: a sikeres átvitt bájt helyett a tényleges nettó hasznot (időnyereség, sorcsökkenés, újraküldés, kommunikációs költség) tanulni, és ezt több, független, hosszabb, eltérő terhelésű futással kontrollálni; utána in-band telemetria és v0.5 főkönyvi integráció.

Korlátok: 90 s szimulált idő; fix 108 peer, nincs kiesés, nincs valódi peer discovery, globális keret és közös késleltetett állapot idealizált; minden kar azonos eljárást használ. Az emlékpeak sikeres hop-bájtokból, nem végleges tranzakcióból képződik, nincs mért nettó előny. Nincs blokképítés, aláírás, PoW, konszenzus, energia-, fizikai memória- vagy gazdasági modell. A P95 csak befejezett tranzakciókra vonatkozik. A v0.7 36 s-os folyamatos terhelési eredményei nem közvetlenül hasonlíthatók ehhez. A három kar a választást izolálja; üzemi, minden időpontban használható memória és újabb tuning nincs validálva. Nem alkalmaztunk ellenséges viselkedést. Külső számítási infrastruktúra nem szükséges ehhez a futásmérethez.

## English summary

Dormant-link memory extends v0.7's demand-driven plastic FCC communication model without altering the ledger. It archives the useful retired link's partner, peak reinforcement, last successful usage time, and target rate at the peak. Memory decays with 60-second half-life and is discounted by the ratio of old/current capacity (smaller/larger). Maximum eight entries per initiator. All arms retain active plasticity and collect history; only recall arms consult it from the third burst (60 s) to isolate the effect of memory. Up to two of eight random candidate slots can be replaced by archived candidates with M≥0.15; the bias arm multiplies candidate score by 1+0.35M. The incumbent's switching guard is unchanged. No future load or pattern label is available to selection.

The 108-peer, 450-base-edge FCC network has up to 48 extra edges and four extra edges per peer, identical shared port limits. Three 12-second bursts start at 0, 30 and 60 s, each followed by 18 s without new input. The third burst repeats source distribution/high-capacity group A or introduces group C. The two profiles use 440/650 offered tx/s and 400/180 kbit/s per-peer ports. There is no churn in this isolated experiment. Fixed roster, common stale two-second observation and ideal edge budget remain assumptions; telemetry/discovery costs are not fully modeled. All methods share the same exogenous inputs per paired seed. 60 main runs (seeds 42–46), 1,177,200 synthetic arrivals and 2,760 counter snapshots. The 300 pre-test observation groups agree on recorded counters; two selected reruns reproduce all 53 result fields. Pilot seed 41 is excluded. See the table and paired deltas above/in CSV. Memory promotes reactivation substantially for recurrent patterns, but the throughput/deadline benefit is weak and inconsistent. It can slightly degrade novel-pattern completion; P95 is conditional on completion. Archived reactivations count any previously stored partner chosen during 60–90 s, including test-time learning or repeated events. This is a communication-processing experiment, not finality, a neural network, or a production protocol. Future work should measure net utility rather than forwarded bytes and validate longer, diverse scenarios before integrating in-band communication and the ledger.

## Reproduction

Python 3, numpy 2.3.5, scipy 1.17.0. From this directory:

```sh
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python memory_sim.py --seeds 42 43 44 45 46 --workers 4 --out reproduced
python summarize_memory.py reproduced --out reproduced_summary
```

Optional `--profiles`, `--policies`, `--scenarios` permit batches. The raw archived measurements contain `memory_results.csv` (53 columns) and `memory_history.csv` (46 time samples/run). `summary.csv` reports mean/sample SD; `paired_deltas.csv` reports within-seed mean/min/max differences versus forget. The summary script checks matching recorded pre-test counters. Compare rows by profile/scenario/seed/policy, not file order. No economic rules or final technology decisions changed.
