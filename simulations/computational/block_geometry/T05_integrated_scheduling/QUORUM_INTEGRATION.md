# T05 — M1-be integrált fedezeti bizonyíték / Integrated funding certificate pilot

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · R2-P9, jóváhagyott M1 (8+1+1).

## Magyar

A cél az eddigi orákulumos, egyetlen állapotátmenetben történő elszámolás fokozatos kiváltása úgy, hogy a hitelesítés, a hálózat, a blokképítés és a számítási kapacitás egymásra gyakorolt hatását együtt lehessen vizsgálni. A meglévő I01/I05/T04.1/P9/M1 források változatlanul megmaradnak; a run_quorum_integration.py azokat ideiglenes munkakönyvtárban építi össze.

### Működés
1. A T04.1 előfeldolgozása és többes fedezetfoglalása megmarad. A közös per-wallet sorrend és a függőségek az eredeti motorból származnak. A forrásoldali, megbízhatónak feltételezett tulajdonos/koordinátor az engedélyezett vagy elutasított kérelmet naplózza.
2. A forrásrégió kijelölt három tagja a konkrét tranzakcióhoz kötött szavazási üzenetet fogad, SQLite fájlban tartós rekordot hoz létre (synchronous=FULL), majd determinisztikus kísérleti HMAC-kulccsal hitelesített szavazatot küld. A kód nem olvassa vissza a távoli replikák adatbázisából a szavazatot. Két különböző érvényes szavazatból 68 bájtos, két aláíróazonosítót és két HMAC-et hordozó bizonyíték keletkezik. A forrásdöntést a koordinátor saját naplójában rögzíti; a már lefoglalt teljes küldőoldali terhelést levonja, a jutalékot és üzemeltetési díjat elkülöníti. Elutasításnál nem történik pénzmozgás.
3. A fogadóhoz továbbított bizonyítékot a címzettoldali koordinátor és a fogadórégió három kijelölt tagja ellenőrzi. Két fogadói szavazat után tartós, idempotens jóváírási rekord készül, a fogadó egyenlege nő, a tranzakció a blokkrögzítési sorba kerül. Az új egyenleg a további tárcaműveletekben használható; a következő tranzakció nem vár a visszaigazolásra. A hitelesített ACK visszaérkezése külön mérendő.
4. A forrásoldali terhelés és fogadói jóváírás közötti fedezet külön, úton lévő állomány. Minden szimulált időlépés végén ellenőrzött: egyenlegek + jutalék + üzemeltetési díj + úton lévő fedezet = induló készlet. A teljes végállapot a független soros referencia szerint ellenőrzött; a referencia nem vezérli a jóváírási eseményeket.

### Közös erőforrások
A T05 kiegészítő üzenetei az eredeti M1 tranzakciós/rendszerfizetési forgalmi osztályt használják. A blokkterjesztés külön üzemmód, közös fizikai port/élkerettel. Az eredeti szimulált 1000 B csomagméretet megtartjuk; minden új üzenet szerializált adattartalma és 16 B absztrakt borítékja belefér egy csomagba. Azonos csomagkulcson változatlan, immutable szimulált wire-adat; nincs valódi hálózati szerializáció vagy TLS. A fogadó CPU-sorban minden protokollüzenet 250 milli-egység (0,25 absztrakt CPU-egység, 0,3125 ms a 8 egység/10 ms kapacitásmodell szerint) munkát igényel. Ez kísérleti paraméter, nem mért HMAC-, lemez- vagy hardverköltség. A SQLite tényleges futási I/O-ja nem szimulált késleltetés. Az I05 blokkelődválasztás 0,50 ms-os kalibrált díja és P9 egzakt audit megmarad. A késői és duplikált üzenetek feldolgozása ugyanabból a CPU- és hálózati keretből fogyaszt.

### Mérési változatok
- Q0: M1, eredeti orákulumos elszámolás.
- Q1: M1, forrás- és fogadói két-három többségi bizonyítéklánc.
- Q2: Q1, determinisztikusan injektált duplikált protokollüzenetekkel (az eredeti j,phase,seed képlet szerint 1/19 lehetőség az első küldéskor; a duplikált kérésből válasz is következhet). Ez nem üzenetvesztés, újraküldési időzítő vagy fizikai partíció.

4 célzott teszt (fedezeti átmenet, továbbköltés, elutasítás/duplikáció, hibás bizonyíték, tartós rekord és konfliktus), 3 rövid integrált konfiguráció pontos ismétléssel, 9 teljes konfiguráció (1 mag, 3 profil, 3 mód, 180 tick). A korábbi M1 mérési adatok változatlanok. A jelentés csak ellenőrzött futási eredménnyel bővíthető.

### Korlátok / következő integrációs kapu
A szavazók nem rendelkeznek még önálló, replikált egyenleg- és foglalásállapottal: az elfogadási döntés a megbízhatónak feltételezett tulajdonos és a T04.1 állapotgép eredményére támaszkodik. Az SQLite napló tartós, de az egyenleg és a protokoll futásállapota memóriában marad, a napló és az egyenleg változása nem atomi együtt. Nincs valódi folyamat-/gépkiesés, automatikus helyreállítás, vezetőválasztás, független quorum állapotátmenet, kulcskezelés, BFT, T06 tényleges nettósítás, teljes gazdasági motor vagy éles véglegesség. A három-három kijelölt tag akár átfedhet; a forrás- és fogadói szavazatok külön domainnel hitelesítettek. A HMAC-kulcsok közös kísérleti szimulátorban ismertek; nem nyilvános ellenőrizhetőségű aláírások. A következő kapu tartós állapot és döntés atomikus kezelése, újraindítás utáni replay, kiesés/üzenetvesztés/partíció és koordinátorátvétel, majd teljes közös regresszió. A T05–T10 sorrend és a gazdasági konszenzusok változatlanok. Első tanulmány: II/8–10 tulajdon és fenntarthatóság, 14–17 egyenlő/díjmentes visszaosztás, 28–29 egyszerűség/autonómia — megőrzés és technológiai konkretizálás.

## English

Q0 = approved M1 oracle; Q1 = fixed-owner pilot with durable per-replica SQLite votes, 2-of-3 source certificate, separate source debit and receiver credit after 2-of-3 receiver votes, authenticated ACK; Q2 = Q1 plus deterministic duplicate protocol messages. Keep T04.1 holds and wallet ordering; record in-flight value and verify conservation each tick and a separate serial final-state reference. HMAC-bound serialized test messages are mapped to the inherited event transport, each fits a modeled 1000 B packet. Each protocol delivery (including local delivery and duplicates) is charged 0.25 abstract CPU units in the same FIFO as other node work; this is not measured crypto/disk latency. Shared M1 ports/edges, R2-P9 construction and exact audit remain. Four unit tests, three short repeated cases and nine full cases, one seed and three profiles.

Important: source votes endorse the trusted owner's T04.1 authorization, not independent replicated balances. The SQLite journal is durable but balance/protocol state remains in memory; journal and wallet mutation are not atomic together. HMACs are experimental symmetric authentication, not public signatures; shared simulated wire registry is not actual multi-host transport. No fault recovery, election, partition, message loss, BFT, net settlement, full economic engine or production finality. Next gate: atomic persistent state/decision, replay and restart, loss/outage/takeover, then integrated regression. Preserve archived data and first-study principles (§§8–10,14–17,28–29).


## Első ellenőrzött integrált mérések / First verified integrated measurements

[Első Actions futás / Initial Actions run 48647123192](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48647123192), head 48d94219962b1591980be04e565cbdc9909cc7d1. 4/4 célzott teszt, 3/3 rövid konfiguráció és pontos újrafuttatás sikeres. 720 kérelem/konfiguráció; 650 sikeres elszámolás, 70 elutasítás. A rövid Q2-ben 495 injektált duplikált üzenet, 32 ismételt bizonyíték, 650 egyszeri jóváírás és ACK. Minden befejezett párosított futás állapothash-e azonos. [Rövid napló](quorum_smoke_summary.jsonl), [hosszú első napló](quorum_initial_full_summary.jsonl), [eredeti sikertelen corridor napló](quorum_initial_corridor_failure.txt).

| Profil | Mód | Rendszer P95 ms | Azonnali P95 ms | Összes peer P95 ms | Hop kB/kérelem | Rendszer határidős |
|---|---|---:|---:|---:|---:|---:|
| hotspot, 30 tick | Q0 | 310 | 270 | 1800 | 24,26 | 135/135 |
| hotspot, 30 tick | Q1 | 2520 | 1880 | 2520 | 43,64 | 56/135 |
| hotspot, 30 tick | Q2 | 2520 | 1860 | 2570 | 44,29 | 55/135 |
| local75, 180 tick | Q0 | 600 | 580 | 7300 | 22,54 | 874/874 |
| local75, 180 tick | Q1 | 7080 | 5920 | 11860 | 41,85 | 73/874 |
| local75, 180 tick | Q2 | 7380 | 6280 | 12060 | 43,03 | 75/874 |
| hotspot, 180 tick | Q0 | 1850 | 1830 | 8170 | 23,31 | 220/874 |
| hotspot, 180 tick | Q1 | 21880 | 20180 | 21050 | 43,59 | 23/874 |
| hotspot, 180 tick | Q2 | 22240 | 20560 | 21430 | 44,90 | 22/874 |
| corridor, 180 tick | Q0 | 3780 | 3630 | 9010 | 27,29 | 94/874 |

Egy mag (401), nem hárommagos átlag. A hosszú eredeti mátrix 7/9 konfigurációja fejeződött be; Q1 corridor a 2680. ticknél (180+2500) 3769/4320 eldöntött kérelemmel a kiürítési korlátba ütközött. Q2 ugyanebben a jobban nem indult el, nem sikeres és nem sikertelen mérés. A hiba nem bizonyít pénzügyi eltérést vagy holtpontot; a teljes végállapot ellenőrzése e futásban nem történt meg. Az eredeti hiba és a részleges napló megőrzendő. A diagnosztikai változat az eredeti határnál külön rögzíti a kérelmek állapotát és a CPU-, hálózati és blokksorokat; a hosszabb kiürítési határ nem teljesítményjavítás vagy az eredeti sikertelenség felülírása.

A hosszú Q1 local75/hotspot 56648/55600 logikai protokollüzenetet, 39676/38874 távoli protokollüzenetet és 44646/43860 tartós naplóírást eredményezett. A blokkdarabszám 320→1017 / 400→1288; a több késleltetett, kisebb blokk a teljes terjesztési terhelést is befolyásolja. Az okok elkülönítéséhez mérendő a per-wallet függőségi sor (különösen a szintetikus rendszerforrások), quorum szakaszonkénti várakozás, kötegelt bizonyíték és visszaigazolás, valamint a blokképítés időzítése. Ezek hipotézisek és további kutatási feladatok, nem igazolt megoldások. A T05 még nincs lezárva, és a Q1/Q2 nem választott éles protokoll.

English: initial run passed four unit tests and three exact smoke repeats. Seven of nine full matrix configurations completed; corridor Q1 exhausted the inherited 2500-tick drain budget at 3769/4320 completed requests, so corridor Q2 was not reached. Completed local75 and hotspot cases conserve the same final state, but latency and traffic regress substantially. Preserve original failure. Extended diagnosis retains the original cutoff as a measured checkpoint; extending a timeout does not fix a performance defect. Separate wallet dependency, protocol stages, batching and block-flush effects in subsequent integrated experiments.


## Adaptív topológia és lezárt corridor diagnosztika / Adaptive topology and completed corridor diagnosis

Az eredeti 48647123192 futás teljes CSV artifactjai (local75 16455407985, hotspot 16456638606) alapján T03.2 kapcsolatvezérlés aktív: Q0/Q1/Q2 local75 0/1/2, hotspot 1/3/2 sikeres kapcsolatcsere; minden kért csere befejeződött. A 252 stabil FCC él és 16 mozgatható gyorskapcsolat induláskor 268 él; átrendezéskor minimum 267 routolható él, visszaáll 268-ra. A gyorskapcsolati keret fix, új kapcsolat csak egy régi áthelyezésével épül; dinamikus nettó növekedés, önálló elosztott kapcsolatfelfedezés, és valódi extra portkapacitás nem implementált. Visszahelyezési esemény a hat futásban nem történt. Példa Q1 hotspot: (19,52) → (0,33) retire 40/activate 44 tick; (14,61) → (4,13) 60/66; (16,41) → (19,38) 140/147. A gate csak a beérkezési horizont alatt kezdeményez új átrendezéseket, a kiürítés alatt az elkezdetteket befejezheti. A T05 forgalom terhelése így valóban része a kapuzott adaptív vezérlésnek; nem igazol önálló decentralizált tanulást vagy nettó hálózatnövekedést.

[Diagnosztikai futás 48647783021](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48647783021), [3 naplósor](quorum_corridor_diagnostic.jsonl). Az eredeti 2680. ticknél Q1 551, Q2 633 függő kérelem; a hosszabb diagnosztikai határral Q1 3426, Q2 3543 ticknél a teljes rendszer kiürült, mindkettőben 3795 sikeres elszámolás és a Q0-val egyező állapothash. A régi időkorlát hibája megmarad; ez nem teljesítményjavítás. A diagnosztikai határnál Q1 15, Q2 4 sorban álló hálózati csomag, CPU-feladat 0/1; a késés egy része a tranzakciófüggőségi és protokollszakaszokhoz köthető lehet, pontos okbontás még nyitott. A szimulált időkorláton túl sikeres kiürítés azt igazolja, hogy ebben a két futásban nem állandó holtpont okozta a függőben maradást.

English: actual artifact CSVs verify T03.2 link replacement counts (Q0/Q1/Q2 local75 0/1/2, hotspot 1/3/2). Fixed budget 252 stable + 16 mobile links; no net growth, no decentralized discovery or extra port bandwidth. Extended corridor diagnostic completed all requests and matched Q0 financial state, but original deadline still failed (551/633 outstanding). No permanent deadlock in these particular extended runs; performance remains unresolved.
