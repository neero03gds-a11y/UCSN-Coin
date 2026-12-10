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
