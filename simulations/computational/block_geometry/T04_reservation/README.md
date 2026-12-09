# T04 — Egyenlegfoglalás / Staged balance reservation (pilot)

2026-12-09 · EXPLORATORY / KÍSÉRLETI. Az R2 és az elfogadott gazdasági szabályok változatlanok. T03.2 alap: `ee34705`.

## Magyar

Cél: az előzetes fedezetfoglalás és a tárcánkénti független előkészítés vizsgálata, az eredeti tranzakciós sorrend és minden pénzügyi döntés megőrzésével. Az örökölt 64 csomópont / 8 régió / 268 kapcsolat, adaptív többútvonalas FCC és torlódásvezérelt gyorskapcsolati mechanizmus, kapacitások, 1024 tárca, 10 ms időlépés, 180 lépésnyi beérkezés, 2400 kérés/s, M01 teljes küldőterhelés és kísérleti fix 0,1 UCSN üzemeltetési díj változatlan.

- `gated_links`: változatlan T03.2, mindkét tárca előző tranzakciójának és minden inputnak meg kell érkeznie a két állapotfeladat indítása előtt.
- `reserve`: a küldő és a fogadó 4-4 CPU-egységnyi állapot-előkészítése külön indulhat, ha saját inputja megérkezett és saját korábbi, tárcáját érintő tranzakciója teljesült. A küldő feldolgozásának végén a teljes M01 összeget (T + jutalék + üzemeltetési díj) foglalja le, ha van fedezet. A könyvelt egyenleg nem változik, elkölthető = könyvelt − foglalt; a fogadó a teljesítésig nem költheti el a beérkezést. A foglalás nem új pénz. Az összes nyugta megérkezésekor a meglévő közös szimulátor-orákulum atomi teljesítést végez, feloldja a foglalást, módosítja a két egyenleget és díjszámlákat. Fedezethiány esetén nincs foglalás, terhelés vagy díj. Egy tárcán egyszerre legfeljebb egy kimenő foglalás, a szigorú korábbi tárcafüggőség miatt. A fogadó állapotának előkészítése nem módosít egyenleget.

Mindkét kar azonos összes CPU-munkát (8 előfeldolgozás + 4 küldő + 4 fogadó) és azonos számú input/nyugta üzenetet kap. Azonos kezelőn a két állapotfeladat után egy nyugta. Az engedélyezés korábban elkészülhet, de külön tárcai foglalási visszaigazolás még nincs modellezve; ezért az authorization P95 a szimulált kezelőoldali döntés, nem ügyfél által látott vagy konszenzusszinten garantált visszaigazolás. A változás két tényezőt (foglalás és tárcaoldali független ütemezés) együttesen vizsgál, a sebességnövekedés nem tulajdonítható kizárólag a foglalásnak. A valódi foglalási tárolás, aláírás és elosztott egyeztetés pluszköltsége nincs beszámítva.

### Mérési eredmények

18 új fő futás, FCC, 401–403 mag, három profil × két kar. 77 760 kérés, 64 206 sikeres elszámolás, 13 554 fedezethiányos elutasítás. Minden kérés eldőlt a kiürítésig, minden végső foglalás nulla, minden tranzakciós döntés és állapothash egyezik a független soros referenciával. Mind a 9 T03.2 kontroll 48 örökölt determinisztikus mezőben pontosan egyezik az archivált sorral; CPU-futásidő kizárva. A 9 foglalásos kar végállapota is egyezik párosított kontrolljával. Új foglalásos futás ismételt, külön reprodukciós mérése még nincs.

| Profil | T03.2 sikeres/s | T04 sikeres/s | T03.2 P95 ms | T04 P95 ms | Foglalásos kezelőoldali döntés P95 ms | Sikeres foglalás élettartama P95 ms |
|---|---:|---:|---:|---:|---:|---:|
| 75% helyi | 1959.07 | 1962.59 | 133.33 | 126.67 | 90.00 | 70.00 |
| Hotspot | 1107.78 | 1152.96 | 1146.67 | 1000.00 | 963.33 | 523.33 |
| Corridor | 779.81 | 777.41 | 2000.00 | 1780.00 | 1726.67 | 793.33 |

Három mag átlagai. Hotspotnál +4,08% sikeres elszámolás/s, −12,79% P95, mindhárom magban több határidőre elszámolt sikeres tranzakció (lásd nyers adatok); a hop-forgalom 6,341 → 6,463 kB/kérés. Corridor esetén −0,31% throughput, −11% P95, 8,340 → 8,530 kB/kérés. Normál profilban a különbség kicsi. A foglalásos karban a futásonkénti egyidejű foglalások maximumának átlaga 75,7 / 238,7 / 281,7; a csúcs összfoglalt állomány átlaga 2256,42 / 6526,04 / 7976,71 UCSN. Ezek nem gazdasági veszteségek, hanem átmenetileg nem elkölthető egyenlegek. A 96 s-os blokkgráf-mérések helyett itt 1,8 s tranzakciós ablak és tényleges kiürítés; a sikeres/s nem finalized TPS.

### Korlátok és következő mérés

Az atomi commit és a per-wallet sorrend továbbra is orákulum. Nem implementált a sikertelen továbbítás, lejárat, visszavonás, foglalás feloldása megszakadt teljesítés után, tényleges elosztott zárolás, újrafelhasználható előzetes jóváírás, többszörös kimenő foglalás, decentralizált foglalási bizonyíték. Minden sikeres foglalás befejeződő tranzakcióhoz tartozik ebben a pilotban. Nem mérünk valódi konszenzust, aláírást vagy R2 blokkgráfot. FCC egyedül; regionális és teljesen szabad topológiai kontroll következhet. A tesztparaméterek és az egy aktív foglalás/tárca szabály kísérleti döntések. A következő T04 lépcsőben a csak ütemezést változtató, foglalás nélküli kontrollt, sikertelen/lejáró foglalást, ismétlést, külön foglalási nyugtát és az erőforrásköltséget kell izolálni. A foglalási sorrend változtatása külön gazdasági kérdés, nem része a pilotnak.

## English

Initial T04 pilot on T03.2 FCC with identical resource budgets and ordered account semantics. Compare original gated_links and reserve: independent sender/receiver preparation once each account's predecessor has committed; funded sender reserves the full M01 burden, no booked balance change until common simulator atomic commit. No multiple outstanding sender holds, no expiry/abort or distributed guarantee. Same modeled work and number of messages; split scheduling and reservation are confounded. Eighteen new runs, three profiles and paired seeds 401–403; 77,760 requests, all final decisions/state hashes and conservation agree with serial reference. All nine baseline rows match 48 deterministic archived fields. Hotspot improves modeled successful/s by 4.08% and P95 by 12.79%; corridor throughput essentially unchanged, latency lower, network traffic slightly higher. Table above. Authorization delay is owner-side, not user-visible confirmation or finality. No production consensus, genuine distributed reservation, R2 integration or real cryptographic costs. Next: isolate scheduling-only control, expiry/abort, explicit acknowledgment and matched topology controls. No economic change.

## Reproduction

Python 3 + networkx. In this directory:

```sh
python build_t04.py
python t04_reserve.py --seeds 401 --models fcc --profiles local75 hotspot corridor --policies reserve gated_links --workers 4 --out pilot.csv
python t04_reserve.py --seeds 402 403 --models fcc --profiles local75 hotspot corridor --policies reserve gated_links --workers 4 --out additional.csv
# reference_T03c.csv is the archived nine-row control subset.
python summarize_t04.py
```

Archived reference and raw outputs are included. CPU timing varies. T03.2 source modules preserved; generator makes t04_reserve.py. No external compute used.
