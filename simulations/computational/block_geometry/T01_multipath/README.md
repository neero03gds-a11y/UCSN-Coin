# T01 — Regionális többútvonalas kommunikáció / Regional multipath transport

2026-12-09 · EXPLORATORY PILOT / KÍSÉRLETI KUTATÁS

Az [R2 kiválasztási döntését](../R2_SELECTION.md) követő önálló kommunikációs kísérlet. Nem módosítja az R2 blokkgráfot, a konszenzust vagy az UCSN gazdasági szabályait. Nem teljes R2/DAG-2 főkönyvi szimuláció.

## Magyar összefoglaló

### Kutatási kérdés

Azonos kapcsolatszám, csomóponti sávszélesség és forgalom mellett mi származik a térbeli geometriából, mi a regionális szervezettségből, és mi az adaptív útvonalválasztásból? Elsőként csak a csomagtovábbítási réteget vizsgáljuk, a blokkgráftól elkülönítve. A fizikai internet valós topológiáját nem ismerjük; a rács logikai kommunikációs overlay.

### Topológia és kontrollok

- FCC: 64 csomópont, 4×4×4 primitív FCC-rács, 8 darab 8 csomópontos logikai régió. 252 helyi rácsél és 16 távoli (legalább 3 eredeti rácslépésnyi), különböző régiókat összekötő extra él; csomópontonként legfeljebb egy extra él. Összesen 268 kétirányú kapcsolat.
- Regional free: az FCC+extra élekből fokszámőrző élcserékkel létrehozott kontroll, amely minden csomópont minden régióba vezető kapcsolatszámát pontosan megőrzi. Az eredeti regionális szervezettség tehát megmarad, a rács geometriai előírása nem kötelező.
- Free: fokszámőrző élcserékkel létrehozott kontroll regionális megkötés nélkül. Minden modellben azonos az egyedi csomópontok fokszáma és az összes él száma; a gráf összefüggő. Nem azonos az élhossz vagy fizikai hálózati költség a valós világban. Az élcserés kontroll nem bizonyítottan egyenletes mintavétel a lehetséges gráfokból.

### Azonos erőforrások és forgalom

1000 bájtos csomag, 10 ms-os diszkrét időlépés. Csomópontonként időlépésenként legfeljebb 4 be- és 4 kimenő csomag (3,2 Mbit/s irányonként); élenként irányonként legfeljebb 2 csomag (1,6 Mbit/s). A csomópont közös kerete valamennyi linkre együtt vonatkozik. Egy hop egy időlépés, nincs külön fizikai késleltetés. Névleges beérkezés 64 csomag/időlépés, 51,2 Mbit/s összes hasznos adat. 300 időlépés (3 s) beérkezés + legfeljebb 1200 időlépés kiürítés. Egy futás 19 200 csomag. Párosított magok 201–203. `local75`: 75% valószínűséggel azonos régióbeli cél; `remote75`: 75% valószínűséggel másik régió. Források és megfelelő célok egyenletes véletlen kiválasztása. Azonos mag/profil esetén az összes bemenet azonos. Nem valós wallet- vagy földrajzi forgalommérés.

### Útvonalválasztás

- `single`: egy előre rögzített legrövidebb út forrás–cél páronként.
- `ecmp`: csomagonként determinisztikus pszeudovéletlen választás a rendelkezésre álló legrövidebb utak közül.
- `adaptive`: csomagonként legfeljebb 8, különböző első hopú, egyszerű út közül választ, legfeljebb két hoppal hosszabb a legrövidebb útnál. A cél a becsült összes sorban állási idő csökkentése. A forrás első-hop kimenő sora aktuális; a távoli sorállapot a legfrissebb lezárt időlépéshez képest 3 időlépéssel késleltetett. A költség minden hopnál 1 + max(élsor/élkeret, kimenő sor/csomópontkeret, bejövő sor/csomópontkeret). A kiválasztott út a csomag továbbítása során nem változik. A sorállapotok terjesztési és útkeresési CPU-költsége nincs beszámítva; ez idealizált információs modell. A közös csomóponti és élkeretek ténylegesen érvényesülnek minden időlépésben.

### Eredmények

54 fő eset (3 topológia × 3 szabály × 2 profil × 3 mag), 1 036 800 ismételt szintetikus csomag. Mind az 54 futásban az összes csomag célba ért. 5 ellenőrző összehasonlítás (3 korábbi pilot + 2 megismételt futás), egyenként 27 determinisztikus mező, 0 eltérés. CPU-idők kizárva.

| Modell | Útvonal | Helyi75 P95 ms | Távoli75 P95 ms | Helyi75 Mbit/s | Távoli75 Mbit/s |
|---|---|---:|---:|---:|---:|
| FCC | single | 40,00 | 553,33 | 51,056 | 49,033 |
| FCC | ecmp | 36,67 | 486,67 | 51,060 | 49,131 |
| FCC | adaptive | 33,33 | 73,33 | 51,061 | 50,798 |
| Regionális szabad | single | 30,00 | 436,67 | 51,075 | 49,252 |
| Regionális szabad | ecmp | 30,00 | 443,33 | 51,075 | 49,201 |
| Regionális szabad | adaptive | 30,00 | 70,00 | 51,068 | 50,788 |
| Teljesen szabad | single | 66,67 | 56,67 | 50,859 | 50,816 |
| Teljesen szabad | ecmp | 56,67 | 53,33 | 50,837 | 50,854 |
| Teljesen szabad | adaptive | 50,00 | 50,00 | 50,911 | 50,898 |

A P95 a csomag keletkezésétől a végső célhoz érkezésig eltelt idő 95. percentilise; a táblázatban a három futás percentiliseinek átlaga, nem összevont percentilis. A hasznos átviteli sebesség a 3 s-os beérkezési szakasz végéig kézbesített egyedi hasznos bájtokból számolt átlag. A kiürítés az utána szükséges további idő. FCC, távoli75: single → adaptive P95 553,33 → 73,33 ms (−86,75%); kiürítés 916,67 → 60,00 ms; csúcsvárakozó csomagszám 875,67 → 240,33. Az adaptív útvonalak 4,5%-a hosszabb a legrövidebbnél; átlagos választott hopszám 2,301 → 2,348, tehát a torlódás csökkentésének kis többlet-továbbítási költsége van.

### Következtetés és további kutatás

A regionális szervezettség a túlnyomórészt helyi forgalom esetén kedvező; a kötött FCC ebben sem múlja felül a regionálisan szervezett szabad kontrollt. Távoli75 forgalomnál a teljesen szabad kontroll adaptív P95 értéke jobb (50 ms, szemben 73,33 ms FCC-vel). A többútvonalas adaptív továbbítás erősen enyhíti az FCC távoli torlódását, de nem igazolja a 3D geometria önálló fölényét. A valódi kérdés, hogy a regionális feladat- és állapotkezelés (T02–T03) képes-e helyi forgalmat létrehozni, és a távoli munkát megfelelően megosztani. T01 előzetes kutatási eredmény, nem elfogadott kommunikációs protokollparaméter.

Következő T01 ellenőrzés: terhelési görbe, eltérő lokalitási arányok, csomópont- és linkkiesés, csomagméret és késleltetés változtatása, vezérlőforgalom és újratervezés CPU-költsége, eltérő rácsméret, külön költségillesztett 2D kontroll. Az adaptív továbbítást majd a tényleges v0.19 R2/DAG-2 kommunikációs motorba integrálva kell mérni. T02-ben a számítási feladatok és azok adatfüggőségeinek regionális ütemezése következhet, azonos erőforrású szabad kontrollokkal. A foglalási és állapotbizonyítási szabályokat ettől külön kell megtervezni.

**Korlátok:** kis, 64 csomópontos ismert topológia, három mag, rövid 3 s-os terhelés, egyetlen terhelési szint és rögzített csomagméret. Nincs 2D kontroll, churn, újraküldés, csomagvesztés, konszenzus, PoW, tranzakcióhitelesítés, aláírás vagy egyenleg. Nincs valós fizikai sávszélesség-mérés, hálózatirányítási overhead, teljes körű útvonalak enumerálása vagy stabilitási/fenntartható kapacitási bizonyítás. Az útvonaljelöltek száma, forgalmi arányok, regionális beosztás, 16 gyorskapcsolat és kapacitások kísérleti választások. A T01 nem módosítja az R2 döntést és nem ad tranzakciós TPS-eredményt.

## English summary

Standalone 64-node packet-transport pilot, not a ledger simulation. Compare an FCC overlay with 16 nonlocal shortcuts (268 total links), a degree- and per-node regional-degree-preserving rewired control, and a degree-preserving unrestricted rewired control. Identical directional edge and shared node caps, identical paired traffic inputs. Compare fixed per-pair shortest routing, per-packet ECMP and queue-aware bounded multipath routing, with 75% local or 75% remote traffic. 54 main cases, 1,036,800 packets, all delivered; five exact deterministic comparisons (27 fields each, excluding runtime). Table above reports means over three seeds. In remote-heavy traffic, FCC P95 improves from 553.33 to 73.33 ms under adaptive routing, without additional modeled link or node capacity; the regional-free control obtains 70 ms and the unrestricted control 50 ms. In local-heavy traffic the two regional overlays outperform unrestricted routing under adaptive selection. No geometry-only advantage is established. Routing uses lagged globally available remote queue information without charging control-plane costs. This is a fixed-load, fixed-size idealized pilot, not a sustainable-capacity or physical network benchmark. No 2D control, outages, ledger, consensus or economics. Future tests must charge routing overhead, vary load and failures, and integrate transport into the R2 and free DAG controls. Regional work scheduling and state placement are separate research questions.

## Reproduction

Python 3; NetworkX 3.6.1 (`requirements.txt`).

```sh
python t01_multipath.py --workers 4 --out reproduced.csv
python summarize_t01.py --input reproduced.csv --summary reproduced_summary.csv --verification reproduced_verification.csv
```

Compare rows by seed/model/policy/profile; CPU timing is not deterministic. `results.csv` contains the 54 main runs; `pilot.csv`, `repeat.csv` the five independently executed matching rows; `summary.csv`, `verification.csv` the derived tables. No external compute used.
