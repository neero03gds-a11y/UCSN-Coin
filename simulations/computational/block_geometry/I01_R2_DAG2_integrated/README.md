# UCSN I01 — R2 / DAG-2 integrated comparison

2026-12-09 · EXPLORATORY / KÍSÉRLETI KUTATÁS

[T04.1](../T04_1_multiple_reservations/README.md) · [R2 kiválasztása](../R2_SELECTION.md) · [v0.19](../v0.19/README.md)

## Magyar összefoglaló

Cél: a kiválasztott T04.1 `multi` feldolgozási szabály megtartása mellett különválasztani a blokkgráf (R2 / DAG-2) és a kommunikációs overlay (FCC / regionális szabad / teljesen szabad) hatását. A `none` kontroll változatlan T04.1, blokkrögzítés nélkül. A blokképítés az orákulum által sikeresnek ítélt elszámolások UTÁN történik, a blokkok többletforgalma a közös hálózati sorokat terheli. Ez nem valódi elosztott főkönyvi konszenzus, hanem csatolt feldolgozás–rögzítés–kommunikáció kísérlet. A T05 még nincs implementálva.

### Modell és azonos paraméterek

T04.1 forrásmoduljai: 64 csomópont, 8 régió, 268 kezdeti kétirányú kapcsolat; azonos csomópontonkénti fokszám, 16 áthelyezhető gyorskapcsolat. 1024 tárca, 10 ms időlépés, 8 absztrakt CPU-egység/csomópont/időlépés, 4 be- és 4 kimenő csomag/csomópont/időlépés, 2 csomag/irányított él/időlépés, 1000 B/csomag. 180 időlépésnyi beérkezés, 24 kérés/időlépés (2400/s), tényleges kiürítés, 401–403 mag. Profilok: `local75`, `hotspot`, `corridor`. A M01 szabály, egész számú egyenlegek, normál/kedvezményes jutalék (0,5%/0,25%) és kísérleti fix 0,1 UCSN üzemeltetési díj változatlanok. T03.2 torlódásvezérelt átkötés, adaptív többútvonalas továbbítás, önálló előfeldolgozás, regionális állapotok, T04.1 többes foglalás. A fő kísérletben nincs lejárat vagy mesterséges hiba (`multi`), ezek kódja megmarad, de nem teszteljük újra. Nincs csomópontkiesés.

Az integráció új, mindkét blokkgráfra azonos szabályai:

- A sikeresen elszámolt tranzakciót a forráscsomópont a saját blokksorába veszi; egyszer szerepelhet. Maximum 40 tx/blokk, 400 ms-os várakozási határ a legkorábbi helyi sikeres elszámolástól; a feldolgozás végén a maradék is blokkba kerül. Mind a 64 csomópont lehet építő, új virtuális PoW-kapacitás nincs. Egy időlépésben csomópontonként legfeljebb egy blokk.
- Az R2 és DAG-2 a v0.19 moduljaival és saját eredeti 80 kezdőblokkos bootstrapjával indul. R2: lokálisan üresnek ismert koordináta legalább két közvetlen foglalt szomszédkoordinátával; két különböző koordinátájú előd 1–2 rácslépésnyire, mohó őselérhetőség szerint, opcionális, pozitív többletelérésű 30 s-on belüli távoli előd. A célkoordináta kiválasztása a H(coord) mod 64 forráspreferenciával, ennek hiányában az összes alkalmas pozícióból determinisztikus RNG-vel történik. Nem a v0.19 súlyozott bányászati ütemezésének reprodukciója. DAG-2: helyileg elfogadott blokkokból az eredeti tip-first, majd mélység/hash sorrend, két előd. Csak helyben ismert és függőségileg elfogadott előd választható.
- A blokk modellmérete a v0.19 `make_block` szerint: 80 B + 32 B minden elsőn túli elődre + 8 B/koordinátakomponens + 250 B/tx. A nonce a teljes eredeti tranzakciórekordokat, magot, forrást és időlépést determinisztikusan hash-eli, a hash az örökölt konstruktorral készül. A csomagok csak szimulációs azonosítókat hordoznak, nem tényleges szerializált/aláírt hálózati adatokat. A teljes modellméretet 1000 B-os csomagokra kerekítjük felfelé. A bootstrap minden csomópontnál kezdetben ismert, ezért nem továbbítjuk.
- A blokk összes töredékét a változatlan alapgráfból forrásonként képzett, 64 csomópontos BFS-fán továbbítjuk. A fa egyes ágaihoz a meglévő adaptív útvonalválasztás tartozik, így a blokktöredékek ténylegesen fogyasztják ugyanazokat az él- és portkereteket, mint az egyenlegműveletek. Nem a v0.19 ID-pull terjesztése. A teljes blokktartalom minden csomóponton megjelenik; a befogadás csak a teljes tartalom és elfogadott elődök birtokában történhet. Az elődhiányosan érkező blokkok várakoznak. Valamennyi blokk egyedi forrásból, egyedi elszámolt tx-ekkel készül; nem versengő mempool-blokképítés. A hash-ellenőrzés és az R2 geometriai ellenőrzés nem állapotvéglegesség. A véglegesítési sorrendet, fedezetet és pénzmegmaradást továbbra is a T04.1 közös orákuluma biztosítja. Az új blokképítés, hash-ellenőrzés és vezérlési logika CPU-költségét nem vonjuk le a modellezett CPU-keretből; az elődkeresés tényleges Python process CPU-idejét külön mérjük.

### Mérések

81 új fő eset: 3 mag × 3 topológia × 3 profil × 3 rögzítési mód; 54 integrált R2/DAG-2, 27 `none`. 349920 ismételt szintetikus kérelem, 288927 fedezett elszámolás, 40760 új blokk az 54 integrált esetben. A 9 archivált T04.1 FCC `multi` sor pontosan egyezik az új kontrollok 72 nem-időzítési mezőjével. Két külön ismétlés (401, FCC, hotspot, R2/DAG-2) 97 nem-időzítési mezőben egyezik. Az első önálló kontroll-CSV exportja hiányos volt; a 27 kontrollt teljesen újrafuttattuk az integrált futtató `none` kapcsolójával; az első FCC hotspot pilot három ép egyedi JSON-sorát a fő mérési halmazba emeltük. Az eredményeket konfigurációnként atomi JSON-írással mentettük, 81 teljes egyedi sorral. Nincs imputáció. A `verification.csv` 128 ellenőrzési sora (81 pénzügyi invariáns, 27 páros egyezés, 9 archív kontroll, 9 közös állapothash és 2 ismétlés) sikeres. A futás közbeni assert-ek ellenőrzik a hálózati kereteket, a megőrzött blokkokat és az elfogadott elődöket. Valamennyi esetben minden kérelem eldől, minden foglalás felszabadul, a pénzmegmaradás és a független soros referencia egyezik. Minden integrált esetben a 64 csomópont ugyanazt a teljes blokkhalmazt fogadja be a tényleges kiürítés végére. Ez nem formális élőképességi/biztonsági bizonyítás.

### Sikeres elszámolás/s az 1,8 s-os érkezési ablakban — három párosított mag átlaga

| Overlay | Profil | T04.1 none | R2 | DAG-2 |
|---|---|---:|---:|---:|
| FCC | local75 | 1962,96 | 702,22 | 702,22 |
| FCC | hotspot | 1190,37 | 457,41 | 457,41 |
| FCC | corridor | 794,63 | 392,22 | 392,22 |
| Regionális szabad | local75 | 1968,89 | 695,74 | 695,74 |
| Regionális szabad | hotspot | 1226,85 | 447,04 | 447,04 |
| Regionális szabad | corridor | 865,56 | 380,74 | 380,74 |
| Teljesen szabad | local75 | 1876,48 | 563,33 | 563,33 |
| Teljesen szabad | hotspot | 1179,44 | 443,89 | 443,89 |
| Teljesen szabad | corridor | 1067,41 | 418,15 | 418,15 |

A 27 R2/DAG-2 pár mindegyikében pontosan egyezik 13 kiválasztott közös mező, többek között az elszámolás/s, állapot P95, kiürítés, hálózati hop-forgalom, blokkszám, blokkcsomagszám, blokkba kerülés/s és állapothash. A két blokkgráf nem azonos méretű: az R2 teljes modellezett nyers blokkmérete kb. 4–4,6%-kal nagyobb. Az 1000 B-os csomagkerekítés azonban ebben a konfigurációban minden párnál azonos csomagszámot ad. A szimulátor nem érvényesíti a tényleges elődkeresési CPU-költséget a virtuális ütemezésben. Az elszámolási azonosság ezért nem bizonyít éles teljesítmény-egyenértékűséget. Az elfogadás csak helyi függőségzárás, nem konszenzus. A blokképítés időrendje nem vezérli a pénzügyi állapotmódosítást.

### FCC szerkezeti eredmények

| Profil | R2 / DAG-2 irányítatlan úthossz | R2 / DAG-2 pontos irányított elődelérés | R2 / DAG-2 előd/blokk | R2 / DAG-2 kiválasztás CPU ms/blokk | R2 / DAG-2 tranzakciótól minden peer befogadásáig P95 ms |
|---|---|---|---|---|---|
| local75 | 4,39 / 13,36 | 59,76% / 30,10% | 2,95 / 2 | 3,94 / 0,28 | 8537 / 8453 |
| hotspot | 4,67 / 16,82 | 80,48% / 47,50% | 2,97 / 2 | 4,27 / 0,29 | 7410 / 7440 |
| corridor | 4,69 / 21,47 | 82,84% / 51,78% | 2,98 / 2 | 3,97 / 0,39 | 8043 / 8067 |

Az irányítatlan gráfút 512 mintapár/futás átlaga; a pontos irányított elérés az összes különböző új blokkpár közül az időben későbbi blokkból elérhető korábbi blokkok aránya. Nem fizikai hálózati út. Mind a kilenc overlay/profil átlagban az R2 rövidebb irányítatlan útvonalat és nagyobb pontos irányított elérést ad. Nem ugyanaz a modell, mint a v0.19: a blokkforrások, blokkkeletkezési folyamat és terjesztés megváltozott, ezért az elérhetőségi javulást nem lehet egyetlen tényezőnek tulajdonítani. A kisebb hash-gráfút nem biztosít gyorsabb blokktovábbítást. A CPU-költség mért Python process idő, nem valós bányászati vagy csomóponti költség.

### Szűk keresztmetszet és élőképesség

A teljes blokkterjesztés a hop-csomagok 71,3–81,4%-át teszi ki. Az átlagos blokk mindössze 4,30–5,11 tx a 40-es felső határ mellett. A 400 ms-os helyi blokképítési szabály, a 64 különálló forrássor és a torlódás töredezett blokkokat okoznak. Az FCC normál esetben a sikeres elszámolás 64,2%-kal esik, a T04.1 120 ms-os állapot-P95 értéke 5927 ms-ra nő. A blokk létrehozásától a mindenkinek elérhetővé válásig mért P95 7393/7197 ms (R2/DAG-2); a tranzakció beérkezésétől ugyanez 8537/8453 ms. Az 1,8 s-os ablak végéig minden peernél befogadott tx/s 7,59/7,59 a normál FCC esetben. A kiürítés további 7430 ms átlagosan. Vándorló túlterhelésnél 7007 ms, corridor esetén 8050 ms. Minden blokk végül eljut minden csomóponthoz, de a terhelés leállása utáni kiürülés nem bizonyít stabil, folyamatos üzemi kapacitást. Valós kiesés, újracsatlakozás, hálózati partíció, elosztott commit/abort vagy adatvesztés nincs ebben a tesztben. A T04.1 állapotkonzisztencia-ellenőrzése orákulum mellett érvényes, nem a blokkgráf konszenzusbizonyítéka.

Elméleti kapacitáskorlát: 64 × 4 × 1000 B / 0,01 s = 25,6 MB/s összes kimenő portkeret (ideális összeg). 2000 sikeres tx/s × 250 B × 63 további példány = 31,5 MB/s, még fejlécek, többhopos többlet és állapotüzenetek nélkül is. A teljes replikáció önmagában elég lehet a szűk keresztmetszethez. A konkrét eredmény függ a választott fix csomagmérettől és blokképítési politikától.

### Következtetés és további kutatás

R2-t egyelőre ne vessük el: az integrált kísérletben erős, sajátos gráfszerkezeti előnyt mutat. A DAG-2 továbbra is sokkal olcsóbb elődkeresésű kontroll. Azonos elszámolási sebesség mellett a geometriából származó nettó haszon még nem igazolt. Az FCC normál és vándorló profilban vezet az integrált topológiák között, a szabad overlay corridor esetén gyorsabb. Nem állapítható meg általános fölény. A következő kutatási lehetőség a blokk- és tranzakcióadatok ismételt továbbításának csökkentése, regionális blokk-összevonás, kompakt blokk / header + célzott pull és hitelesített, megfelelő redundanciájú adat-elérhetőség. A regionális adatkezelés nem jelentheti a hitelesítés vagy az adatok elérhetőségének feladását. A T05 elosztott atomi teljesítése külön szükséges. A valódi feldolgozási költséget, hálózatkiesést és hosszabb állandó terhelést később egyenlő erőforrás- és biztonsági feltételek mellett kell vizsgálni.

### Döntések és korlátok

A 400 ms-os blokkflush, a teljes multicast, a 64 forrás, a fix csomagkerekítés, az egyedi tx-rögzítés, a T04.1 lejárat nélküli kiválasztása és a célkoordináta forráspreferenciája kísérleti implementációs döntések. A v0.19 blokkütemezőjét, bányászati kapacitását, dinamikus blokkbatchét és pull terjesztését nem változatlanul integráltuk. A teljes R2/DAG-2 főkönyvi konszenzus, aláírások, decentralizált foglalás, PoW, állapotreplikáció és regionális atomi commit hiányzik. A szimuláció nem validálja a 30 s-os timestamp-szabályt. A 3 mag és 1,8 s érkezési szakasz nem általánosítható. Nincs gazdasági szabályváltozás, R2-választási döntés nincs felülírva.

## English summary

I01 attaches a causal locally selected R2 or DAG-2 block-recording stage to the same T04.1 no-expiry `multi` account-processing oracle. Three matched seeds, three overlay types and three profiles yield 81 newly executed main cases (54 with ledger traffic, 27 without). Each funded settlement is recorded once at its ingress node; blocks cap at 40 transactions, use a 400 ms local flush, and full modeled payload is distributed to all 64 nodes over stable source-rooted base-graph trees, with adaptive routes on each branch sharing the T04.1 packet/port budgets. R2 reuses the v0.19 geometry and marginal ancestor selection, DAG-2 reuses tip-first selection; the prior Poisson mining and pull protocol are not reused. Initial model-specific 80-block bootstraps are pre-known. Packet sizes round up to 1000 B, yielding identical packet counts and shared processing outcomes in all 27 R2/DAG-2 pairs despite R2's roughly 4–4.6% larger modeled block payload. Actual selection CPU time is measured but not charged to virtual capacity. Both financial and block-reception checks pass, and all holds clear; no distributed settlement, signature, fault-tolerance, finality or steady-state claims. 9 archive comparisons (72 non-runtime fields each), 2 repeats (97 non-timing fields each), and 128 total verification rows pass. 349920 requests, 288927 successful settlements and 40760 blocks across repeated configurations. Full replication consumes 71.3–81.4% of all hop traffic and drops FCC normal successful/s from 1962.96 to 702.22. R2 has stronger structural reach (e.g. FCC hotspot exact causal reach 80.48% vs 47.50%, undirected graph distance 4.67 vs 16.82), but similar all-peer reception latency and higher parent-selection cost. No overall R2 superiority; investigate compact propagation and data availability with matched guarantees, keep both controls. The original economic rules and R2 baseline remain unchanged; T05 is pending.

## Reproduction

Python 3, NetworkX 3.6.1. The source modules in `engine/` are included with the raw individual JSON cases and reference CSV. Run:

```sh
cd engine
python build_integrated.py
python run_cases.py --workers 4 --dir ../cases
python run_cases.py --seeds 401 --models fcc --profiles hotspot --ledgers r2 dag2 --workers 2 --dir ../repeat_cases
python summarize_integrated.py --root ..
```

The case runner resumes existing JSON rows by filename; use an empty output directory for independent reruns. `raw_results.zip` contains `cases/`, `repeat_cases/`, `reference_T041_multi.csv` and `results.csv`. Extract beside this README if using the GitHub version. CPU timing columns are not deterministic. `summary.csv`, `paired_deltas.csv`, `verification.csv` are derived from complete raw rows. No external compute used.
