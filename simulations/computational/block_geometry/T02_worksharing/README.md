# T02 — Regionális számítási kapacitásmegosztás / Regional compute work sharing

2026-12-09 · EXPLORATORY PILOT / KÍSÉRLETI KUTATÁS

[R2 kiválasztása](../R2_SELECTION.md) · [T01](../T01_multipath/README.md). A T02 a T01 kommunikációs overlayre épülő önálló feladatütemezési kísérlet. Az R2 főkönyvi struktúrája és az UCSN gazdasági szabályai változatlanok. Nem tranzakciós TPS-mérés és nem konszenzusvizsgálat.

## Magyar összefoglaló

### Cél és modell

A számítási feladatok térbeli átcsoportosításának hatását mérjük. A feladatok függetlenek, csak olvasó számításokat jelképeznek (pl. aláírás-ellenőrzés előkészítése). A bemenet eredetileg a feladatot fogadó csomóponton van. A másik csomóponton végzett számításhoz a teljes bemenetet át kell vinni, majd az eredményt vissza kell juttatni. Nem delegálunk számlaírást vagy egyenlegmódosítást.

A T01 eredeti, változatlan `t01_multipath.py` topológiái és korlátai: 64 csomópont, 8 logikai régió, 268 kétirányú kapcsolat, ebből az FCC-n 16 távoli extra él. Regionális szabad kontroll: fokszám- és csomópontonkénti régióirányú fokszámőrző élcsere. Teljesen szabad kontroll: fokszámőrző élcsere regionális korlát nélkül. A szabad kommunikációs overlay nem a DAG-2 blokkgráfja; a blokkgráfot most nem szimuláljuk. A három modellben azonos minden egyes csomópont fokszáma, a teljes linkszám és a modellezett kapacitás.

10 ms időlépés, 8 absztrakt CPU-munkaegység/csomópont/időlépés, 4 be- és 4 kimenő csomag/csomópont/időlépés, 2 csomag/irányított él/időlépés. Minden csomag 1000 B. A CPU-k sorban álló feladatokat FIFO sorrendben hajtanak végre, az időlépés keretéig; csak az összes bemeneti csomag megérkezése után indulhat a számítás. Távoli feldolgozás eredménye egy csomag. Helyben a bemenet és az eredmény nem használja a hálózatot. A T01 adaptív, legfeljebb 8 jelölt, legrövidebb+2 hop útvonalát alkalmazzuk csomagonként; a továbbítási kapacitás ténylegesen levonódik minden hopon. A feladat eredményét egyszer vesszük át, a CPU-keretet, csomóponti és élkeretet, valamint a munkaegységek megmaradását futás közben assert ellenőrzi.

### Ütemezési szabályok

- A (`local`): minden feladat a beérkezési csomóponton fut.
- B (`region`): a fogadó csomópont saját régiójának nyolc csomópontja a jelölthalmaz.
- C (`near`): B és a fogadó csomópont összes közvetlen overlay-szomszédja, beleértve a közvetlen távoli gyorskapcsolatot. Ez nem kizárólag földrajzi közelség.
- D (`remote`): C és legfeljebb nyolc további, mag és forrás szerint determinisztikusan mintavételezett csomópont. A jelölthalmaz nagyobb; nem elkülönített, azonos jelöltszámú kísérlet.

A becsült befejezési idő a még elvégzendő CPU-munka, a bemenet és az eredmény útvonalainak becsült sorban állása és a bemeneti csomagok sorosítási költsége. A külső jelöltnél további 1 időlépés preferenciaköltség (maradjon helyben, ha alig jobb a külső jelölt). A távoli CPU- és hálózati telemetria a T01 szerinti késleltetett snapshotból származik; az aktuális első-hop sor csak a forrásnál látható, az ugyanazon forrás adott időlépésbeli saját új foglalásait hozzáadjuk. A snapshot a hozzárendelt, még nem feldolgozott (bejövő adatúton lévő) munkát is tartalmazza; ez idealizált foglalási információ, nincs megvalósított protokoll vagy vezérlőcsomag-költség. A szimulátor nem használ jövőbeli feladatokat a döntésben. A kezdeti pilot után a visszaút becslését korrigáltuk, hogy a forrás ne lássa a távoli végpont aktuális első-hop sorát; a 108 fő futás és a négy reprodukció már ugyanazzal a végső kóddal történt, a korábbi pilot nem része a végső mérésnek.

### Terhelés és mérések

300 időlépés (3 s) beérkezés, 32 feladat/időlépés, összesen 9600/futás (3200 feladat/s). Feladatonként 8, 12 vagy 16 munkaegység, egyenletes véletlen választás; átlagos kínált CPU-terhelés 75%. `balanced_small`: egyenletesen választott forrás, 1 csomag bemenet. `hotspot_small`: a források 75%-át két kijelölt régióból választjuk, a többit az egész hálózatból (várhatóan 81,25% összesen a két célzott régióban); a 150. időlépésben a terhelt régiók 0/7-ről 2/5-re váltanak. `hotspot_large`: azonos munka és forrásfolyam, 4 csomag bemenet. A feladatlista azonos profil/mag mellett minden topológián és szabálynál azonos. A hotspot két adatmérete azonos mag esetén azonos forrás/munkamennyiség. Legfeljebb 2000 további időlépés a kiürítésre. Magok: 301–303.

108 fő futás = 3 topológia × 4 szabály × 3 profil × 3 mag. 1 036 800 ismételt szintetikus feladat, mind teljesült a tényleges kiürítés végére. 4 külön reprodukció, 32 determinisztikus mező/futás, mind egyezett (CPU-futásidő kizárva). A 3 s-os beérkezési ablak végéig elvégzett, a forráshoz visszaérkezett eredményeket tekintjük határidőn belülinek. P95 a végül elvégzett feladatok teljes end-to-end ideje, nem CPU-idő vagy tranzakció-véglegesség. A P95-ek a három futás percentiliseinek átlagai. A hop-bájt a teljes futás minden adat- és eredménycsomagjának minden élen történő továbbítását számolja. A táblázatban decimális kB szerepel.

### FCC eredmények (3 mag átlaga)

| Profil | Szabály | Teljesítés 3 s-ig | Feladat/s | P95 ms | Kiürítés ms | Hop kB/feladat | CPU-kihasználtság |
|---|---|---:|---:|---:|---:|---:|---:|
| Egyenletes, 1 kB | A | 98,97% | 3167,00 | 90,00 | 150,00 | 0 | 74,37% |
| Egyenletes, 1 kB | B | 99,32% | 3178,11 | 53,33 | 46,67 | 0,243 | 74,64% |
| Egyenletes, 1 kB | C | 99,31% | 3177,89 | 50,00 | 50,00 | 0,252 | 74,64% |
| Egyenletes, 1 kB | D | 99,31% | 3177,89 | 50,00 | 50,00 | 0,252 | 74,64% |
| Vándorló hotspot, 1 kB | A | 65,53% | 2097,11 | 2096,67 | 2630,00 | 0 | 49,30% |
| Vándorló hotspot, 1 kB | B | 65,30% | 2089,67 | 2056,67 | 2413,33 | 1,686 | 49,31% |
| Vándorló hotspot, 1 kB | C | 98,13% | 3140,22 | 150,00 | 160,00 | 1,376 | 73,96% |
| Vándorló hotspot, 1 kB | D | 98,22% | 3142,89 | 136,67 | 143,33 | 1,497 | 74,03% |
| Vándorló hotspot, 4 kB | A | 65,53% | 2097,11 | 2096,67 | 2630,00 | 0 | 49,30% |
| Vándorló hotspot, 4 kB | B | 65,48% | 2095,33 | 2056,67 | 2303,33 | 1,548 | 49,29% |
| Vándorló hotspot, 4 kB | C | 94,27% | 3016,67 | 373,33 | 480,00 | 2,678 | 71,04% |
| Vándorló hotspot, 4 kB | D | 94,12% | 3012,00 | 366,67 | 490,00 | 3,095 | 70,97% |

### Topológiai kontroll — C szabály

| Profil | FCC teljesítés / P95 | Regionális szabad teljesítés / P95 | Teljesen szabad teljesítés / P95 |
|---|---|---|---|
| Egyenletes, 1 kB | 99,31% / 50 ms | 99,28% / 50 ms | 99,35% / 50 ms |
| Hotspot, 1 kB | 98,13% / 150 ms | 98,17% / 140 ms | 98,52% / 100 ms |
| Hotspot, 4 kB | 94,27% / 373,33 ms | 94,22% / 353,33 ms | 96,32% / 210 ms |

### Következtetés

A C szabály az FCC-n a kis adatú hotspotnál a beérkezési ablakban 49,74%-kal több befejezett feladatot hoz, a P95 92,85%-kal csökken, a CPU-kihasználtság 49,30→73,96%. A pusztán saját régión belüli megosztás nem oldja meg az egész régió túlterhelését. A C a nagy adatú hotspotnál is 43,84%-kal több feladatot fejez be, bár a P95 373,33 ms-ra nő. A D kis adatú hotspotnál 0,08 százalékpont körüli további teljesítést és 13,33 ms P95-csökkenést ad a C-hez képest; nagy adatú hotspotnál a teljesítés enyhén romlik, a hop-bájt költség 2,678→3,095 kB/feladat (+15,56%). Egyenletes terhelésben a D ugyanazt adja, mint C az FCC-n, nem választ további távoli jelöltet. A C ezért az elsődleges továbbvizsgálandó ütemező, D opcionális kontroll; nem jóváhagyott protokollszabály. A geometriai hálózat kizárólagos fölénye nem igazolt: a teljesen szabad kontroll hotspotban gyorsabb. A regionális szervezettség ugyanakkor helyi munkánál csökkentheti a továbbítási költséget: a B szabály kis adatú hotspotnál FCC 1,686 vs szabad 2,621 hop kB/feladat, közel azonos befejezési aránnyal. A szabad overlay több közvetlen, régión kívüli jelölttel rendelkezhet, így a C jelölthalmaza nem topológiától független. A topológiai eredmény ezért a topológia és a rá épített jelöltszabály együttes hatása.

Következő T03: adatlokalitás szerint szervezett, tényleges számlaállapottal és tranzakciófüggőségekkel működő modell. Az állapot tulajdonlása és egységes elszámolása külön protokollkérdés. A T02 nem igazolja, hogy egyenlegírást szabad tetszőleges másik régióra delegálni. A további kísérletekben mérendő a telemetria/CPU-költség, hosszú terhelés, különböző adat/munkamennyiség, kiesések, gyorskapcsolat-sűrűség és a geometria nélküli regionális kontroll. Az R2 döntés változatlan.

**Korlátok:** absztrakt CPU-egységek (nem mért hardveridő), három mag, kis hálózat, rövid 3 s-os terhelés, rögzített tagság, független feladatok, nincs hibás csomópont, valódi aláírás, konszenzus, bányászat, állapotírás vagy gazdasági elszámolás. Az ütemezés/útkeresés és a telemetria vezérlőforgalma nincs a kapacitásból levonva. A 8 CPU-egység, 32 feladat/időlépés, profil, adatméret, régióbeosztás, 8 távoli jelölt és preferenciaköltség kísérleti választások. A mért feladat/s nem UCSN TPS; nincs igazolt fenntartható maximum. Nem vizsgáltunk tényleges R2/DAG-2 főkönyvi integrációt.

## English summary

Standalone T02 work-sharing pilot using unchanged T01 overlay generation and packet budgets. 64 workers, 8 regions, 268 bidirectional links, matched per-node degrees and modeled capacities. Each worker has 8 abstract CPU units per 10 ms tick; 32 independent jobs per tick require 8/12/16 units (mean 75% total offered CPU load). Remote execution transfers the entire 1 or 4 kB input and a 1 kB result over the actual simulated queues. Policies A: origin only; B: own region; C: own region plus direct overlay neighbors (including direct long-range links); D: C plus eight sampled nonlocal candidates. Queue-aware estimate uses delayed remote workload/network snapshots, current source-local first-hop queues, one-tick external-worker preference and same-source same-tick reservations. Idealized telemetry and scheduler CPU are not charged. Hotspot profiles direct 75% of source draws to two of eight regions (plus uniform residual traffic), shifting halfway. 108 paired main cases, 1,036,800 jobs, all delivered after drain; four separate exact checks, 32 deterministic fields each. Preliminary code was corrected before the main runs to use stale remote return-path queue estimates. Tables above report three-seed means.

On FCC, C raises small-hotspot timely completion from 65.53% to 98.13% (+49.74% jobs/s), CPU utilization from 49.30% to 73.96%, and reduces P95 from 2096.67 to 150 ms. Large inputs increase network cost and latency; C still improves completion from 65.53% to 94.27%. D gives only a small additional benefit on small inputs and adds ~15.6% hop bytes/job on large inputs, with slightly lower completion. C is a candidate for further study, D remains a control. Unrestricted topology achieves better hotspot latency/completion than FCC with the same link/node budgets; no geometry-only superiority. Own-region-only transfers may cost less on a regional overlay. Candidate sets depend on adjacency, so topology and scheduling interact. These are synthetic independent jobs, not ledger TPS, finalized payments, real CPU or sustained capacity. No changes to R2 or economic rules. T03 must separately investigate state placement and dependent transactions, keeping final state mutation under an explicit settlement rule.

## Reproduction

Python 3, NetworkX 3.6.1. From this directory:

```sh
python t02_worksharing.py --workers 4 --out reproduced.csv
python repeat_t02.py
python summarize_t02.py --input reproduced.csv
```

Compare rows by seed/model/profile/policy; runtime_s varies. Original `results.csv` and `repeat.csv` are in `raw_results.zip` (also directly in the local package); `summary.csv` and `verification.csv` are included. No external compute used.
