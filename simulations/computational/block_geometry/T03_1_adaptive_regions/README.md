# T03.1 — Tanuló, önszerveződő regionális feldolgozás / Adaptive regional processing and shortcut relocation

2026-12-09 · EXPLORATORY / KÍSÉRLETI KUTATÁS

[R2 kiválasztása](../R2_SELECTION.md) · [T01](../T01_multipath/README.md) · [T02](../T02_worksharing/README.md) · [T03](../T03_regional_state/README.md)

## Magyar összefoglaló

Felhasználói kutatási irány: a T03 rögzített regionális állapotkezelését a T02 dinamikus munkamegosztásával ötvözni; a térbeli párhuzamos útvonalakat kihasználni; kapacitásarányos kiegyenlítés, szükség esetén célzott kapacitáskoncentráció; tartós régióközi szűk keresztmetszetnél új összeköttetés létesítése. Az első kísérlet a meglévő kapcsolati költségkereten belüli átrendezést méri, nem többlet fizikai sávszélesség kiosztását.

### Modell és azonos erőforrások

T01/T03 változatlan 64 csomópont, 8 régió, 268 kétirányú kapcsolat (FCC: 252 stabil rácsél + 16 gyorskapcsolat); 10 ms időlépés, 8 CPU-egység/csomópont/időlépés, 4 be- és 4 kimenő csomag/csomópont/időlépés, 2 csomag/irányított él/időlépés, 1000 B/csomag. FCC, regionálisan átkötött szabad és teljesen átkötött szabad topológia azonos kezdeti csomópontfokszámokkal. Az utóbbi kettőben 16, egymás végpontjait nem érintő régióközi él kijelölése súlyozott párosítással; a megmaradó alapgráf összefüggő. Eltérő áthelyezhető élhalmaz, ezért a dinamikus topológiák eredménye nem tiszta geometriai faktorteszt. A csomóponti küldési/fogadási plafon változatlan az átrendezéskor is.

1 024 tárca, 16 tárca/állapotkezelő, változatlan T03 regionális affinity-elhelyezés. Az állapotkezelők nem migrálnak. A közös bemeneti sorrend, a tárcafüggőségek, a központi atomi állapotmódosítás és az integer M01 elszámolás megmarad. 0,5%/0,25% jutalék, 0,1 UCSN illusztratív fix U; ez nem új gazdasági szabály. A fedezet nélküli kérelem nem terhelődik. A T04 foglalás, T05 elosztott commit, R2 hash-gráf, valós aláírás és teljes gazdasági motor még nincs integrálva.

### Öt változat

- `baseline`: eredeti T03 affinity, 12 küldői + 4 fogadói CPU-egység; teljes feladat a tárcafüggőségek és bemenetek után.
- `split_local`: a 12 küldői egységből 8 állapotfüggetlen előfeldolgozási egység a beérkezéskor a forráscsomópontnak jut; a maradék 4+4 állapotfüggő egység az eredeti kezelőkön, a régi függőségi sorrendben. A 8/16 arány kísérleti feltevés, nem valós profilozás.
- `adaptive`: ugyanaz az előfeldolgozás átadható másik csomópontnak. A saját régió, közvetlen szomszédok, négy távoli régiójelölt és az állapotkezelők köréből becsült CPU-sor + bemeneti út + két állapotkezelő felé menő út maximuma alapján választ. Az úton lévő feladatok is foglalnak tervezett CPU-kapacitást. Minden átküldött kérelem és előfeldolgozott bemenet hálózati kapacitást fogyaszt. A két állapotkezelő nyugtája az eredeti forráshoz kerül.
- `learn`: adaptív változat, CPU-kihasználás és tényleges élsorbeli várakozás EWMA-jával (alpha=0,15); lagged hálózati/CPU snapshot 3 időlépés. Az idle éltanulási becslés 10 lépésenként 0,8-cal csökken. Nem neurális háló; online, felejtő becslés. Az útvonalválasztás legfeljebb 8, különböző első ugrású, egyszerű út között történik; egymást követő üzenetek külön utakon haladhatnak, egyetlen üzenetet nem duplikálunk. A terhelésarányosságot azonos kapacitások mellett a Jain-féle méltányossági index (1 = azonos kihasználás) méri, nem azonos feladatszámra kényszerítjük a hálózatot.
- `learn_links`: ugyanez, 200 ms-os felülvizsgálati ablakkal, 0,4 friss súlyú régiópár-forgalmi és végpontáramlási EWMA-val. Becsült nyomás = megfigyelt forgalom / (1 + közvetlen régióközi élszám). Legalább 20 EWMA üzenet/ablak és legalább 1,5-szeres relatív nyomás szükséges az átadandó élhez képest. Pozitív megfigyelt forgalommal súlyozott útrövidülés, végponti sorok büntetése. 300 ms tartózkodási idő, egyszerre legfeljebb egy csere; régi útvonalak befejeződhetnek a lezárás alatt, az él új forgalom számára megszűnik, majd kiürülés után 30 ms létesítési késleltetés. Egy csomópont maximum egy mozgatható él végpontja. Stabil alapgráf érintetlen; legfeljebb 268 egyidejű fizikai modellél, 267–268 útvonalválasztásra nyitott él. Nincs csomagvesztés átkötéskor. Az új él a hálózat egy kevésbé terhelt kapcsolatát helyettesíti, nem új hardver.

**Fontos:** az átkötési küszöb jelenleg terhelési proxy és becsült útnyereség, nem teljes, mért tartós torlódás-detektor. A következő finomításban a magas kereslet mellett valódi soridő/kihasználtsági feltétel, tartós fennállás, kapacitásplafon, nettó nyereség, kihűlési idő, visszarendezés és kapcsolatépítési/telemetria-költség szükséges. A jelen modell már használ több útvonalat, de a helyi számítási és hálózati kiválasztás nem éles decentralizált algoritmus; a teljes gráf és közös késleltetett snapshot a szimulátorban rendelkezésre áll, a segítőválasztás az aktuális első ugrás becslését is globálisan elérheti.

### Terhelések és reprodukció

180 lépés = 1,8 s, 24 kérelem/lépés, 2400 kérelem/s, majd tényleges kiürítés. T03 `hotspot`: 75%-os koncentráció a 0/7, majd a 90. lépéstől a 2/5 régiókra. `corridor`: ugyanaz a forráslista és összegek, a kijelölt régiópárba tartozó források 80%-ánál a másik kijelölt régió címzettje; külön determinisztikus RNG. `local75`: eredeti T03 térben kiegyensúlyozott, 75%-os helyi címzettű profil, nem alacsonyabb ajánlott terhelés. A 90 túlterheléses fő eset (3 topológia × 2 profil × 5 szabály × 3 mag) és 15 helyi FCC-eset összesen 105 fő futás, 453600 ismételt szintetikus kérelem, 371925 sikeres és 81675 fedezethiány miatt elutasított tranzakció. 146 gyorskapcsolatcsere. 4 külön újrafuttatás 42 determinisztikus mező/futás egyezik. 12 eredeti T03 affinity kontroll 28 közös determinisztikus mezőben/futás egyezik. Minden kérelem eldől a kiürítés után, minden egyes döntés és egyenleg egyezik a független soros referenciával; 9 seed/profil csoporton belül az állapothash azonos. Pénzmegmaradás és azonos összes CPU-munka (16 egység/kérelem) minden futásban ellenőrzött. Az 1,8 s végén mért teljesítési arány a sikeres és elutasított döntések aránya; sikeres/s csak fedezett elszámolás. P95 a végül eldöntött összes kérelem késleltetése. Nem véglegességi TPS.

### FCC eredmények — három mag átlaga

| Profil | Modell | Döntési arány % | Sikeres/s | P95 ms | Hop kB/kérés | CPU Jain | Régió CPU Jain | Átkötés |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| corridor | adaptive | 34.98 | 726.67 | 2283.33 | 8.209 | 0.908 | 0.926 | 0.00 |
| corridor | baseline | 31.48 | 658.52 | 3680.00 | 7.634 | 0.722 | 0.735 | 0.00 |
| corridor | learn | 35.45 | 735.93 | 2233.33 | 8.618 | 0.954 | 0.961 | 0.00 |
| corridor | learn_links | 38.48 | 794.44 | 1883.33 | 8.027 | 0.936 | 0.942 | 7.67 |
| corridor | split_local | 26.74 | 562.78 | 2616.67 | 7.498 | 0.691 | 0.694 | 0.00 |
| hotspot | adaptive | 54.44 | 1058.89 | 1166.67 | 6.076 | 0.860 | 0.874 | 0.00 |
| hotspot | baseline | 40.66 | 811.11 | 2780.00 | 5.464 | 0.555 | 0.560 | 0.00 |
| hotspot | learn | 54.71 | 1066.11 | 1193.33 | 6.324 | 0.904 | 0.911 | 0.00 |
| hotspot | learn_links | 56.07 | 1091.30 | 1156.67 | 6.338 | 0.905 | 0.912 | 8.00 |
| hotspot | split_local | 25.62 | 527.22 | 1953.33 | 5.376 | 0.668 | 0.671 | 0.00 |
| local75 | adaptive | 96.83 | 1968.15 | 116.67 | 5.552 | 0.996 | 0.999 | 0.00 |
| local75 | baseline | 94.94 | 1932.96 | 196.67 | 5.354 | 0.991 | 0.998 | 0.00 |
| local75 | learn | 96.38 | 1959.07 | 133.33 | 5.663 | 0.997 | 0.999 | 0.00 |
| local75 | learn_links | 96.40 | 1959.44 | 130.00 | 5.656 | 0.997 | 0.999 | 2.00 |
| local75 | split_local | 95.93 | 1951.85 | 143.33 | 5.352 | 0.993 | 0.998 | 0.00 |

### Szabad topológiai kontroll — learn_links

| Topológia | Profil | Sikeres/s | P95 ms | Hop kB/kérés | CPU Jain |
|---|---|---:|---:|---:|---:|
| fcc | corridor | 794.44 | 1883.33 | 8.027 | 0.936 |
| fcc | hotspot | 1091.30 | 1156.67 | 6.338 | 0.905 |
| free | corridor | 1016.48 | 1593.33 | 8.360 | 0.960 |
| free | hotspot | 1085.37 | 1240.00 | 7.896 | 0.959 |
| regional_free | corridor | 818.33 | 1810.00 | 7.665 | 0.939 |
| regional_free | hotspot | 1138.52 | 1090.00 | 6.135 | 0.905 |

A FCC hotspotnál a kombinált modell +34,5% sikeres elszámolás/s, −58,4% P95 a baseline-hoz képest, magasabb hop-adatforgalom mellett. A CPU-kihasználás Jain-indexe 0,555-ről 0,905-re nő. A koncentrált régióközi forgalomnál a rögzített tanuló modellhez képest a gyorskapcsolatok átrendezése +7,95% sikeres/s, −15,67% P95, −6,86% hop-kB/kérés. Mindhárom FCC-magnál pozitív sikeres/s eltérés a rögzített tanulóhoz képest a corridor profilban. A regionális szabad kontroll is nyer, a teljesen szabad hálózat már eleve rövid régióközi utakat biztosít; a corridor profilban gyorsabb a FCC-nél. A hotspotban az előnyök vegyesek az egyes magokban/topológiákban; a megtanult becslés nem mindig gyorsabb a pillanatnyi adaptív választásnál. Normál local75 forgalomban az átkötés nem hoz érdemi többletet; átlagosan két csere történik mégis. A szabályos geometria kizárólagos fölénye nem igazolt.

Példa: 401-es mag FCC corridor. Az első nagy forgalmú 0–7 régiópár 0 közvetlen összeköttetésről 4-re bővült (3 új kapcsolat a 900 ms-os terhelésváltás előtt, egy utána). A 2–5 pár kezdeti 1 közvetlen kapcsolatáról 4-re bővült 1,65 s-ig. A kapcsolati napló minden átkötés kezdő/befejező lépését és végpontjait rögzíti. A korábbi régiópár megmaradó kapcsolatai nem csökkentek ebben a rövid mérésben; a teljes visszaelosztási ciklus még nem igazolt. Az összes kapacitásplafon változatlan.

### Döntés és következő finomítás

A számítási kapacitás adaptív megosztása továbbvihető. A tanulás és a gyorskapcsolat-építés ígéretes opció, de a fizikai/vezérlési költségek és a tényleges tartós torlódási feltételek méréséig nem végleges kiválasztás. Többszörös, független adatút a külön üzenetekhez, új összeköttetés csak meglévő port-/élkeretből; tényleges teljes porttelítettségnél a plusz overlay él nem teremt sávszélességet. Javasolt a normalizált CPU- és portterhelés, a hosszabb távú regionális igény, a mért soridő és a nettó áthelyezési nyereség közös szabályozása, majd T04/T05. A T03.1 nem oldja fel a tárcafüggőségeket, nem ad át egyenlegírási jogot. A T03 és R2 referencia változatlan.

**Korlátok és választások:** a 8 egységnyi állapotfüggetlen munka, az EWMA-k, a 200/300/30 ms időablakok, a keresleti küszöb, a corridor profil és a jelöltek kiválasztása kísérleti döntések. A vezérlőforgalom, útvonalszámítás, kapcsolati felépítés tényleges CPU-/bájtköltsége és hálózati hibák nincsenek teljesen modellezve. A 30 ms setup csak időmodell. Nincs valós konszenzus, replikáció, aláírás, PoW, blokképítés, foglalás, gazdasági kiosztás, regionális migráció vagy véglegesség. Rövid időablak, 3 mag, szintetikus forgalom. Nincs bizonyított fenntartható kapacitás vagy biztonsági egyenértékűség. Az előző T03 baseline reprodukciója sikeres, a vizsgált új mechanizmusok csak a feldolgozási és kommunikációs réteget érintik.

## English summary

T03.1 combines T03 state affinity with T02-style movable preprocessing and T01 adaptive multipath messaging under the same 64-node, 8-region, 268-link resource budget. It keeps wallet owners, per-wallet arrival ordering and the simulator's atomic settlement oracle unchanged. Five arms: baseline, local preprocessing split, reactive work sharing, EWMA learning, and learning with budget-neutral shortcut relocation. The assumed movable 8/16 CPU work units are not measured signature costs. Every transmitted input or receipt consumes modeled network capacity. Existing overlay shortcuts are retired only for new routing, drained, then replaced after a 30 ms setup delay; the base graph and port caps stay fixed. A demand-per-direct-link proxy, positive estimated route gain and endpoint queue penalties drive relocation; it is not yet a full sustained-congestion detector. 105 main runs (90 matched hotspot/corridor across all three topologies, 15 balanced local FCC), 453600 requests, 371925 accepted settlements, 146 completed relocations, 4 exact reruns (42 fields each) and 12 exact historical T03 comparisons (28 fields each). All outcomes, balances, fees and supply invariants match the independent serial reference; identical final state hashes by seed/profile. FCC hotspot learns to use spare CPU: 1091.30 successful/s vs 811.11 baseline, 1156.67 vs 2780 ms P95. In corridor, learning+relocation yields 794.44 successful/s vs 735.93 fixed learning, 1883.33 vs 2233.33 ms P95. Free topology remains faster on corridor; geometry-specific superiority is not established. Local profile shows no meaningful gain from relocation. No real finality, distributed consensus, measured physical CPU, signature validation, controller traffic or R2 integration. Keep the reactive scheduler as a control; refine sustained overload and net benefit gating and charge real control overhead before selecting the dynamic variant. No economic change.

## Reproduction

Python 3 and NetworkX 3.6.1 (same as T03). Run from this directory. The raw archive contains all named CSVs and historical reference rows.

```sh
python t03b_adaptive.py --seeds 401 --models fcc --profiles hotspot corridor --workers 4 --out pilot.csv
python t03b_adaptive.py --seeds 402 403 --models fcc --profiles hotspot corridor --workers 4 --out fcc_more.csv
python t03b_adaptive.py --models regional_free --profiles hotspot corridor --workers 4 --out regional_free.csv
python t03b_adaptive.py --models free --profiles hotspot corridor --workers 4 --out free.csv
python t03b_adaptive.py --models fcc --profiles local75 --workers 4 --out fcc_local.csv
python t03b_adaptive.py --seeds 401 --models fcc --profiles hotspot corridor --policies learn learn_links --workers 4 --out repeat.csv
python summarize_t03b.py
```

Compare rows by model/profile/seed/policy, not file row order (parallel completion order). Only runtime is non-deterministic in exact repeat comparison. `summary.csv` reports means and sample SDs. No external compute used.
