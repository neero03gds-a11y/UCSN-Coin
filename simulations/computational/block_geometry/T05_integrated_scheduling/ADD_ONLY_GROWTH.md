# T05/M1 — eredeti kapcsolatokat megőrző adaptív hálózatbővülés / Add-only adaptive topology growth

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · R2-P9, jóváhagyott M1 (8+1+1), T05 Q1.

## Magyar

A projektgazda kérése: a tartós torlódásnál vizsgáljuk meg a hálózat új gyorskapcsolatokkal bővítését úgy, hogy egyetlen eredeti kapcsolatot se bontsunk le. A már meglévő 252 stabil FCC él és 16 gyorskapcsolat megmarad. Összehasonlítjuk az eredeti kapcsolatcserével és a statikus hálózattal. A [T05 integrált hitelesítési pilot](QUORUM_INTEGRATION.md) és az [M1 kommunikáció](THREE_MODES.md) változatlan pénzügyi, blokk- és hálózati szabályokkal fut. Nem végleges protokollparaméter.

### Mérési változatok

| Kar | growth_mode | Topológia |
|---|---:|---|
| A | -1 | Statikus 268 él, nincs csere vagy bővítés |
| B | 0 | T03.2, meglévő 16 mozgatható gyorskapcsolat átszervezése |
| C | 4 | 268 eredeti él + legfeljebb 4 új |
| D | 8 | 268 eredeti él + legfeljebb 8 új |

Minden karban ugyanaz a 64 csomópont, 8 régió, 4 csomagos be- és kimenő portkeret/tick, irányonként 2 csomag/él/tick, CPU-keret és T05 Q1 üzenetenkénti 0,25 egységnyi feldolgozási többlet. A fizikai portok nem lesznek gyorsabbak; új logikai él csak a meglévő erőforrás más felhasználását teszi lehetővé. A statikus karból csak a kapcsolat-átrendezést kapcsoljuk ki, az adaptív útvonalválasztás és az M1 kapacitásmegosztás megmarad.

### Növekedési kapu

A T03.2 eredeti, két egymást követő 20 tickes torlódásmegfigyelési ablakát, igény- és várakozási küszöbeit megtartjuk. Az add-only kapu nem választ megszüntetendő kapcsolatot. A mért korábbi irányított várakozásból, EWMA-forgalomból és portok szabad kapacitásából becsüli az új él várható hasznát; pozitív nyereség és legalább 0,5 csomag/tick összes becsült szabad kétirányú kapacitás szükséges. Egy időpontban legfeljebb egy építés indulhat. Egy csomópont a kísérletben legfeljebb egy **új** gyorskapcsolat végpontja lehet (az eredetitől függetlenül). Az aktiválás 3 tick modellezett setup után történik; meglévő csomagok útvonala nem változik. Új útvonalkeresési tábla csak az aktiválás után épül. A 180 tickes beérkezési horizont után nincs új kezdeményezés, az elkezdett építések befejezhetők. A többlet éleket a futás végéig megtartjuk, visszabontás nincs. A setup, telemetria, topológiaépítés és útvonal-újraszámolás valódi CPU/üzenetköltsége még nincs beterhelve; a portkapacitás ellenőrzése és a T05/ledger számítási költsége változatlan. Az eredeti T03.2 mérésekhez hasonlóan a keresés közös szimulátoradatokra támaszkodik, nem elosztott felfedezés.

### Ellenőrzés és mérés

4 egységteszt: kétszeri torlódási feltétel, eredeti élek megőrzése, bővítési plafon és tényleges új él használata; telített portok; igényhiány; új végpont korlátja. 4 rövid eset (60 tick, hotspot) pontos ismétléssel; 36 fő eset (3 mag, 3 profil, 4 változat, 180 tick). A régi 2500 tick kiürítési határnál külön diagnosztikai adat, a hosszabb 6000 tickes mérési keret azonos minden karban. A régi határ sikertelenségét nem írjuk felül. Pénzügyi állapothash, úton lévő fedezet és pénzmegmaradás, lezárt foglalások, P9 audit, blokkbefogadás, port/él limitek és eredeti élek megőrzése ellenőrzendő. Új linkek száma, forgalmuk, használt új élek, késleltetés, hop-bájt, határidő és kiürítési idő mérendő. Eredmények csak sikeresen ellenőrzött futás után kerülnek ide. A +4/+8 keret, végpontkorlát és setup kísérleti választás.

A T05 pilot változatlanul megbízhatónak feltételezett tulajdonost, tartós szavazási naplót és közös memóriában tartott egyenlegeket használ; nem teljes elosztott konszenzus vagy crash-safe állapotgép. A növekedés mérésével nem tekintjük lezártnak a hitelesítési és gazdasági integrációt. Első tanulmány II/10,14–17,28–29: önfenntartás, közösségi érték, egyszerűség/autonómia megőrzése, technológiai kiegészítés.

## English

Compare static A, original replacement B, add-only C (+4) and D (+8), all on the same M1 + T05 Q1 + R2-P9 engine. Keep the 252 stable and 16 original shortcut links intact in A/C/D. Use prior T03.2 congestion and spare-port thresholds, estimated gain without donor removal, at most one new endpoint link per node and one setup in flight (three ticks). No additional CPU or port bandwidth; directional edge limits remain enforced. New edges retained for the whole run. Actual setup/telemetry/controller processing costs are not yet charged. Global simulator observations, not decentralized discovery. Four focused tests, four short repeated cases, 36 full cases across three profiles/seeds; original drain checkpoint retained, 6000 tick diagnostic limit. Measure preservation, new edge traffic, payment/propagation latency, hops and completion, and verify conservation, state equivalence, P9 and common resource budgets. No results claimed before the verified runs. This is an experimental topology policy, not production consensus or a change to economic rules.


## Első ellenőrzött eredmények / First verified results

[Actions futtatás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48649756085), head 55554e9faa30245aa94614ddab0701b2e9dde0c9. Az első ellenőrzéskor két teljes párosított csoport (local75/401 és corridor/402, 8/36 fő eset) sikeresen lezárult. [Nyolc ellenőrzött naplósor](growth_first_verified.jsonl). Minden csoportban egyező pénzügyi végállapot, P9 audit, minden elfogadott tranzakció és nyugta lezárva, fizikai keretek teljesülnek. A többi eset még nem értékelhető.

| Profil/mag | Kar | Új él | Megőrzött eredeti él | Új éleken hop | Rendszer P95 ms | Azonnali P95 ms | All-peer P95 ms | Hop kB/kérelem |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| local75/401 | A | 0 | 268 | 0 | 7090 | 5920 | 11870 | 41,9412 |
| local75/401 | B | csere | 267 | – | 7080 | 5920 | 11860 | 41,8458 |
| local75/401 | C | 3 | 268 | 548 | 7070 | 5930 | 11720 | 41,7218 |
| local75/401 | D | 3 | 268 | 548 | 7070 | 5930 | 11720 | 41,7218 |
| corridor/402 | A | 0 | 268 | 0 | 27500 | 26630 | 27280 | 49,2012 |
| corridor/402 | B | csere | 264 | – | 27230 | 26390 | 26980 | 48,2748 |
| corridor/402 | C | 4 | 268 | 2646 | 27370 | 26500 | 27140 | 48,5942 |
| corridor/402 | D | 6 | 268 | 4343 | 26740 | 25940 | 26480 | 47,7926 |

Az összes létrejött új él használt. A corridor/402 D karban a régi időhatárnál 322 függő kérelem, B-ben 382, A-ban 433. Minden kar végül kiürült, de az eredeti határ elmulasztása megmarad. Egy-egy mag eredménye nem általánosítható. A 180 tickes beérkezési horizont és a 2×20 tick kapuzás mellett legfeljebb 7 új építés kezdeményezhető (40,60,...,160), tehát +8 itt felső, nem elérhető tényleges keret. Hosszabb terhelés kell a nagyobb növekedési keretek összevetéséhez. Az eredmények eddig nem igazolnak nagy javulást a T05 torlódási problémájában; a per-wallet/protokollfüggőségek további vizsgálata szükséges. Az új élek setup- és fenntartási költsége nincs teljesen modellezve.

English: 8/36 full cases verified at first check, two paired groups; all original edges retained in growth arms and every added edge used. In corridor/402 D, +6 edges, 4,343 hop transmissions on them, 1.8% lower system P95 than replacement B; 322 vs 382 outstanding at the original drain checkpoint. All eventually completed. The short arrival horizon permits at most seven growth initiations, so the +8 cap cannot be reached in this run. No final policy selection; true setup/control and maintenance costs remain uncharged.


## Teljes ellenőrzött mátrix / Complete verified matrix

Mind a 36 fő konfiguráció és a 4 rövid konfiguráció pontos ismétlése, valamint mind a négy célzott egységteszt sikeresen lezárult az Actions 48649756085 futásban. A teljes fő mátrix 155 520 ismételt szintetikus kérelem, azonos párosított pénzügyi végállapotokkal. [Teljes napló](growth_full_summary.jsonl), [rövid napló](growth_smoke_summary.jsonl).

| Profil | Kar | Rendszer P95 ms | Azonnali P95 ms | All-peer P95 ms | Hop kB/kérelem | Függő kérelem a régi határnál (3 futás összege) | Új él (3 futás összege) |
|---|---|---:|---:|---:|---:|---:|---:|
| local75 | A | 7060 | 6053,33 | 11660 | 41,87 | 0 | 0 |
| local75 | B | 7133,33 | 6120 | 11660 | 41,91 | 0 | 0 |
| local75 | C | 7096,67 | 6106,67 | 11503,33 | 41,73 | 0 | 7 |
| local75 | D | 7096,67 | 6106,67 | 11503,33 | 41,73 | 0 | 7 |
| hotspot | A | 20826,67 | 19016,67 | 19886,67 | 43,73 | 0 | 0 |
| hotspot | B | 20780 | 18920 | 19820 | 43,80 | 0 | 0 |
| hotspot | C | 20803,33 | 18996,67 | 19876,67 | 43,73 | 0 | 12 |
| hotspot | D | 20700 | 18920 | 19810 | 43,76 | 0 | 17 |
| corridor | A | 29803,33 | 27970 | 28883,33 | 49,63 | 1748 | 0 |
| corridor | B | 29093,33 | 27393,33 | 28256,67 | 49,22 | 1536 | 0 |
| corridor | C | 28893,33 | 27053,33 | 27973,33 | 48,81 | 1441 | 12 |
| corridor | D | 28083,33 | 26330 | 27200 | 48,34 | 1189 | 19 |

P95 oszlopok a három futás P95 értékeinek számtani átlagai. C és D összesen 31 és 43 új élt aktivált a kilenc-kilenc fő futásban; mind a 74 létrehozott él legalább egy csomagtovábbításban részt vett, minden add-only futásban megmaradt mind a 268 eredeti él. A D kar régióközi profilban B-hez képest 3,47%-kal alacsonyabb rendszerfizetési P95-öt és 22,59%-kal kevesebb régi határidőnél függő kérelmet eredményezett; a javulás a többi profilon csekély. Az eredmények az add-only irány további integrált vizsgálatát indokolják, nem a +8 plafon véglegesítését. A T05 késleltetési problémája továbbra is fennáll. Az új élek létrehozási/fenntartási és topológiavezérlési költsége továbbra sincs teljesen beterhelve; a hosszabb terhelés és az új élek visszabontásának vizsgálata nyitott.

English: all 36 full cases, four exact smoke repeats and four unit tests passed. All 74 additions across the two growth arms carried traffic, with all 268 original edges retained in every add-only case. Corridor D vs replacement B: system P95 -3.47%, outstanding requests at old drain cutoff -22.59%; small differences in other profiles. Keep add-only as a research candidate, not an accepted final cap or a fix for T05 latency. Full setup/control/maintenance cost and removal of newly added edges remain untested.
