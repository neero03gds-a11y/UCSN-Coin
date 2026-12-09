# T04.1 — Többes egyenlegfoglalás, lejárat és feloldás / Multiple reservations, expiry and release

2026-12-09 · EXPLORATORY / KÍSÉRLETI KUTATÁS

[T04](../T04_reservation/README.md) · [T03.2](../T03_2_congestion_control/README.md) · [R2 kiválasztása](../R2_SELECTION.md)

## Magyar összefoglaló

Cél: elkülöníteni a korábbi T04 két módosítását (független tárcaoldali ütemezés és foglalás), majd engedélyezni a több egyidejű kimenő foglalást, lejáratot és sikertelen teljesítés utáni feloldást. A modell nem elosztott konszenzus és nem éles fizetési protokoll. R2 és az elfogadott gazdasági szabályok változatlanok.

### Modell és pénzügyi szabályok

Változatlan T04/T03.2 motor: FCC kommunikációs overlay, 64 csomópont, 8 régió, 268 kapcsolat, adaptív többútvonalas továbbítás, torlódásvezérelt gyorskapcsolatok, 1024 tárca, 10 ms időlépés, 180 lépésnyi beérkezés (4320 kérés/futás, 2400 kérés/s), majd tényleges kiürítés. A szimulátor biztosítja a közös per-wallet bemeneti sorrendet és az atomi végrehajtást. A pénzügyi értékeket egész számú 1/10000 UCSN egységben tároljuk. M01 teljes küldőterhelés K=T(1+r)+U; r=0,5%/0,25%, U=0,1 UCSN kísérleti fix érték, nem új díjszabály. Az összes CPU-munka 16 absztrakt egység/kérés (8 előfeldolgozás, 4 küldő, 4 fogadó), azonos input/nyugta üzenetszám; foglalás és időzítő erőforrásigénye nincs külön beszámítva.

- `gated_links`: változatlan T03.2, mindkét tárca előző tranzakciója és inputja elkészül, majd a két állapotfeladat indul.
- `parallel`: független tárcaoldali ütemezés, foglalás nélkül. Az adott tárca előző művelete teljesült, a saját input megérkezett. A küldő előzetes fedezetellenőrzése nem pénzügyi állapotmódosítás.
- `reserve`: ugyanaz az ütemezés, tényleges M01 összegfoglalással, tárcánként egy aktív foglalás. A korábbi T04 viselkedése változatlan.
- `multi`: egy későbbi kimenő tranzakció már az előző, ugyanazon tárcából indított tranzakció engedélyezése után megkezdheti a foglalását, ha a teljes szabad fedezet rendelkezésre áll. Egy korábbi beérkező tranzakció könyvelését meg kell várni; függő jóváírás nem elkölthető. Ha szabad fedezet nincs, várunk az előző tranzakció rendezésére, nem utasítunk el idő előtt. A végleges elszámolás megőrzi mindkét tárca eredeti tranzakciós sorrendjét. A fogadó feldolgozása változatlanul megvárja saját előző tranzakcióját. Nincs spekulatív jóváírás.
- `reserve_fault`, `multi_fault`: az egyes és többes foglalás 400 ms-os, engedélyezéstől számított lejárattal. A szintetikus hibacélok tranzakcióazonosító és seed alapján előre rögzítettek, kb. 5%: fedezett engedélyezés után 20 ms-mal mesterséges külső elutasítás érkezik, ha a foglalás még aktív. Az azonos seed/profil hibacéljai ugyanazok, a tényleges megszakítások a feldolgozás időzítésétől függenek. A már rendezett tranzakciót nem vonja vissza a késői esemény. Minden aktív foglalás lejárhat. Az adott időlépés kezdetén jár le, az ugyanakkori beérkező nyugta előtt.
- `reserve_fault_long`, `multi_fault_long`: ugyanaz, 1000 ms lejárattal, kizárólag hotspot/corridor érzékenységi teszt.

A foglalási nyilvántartás kulcsa a tranzakcióazonosító, az értéke (tárca, összeg, foglalás ideje). A könyvelt egyenleg változatlan, szabad egyenleg = könyvelt − összes aktív foglalás. Foglalás létrehozásakor és elengedésekor ellenőrzött 0 ≤ foglalt ≤ könyvelt invariáns. Teljesítéskor pontosan egyszer feloldás + terhelés + jóváírás + két díj. Lejárat vagy külső elutasítás esetén az összeg azonnal szabad lesz, nincs terhelés/jóváírás/díj; a hátralévő eredeti hálózati és CPU-feladatok a modellben változatlanul lefutnak, így nem adunk mesterséges kapacitásnyereséget megszakításkor. A megszakított tranzakció a függőségi sorban csak a nyugták beérkezése és elődei rendezése után zárul elutasítással. Késői nyugta nem éleszti újra a terminális foglalást. A duplikált foglalás/feloldás idempotenciáját külön egységteszt ellenőrzi; ez nem valós elosztott üzenetduplikációs vagy hálózati partíciós teszt.

### Mérések — három párosított mag átlaga, FCC

| Profil | T03.2 sikeres/s | Parallel | Reserve | Multi | P95 T03.2 / Reserve / Multi (ms) |
|---|---:|---:|---:|---:|---|
| local75 | 1959.07 | 1962.59 | 1962.59 | 1962.96 | 133.33 / 126.67 / 120 |
| hotspot | 1107.78 | 1152.96 | 1152.96 | 1190.37 | 1146.67 / 1000 / 950 |
| corridor | 779.81 | 777.41 | 777.41 | 794.63 | 2000 / 1780 / 1670 |

A parallel és reserve mind a 9 párosításban 11 teljesítmény/állapot/forgalmi mezőben pontosan egyezik. A korábbi T04 gyorsulását az ütemezési változás eredményezte ezen a költségmodellen; az önálló foglalás további sebességnyeresége nem igazolt. A multi eltérő engedélyezési ütemezése hotspotnál +3.24% a reserve-hez, +7.46% a T03.2-höz képest; P95 −5%/−17.15%. Az összes lejárat nélküli futás a párosított referenciaazonos tranzakciódöntéseket és állapotot adja. Az egyes tárcák megfigyelt legnagyobb egyidejű foglalásszáma 8 (nem fix limit). Multi hotspotnál átlagosan 775.33 olyan foglalás jön létre, amelykor ugyanazon tárcán már van egy másik foglalás; corridor 914.33. A no-fault multi átlagos hop-forgalom 6.525/8.527 kB/kérés hotspot/corridor, reserve 6.463/8.530.

### Lejárati érzékenység — hibainjektálással együtt

| Profil | Modell | TTL ms | Sikeres/s | Lejárt/futás | Külső elutasítás/futás | P95 ms |
|---|---|---:|---:|---:|---:|---:|
| hotspot | reserve_fault | 400 | 1026.67 | 266.33 | 122.67 | 1000 |
| hotspot | multi_fault | 400 | 996.11 | 491.00 | 131.33 | 953.33 |
| hotspot | reserve_fault_long | 1000 | 1112.22 | 3.00 | 121.00 | 1000 |
| hotspot | multi_fault_long | 1000 | 1126.48 | 2.33 | 128.33 | 970 |
| corridor | reserve_fault | 400 | 655.37 | 448.33 | 123.33 | 1780 |
| corridor | multi_fault | 400 | 587.78 | 763.67 | 137.33 | 1670 |
| corridor | reserve_fault_long | 1000 | 742.04 | 107.67 | 122.00 | 1780 |
| corridor | multi_fault_long | 1000 | 730.19 | 195.67 | 136.33 | 1680 |

Normál 75% helyi forgalomban 400 ms mellett egyik modellben sincs lejárat, csak kísérleti külső elutasítás. A 400 ms az erős torlódásnál túl agresszív; a többes foglalás korábbi kezdése növelheti a foglalások életidejét. Az 1000 ms javítja a befejezési arányt, de a corridor torlódását nem oldja meg, és hosszabb ideig korlátozhatja a szabad fedezetet. Nem igazolt általános optimális időablak; a hálózat késleltetéséhez igazított, maximális lejáratú szabály későbbi kutatás.

### Ellenőrzés és adathelyreállítás

66 külön konfiguráció (54 fő és 12 hosszú TTL érzékenységi eset), 285120 szintetikus kérés, 224691 sikeres elszámolás, 49725 fedezethiány, 6834 lejárat, 3870 mesterséges külső elutasítás. 171189 létrehozott foglalás, ebből 16223 másik aktív foglalás mellé érkezett. 11280 ténylegesen a megszakítás után beérkező nyugta (nem egyedi tranzakciószám). Minden foglalás megszűnik, minden döntés befejeződik, minden futásban pontos pénzmegmaradás. A lezárt foglalás késői teljesítése nem történik meg. A lejárat nélküli futások független soros referenciával egyeznek; a hibás futásoknál a külön soros replay a megfigyelt megszakítási azonosítókat exogén tiltásként kapja, így az elszámolási és fedezeti aritmetikát ellenőrzi, nem a megszakítási időpontok önálló predikcióját. A fault karok végső állapota a különböző megszakítási halmaz miatt nem szükségszerűen egyezik egymással. Minden lejárat ténylegesen a 400/1000 ms határon, a külső elutasítás 20 ms-on oldódik fel az orákulum idejében.

Az első 54 konfiguráció naplója teljes, de a nyers CSV-ből csak 6 ép sor maradt meg az exportálás után. Mind az 54 konfigurációt magonként újrafuttattuk; nincs imputáció. Mind az 54 eredeti kerekített naplóhármas egyezik (teljesítési arány/P95/kapcsolatcsere), mind a hat megmaradt teljes sor 72 determinisztikus mezőben egyezik. A 18 T04 archív sor újrafuttatása 55 determinisztikus mezőben egyezik. Négy új, külön megismételt multi/multi_fault_long futás 72 determinisztikus mezőben egyezik. 175 soros ellenőrzési jegyzék (66 életciklus, 54 napló, 18 archív, 18 no-fault állapotpár, 9 ütemezés/foglalás pár, 6 megmaradt sor, 4 új ismétlés); három egységteszt sikeres. CPU-futásidő kizárva. A 54 eredeti naplózott és az újrafuttatott sorok nem független esetek; a 66 egyedi konfiguráció nem a tényleges programindítások száma.

### Korlátok és döntés

A többes foglalást érdemes továbbvizsgálni a T05 atomi régióközi teljesítéshez, de a lejárati mechanizmust nem szabad véglegesnek tekinteni. A többes foglalás engedélyezési szabálya, 400/1000 ms időkorlát, 5% hibacél és 20 ms hibajelzés kísérleti választások; nem elfogadott gazdasági vagy protokollparaméterek. Nincs valódi elosztott lock/lease, quorum, hibatűrő döntési protokoll, tartós tárolás, aláírás, blokképítés, R2 hash-gráfintegráció, foglalási nyugta a felhasználó felé vagy véglegességi TPS. Nincs elveszett üzenet/csomópontkiesés/migráció. A foglalási művelet, időzítő, megfigyelés és hibaüzenet költségét nem árazzuk be, az állapotmódosítás az orákulumon atomi és nulla késleltetésű. A foglalás feloldása nem a teljes tranzakciós függőségi sor azonnali lezárása. Csak FCC, három seed, rövid forgalmi ablak. A T05-ben a commit és abort döntés valódi költsége és hibakezelése szükséges. A sikeres/s 1,8 s alatti szimulált állapotátmenet, nem végleges hálózati TPS. A P95 az összes végül eldöntött kérés késleltetése. R2 és a gazdasági modell nem változott.

## English summary

T04.1 isolates independent account-side scheduling without reservations (`parallel`) from the unchanged single-reservation T04 (`reserve`) and adds ordered overlapping outgoing reservations (`multi`). The full M01 burden is held using integer balances. Incoming funds cannot be spent before commit; later outgoing authorizations may overlap only when their predecessor is an already authorized outgoing request and unreserved funds cover the debit. Insufficient speculative requests wait for the predecessor; final settlements retain the original per-wallet order. Expiry (400 or 1000 ms since authorization) and injected external rejection (about 5% target IDs, 20 ms after funded authorization if still active) release the hold without charging fees or crediting the receiver. Late receipts cannot revive terminal holds. Original network/CPU tasks still drain after cancellation. A central oracle serializes atomic settlement, not a distributed guarantee. Cancellation-conditioned independent replay validates balances and decisions, not independent prediction of failure timing.

66 unique configurations, 285120 requests, 224691 successes, 6834 expiries, 3870 injected rejections, 49725 insufficient funds. 171189 holds, 16223 created alongside another active hold on the same wallet, maximum eight concurrent holds per wallet observed. All balances conserved, all holds cleared, all oracle checks pass. Three unit tests, 18 exact T04 archive matches, 4 exact new reruns. Initial CSV export preserved only six complete rows; all 54 main cases rerun and matched the original rounded log, and the six preserved rows matched exactly. No imputed data. Parallel and single reservation perform identically under the idealized cost model. Multi improves hotspot successful/s 1152.96→1190.37, P95 1000→950 ms without changing no-fault final state. A 400 ms lease is too aggressive under modeled congestion; 1000 ms substantially reduces expiries, especially hotspot, but does not solve corridor congestion. See HU tables. No real finality, distributed locking, fee-rule change, message loss, R2 integration, extra control CPU/network accounting or validated adaptive TTL. T05 should investigate cross-region atomic settlement and its actual commit/abort overhead.

## Reproduction

Python 3, networkx 3.6.1 tested. The preserved T04 generator and dependencies are included. Run:

```sh
python build_t04.py
python build_t041.py
python test_holdbook.py
for s in 401 402 403; do
  python t041_sim.py --seeds "$s" --models fcc --profiles local75 hotspot corridor --policies gated_links parallel reserve multi reserve_fault multi_fault --workers 4 --out seed$s.csv
done
python t041_sim.py --seeds 401 402 403 --models fcc --profiles hotspot --policies reserve_fault_long multi_fault_long --workers 4 --out long_hotspot.csv
python t041_sim.py --seeds 401 402 403 --models fcc --profiles corridor --policies reserve_fault_long multi_fault_long --workers 4 --out long_corridor.csv
python t041_sim.py --seeds 401 --models fcc --profiles hotspot corridor --policies multi multi_fault_long --workers 4 --out repeat.csv
# Extract raw_results.zip for initial.log, initial_partial.csv and reference_T04.csv
python summarize_t041.py
```

Compare rows by seed/model/profile/policy; runtime varies. The raw archive includes initial logs, all 66 complete main cases, repeats, archive controls and the combined results. No external compute used.
