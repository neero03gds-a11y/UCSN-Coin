# S01 · Kötelező teljesítés / Mandatory settlement

2026-12-15 · [S01](../../docs/prototype/SPRINTS.md#s01) · [Q01](../../docs/prototype/QUESTIONS.md#q01) · [Q02](../../docs/prototype/QUESTIONS.md#q02) · [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6) · [Kód / Code](commitment.py) · [Adatok / Results](commitment.json) · [English](#english)

## Elfogadott protokollkövetelmény

A hitelesített, tartós foglalás és az értesítés, illetve az elszámolás elindítása után a hálózat visszavonhatatlanul köteles az eredeti címzettnek az eredeti összeget pontosan egyszer jóváírni. Az indítás a két feladat ütemezése, a kézbesítés és a nyugta nem feltétel. A küldő vagy a fogadó kilépése, az üzenet elvesztése, az időtúllépés és az újraindítás nem törölheti a kötelezettséget. A foglalás csak az azonos fizetés igazolt terhelésével fogyhat el. Megszakításkor a hálózat a megőrzött bizonyítékokból, azonos azonosítóval folytatja az elszámolást, új tulajdonosi jóváhagyás nélkül.

Az egyszerű kérelem, az indítási szándék és a kézbesítési nyugta önmagában nem alapoz meg garanciát. A fogadó az összeghez, címzetthez és tranzakcióhoz kötött kötelezettség ellenőrzése után láthatja a „Garantált, jóváírásra vár” állapotot. Az összeg csak igazolt végleges jóváírás után költhető. Ha a bizonyíték nem ellenőrizhető, a tárca függő állapotot mutat. A késői értesítés nem írhatja felül a jóváírást.

**A kötelezettség időkorlát nélkül fennmarad.** Ha a hálózat nem tud döntést hozni, a teljesítés vár. A szükséges résztvevők, adatok és kapcsolatok helyreállásával folytatódnia kell. A szabály nem ígér határidőt. Sikertelen foglalásból nem keletkezik jogosultság. A fizetési kérelem visszavonása legfeljebb a fizetési kötelezettség létrejötte előtt érvényesülhet.

## Mit próbáltunk ki?

Az [előző párhuzamos próba](PARALLEL.md) egyetlen kötegét használtuk, benne egy 5 UCSN összegű fizetéssel és egy fedezethiányos kéréssel. A 0,025 UCSN jutalékkal és nulla külön díjjal a küldő 10 UCSN egyenlegéből 4,975 marad a fizetés után, a fogadó 0,9 UCSN egyenlege 5,9-re nő. Ezt a blokk bányászati jutalmának könyvelése előtt ellenőrizzük, mert ebben a mintában a küldő a blokk előállítója is.

Mindegyik sorban külön tesztfolyamat állt le szabályos lezárás nélkül. A leállás az összes memóriában maradt üzenetet eldobja. A helyreállítás újra megnyitja a tartós sorrendi és tárcaadatbázisokat, ellenőrzi az eredeti aláírt köteget, folytatja a befejezetlen szavazási köröket, és a hiányzó lépésekre használja a helyi bizonyítékokat. A küldő új aláírásának létrehozását a teszt tiltja. A már alkalmazott foglalás, terhelés és jóváírás ismételt beadásakor mindhárom tárcareplika állapotának változatlannak kell maradnia.

| Megszakítás / Interruption | R2-P9 v1 | R2-P9 v2 | DAG-2 |
|---|---|---|---|
| Értesítés sorba téve / Notice queued | PASS | PASS | PASS |
| Terhelési kör mentve / Debit round persisted | PASS | PASS | PASS |
| Fogadói mentés után, nyugta előtt / Receipt stored before ACK | PASS | PASS | PASS |
| Terhelés igazolva, jóváírási kör mentve / Debit certified, credit round persisted | PASS | PASS | PASS |
| Jóváírás után, blokkkiadás előtt / Credit recorded before publication | PASS | PASS | PASS |

**15/15 helyreállítás sikerült.** Mindegyik a megszakítás nélküli kontrollal egyező sorrendet, egyenleget és gazdasági végállapotot adott. Minden esetben egy sikeres utalás, egy elutasítás, négy tárcaművelet és egy blokk volt. A foglalás és jóváírás azonosítói egyeztek minden futásban. A fogadói mentéses esetben az újra megnyitott bizonylat az eredeti foglaláshoz tartozott.

## Hatókör és hátralévő munka

Ez elkülönített laborpróba, nyilvános tesztkulcsokkal, ép tartós adatbázisokkal, azonos bemeneti forgatókönyvvel és helyreállított kommunikációval. A leállított folyamatot a teszt indítja újra. A rendes blokkterjesztés a helyreállítás után fut le. A kísérlet nem teszteli a már közzétett blokk újbóli kiadását, a tartós bizonyítékok elvesztését vagy egy határozatlan ideig döntésképtelen hálózatot.

Az S01 lezárásához még szükséges az automatikus folytatás beépítése, a foglalás és a két feladat tartós összekapcsolása, a rögzített értesítésküldő kiesésének és a versengő helyreállításoknak az [együttes vizsgálata vezetőválasztás nélkül](../../docs/prototype/QUESTIONS.md#q09). A tárca számára önállóan ellenőrizhető garanciaigazolást még igazolni kell. Addig az éles használatra vonatkozó garanciajelzés nem tekinthető késznek.

<a id="english"></a>
## English

**Accepted protocol requirement.** After a durable certified hold and the launch of notification and settlement, the network must irrevocably credit the original amount to the original recipient exactly once. Launch means scheduling both operations. Delivery and acknowledgement are independent. Neither party disconnecting, message loss, timeouts nor restart can cancel the obligation. Only a certified debit for that same payment may consume the hold. After interruption the network resumes from retained evidence with the same identity and no new owner approval.

A request, intent or delivery ACK alone proves no guarantee. The receiver may see “Guaranteed, awaiting credit” only after verification of the obligation bound to the amount, recipient and transaction. Only verified final credit makes the funds spendable. When evidence cannot be verified the wallet shows pending. Late notices cannot reverse a credit.

The obligation survives an outage without expiry. Settlement resumes once quorum, connectivity and evidence are available. No fixed deadline is promised. A failed hold creates no entitlement. A payment request can be cancelled only before commitment.

The test interrupts a disposable subprocess at five points per variant, losing in-memory packets. It reopens the original order and wallet databases, verifies the signed batch and resumes incomplete rounds without obtaining a new owner signature. All 15 recoveries matched uninterrupted order, balances and economic state. Each produced one 5 UCSN transfer, one insufficient-funds rejection, four wallet operations and one block. The 0.025 levy and zero operating fee yield balances of 4.975 and 5.9 before mining rewards. Replaying all three certificates changed no wallet. In the receipt case the reopened proof matched the same hold.

This isolated single-batch experiment uses public lab keys, the same scenario, intact local storage, harness-driven restart and restored communication. Publication follows recovery. Crashes after publication, persistent evidence loss and indefinite partitions remain outside scope. Integrate autonomous restart, durable coupling of hold and both jobs, [competing repairs during notifier loss without leader election](../../docs/prototype/QUESTIONS.en.md#q09) and independently verifiable recipient evidence before claiming operational guarantees.

## Futtatás / Reproduction

Python 3.12 · új kimeneti könyvtár / fresh output directory

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/hold_notice/commitment.py s01-restart
```
