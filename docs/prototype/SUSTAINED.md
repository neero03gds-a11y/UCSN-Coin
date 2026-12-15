# S02.4 · Tartós párhuzamos terhelés

2026. december 15. · [English](#english) · [Sprint](SPRINTS.md#s02-4) · [Q06–Q10](QUESTIONS.md#q06) · [Kód](../../experiments/system_address/sustained.py) · [Összesített eredmények](../../experiments/system_address/sustained/summary.json)

**A kilenc futás mindegyikében ugyanaz a 480 fizetés teljesült, és ugyanaz a 240 kérelem kapott elutasítást.** A három prototípuson a szakaszos kontroll, a párhuzamos ütemezés és a kieséses párhuzamos futás sorrendje, kötegenkénti gazdasági eredménye, végállapota és egyenlegei egyeztek. Minden kérelem lezárult. A jóváírások azonosítóját, összegét és címzettjét mindhárom tárolón visszaellenőriztük.

**A párhuzamos ütemezés hatása.** A szakaszos futáshoz képest az R2-P9 v1 és a DAG-2 6,80%-kal, az R2-P9 v2 11,21%-kal kevesebb időrést használt. Az utolsó érkezéskor a v1 és a DAG-2 már 333 kérelmet lezárt a szakaszos 309 helyett, a v2 pedig 657-et az 576 helyett. A szakaszos kontrollban is érkezhetnek új kérelmek a tárolókba. Az eltérés a következő köteg sorrendképzésének kezdetében van.

## Bemenet és döntési szabály

- Azonos öt teszttárca, 240 háromelemű fizetési köteg, egy üres kör a kilencedik helyen. Az üres körben nincs blokk és jutalom. A teszt minden hálózathoz a saját geneziséhez kötött aláírást használ.
- A 3. tárca 100 000 atom egyenleggel indul. Minden második kötegben két különböző címzettnek küldene 80 000–80 000 atomot, utalásonként 400 atom jutalékkal. A tanúsított sorrend első utalása után 19 600 atom marad. A második elutasítást kap. A következő köteg 80 400 atomot utal vissza a tárcának. Így a 120 versenyhelyzet egymásra épül. A további 120 elutasítás szándékosan túl nagy kérelmekből származik.
- Az első 24 kérelem 60 időrésenként érkezik. A szünet után a 12 000–12 003. időrésben időrésenként 24, majd a 12 004. időréstől 102 időrésenként további 600 kérelem érkezik. Az utolsó érkezés a 73 102. időrésben van. A beérkezési időpontokat a terhelés nem tolja el.
- Futásonként 720 névjegylekérdezés, 8 aláírt profilfrissítés, 8 adat- és 8 bizalmi szavazat, valamint 80 szimulált fizetési kérelem és a rájuk érkező nyugták terhelik a hálózatot. A szimulált kérelmekhez nem tartozik pénzmozgás vagy tárcabeli jóváhagyási folyamat. A profilválasz az adott blokkolvasó helyi állapotából jön.
- A [történeti C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) saját adatsora, 1024 tárcája, korábbi díjai és 649/71 eredménye változatlan. Az S02.4 új, célzott terhelés. A közvetlen összevetés alapja az ugyanitt futtatott `staged` sor.

## Idő és torlódás / Timing and congestion

A mód nevére kattintva elérhető mind a 720 kérelem idővonala. A beérkezési szakasz mindegyik futásban 73 102 szimulációs időrés. A harmadik oszlop az addig lezárt kérelmek száma. A csúcs az egyszerre már feladott, még le nem könyvelt kérelmek legmagasabb száma. Az ürítés az utolsó beérkezéstől az utolsó könyvelésig tart. A késleltetés a feladástól a végleges könyvelésig tart, elutasítás esetén is. A percentilisekhez a rendezett minta felfelé kerekített rangját használjuk. Az átvitel a teljes futás alatt lezárt kérelmek száma ezer időrésre vetítve.

Mode links open per-request traces. All runs share a 73,102-tick arrival span. The table shows requests posted by the final arrival, peak outstanding requests, tail drain, total ticks, offer-to-posting latency at nearest-rank percentiles and terminal outcomes per 1,000 ticks including rejections.

| Rendszer / Variant | Mód / Mode | Lezárt / Posted | Csúcs / Peak | Ürítés / Drain | Összes / Total | p50 / p95 / p99 | /1000 |
|---|---|---:|---:|---:|---:|---|---:|
| R2-P9 v1 | [staged](../../experiments/system_address/sustained/r2_v1-staged.csv) | 309 | 411 | 86548 | 159650 | 47421 / 82833 / 85998 | 4.5099 |
| R2-P9 v1 | [overlap](../../experiments/system_address/sustained/r2_v1-overlap.csv) | 333 | 389 | 75694 | 148796 | 42138 / 72616 / 75323 | 4.8388 |
| R2-P9 v1 | [outage](../../experiments/system_address/sustained/r2_v1-outage.csv) | 330 | 392 | 76333 | 149435 | 42780 / 73255 / 75962 | 4.8181 |
| R2-P9 v2 | [staged](../../experiments/system_address/sustained/r2_v2-staged.csv) | 576 | 146 | 15683 | 88785 | 12946 / 15539 / 15770 | 8.1095 |
| R2-P9 v2 | [overlap](../../experiments/system_address/sustained/r2_v2-overlap.csv) | 657 | 101 | 5732 | 78834 | 7528 / 9377 / 9566 | 9.1331 |
| R2-P9 v2 | [outage](../../experiments/system_address/sustained/r2_v2-outage.csv) | 654 | 101 | 6197 | 79299 | 7955 / 9647 / 9857 | 9.0796 |
| DAG-2 | [staged](../../experiments/system_address/sustained/dag2-staged.csv) | 309 | 411 | 86548 | 159650 | 47421 / 82833 / 85998 | 4.5099 |
| DAG-2 | [overlap](../../experiments/system_address/sustained/dag2-overlap.csv) | 333 | 389 | 75694 | 148796 | 42138 / 72616 / 75323 | 4.8388 |
| DAG-2 | [outage](../../experiments/system_address/sustained/dag2-outage.csv) | 330 | 392 | 76333 | 149435 | 42780 / 73255 / 75962 | 4.8181 |

### Mi változott az ütemezéstől?

A gyorsulást ugyanazon változat szakaszos kontrolljához mérjük. A kiesés többlete a hibamentes párhuzamos futáshoz képest számított különbség. A v2 húsz további irányított rendszerkapcsolatot használ. A változatok közti eltérésből nem következik azonos kapacitás melletti rangsor.

| Változat / Variant | Megtakarított időrések / Saved ticks | Időcsökkenés / Reduction | Kiesési többlet / Outage overhead |
|---|---:|---:|---:|
| R2-P9 v1 | 10854 | 6.80% | 639 |
| R2-P9 v2 | 9951 | 11.21% | 465 |
| DAG-2 | 10854 | 6.80% | 639 |

### Mikor fedték egymást a műveletek?

A második táblázat hivatkozásai a kötegenkénti naplót nyitják meg. A befogadás oszlopa azt számolja, hányszor került a következő köteg a helyi függő sorokba az előző pénzügyi szakasza közben. A szavazás ütemezése a helyi blokkellenőrzés és a három aláírt időminta beérkezése utáni pillanat. A következő oszlop szigorúbb feltételt vizsgál. Megvolt-e már az első mentett sorrendi tanúsítvány az előző blokk utolsó átvétele előtt? Az új pénzügyi végrehajtás minden esetben megvárta az előző könyvelést.

Epoch traces distinguish overlapping admission, scheduling the next vote during dissemination and actually saving its first order certificate before dissemination ends. Frame peak covers all edge queues together. Edge wait is the longest single queued hop. Retries count deferred copies sent to a returning participant.

| Rendszer / Variant | Mód / Mode | Befogadás / Admission | Ütemezés / Scheduled | Tanúsítvány / Certified | Keretcsúcs / Frames | Max. várakozás / Wait | Pótlás / Retried |
|---|---|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | [staged](../../experiments/system_address/sustained/r2_v1-staged-epochs.csv) | 0 | 0 | 0 | 205 | 34 | 0 |
| R2-P9 v1 | [overlap](../../experiments/system_address/sustained/r2_v1-overlap-epochs.csv) | 237 | 230 | 0 | 200 | 38 | 0 |
| R2-P9 v1 | [outage](../../experiments/system_address/sustained/r2_v1-outage-epochs.csv) | 231 | 224 | 0 | 197 | 39 | 14 |
| R2-P9 v2 | [staged](../../experiments/system_address/sustained/r2_v2-staged-epochs.csv) | 0 | 0 | 0 | 203 | 34 | 0 |
| R2-P9 v2 | [overlap](../../experiments/system_address/sustained/r2_v2-overlap-epochs.csv) | 237 | 230 | 109 | 192 | 38 | 0 |
| R2-P9 v2 | [outage](../../experiments/system_address/sustained/r2_v2-outage-epochs.csv) | 231 | 224 | 113 | 203 | 38 | 6 |
| DAG-2 | [staged](../../experiments/system_address/sustained/dag2-staged-epochs.csv) | 0 | 0 | 0 | 205 | 34 | 0 |
| DAG-2 | [overlap](../../experiments/system_address/sustained/dag2-overlap-epochs.csv) | 237 | 230 | 0 | 200 | 38 | 0 |
| DAG-2 | [outage](../../experiments/system_address/sustained/dag2-outage-epochs.csv) | 231 | 224 | 0 | 197 | 39 | 14 |

**Mit jelent a különbség?** A hibamentes párhuzamos próbában mindhárom változaton 230 alkalommal került sorra a következő szavazás ütemezése még a blokk teljes terjedése előtt. A v2-nél ebből 109 esetben az első tanúsítvány is elkészült addigra. A v1-nél és a DAG-2-nél az első tanúsítvány mindig később érkezett. A v1 és a DAG-2 azonos időeredménye erre a terhelésre érvényes.

## Helyreállítás és ellenőrzés

- A [közös futtató](../../simulations/computational/system_lab/run.py) választható mérési osztályt fogad. A rendes futás továbbra is az eredeti osztályokat használja. A külön próba minden replikán saját SQLite-sorba menti a beérkezett aláírt példányokat. A lezárt sorrendi tanúsítvány és szavazási előzmény egyetlen helyi tranzakcióban kerül az archívumba. A lezárt azonosítók a duplikációszűréshez megmaradnak. A végén a program újranyitja mindhárom sorrendi tárolót és ellenőrzi a teljes tanúsítványláncot.
- Az `outage` mód a meglévő [értesítési próbát](../../experiments/hold_notice/INTEGRATED.md) használja. A kezdeti átviteli szünet, az 1., 2. és 5. köteg egy-egy pénzügyi szereplőjének kiesése, a 2. köteg megszakított naplóírása és a 3. köteg foglalása utáni értesítőleállás mellett is megmaradt mind a 480 igazolt foglalási értesítés. A 15., 41. és 81. kötegnél a [korábbi szakadáskezelés](PARTITION_SETTLEMENT.md) választja le sorban a 0., 1. és 2. sorrendi és pénzügyi végpontot. Mindegyik alkalommal hét tanúsított lépés pótlása és hét ismételt kézbesítés történt. A kiesés alatt érkező későbbi kérelmek hiányzó példányait az eredeti aláírással küldjük újra.
- A kérelmenkénti CSV-ben a `stored0–2` a helyi tartós mentés, az `admit` a sorrendképző sorba helyezés, a `vote` a szavazás ütemezése, az `order` mindhárom sorrendi példány megléte. A `hold`, `debit`, `credit` és `reject` az első észlelt tanúsított műveletek időpontja. A `posted` a végleges könyvelés. A kötegnaplóban a `start` a teljes csoport pénzügyi szakaszának kezdete. Szakadáskor a páros már a `cut` és `reconnect` között elszámol, ezért a jóváírás megelőzheti a harmadik sorrendi példány mentését.
- A 210 közös, 29 célzott és 3 dokumentációs teszt sikerült. A [hét új teszt](../../experiments/system_address/test_sustained.py) a tartós sor ütközéseit, visszagörgetést, ismétlést, az archiválás megszakítását, hibás tanúsítványt, a következő megkezdett kör megőrzését és a mérés bemenetét, illetve percentiliseit ellenőrzi. A 24 rövid gazdasági futás összesítése bájtra egyezik az [S02.1 óta használt referenciával](../../simulations/computational/system_lab/evidence/s021.json).

**Hatókör.** Egy folyamatban szimulált hálózat, előre ismert köteghatárok, tesztkulcsok, működő útválasztók, ép tárolók. A várakozási sor mérete nincs korlátozva. A szimulátor a szakadás végét jelzi. Az időrések nem fizikai másodpercek. A helyi tároló újranyitását ellenőriztük. A teljes új ütemező folyamatleállás utáni önálló folytatása, a több egymást követő kötegen át fennmaradó szakadás és a végleges tárolóvesztés még nyitott. A következő mérés a korlátozott sor és az újraküldés kölcsönhatása.

<a id="english"></a>
## English

The nine runs use one workload with five test wallets, 240 paid batches and one empty epoch. The first 24 payments are spaced by 60 ticks. After a gap, 96 arrive over four ticks. The remaining 600 arrive every 102 ticks. Each run also sends 720 profile queries, eight signed profile updates, 16 votes and 80 explicitly simulated payment requests with receipts. The latter do not authorize any financial operation. Historical C6 uses different accounts, inputs and fees. The staged rows here provide the matched controls.

Concurrent scheduling reduced total ticks by 6.80% on R2-P9 v1 and DAG-2 and 11.21% on R2-P9 v2 versus their respective staged runs. In 109 of the v2 overlap cases the first order certificate was already saved before the preceding block finished propagating. This happened zero times in v1 and DAG-2.

All schedules and variants agreed on the same 480 credits, 240 rejections, certified order, economic events and balances. Of 120 pairs competing for the same funds, only the first in certified order succeeded each time. All queues drained. In outage runs the existing notifier failure and recovery controls were combined with isolation of members 0, 1 and 2 at epochs 15, 41 and 81 respectively. Each return applied seven certified commands and repeated all seven without changing the wallets. Later arrivals were retried with their original signatures. Checkpoints waited for reconnection.

This single-process experiment uses known batch boundaries, intact stores, fixture keys and controlled endpoint isolation. The separate v2 links add capacity. The tables measure simulated time. They do not predict hardware throughput or select a winner at equal resources. The runner reopens and verifies all three order archives. Full scheduler crash recovery, sustained disconnection across multiple batches and permanent storage loss remain open. The next measurement concerns bounded queues and retries.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/4c10ead20c5fc52c0713e8cdb9849e802ef3c98a) · Python 3.12.16 · NetworkX 3.4.2

Új kimeneti könyvtárral, a dokumentumot tartalmazó verzió gyökeréből. From this revision's root, with a new output directory.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/sustained.py s024-run --workers 3
cmp experiments/system_address/sustained/summary.json s024-run/summary.json
for file in experiments/system_address/sustained/*.csv; do cmp "$file" "s024-run/$(basename "$file")"; done
python -B -m unittest discover -s experiments/system_address -v
python -B ucsn.py suite --out s024-control
```
