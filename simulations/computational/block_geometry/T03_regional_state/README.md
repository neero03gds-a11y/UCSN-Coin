# T03 — Regionális tranzakció- és állapotkezelés / Regional transaction-state locality

2026-12-09 · EXPLORATORY / KÍSÉRLETI KUTATÁS

[R2 kiválasztása](../R2_SELECTION.md) · [T01](../T01_multipath/README.md) · [T02](../T02_worksharing/README.md)

## Magyar összefoglaló

Cél: a T01/T02 kommunikációs modelljén a tárcaállapotok és a feldolgozás helyének összehangolása, tényleges egész számú szimulált egyenlegekkel, egymástól függő tranzakciókkal. A T02 független feladatait most egyenlegműveletekkel helyettesítjük. A T02 dinamikus ütemezőjét, az R2 hash-gráfot, blokképítést és a gazdasági visszaosztási motort még nem integráljuk. A konszenzus és a regionális atomi teljesítés nem megoldott: az érkezési sorrend és az atomi állapotmódosítás közös szimulátor-orákulum. Ez NEM éles főkönyv és nem véglegesített TPS.

### Modell

Változatlan T01 topológiák és adaptív többútvonalas továbbítás: 64 csomópont, 8 régió, 268 kétirányú kapcsolat, azonos fokszám és csomóponti/élkapacitás a három topológián (FCC, regionális szabad, teljesen szabad). 10 ms időlépés, 8 absztrakt CPU-egység/csomópont/időlépés, 4 be- és 4 kimenő csomag/csomópont/időlépés, 2 csomag/irányított él/időlépés, 1000 B/csomag. A T01 késleltetett hálózati snapshotja és legfeljebb 8 útvonaljelöltje. Az útkeresés, telemetria, aláírások tényleges költsége továbbra sincs levonva. A T01 modul byte-azonos a T02 archivált moduljával.

1 024 tárca, 128 logikai otthonrégiónként. Minden tárca kezdetben 15–200 UCSN egész számú, véletlenül választott egyenleget kap. Az összegek 1/10000 UCSN egységekben tárolódnak, nincs lebegőpontos pénzügyi számítás. Átutalás 1–60 UCSN. A 0,5% normál és 0,25% kedvezményes jutalékból az utóbbit kísérleti 20%-os valószínűséggel választjuk; nincs jogosultsági motor. U=0,1 UCSN, kizárólag kísérleti állandó, nem az elfogadott dinamikus üzemeltetési díj új szabálya. A küldő terhelése M01 szerint T(1+r)+U, a fogadó T-t kap, a két díj külön gyűlik. Fedezethiány esetén nincs terhelés, jóváírás vagy díj. Az érmék összege megmarad: tárcák + jutalékszámla + üzemeltetési számla = kezdeti készlet. Nincs kibocsátás, visszaosztás, foglalás, külső likviditás vagy egyéb gazdasági változás.

- `full`: nyolc teljes regionális másolat, régiónként egy teljes tranzakciófeldolgozás; tárcaállapothoz a régió egy csomópontja rendelt. Minden másolat külön hajtja végre az azonos tranzakciósorozatot, a kérés csak mind a nyolc után tekinthető befejezettnek. A közvetlen fan-out nem optimalizált multicast. Nagyobb redundancia, eltérő befejezési kritérium és nyolcszoros CPU-munka, ezért NEM azonos rendelkezésre állású vagy biztonságú kontroll. Csak kis terhelésen szerepel a fő mérésben; külön, magas terhelésű pilot megőrizve.
- `hash`: egyszeres állapottulajdonlás, kiegyensúlyozott véletlen permutáció (a név ellenére nem kriptográfiai hash); csomópontonként 16 tárca, az otthonrégiótól függetlenül.
- `affinity`: ugyanolyan egyszeres állapottulajdonlás, csomópontonként 16 tárca, az otthonrégión belül. A tranzakció forrása a küldő otthonrégiójának egy csomópontja. A két felosztás azonos tranzakciólistát és feldolgozási kapacitást kap; a helyi forgalom feltételezett térbeli korreláció. A valódi tárca–régió hozzárendelés, migráció és redundancia még nincs meghatározva.

A tranzakció egy 1 kB-os bemeneti csomaggal indul minden érintett különböző állapotkezelő felé; helyi átadás hálózatmentes. Minden tárca írási/olvasási függősége a közös bemeneti sorrendet követi: az adott tranzakció mindkét tárcájának korábbi tranzakciói befejeződtek, és minden bemeneti csomag megérkezett, mielőtt a CPU-munka indul. Független tárcapárok párhuzamosan futhatnak. Egy tranzakciómásolat 12+4 CPU-egységet igényel, a küldő és a fogadó kezelőjén (azonos kezelőn 16); fedezethiánynál is azonos becsült munka. FIFO, forgó csomópontsorrend. A feldolgozás után minden különböző kezelő egy 1 kB-os nyugtát küld vissza a tranzakció forrásához. Ezek útvonalanként tényleges hálózati kapacitást fogyasztanak. Az összes nyugta megérkezése után a szimulátor központi állapottömbjén atomi módosítás történik, az állapotmódosításnak nincs külön üzenet- vagy időigénye. Nincs valódi regionális megegyezés, elosztott zárolás, commit-visszaigazolás, fizikai adatbázis vagy bizonyíték. A függőségi sor nem pénzügyi foglalási mechanizmus.

### Terhelések és reprodukció

180 időlépés (1,8 s) beérkezés, majd tényleges kiürítés, legfeljebb 2500 további időlépés. `low_local`: 4 kérés/időlépés = 400/s; `local75`, `remote75`, `hotspot`: 24/időlépés = 2400/s. A lokális címzett valószínűsége 75% (`low_local`, `local75`, `hotspot`) vagy 25% (`remote75`), különböző küldő/fogadó tárca. A hotspot a forrásválasztások 75%-át két régióra koncentrálja (a maradék egyenletes), a 90. lépésben 0/7-ről 2/5-re vált. A három terhelt profil azonos névleges CPU-kínálatot használ; egyszeres másolatnál 75%, teljes másolatnál a kis terhelés 100%. A valós terhelés eltérhet a sorok és függőségek miatt. Magok: 401–403.

81 fő futás: 27 kis terhelés (3 topológia × 3 szabály × 3 mag) + 54 nagy terhelés (3 topológia × 2 szabály × 3 profil × 3 mag). 252 720 ismételt szintetikus kérés, 210 855 fedezett sikeres tranzakció, 41 865 fedezethiányos elutasítás; 298 080 tranzakciómásolat-állapotátmenet. Mind a 81 futásban valamennyi kérés eldőlt a tényleges kiürítés végére. A független, soros referenciaszámítás minden egyes tranzakció döntésével és minden tárca végső egyenlegével, jutalékkal, üzemeltetési díjjal, forgalommal és állapothashsel egyezik. A 7 külön újrafuttatás 37 determinisztikus mezőben/futás egyezik, CPU-futásidő kizárva. A `summary.csv` átlagok és mintaszórások; a nyers adatok a `raw_results.zip`-ben. Az 1,8 s végén mért teljesítés az eldöntött (sikeres + elutasított) kérések aránya; a sikeres/s csak a fedezett, elszámolt kérés. P95 az összes végül eldöntött kérés teljes késleltetése. Hop-kB a kiürítésig minden egyes élen átvitt bájt, kérésenként; nem a tranzakció adattartalma.

### FCC eredmények — három mag átlaga

| Profil | Felosztás | Eldöntött 1,8 s-ig | Sikeres/s | P95 ms | Hop kB/kérés | CPU-kihasználás az ablakban |
|---|---|---:|---:|---:|---:|---:|
| 400/s, 75% helyi | Teljes | 23,29% | 82,96 | 1880 | 75,56 | 62,81% |
| 400/s, 75% helyi | Véletlen | 96,99% | 344,63 | 90 | 9,48 | 12,28% |
| 400/s, 75% helyi | Regionális | 98,01% | 348,33 | 70 | 5,30 | 12,34% |
| 2400/s, 75% helyi | Véletlen | 60,35% | 1247,96 | 1003,33 | 9,90 | 47,17% |
| 2400/s, 75% helyi | Regionális | 94,94% | 1932,96 | 196,67 | 5,35 | 71,98% |
| 2400/s, 75% távoli | Véletlen | 60,44% | 1238,70 | 993,33 | 9,89 | 47,01% |
| 2400/s, 75% távoli | Regionális | 91,30% | 1852,59 | 300 | 6,93 | 69,56% |
| 2400/s, hotspot | Véletlen | 27,48% | 562,78 | 2633,33 | 10,09 | 21,20% |
| 2400/s, hotspot | Regionális | 40,66% | 811,11 | 2780 | 5,46 | 30,89% |

Helyi nagy terhelésnél a regionális felosztás +54,9% sikeres elszámolás/s, −80,4% P95, −45,9% hop-bájt az azonos redundanciájú véletlen felosztáshoz képest. A két különböző régióban tárolt érintett tárcák aránya 87,75% → 25,09%. A távoli profilnál is javulás, mert a forrás régiója a küldő állapotát helyben találja. A teljesen szabad topológia nem garantálja az adatközelséget. A teljes másolat többletköltsége szemléltető kontroll, nem skálázási vagy biztonságegyenértékű bizonyítás.

### Topológiai kontroll — regionális állapotfelosztás

| Profil | FCC döntési arány / P95 | Regionális szabad | Teljesen szabad |
|---|---|---|---|
| 75% helyi, 2400/s | 94,94% / 196,67 ms | 95,08% / 190 ms | 85,45% / 443,33 ms |
| 75% távoli, 2400/s | 91,30% / 300 ms | 92,59% / 260 ms | 82,50% / 496,67 ms |
| Hotspot, 2400/s | 40,66% / 2780 ms | 41,43% / 2750 ms | 41,11% / 2853,33 ms |

A regionális szerveződés igazolt előnyt ad a feltevéseink mellett, a szabályos FCC kizárólagos fölénye továbbra sem igazolt. A hotspotnál a rögzített regionális állapottulajdonlás maga válik szűk keresztmetszetté: FCC-n a feldolgozott arány nő a véletlen felosztáshoz képest, a P95 viszont romlik. A teljesen szabad, véletlen elhelyezésű kontroll a hotspotnál 47,61% és 1810 ms eredményt ad. A helyi tárolás nem jelent automatikus terheléskiegyenlítést. Az egyenleget nem szabad tetszőleges, szabad kapacitású csomópontnak átadni koordináció nélkül; olvasó munka, hitelesítési előkészítés delegálása és az állapottulajdonlás szabályozott átadása külön kutatási irány.

### Példa és továbbhaladás

401-es mag, FCC, 75% helyi nagy terhelés: 4320 kérésből 3645 fedezett, 675 elutasított. Kezdeti 108912 UCSN = végső tárcák 108085,4275 + jutalék 462,0725 + üzemeltetés 364,5 UCSN. Bruttó sikeres forgalom 102979 UCSN. A pénzmegmaradás és az azonos végső állapot a számítási modell ellenőrzése, nem hálózati véglegességi garancia.

T04 javaslat: a küldő teljes M01 terhelésének előzetes foglalása, külön könyvelt/lefoglalt/elkölthető egyenleg, egyértelmű teljesítés vagy feloldás. Azonos érkezési sorrend és közös elszámolási feltételek mellett mérendő a várakozás, párhuzamos függőségek, foglalás élettartama és a távoli nyugta költsége. Később T05: atomi régióközi állapotmódosítás valódi protokollja; T06: nettósított frissítés az eredeti jutalék- és forgalmi események megőrzésével. Az R2 kiválasztása változatlan.

**Korlátok és választások:** kis rögzített hálózat, rövid terhelés, három mag, szintetikus kezdeti egyenlegek és forgalmi lokalitás, előre meghatározott teljes bemeneti sorrend, központi szimulátor, nulla költségű atomi commit, egyszeres állapottulajdonlás nem azonos a decentralizált replikációval. Absztrakt CPU és csomagméret, nincs valós aláírás, PoW, blokkgráf, állapotbizonyítás, hibakezelési protokoll, dinamikus díj, foglalás, kiosztás, T02 ütemezőintegráció vagy véglegesség. A tárcaszám, régióbeosztás, terhelési arány, díjpélda, CPU-arány, üzenetméret, időablak és tesztparaméterek kutatási döntések, nem elfogadott gazdasági/protokollszabályok. A munkamegosztás és redundancia együttes optimalizálását még nem végeztük el. A rögzített regionális struktúra saját előnye nem azonos az R2 főkönyvi struktúrájának előnyével.

## English summary

T03 studies synthetic account-state locality on the unchanged T01 communication overlays: 64 workers, 8 regions, 268 links, matched resource budgets. 1024 wallets, integer 1/10000 UCSN units, funded transfers, deterministic per-wallet order, M01 sender burden including 0.5%/0.25% commission and illustrative fixed 0.1 UCSN operating fee. No fee on insufficient funds. Compare eight complete regional replicas (low-load cost reference only, different redundancy and completion criterion), balanced random single-owner placement and regional single-owner affinity placement. Inputs and receipts consume modeled network capacity; 16 abstract CPU units per replica transaction. Atomic state mutation and common arrival order are simulator oracles, NOT a distributed commit/finality protocol. No reservation, real signatures, mining, ledger graph or T02 scheduler integration. 81 main cases, 252720 requests (210855 successful and 41865 rejected), 298080 replica transitions, every request decided after drain; all outcomes and final state match an independent serial reference; 7/7 exact repeat comparisons, 37 non-runtime fields each. At 2400 offered requests/s and 75% intra-region destination draws, FCC affinity achieves 1932.96 successful settlements/s versus random placement 1247.96, P95 196.67 versus 1003.33 ms, 5.35 versus 9.90 hop-kB/request. These are modeled state-transition rates, not finalized TPS. Regional-free topology slightly outperforms FCC; no uniquely geometric advantage established. Hotspot exposes a fixed-owner bottleneck; placement alone cannot solve it. Next T04 reservation under the same ordered-input assumptions, later T05 actual cross-region atomic settlement and T06 net updates. No accepted economic rules or R2 baseline changed.

## Reproduction

Python 3, networkx (tested 3.6.1), otherwise standard library. Run from this directory. The CSV names and case grid are deliberate; full replication is not a high-load main arm.

```sh
python t03_state.py --profiles low_local --workers 4 --out low.csv
python t03_state.py --profiles local75 remote75 hotspot --policies hash affinity --workers 4 --out high.csv
python t03_state.py --seeds 401 --models fcc --profiles low_local --workers 1 --out repeat_low.csv
python t03_state.py --seeds 401 --models fcc --profiles local75 hotspot --policies hash affinity --workers 1 --out repeat_high.csv
python summarize_t03.py
```

Compare deterministic columns by seed/model/profile/policy. Runtime varies. To reproduce the separate pilot use `--seeds 401 --models fcc --profiles local75 --workers 1 --out pilot.csv`. No external compute used.
