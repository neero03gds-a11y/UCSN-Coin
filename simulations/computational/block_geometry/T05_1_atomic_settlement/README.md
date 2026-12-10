# UCSN T05.1 — Tartós kétfázisú régióközi elszámolás / Durable cross-region settlement pilot

Kísérleti kutatás / Exploratory research. Az elfogadott fejlesztési sorrend szerint a helyes működés elsőbbséget élvez a gyorsítással szemben. Az R2-P9, DAG-2 és a gazdasági szabályok változatlanok. T05.1 önálló protokollkísérlet, nem teljes T05 vagy integrált hálózati mérés.

## Magyar

### Modell

Két régió, régiónként egy tárca és egy helyi SQLite-adatbázis; két külön, a küldő régió szerint kijelölt koordinátor, saját tartós döntési adatbázissal. Egyetlen tranzakcióhoz egy koordinátor tartozik, nincs koordinátorreplikáció. A résztvevők kizárólag üzenetekkel egyeztetnek; a megfigyelő csak ellenőriz, nem módosít egyenleget. A szimulátor közös eseményórája nem hálózati konszenzus. A szereplők hibamentes protokollt követnek, a hibamodell átmeneti leállás, üzenetvesztés, ismétlés és késleltetés. A leállást adatbázis-kapcsolat bezárása és későbbi újranyitása modellezi, nem tényleges folyamatkilövés vagy tárolóvesztés.

A teljes küldőterhelés az M01 szerint T + jutalék + üzemeltetési díj, egész 1/10000 UCSN egységekben; 0,5%/0,25% jutalék, kísérleti fix 0,1 UCSN üzemeltetési díj. A díjak külön helyi számlálókban maradnak. A teljes gazdasági motor nem része a kísérletnek.

1. PREPARE: a küldő a teljes összeget foglalja, a fogadó tartós előkészítési állapotot rögzít. A szabad fedezet nem lehet negatív.
2. VOTE: a koordinátor tartósan rögzíti a szavazatokat; két igen után COMMIT, nem szavazat vagy döntés előtti lejárat esetén ABORT.
3. DECISION: a résztvevők saját adatbázis-tranzakciójukban pontosan egyszer könyvelnek vagy feloldanak. A döntés tartós, nem fordítható vissza. A megszakítási bejegyzés késői PREPARE esetén is megakadályozza az új foglalást.
4. ACK: a koordinátor nyugtáig ismétli a döntést. Újraindítás után a tartós állapotból folytatódik az egyeztetés. Az előkészített résztvevő nem oldhatja fel önállóan a foglalást pusztán időtúllépés miatt, mert lehet már tartós COMMIT.

A normál üzenetkésés 1 absztrakt időlépés, újraküldés 3 lépésenként, döntési határ 30 lépés (abort_late esetben 8). Az azonos időlépésben érkező szavazat feldolgozása megelőzi a lejárati ellenőrzést. A véletlen hibás esetekben 1–4 lépés késés, 20% üzenetküldési veszteség, a nem elveszett üzeneteknél 25% ismétlési valószínűség. Ezek kísérleti paraméterek, nem milliszekundumos vagy elfogadott protokollértékek.

### Eredmények

17 konfiguráció, 52 szintetikus kérelem: 33 COMMIT, 18 ABORT, 1 szándékosan tartós koordinátorkiesés miatt függőben. 51/51 nem tartósan blokkolt kérelem mindkét résztvevőnél lezárult; a nyugták is beérkeztek. 966 küldési kísérlet, 334 veszteség (küldési és kézbesítési események), 158 további ismételt üzenetpéldány. 17/17 pénzügyi invariáns-ellenőrzés sikeres. A `results.csv`, `repeat.csv`, `verified.csv` bájtról bájtra egyezik. Hat célzott egységteszt sikeres.

| Eset | COMMIT | ABORT | Függő | Utolsó lezárási lépés |
|---|---:|---:|---:|---:|
| normál | 1 | 0 | 0 | 4 |
| fedezethiány | 0 | 1 | 0 | 4 |
| párhuzamos foglalás | 2 | 1 | 0 | 4 |
| üzenetvesztés/ismétlés (3 mag) | 3 | 0 | 0 | 13–19 |
| átmeneti hálózati szakadás | 1 | 0 | 0 | 22 |
| koordinátor kiesése döntés előtt | 0 | 1 | 0 | 43 |
| koordinátor kiesése tartós COMMIT után | 1 | 0 | 0 | 28 |
| fogadó kiesése | 1 | 0 | 0 | 22 |
| küldő kiesése | 1 | 0 | 0 | 22 |
| késői PREPARE megszakítás után | 0 | 1 | 0 | 10 |
| tartós koordinátorkiesés | 0 | 0 | 1 | — |
| blokkolás, majd helyreállás | 0 | 1 | 0 | 43 |
| vegyes véletlen hibák (3 mag) | 23 | 13 | 0 | 30–37 |

A párhuzamos foglalási esetben két foglalás egyidejűleg fennállt, a harmadik fedezethiány miatt elutasításra került. A véletlen esetekben a megfigyelt maximum öt egyidejű foglalás egy tárcán. A tartósan blokkolt esetben a 20,2 UCSN foglalás megmarad, nincs jóváírás vagy levonás. A koordinátor visszatérésekor az előkészített, még nem eldöntött tranzakció megszakad. A már tartós COMMIT visszatéréskor teljesül.

### Fontos korlát: atomi döntés nem egyidejű láthatóság

A két régió a közös, visszavonhatatlan döntést eltérő időpontban könyvelheti. Például a fogadó kiesése esetén 18 lépésig eltérő a két helyi könyvelési állapot. A megfigyelő a tartósan eldöntött, még nem könyvelt lábakat is figyelembe véve ellenőrzi a logikai pénzmegmaradást; a nyers helyi egyenlegek összege átmenetileg eltérhet. Nincs elosztott, egységes pillanatfelvétel vagy atomikusan látható egyenleg, és a fogadó a helyileg könyvelt COMMIT után elköltheti a jóváírást. A végállapot a tartós döntésekből számolt referenciaegyenleggel egyezik; ez nem független tranzakciós sorrend- vagy döntéspredikció. A T04.1 per-wallet sorrendjét ez a kis protokollpilot nem reprodukálja.

### Következő lépés és döntés

A kétfázisú commit önmagában blokkoló protokoll. T05.2-ben replikált döntési napló, többségi döntés és koordinátorátvétel vizsgálata szükséges; a döntés előtti és utáni kiesést külön kell kezelni. A foglalás nem szabadulhat fel, amíg a COMMIT/ABORT állapot nem tisztázott. A kisebbségben lévő, elszigetelt régió nem ígérhet véglegességet. Külön vizsgálandó az egységes olvasási láthatóság és a T04.1 tárcasorrend visszaépítése. Nem vezetünk be végleges konszenzus-, díj- vagy időkorlátszabályt.

Nincs valódi többgépes kommunikáció, quorum, vezetőválasztás, replikált napló, bizánci hibatűrés, aláírás, PoW, R2/DAG-2 blokképítés, T03.2 útvonalvezérlés, teljes gazdasági motor, terhelési TPS vagy erőforrásmérés. A szintetikus tranzakciók, hibák, időablakok, koordinátorkijelölés és két régió kísérleti döntések. A T05 még nincs lezárva.

## English

Standalone crash-recovery two-phase commit pilot, two regions with separate SQLite wallet/hold databases and two sender-assigned coordinators with separate durable decision logs. Each transaction has a single non-replicated coordinator. Participants communicate by messages; the observer checks but never updates financial state. M01 full debit and integer balances retained; experimental fixed operating fee. PREPARE reserves sender funds, VOTE persists readiness, COMMIT/ABORT is durable and irreversible, local posting/release is idempotent, ACK/retry enables recovery. A prepared participant cannot independently expire its hold when a commit might exist. Time is abstract ticks; crashes are connection close/reopen, not abrupt process or disk failure. Synthetic faults and timeout values are not protocol decisions.

17 configurations, 52 requests, 33 commits, 18 aborts and one intentionally unresolved transaction under persistent coordinator outage. All 51 other requests complete at both participants with acknowledgements. All invariant checks pass, three identical CSV runs, six focused unit tests. 966 send attempts, 334 send/delivery losses and 158 extra duplicate copies. Temporary partition, sender/receiver failure, coordinator failure before and after durable decision, duplicate messages and late prepare are covered. The permanently blocked hold remains reserved; restart resolves it. No double posting in the tested cases.

Atomic durable decision does not imply simultaneous visibility: local postings can differ for 18 ticks in a participant outage. Logical conservation includes committed but not-yet-posted legs; raw local balances may temporarily differ from the global total. No atomic read snapshot. Final accounting is checked against observed durable decisions, not independently predicted decisions or T04.1 per-wallet ordering. T05.2 should evaluate replicated decision logs, quorum and coordinator failover, plus consistent visibility and wallet ordering. No consensus or liveness proof, Byzantine fault tolerance, physical network, R2 integration, TPS benchmark, or economic rule change. T05 remains open.

## Reproduction

Python 3 standard library only. Run from this directory (without Python -O, which disables assertions):

```sh
python t05_atomic.py --out reproduced.csv
python -m unittest -v test_atomic
```

Compare `reproduced.csv` with `results.csv`. `repeat.csv` and `verified.csv` are separate runs. `unit_tests.txt` records the six tests. Runtime in unit-test output is not deterministic. All amounts in CSV are integer 1/10000 UCSN; timing columns are abstract ticks.
