# T05 H0–H5 — Helyreállítási kutatási sorozat / Recovery research sequence

2026-12-10 · EXPERIMENTAL. A projektgazda jóváhagyta a H0–H5 szimulációs irányt. A teljes R2-P9 rendszer elsődleges; az eredeti kontrollok és a kötelező [hangolási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/TUNING_REGISTER.md) megmaradnak.

| Modell | Funkció / Function | Állapot / Status |
|---|---|---|
| H0 | M1 + T05 Q1 + P1 tartós helyi állapot + add-only max 8 | Meglévő kontroll / existing |
| H1 | Tulajdonosi protokoll-cache visszaépítése, tartós inbox/outbox, hitelesített szállítási nyugta | Kísérleti implementáció |
| H2 | H1 + időzített fogadói protokoll-actor kiesés, kezdeti üzenet- és nyugtavesztés, tartós visszaküldés | Kísérleti implementáció |
| H3 | Többségi vezetőváltás, korszak, replikált állapot és döntés, elavult koordinátor kizárása | Nyitott funkcionális kapu |
| H4 | H3 + párhuzamos koordináció, azonos döntés/idempotens első érvényes bizonyíték | Nyitott |
| H5 | H4 + hitelesített állapotmentés, naplótail, függő foglalások/outbox | Nyitott |

## H1/H2 integráció

A [tartós tulajdonosi pilot](DURABLE_OWNER.md) változatlan helyi atomi pénzügyi tranzakcióit a recovery_pilot.py bővíti: minden protokolladat-üzenet tartós transport rekordot kap a feladónál (tx/phase, payload, cél, nyugtázás, attempts, due), a fogadó idempotens inbox rekordot ír. A nyugta külön hitelesített protokollüzenet, az M1 felhasználói vagy rendszerfizetési forgalmi osztályban; ugyanaz a hálózati és 0,25 CPU-egység/kezelés elszámolás érvényes rá, mint a korábbi T05 üzenetekre. A nyugta nem kap külön nyugtát. Az újraküldések ugyanazt a tranzakció-/fázisazonosítót és payloadot hordozzák. A protokoll befejezéséhez minden tartós transport rekord nyugtázása szükséges.

H1-ben 40, 100, 160, 300, 600 ticknél determinisztikusan kiválasztott actor adatbázis-kapcsolata újranyílik, és a tulajdonosi egyenleg/foglalás-projekció, fogadott szavazatok, kérelmek, bizonyíték, döntés, nyugtaállapot, saját transport-payload és timer-cache helyi tartós rekordokból újraépül. H1 veszteség nélküli, a nyugtázás többletköltsége a H0-hoz képest külön megfigyelhető. H2-ben ezeknél a kiválasztott actoroknál 12 tickig az érkező protokollkezelés nem működik; a továbbító és blokképítő hálózati réteg online marad. Determinisztikusan a távoli adatüzenetek első próbálkozásának kb. 1/97-e és a távoli transport nyugták első küldésének kb. 1/113-a elvész. A tartós outbox lejáratainak exponenciális újraküldése 200,400,800,1600,3200 tick; legfeljebb 4 retry/tick (globális kísérleti limit). A rekonstruált timerek a saját adatbázisból származnak. A konkrét küszöbök nem végleges protokollparaméterek.

### Korlátok
A kiesés actor-szintű, nem fizikai csomópont- vagy teljes folyamatkiesés. A közös T04.1 sorrendi ütemező és auth_at/terminális metaadat, az útban lévő csomagok és a többi actor állapota a memóriában marad. A fogadói inbox bejegyzése nem atomi a teljes üzenetkezelő eseménnyel; a hibákat csak eseményhatáron injektáljuk. A pénzügyi outbox és a transport sor közötti valódi crash-ablak, a teljes folyamatrestart, a replikált tulajdonosi állapot és vezetőváltás további BLOCKER. A beérkező kérés ütemezője és a forrás oldali begin működése nem áll le a fogadói actor-outage alatt. A tartós adatbázis tényleges I/O-, restart- és vezérlési költsége továbbra sem terhelt vissza a virtuális tickbe. Nincs nyilvános kulcsú vagy bizánci konszenzus. Nem nevezzük a H1/H2-t teljes csomópont-helyreállításnak.

### Tesztek
4 célzott teszt (szavazat-cache újraépítés, elveszett bizonyíték, fogadói actor kiesése/továbbköltés, duplikált adat), 3 rövid, 30 tickes hotspot konfiguráció pontos ismétléssel, 9 teljes konfiguráció egy maggal és három profillal. Minden kar 64 csomópont, R2-P9 egzakt audit, M1 8+1+1, az add-only topológiaváltozat max +8 és azonos port/él/CPU-keret. A 2500 tick kiürítési referencia külön mérve; 18000 tick diagnosztikai limit a helyreállítási vizsgálathoz, nem javított teljesítménymutató. Pénzügyi állapothash, úton lévő fedezet, foglalás, blokkterjesztés, nyugtázás és tartós egyenleg egyezése ellenőrzendő. Eredmények csak sikeresen ellenőrzött futásból kerülnek ide.

## English

Preserve H0–H5 as the approved research sequence. H0 is P1 + M1 + Q1 + add-only. H1 implements local actor-cache reconstruction from durable owner records, persistent transport/inbox and authenticated per-message transport receipts. H2 adds deterministic first-send and first-receipt loss, twelve-tick receive-handler outages, persistent exponential retry timers (200–3200 ticks, max four retries per tick). Every receipt/retry uses the shared M1 packet and CPU budget; completion requires all durable transport rows acknowledged. This is a fixed-owner actor fault, not a physical node outage or a full process restart; inherited scheduler state and in-flight packets survive, inbox processing is not atomic across the entire handler, and financial outbox-to-transport crash gap remains. H3 majority takeover/independent state, H4 parallel coordination, H5 certified checkpoint recovery remain open until separately implemented and verified. Four unit tests, three exact short cases, nine integrated full cases. Retain the old drain checkpoint; extended limit is diagnostic. Register tuning for retry delay, batch receipts, disk/CPU cost and recovery duration separately from correctness blockers. No new economic rule or finalized consensus.

## H1/H2 rövid mérés — ellenőrzött / Verified smoke

[Actions 48656782425](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48656782425). 4/4 célzott teszt, 3/3 rövid integrált konfiguráció és pontos újrafuttatás sikeres; [napló](recovery_smoke_summary.jsonl). Minden kar 720 kérelem, 650 siker, azonos pénzügyi hash és 1300 tartós posting.

| Kar | Rendszer P95 ms | Azonnali P95 ms | All-peer P95 ms | Hop kB/kérelem | Tartós transport nyugtázva |
|---|---:|---:|---:|---:|---:|
| H0 | 2520 | 1880 | 2520 | 43,64 | – |
| H1 | 2980 | 2280 | 3010 | 57,70 | 9520/9520 |
| H2 | 4970 | 3490 | 4790 | 59,48 | 9520/9520 |

H2: 66 első adatüzenet-vesztés, 63 első nyugtavesztés, 8 offline kézbesítés, 137 retry, 65 duplikált kézbesítés, 5 actor restart, 7 timerrekonstrukció. Nem teljes fizikai node restart. A 9 hosszú eset az első ellenőrzéskor még futott. H1/H2 külön kezelési késleltetése és nyugtaforgalma hangolandó; a teljes actor/inbox-outbox crash-atomicitás, replikált állapot és koordinátorátvétel továbbra is BLOCKER.

## H3–H5 — célzott tartós döntési napló pilot / Focused durable decision-log pilot

A replicated_decision_pilot.py egy háromtagú regionális, crash-fault modell, külön tartós SQLite replikákkal. A szavazók helyben ellenőrzik a sorrendet, előző állapotgyökeret, összeget, egyedi azonosítót és fedezetet. Két prepare-ígéret után a proposer a legmagasabb elfogadott korábbi értéket viszi tovább, két accept-szavazatból hitelesített bizonyíték. H3 egy aktív kezdeményező, H4 párhuzamos versengő kezdeményezők, H5 hitelesített checkpoint és certifikált suffix. Az első 36 eset után a második futtatás külön bővítette a konfliktus- és kisebbségtesztet. Azonos 24 tranzakció/case, 3 mag, 5 forgatókönyv (normál, döntés előtti kiesés, többségi accept utáni kiesés, veszteség, kisebbség). A szimulátor osztja a ballotokat, a helyreállító commit/catch-up csatorna megbízható; a checkpoint adatátvitel absztrakt, nem M1-en történik. Ez **nem** a teljes integrált T05, nem éles vezetőválasztás, nem kétoldali rendezés és nem BFT.

[Első 36 eset](replicated_decision_initial.jsonl) · [Első futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48657441871) · [Bővített 45 eset](replicated_decision_stress.jsonl) · [Második futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48657654367). Mind a 45 bővített eset és pontos újrafuttatása sikeres, 1080 certifikált döntés, replikánként egyező állapot minden lezárt slotnál. Módonként 360 döntés. Mindhárom módban 18/18 többségileg már elfogadott korábbi érték megőrzése és 18/18 kisebbségben blokkolt új döntés. H4/H5 módonként 345 párhuzamos kör, 160 esetben másik érvényes parancs került első helyre; mindegyik azonosító pontosan egyszer teljesült. H5: 60 checkpoint, 45 szándékos lemezvesztés utáni helyreállítás, 135 suffix-replay. H3/H4/H5 üzenetszám 7018/11141/11141; H4 párhuzamossága több üzenettel jár. A H5 snapshot/replay overhead nem szerepel teljesen az üzenetszámban. További integráció: tartós választási korszak és ballotképzés, quorum-állapot és függő foglalások/outbox, közös M1 hálózati/CPU/IO-keret, teljes rendszer hibafeltárás.

## Teljesítményalapú koordináció / Performance-ranked coordination (approved research direction)

A projektgazda kiegészítése: a nagyobb tényleges rendelkezésre álló teljesítményű jogosult csomópont legyen elsődleges koordinátor; a kisebb teljesítményű csomópont normál esetben hitelesítő, koordinációra csak helyettesítéskor. A teljesítmény nem szavazati súly. Csak szabályos quorum-ígéretek/ballotváltás alapján fogadható el döntés, korábbi elfogadott értéket meg kell őrizni. A H4 párhuzamos kezdeményezést kontrollként tartjuk meg; a rangsorolt, késleltetett tartalék a további vizsgálat új változata, nem végleges protokoll. Rangsorban mért rendelkezésre álló CPU/IO, várakozási idő, hálózati késleltetés, stabilitás; a küszöböket, ablakokat és váltási költséget a hangolási nyilvántartásban rögzítjük. A ranked_coordinator_pilot.py célzott H3 variánsa szintetikus eltérő node-szolgálati időkkel és sorokkal fut, 4 slotonként mért helyi szolgálati próba és EWMA, csak timeoutnál helyettesítés; statikus vs rangsorolt, stabil/terhelésváltás/kiesés/veszteség, 3 mag, 24 eset pontos ismétléssel. A próba költsége mindkét karban terhelt; nem teljes M1 vagy hardvermérés. Eredmény külön ellenőrzés után.

English: H1/H2 smoke passed with all transport rows acknowledged and identical financial state. H3–H5 focused 45-case stress matrix passed, 1,080 decisions, 54 preserved prior-majority values and 54 blocked minority decisions across all three modes; H5 recovered 45 lost disks from certified checkpoint and 135 suffix entries. This is a serial regional log pilot outside the full M1 engine, with reliable catch-up, not completed integrated recovery. User-approved research direction: fastest eligible available coordinator, lower-ranked nodes remain equal voters and standby coordinators; rankings select proposals, not voting weight or finality. Keep eager H4 parallel coordination as control, test timeout-only ranked backups. No final parameter or economic changes.


### Teljesítményrangsor — ellenőrzött célzott eredmények / Verified focused ranking results

[Actions 48658164333](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48658164333), [24 nyers eset](ranked_coordinator_results.jsonl). 24/24 konfiguráció és pontos újrafuttatás sikeres; 576 döntés, párosított állapothash egyezik. Három mag, 24 soros parancs/eset, három replika, eltérő szintetikus szolgálati idők; a fix kontroll szándékosan a kezdetben leglassabb 0. node-ot használja, a rangsorolt kar először a 2. node-ot. Az absztrakt tick nem ms, az értékek három futás átlagai.

| Profil | P95 fix / ranked (tick) | Átlag fix / ranked (tick) | Teljes idő fix / ranked (tick) | Üzenet fix / ranked (3 futás összege) |
|---|---:|---:|---:|---:|
| stabil | 78 / 35 | 65,89 / 23,22 | 2232,67 / 724,33 | 1719 / 1080 |
| terhelésváltás | 77,33 / 39,33 | 49,07 / 23,53 | 1611,67 / 760 | 1398 / 1080 |
| kiesés | 77,67 / 114 | 64,61 / 36,31 | 2250,67 / 1042 | 1598 / 1116 |
| veszteség | 132,33 / 187,33 | 84,01 / 62,47 | 2369,33 / 1696 | 1553 / 1336 |

Stabil profilban a 2. csomópont 72/72 elsődleges koordinációt kapott, a tartalékok egyet sem; terhelésváltáskor a 2. és 1. node 36/36 elsődleges munkát kapott, magonként egy szerepváltással. Kiesésnél 12/12 szintetikus kiesés mellett a rangsorolt kar 12 helyettesítési kísérletet indított. A rangsorolt változat átlagos és teljes időben minden profilon kedvezőbb, de a P95 kiesés és veszteség alatt rosszabb. A fix kontroll a lassú vezető és 60 tickes timeout miatt stabil helyzetben is 72 átvételt produkált; ezért a javulás nem általános előny egy optimalizált fix vagy eleve leggyorsabb vezetőhöz képest. A szolgálati próba 4 slotonként történik, EWMA 0,6/0,4; a próbaköltség mindkét karban terhelt. A rangsor nem függ a jövőbeli forgalomtól, de közös szimulátorban képződik, nem decentralizált mérési/vezetőválasztási protokoll. További TUNE: eleve gyors fix kontroll, adaptív timeout és elérhetőség, terhelési ablak, hiszterézis, helyettesítési költség, p95/p99 és teljes M1 hálózati erőforrás. A H3–H5 integráció továbbra is nyitott; jelen célzott modell nem bizonyít teljes hálózati hibatűrést.

English: all 24 focused ranked cases and exact repeats passed with identical paired financial state. Ranking improved mean and total modeled time across profiles versus the deliberately slow fixed leader, but worsened P95 under outage/loss. Stable profile selected the fastest node exclusively; after the load shift it selected the new fastest node. Equal voter weights, timeout-only backups. Add a fastest-fixed control, calibrate adaptive timeout/availability, ranking windows and hysteresis later; integrate durable election/replica logic into M1 before claiming system-level recovery. No final election parameter adopted.


## H1/H2 teljes mátrix / Verified full matrix

[Actions 48656782425](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48656782425), [9 naplósor](recovery_full_summary.jsonl). Mindhárom profil mindhárom karja lezárult a kibővített kereten belül, 38 880 ismételt kérelem, azonos párosított pénzügyi végállapot. H2: 168 528 tartós adatüzenet mind nyugtázva; 2263 első adat/nyugtavesztés, 123 offline kézbesítés, 2395 retry, 11346 sikeres tranzakció. A három H0/H1/H2 rendszerfizetési P95 local75 7070/9480/12820 ms, hotspot 21780/24420/29070 ms, corridor 27690/29700/38840 ms. A régi időhatárnál corridor 289/527/1201 függő kérelem. A nyugtázás és retry jelentős többletforgalom; H2 corridor 64,16 hop kB/kérelem vs H0 48,39. Nem teljes node-kiesés, a H3–H5 integráció és crash-atomicitás BLOCKER változatlan. A projektgazda visszaállította a párhuzamos R2/DAG-2 integrációt: a következő kapu közös kétadapteres regresszió, az eredeti eredmények megőrzésével.

English: all nine full H0–H2 cases completed within the extended diagnostic window, same paired financial state; H2 acknowledged all 168,528 durable messages despite 2,263 injected first message/receipt losses, 123 offline deliveries and 2,395 retries. Tail latency and traffic worsen; full recovery remains open. Parallel ledger integration restored by owner.
