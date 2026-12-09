# T03.2 — Mért torlódáson alapuló adaptív kapcsolatvezérlés / Congestion-gated adaptive shortcuts

2026-12-09 · EXPLORATORY / KÍSÉRLETI KUTATÁS

[R2](../R2_SELECTION.md) · [T03](../T03_regional_state/README.md) · [T03.1](../T03_1_adaptive_regions/README.md)

## Magyar összefoglaló

A T03.1 tanuló regionális munkamegosztását, állapotkezelését és párhuzamos útvonalválasztását változatlanul hagyjuk. Csak a mozgatható gyorskapcsolatok átrendezési feltételét módosítjuk. A cél a felesleges átkötések elkerülése és a tartós torlódás célzott enyhítése, többlet fizikai kapacitás nélkül. Továbbra is 64 csomópont, 8 régió, 268 kapcsolat (16 mozgatható), 10 ms lépés, 8 CPU-egység/csomópont/lépés, 4 küldő és 4 fogadó csomag/csomópont/lépés, 2 csomag/irányított él/lépés. Az előző kísérlet 1024 tárcája, 16 egység/kérelem, az integer M01 elszámolás, a tárcafüggőségek és az atomi commit-orákulum változatlanok. Nem valós konszenzus.

### Új szabály: `gated_links`

200 ms-os időablakban, a ténylegesen továbbított hopok soridejét mérjük az üzenet eredeti forrás- és célrégiója szerint. Két egymást követő ablak szükséges: legalább 40 új régióközi üzenet, 40 továbbított hop, legalább 0,75 időlépés átlagos hop-várakozás, legalább 20% pozitív várakozású hop. Ez mért torlódásjelző, de nem teljes fizikai telítettségi diagnózis (a még sorban álló hopokat nem számolja a várakozásba). A mérést függőben levő átkötéskor is folytatjuk. A keresleti és forgalmi EWMA változatlanul 0,4 friss súllyal működik.

A három legkevésbé használt, legalább 300 ms életkorú mozgatható élből keresünk donort. A tényleges előző időablak élsoridőiből számított irányított költségek mellett a donor elvételekor várható teljes forgalmi többletköltséget levonjuk az új él becsült hasznából. Az él két irányának becsült szabad kapacitását külön számítjuk az elmúlt ablak portkihasználásából, és a várható nyereséget ezzel korlátozzuk; legalább 0,5 csomag/lépés összes szabad kapacitás szükséges. A célrégiópár forgalmi nyereségének becslését mínusz a donor teljes hálózati veszteségét és egy 4 csomag-időlépésnyi küszöböt maximalizáljuk; ez nem valós overhead-számla. A jelöltél becsült késleltetése egy időlépés. Pozitív nettó becslés esetén történik csere. Az időablakos, rögzített költségű legrövidebbút-becslés nem szimulálja előre a teljes új torlódási állapotot. Megmarad a stabil alapgráf, az élkeret, a meglevő utak biztonságos kiürítése és a 30 ms setup-késleltetés. Egyidejűleg egy csere lehet folyamatban. A portkapacitások nem nőnek.

Visszaállítási jelölt: az áthelyezett él eredeti pozíciója, ha a jelenlegi régiópár legalább két ablakon át alacsony várakozást mutat (0,375 lépés, 10% alatti késleltetett hoparány), az él kihasználása legfeljebb 10%, a szükséges végpontok elérhetők, és a becsült nettó veszteség legfeljebb 2 csomag-időlépés. Az eredeti élhez való visszatérés nem kötelező, ha ezek a feltételek nem teljesülnek. A fő futásokban **egyetlen visszaállítás sem következett be**. A recovery profilban az eredeti 16 gyorskapcsolatból átlagosan 12 maradt az eredeti helyen; a teljes visszaelosztási ciklus tehát nem igazolt.

### Mérések

21 új rövid gated futás (FCC local75/hotspot/corridor, valamint két szabad topológia hotspot/corridor, három mag) + 42 azonos feltételű T03.1 archivált learn és learn_links kontroll. 9 új FCC recovery eset: három policy × három mag; 900 ms kezdeti corridor-forgalom után 2700 ms egyenletes, 75%-ban helyi terhelés, azonos 2400 kérés/s. Az első 900 ms az eredeti corridor beérkezéseivel azonos. A normál rövid teszt 180 lépés, recovery 360 lépés; minden esetben tényleges kiürítés. A recovery hosszabb, ezért a rövid profilokkal nem közvetlenül hasonlítandó össze. Magok: 401–403. A korábbi rövid pilot külön szerepel, nem része a fő statisztikának (a végleges streak-kezelés és recovery-horizont előtti verzió). 72 fő összehasonlított eset, ebből 30 új és 42 archív. 349920 kérelem, 286188 fedezett tranzakció. 212 kapcsolatcsere az összes fő esetben, ebből 47 a gated modellben. Minden kérelem eldől, minden pénzmegmaradási és referenciaállapot-ellenőrzés teljesül. Négy újrafuttatás: két gated sor 48-48, két régi kontroll 42-42 determinisztikus mezőben egyezik.

### FCC eredmények — három mag átlaga

| Profil | Learn tx/s | T03.1 tx/s | T03.2 tx/s | T03.1 P95 ms | T03.2 P95 ms | T03.1 cserék | T03.2 cserék |
|---|---:|---:|---:|---:|---:|---:|---:|
| local75 | 1959.07 | 1959.44 | 1959.07 | 130 | 133.33 | 2 | 0 |
| hotspot | 1066.11 | 1091.30 | 1107.78 | 1156.67 | 1146.67 | 8 | 1.67 |
| corridor | 735.93 | 794.44 | 779.81 | 1883.33 | 2000 | 7.67 | 5.67 |
| recovery | 1104.35 | 1292.41 | 1320.09 | 1706.67 | 1676.67 | 6.33 | 4 |

A T03.2 local75 azonos a változatlan learn kimenetével. Hotspot: 79,2%-kal kevesebb csere, +1,51% sikeres elszámolás/s a T03.1-hez képest. Corridor: −1,84% elszámolás/s, magasabb P95, kisebb csereszám. Recovery: +2,14% elszámolás/s, alacsonyabb P95, 4 csere/futás, de nincs visszaállítás. A teljesen szabad hálózat gated változata egyik rövid terhelésnél sem kezdeményezett cserét, ezért az eredmény az ottani learn változattal egyezik. Regionális szabad corridor: 843,52 tx/s (T03.1 818,33), 1836,67 ms P95 (1810), 3,67 csere (7,67). FCC geometriai fölény nem igazolt. A kisebb csereszám nem igazol valós CPU-/energiamegtakarítást, mert a számítási és kommunikációs vezérlés overheadje nincs levonva.

### Döntési javaslat és korlátok

T03.2 a kevésbé beavatkozó vezérlés kutatási jelöltje; nem igazolt általánosan gyorsabb T03.1-nél. A T03.1 és a rögzített tanuló változat maradjon kontroll. Külön vizsgálandó a tartósan kihasználatlan él visszaosztása, a hosszabb távú helyreállás és a szabályok érzékenysége. A T04 előtt nem szükséges újabb geometriai szabályokat bevezetni. A 200/300/30 ms időállandók, kapacitás- és várakozási küszöbök, három donor, költségbecslés, visszaállítási szabály és recovery profil kísérleti választások. Rögzített kis hálózat, három mag, szintetikus terhelés. A vezérlés globális méréseket használ a szimulátorban; nincs decentralizált telemetria, valós kapcsolatépítési erőforrásmérés, valódi replikáció, konszenzus, R2 hash-gráf, foglalás, PoW vagy véglegesség. Nem módosítjuk a gazdasági szabályokat. A sebesség az időablakon belül sikeresen elszámolt kérelmeké, nem finalized TPS.

## English summary

T03.2 retains the T03.1 work-sharing and state-affinity machinery, with a stricter, history-only shortcut relocation rule. Require two consecutive 200 ms epochs of high interregional message demand and measured queue waits on transmitted hops. Estimate net benefit against the cost of removing a low-use mature shortcut; cap expected gain by recent directional endpoint spare capacity. Keep existing port and link budgets, drain old routes, 30 ms setup. Attempt return only when low measured waiting/use, available original endpoints and near-nonnegative expected benefit coexist. No return occurred in the experiment; full restoration is not demonstrated. 30 new runs, 42 archived matched controls, 4 exact repeats. 349920 requests, 286188 funded settlements; all conserve money and match the serial reference state. FCC hotspot gets 1107.78 vs 1091.30 successful/s with 1.67 vs 8 relocations; corridor 779.81 vs 794.44 with 5.67 vs 7.67 relocations. Local75 zero relocations; recovery 1320.09 vs 1292.41 with 4 vs 6.33 relocations. No unique FCC superiority or general throughput dominance. Controller overhead, distributed telemetry and settlement/finality not modeled. No economic changes. Keep controls; prefer gated policy as a research candidate only.

## Reproduction

Python 3 + NetworkX 3.6.1. From this directory:

```sh
python build_t03c.py
python t03c_adaptive.py --models fcc --profiles local75 hotspot --policies gated_links --workers 4 --out fcc_local_hot.csv
python t03c_adaptive.py --models fcc --profiles corridor --policies gated_links --workers 3 --out fcc_corridor.csv
python t03c_adaptive.py --models regional_free free --profiles hotspot --policies gated_links --workers 4 --out other_hot.csv
python t03c_adaptive.py --models regional_free free --profiles corridor --policies gated_links --workers 4 --out other_corridor.csv
python t03c_adaptive.py --models fcc --profiles recovery --policies learn --workers 3 --out recovery_learn.csv
python t03c_adaptive.py --models fcc --profiles recovery --policies learn_links --workers 3 --out recovery_links.csv
python t03c_adaptive.py --models fcc --profiles recovery --policies gated_links --workers 3 --out recovery_gated.csv
python t03c_adaptive.py --seeds 401 --models fcc --profiles hotspot corridor --policies gated_links learn_links --workers 4 --out repeat.csv
# Extract raw_results.zip for reference_T03b.csv if needed.
python summarize_t03c.py
```

Compare rows by seed/model/profile/policy. Runtime varies. All sources and raw measurements included; inherited modules preserved. The old pilot is exploratory and not reproducible from the final controller alone. No external compute used.
