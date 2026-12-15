# S02 · Mi történik, ha megtelik a fogadó sora?

2026. december 15. · [English](#english) · [Sprint](SPRINTS.md#s02) · [Kód / Code](../../experiments/system_address/bounded.py) · [Adatok / Data](../../experiments/system_address/bounded/summary.json) · [Kontroll / Control](SUSTAINED.md)

**A fogadónkénti 12 hely elegendő volt a teljes tesztsor feldolgozásához.** A három prototípuson, folyamatos üzemben és kiesések mellett is ugyanaz a 480 fizetés teljesült, és ugyanaz a 240 kérelem kapott elutasítást a foglalás előtt. Minden futásban 120 versengő párból a tanúsított sorrend első tagja teljesült. A pénzügyi eredmény, az egyenlegek és a sorrend egyeztek a korlátlan befogadású kontrollal.

A korlát ára a küldőoldali tárolás és az újraküldés ideje. Futásonként 688–696 különböző kérés legalább egy példánya várt újraküldésre. A küldő egyszerre legfeljebb 1 164 nyugtázatlan példányt őrzött a három célponthoz együtt. Az újraküldésekkel, nyugtákkal és hibapróbákkal együtt a futási idő 2,01–4,79%-kal nőtt a megfelelő kontrollhoz képest. Az S02 laborfeltételei teljesültek. Az önálló kliensek méretezése és a tartós adatvesztés továbbra is nyitott.

## Mit változtattunk?

- A [terhelés és az időzítés](../../experiments/system_address/sustained.py) azonos az S02.4-ével. Öt tárca, 64 hálózati végpont, 240 háromelemű fizetési köteg, egy üres kör, 720 névjegylekérdezés, 24 aláírt rendszerüzenet, 80 szimulált kérelem és a rájuk érkező nyugták. A 24 ritka érkezést szünet, négy időrés alatt 96 kérelem, majd 600 egyenletes érkezés követi.
- A 12 hely négy fizetési kötegnek felel meg. Ezt a próbához választottuk. A rögzített bemeneti sorrendben a következő 12 még le nem könyvelt kérésnek tartjuk fenn a helyet. Így egy késve érkező korábbi kérést a későbbiek nem szoríthatnak ki. A pénzügyi sorrendet továbbra is a replikák igazolják.
- A kliens az eredeti aláírt példányokat célpontonként SQLite-ban rögzíti. A fogadó a helyi tárolás után küld nyugtát, halasztáskor pedig foglaltságot jelez. Mindkét válasz USER forgalom. Könyveléskor a labor ütemezője előrelépteti az ablakot. Csak az újonnan sorra kerülő halasztott példányokat és a már könyvelt, nyugtázatlan eredetiket küldi újra. A tárolási nyugta nem engedélyez fizetést.
- Mindkét módban elvész az első kérés egyik tárolási nyugtája. A könyvelés utáni újraküldés ugyanahhoz az azonosítóhoz új nyugtát kap. A második kérés egyetlen példányához szándékosan több keretre bontott tesztborítékot adunk. Egy töredék kiesik. A fogadó 32 időrés után eldobja a hiányos példányt, a késői töredék már nem éleszti fel. A kliens az eredeti aláírással újraküldi a teljes példányt. A 32 időrés kizárólag erre a próbára vonatkozik. A pénzügyi kötelezettség nem jár le.
- Az `outage` mód a fentieken túl megtartja az S02.4 értesítési és helyreállítási hibáit. A 15., 41. és 81. körben más-más replika esik ki. A visszatérő tagok összesen 21 pénzügyi műveletet vesznek át, majd 21 ismétlést ellenőriznek. A következő pénzügyi szakasz megvárja az előző könyvelést.

## Idő és átvitel / Timing and throughput

A hivatkozások a kérelmek naplóit nyitják meg. Az érkezési időszak 73 102 szimulációs időrés. A lezárt oszlop az addig lekönyvelt kéréseket számolja, az ürítés az ezután szükséges idő. A többlet az azonos változat és üzemmód [S02.4 eredményéhez](../../experiments/system_address/sustained/summary.json) viszonyított különbség. Tartalmazza a válaszok és a két hibapróba költségét is. A késleltetés a feladástól a könyvelésig tart. Az átvitelnél az elutasított kérelmek is lezártak.

Links open per-request logs. Posted counts completions by tick 73,102. Drain measures remaining ticks. Extra ticks include replies and both fault probes relative to the same S02.4 mode and variant. Latencies use nearest ranks from offer to posting. Throughput includes rejections.

| Futás / Run | Lezárt / Posted | Ürítés / Drain | Összes / Total | Többlet / Extra | p50 / p95 / p99 | /1000 |
|---|---:|---:|---:|---:|---|---:|
| R2-P9 v1 · [overlap](../../experiments/system_address/bounded/r2_v1-overlap.csv) | 324 | 78691 | 151793 | 2997 | 43798 / 75514 / 78320 | 4.7433 |
| R2-P9 v2 · [overlap](../../experiments/system_address/bounded/r2_v2-overlap.csv) | 621 | 9506 | 82608 | 3774 | 10002 / 10210 / 10297 | 8.7159 |
| DAG-2 · [overlap](../../experiments/system_address/bounded/dag2-overlap.csv) | 324 | 78691 | 151793 | 2997 | 43798 / 75514 / 78320 | 4.7433 |
| R2-P9 v1 · [outage](../../experiments/system_address/bounded/r2_v1-outage.csv) | 321 | 79456 | 152558 | 3123 | 44524 / 76279 / 79085 | 4.7195 |
| R2-P9 v2 · [outage](../../experiments/system_address/bounded/r2_v2-outage.csv) | 618 | 9794 | 82896 | 3597 | 10380 / 10616 / 10641 | 8.6856 |
| DAG-2 · [outage](../../experiments/system_address/bounded/dag2-outage.csv) | 321 | 79456 | 152558 | 3123 | 44524 / 76279 / 79085 | 4.7195 |

## Várakozás és átfedés / Queues and concurrency

A körnaplókban a következő köteg befogadása az előző elszámolása közben történhet. Az utolsó két oszlop azt számolja, hányszor indult el a következő szavazás ütemezése, illetve készült el az első helyi tanúsítvány az előző blokk terjesztésének vége előtt. A foglaltsági válaszok mindegyikét egyetlen újraküldés követte. A küldő csúcsértéke példányokat számol, a függő oszlop különböző kérelmeket.

Links open epoch logs. Deferred counts distinct requests. BUSY counts copies, each retried once. Sender peak counts outstanding copies. Pending counts peak distinct unposted requests. The last three columns count admissions during settlement, votes scheduled and first certificates stored during prior publication.

| Futás / Run | Halasztott / Deferred | BUSY | Küldő / Sender | Függő / Pending | Befogadás / Admission | Szavazás / Vote | Igazolás / Cert |
|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 · [overlap](../../experiments/system_address/bounded/r2_v1-overlap-epochs.csv) | 694 | 2082 | 1152 | 396 | 237 | 230 | 0 |
| R2-P9 v2 · [overlap](../../experiments/system_address/bounded/r2_v2-overlap-epochs.csv) | 688 | 2064 | 291 | 102 | 237 | 230 | 111 |
| DAG-2 · [overlap](../../experiments/system_address/bounded/dag2-overlap-epochs.csv) | 694 | 2082 | 1152 | 396 | 237 | 230 | 0 |
| R2-P9 v1 · [outage](../../experiments/system_address/bounded/r2_v1-outage-epochs.csv) | 696 | 2088 | 1164 | 400 | 231 | 224 | 0 |
| R2-P9 v2 · [outage](../../experiments/system_address/bounded/r2_v2-outage-epochs.csv) | 692 | 2076 | 291 | 105 | 231 | 224 | 105 |
| DAG-2 · [outage](../../experiments/system_address/bounded/dag2-outage-epochs.csv) | 696 | 2088 | 1164 | 400 | 231 | 224 | 0 |

## Hálózat / Network

A három osztály oszlopai a továbbított kereteket ugrásonként számolják. Az utolsó oszlop az egy élen mért leghosszabb várakozás. A portonkénti 4 és élenkénti 2 keretes időréskorlát megmaradt. A v2 húsz további irányított kapcsolatot használ. Azonos összkapacitást az S03 vizsgál.

Each class counts frame hops. Extra bytes are summed across hops against the matched control. Peak frames are queued across edges. Maximum wait covers one edge. The port and edge limits remained four and two frames per tick. The v2 topology has twenty extra directed links.

| Futás / Run | USER | SYSTEM | BLOCK | Többletbájt / Extra bytes | Keretcsúcs / Peak frames | Várakozás / Max wait |
|---|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 overlap | 63063 | 933552 | 258048 | 3906921 | 192 | 39 |
| R2-P9 v2 overlap | 62953 | 350082 | 258048 | 3878923 | 194 | 38 |
| DAG-2 overlap | 63063 | 933552 | 258048 | 3901881 | 192 | 39 |
| R2-P9 v1 outage | 63253 | 922208 | 258048 | 3914235 | 192 | 38 |
| R2-P9 v2 outage | 63169 | 345804 | 258048 | 3892443 | 203 | 37 |
| DAG-2 outage | 63253 | 922208 | 258048 | 3916251 | 192 | 38 |

## English

The laboratory criteria for S02 passed. All six runs produced the same 480 credits, 240 pre-hold rejections, ordering, balances and financial results as the matched S02.4 controls. The first certified request in each of 120 competing pairs won. A gap and a 96-request burst over four ticks interrupt steady traffic. The same 720 profile reads, 24 signed system updates and 80 simulated requests with replies share the network.

Each replica reserves twelve pending places for the next four fixed batches. This prevents a late earlier request from being displaced. SQLite retains signed originals by destination until storage acknowledgement. Busy and storage replies consume USER traffic. Posting advances the simulated client's window. One storage ACK is lost and the already posted copy is retried. One padded test envelope loses a fragment, expires after 32 ticks and rejects a late piece. A fresh attempt delivers the same signed original. The expiry applies only to that envelope. Outage runs also repeat notifier loss and three separate isolations, repairing 21 operations and replaying them without extra postings.

All pending queues emptied. The client retained up to 1,164 unacknowledged copies across destinations. Total ticks increased 2.01–4.79% versus matched controls, including replies, retries and fault probes. These single-process trials assume known batch membership, a posting signal from the scheduler, test keys and intact stores. Client storage, archives and network queues have no hard cap here. The results leave independent client flow control, permanent storage loss and longer partitions open. S03 will compare equal resource budgets.

## Ellenőrzés / Verification

A szimuláció előre ismeri a kötegek tagságát. A kliens a labor ütemezőjéből értesül a könyvelésről. A korlát csak a fogadók függő kérelmeire érvényes. A kliens, az előzményadatok és az átviteli sorok mérete nincs korlátozva. Egyetlen folyamatban, tesztkulcsokkal, ép tartós tárolókkal mértünk. A mért időrésből nem számítunk valós másodpercenkénti teljesítményt.

A `busy_mask` 1, 2 és 4 helyi értékű bitje a 0., 1. és 2. replika halasztását jelzi. Az `attemptsN` a hálózatra küldött példányok száma, az `ackN` a tárolási nyugta beérkezése. A leválasztott végpontra váró példány csak tényleges feladáskor számít küldésnek. A [teszt](../../experiments/system_address/test_bounded.py) összeveti a 4320 naplóbejegyzést a kontrollal. A [sorrendi próba](../../experiments/system_address/test_sustained.py) a második döntés után ellenőrzi az első tanúsítvány és egy átírt körszámú példány hatástalanságát.

Bits 1, 2 and 4 of `busy_mask` identify deferrals by peers 0, 1 and 2. `attemptsN` counts actual sends and `ackN` records the storage acknowledgement tick. Offline copies count only once transmitted. Tests compare all 4,320 rows to controls and replay an earlier certificate and a relabelled copy after the second order.

[Forrás / Source](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d6cea666935370eb5569d47e13b8bc72c05e317d) · Python 3.12.16 · NetworkX 3.4.2 · 210 + 38 + 3 teszt / tests · 24 gazdasági kontroll / economic controls

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/bounded.py bounded-run --workers 3
cmp experiments/system_address/bounded/summary.json bounded-run/summary.json
for file in experiments/system_address/bounded/*.csv; do cmp "$file" "bounded-run/$(basename "$file")"; done
python -B -m unittest discover -s experiments/system_address -v
python -B -m unittest discover -s docs/prototype -v
python -B ucsn.py suite --out bounded-control
cmp simulations/computational/system_lab/evidence/s021.json bounded-control/summary.json
```
