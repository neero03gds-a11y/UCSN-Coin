# S02 · Szavazás blokkterjesztés közben / Voting during block dissemination

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q06](QUESTIONS.md#q06) · [Q10](QUESTIONS.md#q10) · [Q62](QUESTIONS.md#q62) · [Előzmény / Baseline](PAYMENT_OVERLAP.md) · [Kód / Driver](../../experiments/system_address/publication_overlap.py) · [Adatok / Results](../../experiments/system_address/publication_overlap.json) · [Tesztek / Tests](../../experiments/system_address/test_publication_overlap.py)

## Eredmény

Mind a kilenc párhuzamos próbában a harmadik blokk terjesztése alatt indult el a negyedik köteg sorrendjéről szóló szavazás. Sűrű névjegyforgalomnál mindhárom replika már a terjesztés befejezése előtt eltárolta a sorrendet. Üres és egyenletes olvasási terhelés mellett a szavazás befejezése átnyúlt a blokk terjesztése utáni időszakra. A negyedik köteg pénzügyi végrehajtása minden esetben megvárta az előző köteg könyvelését.

Az alapfuttató továbbra is szakaszos. A [közös hálózati modulban](../../simulations/computational/system_lab/network.py) külön hívható egy replika aláírt időadatának küldése és szavazásának ütemezése. A futtató feltételhez kötött megállás után ugyanazokból a sorokból dolgozik tovább. A kísérlet csak a kijelölt olvasó független lekérdezéseit és blokkpótlását engedi a fizetési szakaszok között tovább futni. A pénzügyi üzenetek, függő értesítések és ütemezett replikaműveletek ellenőrzése megmarad.

## Három ütemezés / Three schedules

| Mód / Mode | Működés | Behavior |
|---|---|---|
| `control` | Az előző mérés `local_chain` módja. A szakaszok között minden sor kiürül. | Reproduce the previous local settlement schedule with full drains between stages. |
| `publish` | A fizetési munka befejeztével indulhat a terjesztés. Az olvasó tovább dolgozik. Az új időegyeztetés és szavazás a könyvelés után indul. | Let reader traffic continue across stages. Start clock exchange and voting after posting. |
| `overlap` | Ugyanez, de a helyileg elfogadott blokk után a replika elküldi az időadatát. Három hiteles időadat és a helyi függő sor ellenőrzése után szavazhat. | Each replica sends its clock sample after local acceptance. Voting requires all three signed samples and matching local pending requests. |

## 720 névjegylekérés az első 240 időrésben / Burst of 720 queries in 240 ticks

A nulla a harmadik köteg első igazolt foglalása. A harmadik blokk oszlopa az első és utolsó helyi elfogadás időpontját mutatja. A szavazás első időpontja a legelső sorrendi kérelem ütemezése, az utolsó a harmadik replika tartós igazolása. A két utolsó oszlop a negyedik köteg elszámolásának kezdetét és a negyedik blokk ellenőrzött közzétételének végét mutatja. Minden adat szimulációs időrés.

| Változat / Variant | Mód / Mode | 3. blokk / Block 3 | Szavazás / Vote | Elszámolás / Settlement 4 | 4. blokk / Block 4 |
|---|---|---:|---:|---:|---:|
| R2-P9 v1 | control | 789–835 | 864–934 | 952 | 1464 |
| R2-P9 v1 | publish | 422–713 | 726–799 | 817 | 1329 |
| R2-P9 v1 | overlap | 422–713 | 443–515 | 713 | 1225 |
| R2-P9 v2 | control | 766–812 | 834–871 | 884 | 1145 |
| R2-P9 v2 | publish | 219–659 | 665–702 | 715 | 984 |
| R2-P9 v2 | overlap | 219–659 | 233–275 | 659 | 973 |
| DAG-2 | control | 789–835 | 864–934 | 952 | 1464 |
| DAG-2 | publish | 422–713 | 726–799 | 817 | 1329 |
| DAG-2 | overlap | 422–713 | 443–515 | 713 | 1225 |

A v1-en és a DAG-2-n a korábbi közzététel és az olvasói várakozás feloldása 135 időrést nyert a negyedik blokkig. A párhuzamos szavazás további 104-et. A v2-n ugyanez 161 és 11 időrés. A v2-n a szavazás 275-nél már kész, de a terjesztés csak 659-nél ér véget. A korábbi indítás miatt a terjesztés tovább tart, bár hamarabb véget ér. A v2 húsz további irányított élt használ, így a módokat változaton belül hasonlítjuk össze.

A névjegylekérések P95 ideje a sűrű terhelésnél 495-ről 505-re, a P99 500-ról 510-re nőtt már a `publish` módban. A további átfedés ezeket az értékeket nem növelte. Az olvasó két kihagyott blokkjának pótlása azonos ideig tartott mindhárom módban. A v1-en és a DAG-2-n 400, a v2-n 455 időrésig. Egyenletes terhelésnél három időrésenként egy lekérdezést indítottunk, a P95 mindvégig 3 időrés volt. Az összes lekérdezés pontosan egy választ kapott.

## Ellenőrzések és korlátok

- Három prototípus × három terhelés × három ütemezés. A 27 futásban azonos sorrend, gazdasági állapot és egyenlegek mellett 12 kérésből nyolc teljesült és négyet elutasított a rendszer. A kilenc kontroll korábbi eseményideje is egyezett. Az első összevetésben a memóriabeli egész tranzakcióazonosítókat a JSON szöveges kulcsaival hasonlítottuk össze. A kulcsokat egységesítettük és megismételtük a teljes mérést.
- A helyi ellenőrzés a rögzített negyedik köteg kérelmeit és díjait számolja újra. A tesztben a címek és a díjszabály előre ismertek. Könyvelés után a teljes gazdasági motor ismét ellenőrzi a bemenetet. A következő sorrend igazolása önmagában nem keletkeztet foglalást. Mindhárom replikán visszaolvassuk az előző köteg végleges jóváírásait a hozzájuk tartozó sorrendazonosítóval.
- A négy célzott teszt ellenőrzi a sorok folytatását, az időadatok hiányát és ismétlődését, a hibás vagy elavult időüzeneteket, valamint a megszakított könyvelést. Mindhárom változaton a harmadik köteg első naplóírása közben kivételt váltottunk ki. A naplókban két bejegyzés maradt, a negyedik pénzügyi ablak nem nyílt meg. Az összes sorrendi adatbázisban már a negyedik köteg volt igazolva.
- Az S01 visszajátszását ép tartós adatokkal, új naplókba futtattuk. A fizetési kérelmek újbóli aláírását a teszt megtiltotta. Az eredmény egyezett a kontrollal, replikánként nyolc végleges jóváírással. A szimulált írási hiba után ugyanabban a folyamatban újranyitottuk az adatbázisokat. Hirtelen folyamatleállás és részlegesen mentett sorrend esetén külön próba szükséges.
- A közös tesztsor 197 tesztje sikerült. A 24 normál és kieséses futás összes összehasonlított mezője egyezett a [rögzített kontrollal](../../simulations/computational/system_lab/evidence/comparison.json). Ezek az alapütemezést vizsgálták.

**Következő mérés.** Szakítsuk meg a szavazást az első, majd a második tartós igazolás után. Ellenőrizzük, hogy a hiányos állapot felismerhető-e, és az eredeti kérelmek biztonságosan folytathatók-e. A teljes 720 fizetéses S02, a hálózati szakadás, a változó díjak, az ütköző, üres és teljesen elutasított kötegek vizsgálata továbbra is nyitott.

## English

The nine overlap trials all started voting before every peer had accepted block three. Only burst traffic left enough time to finish all three order certificates during dissemination. Settlement always waited for the previous journal posting. The shared runner still drains queues by default. The experiment reuses the clock exchange and local vote scheduling, allowing independent reader work to continue. Signed samples bind to the previous order. Each node checks its local pending set and fees for the fixed fixture. The economic engine checks the requests again after posting.

Times are simulation ticks since the first certified hold in batch three. The table shows first and last block acceptance, first order request through last durable certificate, start of the next settlement and completion of block four publication. The two changes saved 135 then 104 ticks on v1 and DAG-2, and 161 then 11 ticks on v2. Earlier dissemination took longer under contention but finished sooner. Compare within each variant because v2 has 20 extra directed links. Burst query P95 rose from 495 to 505 and P99 from 500 to 510 with earlier publication. Overlapping votes added no further increase in these percentiles. Steady traffic offered one query every third tick with P95 of 3. The quiet control had no queries.

All 27 runs matched on order, economic state, balances and counts of eight successful payments and four rejections. All nine controls reproduced the prior timeline after normalizing JSON transaction keys and rerunning the matrix. The trace records local block acceptance, voting, persisted certificates, outstanding profile requests, journal completion and financial execution. Checkpoint hashes can differ with block timing.

Four focused tests covered queue continuation, distinct clock samples, stale or invalid messages and interrupted posting. On each variant a simulated exception during the first journal write for batch three left all journals at height two. All three order databases already held the fourth certificate. No fourth financial window opened. Reopening intact state in the same process and replaying into fresh journals without signing requests again reproduced the financial control with eight final credits per replica. All 197 shared tests passed. All comparison fields from 24 runs with and without faults matched the default schedule reference.

Next, interrupt voting after one and two persisted certificates. Process loss, partitions, changing fees, conflicting or empty batches, all-rejected batches and sustained 720-payment testing remain open.

## Megismétlés / Reproduction

[Kiindulás / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/99b02eb4355eb6dcc973cef4c49af327d3d0c0f7) · Python 3.12 · NetworkX 3.4.2

A dokumentumot tartalmazó verzió gyökeréből, új kimeneti útvonalakkal futtasd. Use fresh output paths at the revision containing this document.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/publication_overlap.py publication-run.json
cmp experiments/system_address/publication_overlap.json publication-run.json
python -B -m unittest discover -s experiments/system_address -p test_publication_overlap.py -v
python -B ucsn.py suite --out pub-suite
```
