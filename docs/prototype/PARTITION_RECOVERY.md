# S02 · Q10 · Helyreállítás hálózati szakadás után / Recovery across a partition

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q10](QUESTIONS.md#q10) · [Befogadás / Admission](ADMISSION_RECOVERY.md) · [Kód / Code](../../simulations/computational/system_lab/hold_notices.py) · [Futtató / Driver](../../experiments/system_address/partition_recovery.py) · [Adatok / Results](../../experiments/system_address/partition_recovery.json)

## Mikor folytathatja a két elérhető replika?

A két elérhető replika akkor igazolhatja a rögzített köteg sorrendjét, ha együtt megvan az összes eredeti, aláírt kérelem, és a hiányzó példányok átvétele után mindketten a teljes köteget ellenőrizték. Az [L2 szavazási szabálya](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) változatlan. A három tagból két különböző tagnak kell aláírnia az azonos döntést. Az egyedül maradt replika teljes köteggel sem dönthet.

**A sorrend igazolása és az elszámolás külön lépés.** Ebben a próbában a negyedik köteg pénzügyi végrehajtása csak a harmadik replika visszatérése és a három helyi sorrend egyezése után indul. A korábbi köteg igazolt foglalásait már a szakadás előtt végrehajtja a helyreállítás.

### A mérés határa

A teszt a [megszakított befogadás](ADMISSION_RECOVERY.md) ép mentéseiből indul. A negyedik köteghez három fizetési kérelem tartozik, azonosítóik 30, 27 és 33. A futtató a harmadik köteg visszajátszása és a negyedik időegyeztetése után, a függő sorok javítása előtt választ le egy sorrendképző replikát. A kieső tagot minden elrendezésnél végigváltjuk a 0., 1. és 2. replika között.

A teszt a leválasztott végpont olvasását, írását és üzenetfogadását hibával tiltja. A megmaradt két tag csak egymásnak és önmagának kézbesíthet. A teljes tagság, a korábbi sorrend és a díjellenőrzés megmarad. A labor előre ismeri a várt köteget és azt, hogy melyik tag érhető el. A kapcsolat helyreállását a teszt jelzi. A szimuláció a sorrendképző végpontot választja le. Nem modellez fizikai kapcsolatfelismerést, teljes gépkiesést, végleges adatvesztést vagy dinamikusan változó köteget.

### A visszatérés menete

- **Hiányzó eredeti.** Ha egy kérelem egyetlen példánya a leválasztott tagnál maradt, az elérhető páros változatlan sorokkal vár. Visszatérés után a rendes kérelmek továbbítása és a szavazás következik. A teszt minden új tulajdonosi aláírást tilt.
- **Már van döntés.** A meglévő [tanúsítvány-helyreállítás](PARTIAL_ORDER.md) eredetileg minden lemaradt replikától teljes függő sort várt. A szavazás előtt leválasztott tag ezzel nem feltétlenül rendelkezik. Ha még nem indított kört, nincs függő szavazati üzenete, és a helyi kérelmek pontosan egyeznek az igazolt köteg megfelelő elemeivel, a tanúsítványt őrző tagok újraküldik a hiányzó aláírt kérelmeket. A futtató visszaolvassa a teljes sort, ezután engedi a tanúsítvány ismételt kézbesítését. Új szavazásra nincs szükség.
- **Elveszett válaszok a döntés előtt.** A célzott próbában mindkét tag megnyitotta a szavazást, majd az összes válasz elveszett. Az első változat a harmadik tag hiányos sora miatt megállt. A javítás a [korábbi szavazás ellenőrzését](UNFINISHED_ORDER.md) még a pótlás előtt lefuttatja azokon, akik már elkezdték a kört. A megkezdett javaslatot nem lehet átírni. A harmadik tag pótolja a hiányát, majd a két mentett kör folytatódik, és a harmadik tag saját kört indít.

## Mérések / Measurements

A három érték rendre a 0., 1. és 2. replika leválasztását jelenti. Each triplet corresponds to isolating replica 0, 1 and 2, respectively.

| Változat / Variant | Kiindulás / Cut | Korai döntés / Before rejoin | Munka szakadás alatt / Split ticks | Felzárkózás / Rejoin ticks |
|---|---|---:|---|---|
| R2-P9 v1 | split | 0/3 | 0, 0, 0 | 113, 113, 113 |
| R2-P9 v2 | split | 0/3 | 0, 0, 0 | 62, 62, 62 |
| DAG-2 | split | 0/3 | 0, 0, 0 | 113, 113, 113 |
| R2-P9 v1 | pairs | 3/3 | 82, 89, 98 | 50, 44, 51 |
| R2-P9 v2 | pairs | 3/3 | 45, 45, 45 | 24, 22, 24 |
| DAG-2 | pairs | 3/3 | 82, 89, 98 | 50, 44, 51 |
| R2-P9 v1 | covered | 2/3 | 82, 0, 98 | 52, 109, 51 |
| R2-P9 v2 | covered | 2/3 | 45, 0, 47 | 28, 63, 24 |
| DAG-2 | covered | 2/3 | 82, 0, 98 | 52, 109, 51 |

- `split` · Három különböző, egyedi példány. One distinct original per replica.
- `pairs` · Minden replikán két különböző kérelem, az elérhető páros együtt mindig teljes. Two requests per replica, with complete coverage in every pair.
- `covered` · Az első pillanat, amikor együtt minden eredeti megvan. Csak az 1. replikán van meg a 27-es kérelem. First complete union during ordinary delivery. Only replica 1 holds request 27.

A JSON-ban a `pending` a leválasztás előtti helyi kérelmeket, a `missing` az elérhető párból hiányzó azonosítókat mutatja. A `partition_ticks` a leválasztás alatti ténylegesen végrehajtott szimulációs munkát méri. Ha a szükséges eredeti hiányzik, a futtató rögtön várakozást jelez, ezért ez az érték nulla. A `rejoin_ticks` a visszatéréstől a sorrend egyezéséig eltelt időrések száma. A kiesés valós időtartama, az elszámolás és a külön ismételt kézbesítés ezen kívül esik. A `restored_requests` csak a már igazolt döntésből pótolt helyi kérelmeket számolja.

### Ellenőrzések

- **27-ből 15** esetben a páros még a szakadás alatt igazolta a sorrendet. A visszatérő replikák összesen 19 hiányzó helyi példányt kaptak a mentett döntésekből. A többi 12 esetben pontosan egy eredeti kérelem volt elérhetetlen. Visszatérésig nem kezdődött szavazás.
- **Mind a 27** helyreállítás és ismételt visszajátszás egyezett a [megszakítás nélküli futással](PUBLICATION_OVERLAP.md) a sorrend, a gazdasági állapot és az egyenlegek tekintetében. A négy köteg 12 fizetéséből 8 teljesült, 4 elutasítást kapott. Mindhárom replikán ellenőriztük az egyedi jóváírások azonosítóját, címzettjét és összegét. Egy régi kérelem és egy ismételt tanúsítvány a visszatérés után egyik esetben sem módosította a sorrendet.
- **Kilenc újabb leállás.** A `pairs` beállításoknál külön gyermekfolyamatban a két mentett döntés után, visszakapcsolás előtt az `os._exit` hívás megszakította a futást. A következő folyamat ugyanarra a sorrendre és pénzügyi eredményre jutott új szavazás nélkül.
- **11 rövid teszt** sikerült, köztük a [vegyes állapot és újabb üzenetvesztés](../../experiments/system_address/test_partition_recovery.py), valamint a [korábbi három befogadási teszt](../../experiments/system_address/test_admission_recovery.py). A két megkezdett kör és a harmadik hiányos sor esetét mindhárom változaton teszteltük. Érvénytelen javaslattal, hiányos szavazói sorral vagy hibás szakasszal a pótlás előtt megállt a folyamat.
- **Korábbi eredmények.** 197 alapteszt sikerült. A 24 gazdasági futás, a 21 korábbi befogadási állapot helyreállítása és a hat részlegesen mentett sorrend eredményfájlja bájtra azonos a referenciával. A sorrendképzést külön is újraellenőriztük a 27 hálózati esetben és 27 korábban mentett szavazási vagy tanúsítványállapotból. Az utóbbiaknál mind a 210 módosított állapot elutasítást kapott.

## English summary

The laboratory starts from the three intact admission stores. It isolates one ordering endpoint after prior settlement replay and fourth-batch clock synchronization. The driver supplies reachability and expected batch membership. Reads, writes and message delivery at the isolated replica are forbidden during the partition. No new owner signature is allowed. The original L2 roster and two-signature quorum remain unchanged.

The connected pair can certify an order when it recovers every original signed request. Otherwise it waits without voting. A returning replica that never started voting can receive missing originals from a verified certificate before the decision is relayed. Any local entries must match the signed batch exactly. A participant with a saved vote must retain the full proposal. Settlement starts only after all three orders agree.

A separate test lost all responses after both connected replicas opened their rounds. The first implementation rejected the mixed state. Checking the existing proposals before any relay now allows the late entrant to complete its queue while both existing rounds resume unchanged apart from renewed response collection.

The connected pair certified 15 orders during isolation. Returning replicas recovered 19 missing local copies from these decisions. In 12 cases one original was unavailable until reconnection. All 27 runs and 27 repeat replays matched the uninterrupted order, economic state, balances and eight distinct verified credits with four rejections. Redelivery of an old signed request and certificate changed no order. In all nine `pairs` cases a separate hard process stop after both decisions and before reconnection recovered without another vote.

All 11 focused tests and 197 shared tests passed. The 24 economic comparisons, 21 admission recoveries and six partial-certificate cases matched the reference JSON files byte for byte. An additional order-only check replayed all 27 partitions and 27 prior voting or certificate states, rejecting all 210 altered controls.

These are simulated endpoint partitions, with the recovery phase controlled by the test. The timing columns count simulated work during the split and from reconnection to order agreement. Zero work means an immediate wait for a missing original. The experiment excludes outage duration, autonomous failure detection, permanent storage loss, variable batches and financial execution while isolated.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/3ac4400c996b769c2eb8b13574aa492b179874ef) · Python 3.12 · NetworkX 3.4.2

Új kimeneti útvonalakat használj a dokumentumot tartalmazó verzió gyökeréből. Run from the repository root at this revision with fresh output paths.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/partition_recovery.py partition-run --workers 2
cmp experiments/system_address/partition_recovery.json partition-run/partition_recovery.json
python -B -m unittest discover -s experiments/system_address -p 'test_*recovery.py' -v
python -B experiments/system_address/admission_recovery.py admission-control --workers 2
cmp experiments/system_address/admission_recovery.json admission-control/admission_recovery.json
python -B experiments/system_address/partial_order.py partial-control --workers 2
cmp experiments/system_address/partial_order.json partial-control/partial_order.json
python -B ucsn.py suite --out partition-control
cmp simulations/computational/system_lab/evidence/comparison.json partition-control/summary.json
```

A mérésben a már mentett befogadási állapotokat használtuk. A fenti első parancs a próba bemeneteit is újra előállítja. A meglévő állapotok használatához adjuk meg a `--source admission-control` kapcsolót a partíciós futtatónak. The recorded run reused the original admission stops. The partition driver can either generate them or reuse them with `--source admission-control`.
