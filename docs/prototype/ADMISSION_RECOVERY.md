# S02 · Q10 · Megszakított befogadás / Interrupted admission

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q10](QUESTIONS.md#q10) · [Előzmény / Previous trial](UNFINISHED_ORDER.md) · [Protokoll / Protocol](../../simulations/computational/system_lab/hold_notices.py) · [Beküldés / Submission](../../experiments/system_address/payment_overlap.py) · [Kísérlet / Driver](../../experiments/system_address/admission_recovery.py) · [Eredmények / Results](../../experiments/system_address/admission_recovery.json)

**Későbbi kiegészítés / Follow-up.** A [hálózati szakadás próbája](PARTITION_RECOVERY.md) külön kezeli a szavazás előtt leválasztott replikát és a már mentett javaslatot. The [partition trial](PARTITION_RECOVERY.md) distinguishes a replica isolated before voting from one with a saved proposal.

## Mire elegendő egyetlen példány?

Ha **minden kérelemből legalább egy ép, aláírt példány** megmaradt valahol a három elérhető replikán, a közös labor helyre tudta állítani a rögzített köteget. Ez akkor is sikerült, amikor mindhárom replika másik kérelmet tárolt, és egyikük sem ismerte a teljes köteget. Egyetlen aláírt kérelem önmagában még nem jelent igazolt foglalást.

A [korábbi változat](https://github.com/neero03gds-a11y/UCSN-Coin/blob/0644cae393c266c35862bfe42026ced30f073e8b/simulations/computational/system_lab/hold_notices.py) teljes függő sorokat várt. Három üres sor és meg nem kezdett szavazás esetén az új beküldés kódja ismét aláírhatta a kérelmeket a tesztkulcsokkal. Most a labor a küldés kezdetét kötegenként egy üres `submitted-<sorszám>` fájllal jelzi a futás könyvtárában. A jelző kizárólag az automatikus újrabeküldést akadályozza meg. Nem tartalmaz kérelmet, kulcsot vagy pénzügyi bizonyítékot.

1. A helyreállítás előtt a futtató ellenőrzi a köteghatárt, az előzményeket és minden mentett példány azonosítóját, aláírását, tartalmát és díját. A pótlás csak a szavazás és a pénzügyi ablak megnyitása előtt indulhat.
2. Ha a rögzített köteghez minden eredeti megvan, a hiányosan terjedt kérelmeket a példányt őrző replikák újra továbbítják. Az [L2 meglévő fogadója](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) ellenőrzi, menti és továbbítja az új példányokat. A már ismert azonosítókat figyelmen kívül hagyja.
3. A futtató visszaolvassa a három sort. A [meglévő ellenőrzés](UNFINISHED_ORDER.md) csak a teljes és egyező készletekkel engedi a szavazást. Az elszámoláshoz továbbra is igazolt sorrend kell.
4. Ha egy eredeti mindenhonnan hiányzik, a negyedik köteg megáll a szavazás előtt. A harmadik köteg teljesül, a negyedikhez tartozó sorok változatlanok. A próbában a külön tesztkliens ezután a hiányzó eredeti aláírt üzeneteket küldi újra egy replikára a felhasználói csatornán. Új tulajdonosi aláírást a teszt tilt.

## Leállítási pontok / Process stops

Az R2-P9 v1, az R2-P9 v2 és a DAG-2 ugyanazt a négyköteges [terhelési forgatókönyvet](PUBLICATION_OVERLAP.md) kapta. A harmadik köteg első igazolt foglalása után indult a negyedik köteg három kérelmének beküldése. A gyermekfolyamatot az `os._exit` hívás állította le. Mindhárom pénzügyi naplóban két lezárt köteg volt. Az első öt esetben a teszt szándékosan kihagyott kézbesítéseket. Az utolsó kettő a szokásos üzenetforgalom közben állt meg.

| Eset / Cut | Mentett példányok a 30, 27, 33 kérelmekből / Durable copies by request | Kliens által újraküldött kérelmek / Client retries | Egyezés a kontrollal / Matches |
|---|---|---|---:|
| none | 0, 0, 0 | 30, 27, 33 | 3/3 |
| one | 1, 0, 0 | 27, 33 | 3/3 |
| two | 1, 1, 0 | 33 | 3/3 |
| split | 1, 1, 1 | — | 3/3 |
| pairs | 2, 2, 2 | — | 3/3 |
| covered | 3, 1, 2 (v1, DAG-2) · 2, 1, 2 (v2) | — | 3/3 |
| eight | 3, 3, 2 | — | 3/3 |

A `covered` az első pillanat, amikor együtt minden eredeti megvan. Az `eight` esetben a kilencedik példány hiányzik. A JSON `pending` mezője a replikákon talált tranzakcióazonosítókat mutatja a 0., 1. és 2. replika sorrendjében. A `reannouncements` a helyreállítás során egy-egy tároló által kezdeményezett ismételt továbbításokat számolja. A további hálózati ugrások és a kliens küldései külön műveletek.

## Eredmények és korlátok

- **12 önálló helyreállítás és 9 kliensoldali pótlás.** Minden futásban azonos volt a megszakítás nélküli kontroll és az újraindítás utáni sorrend, gazdasági állapot és egyenleg. A 12 fizetésből 8 teljesült, 4 elutasítást kapott. Mindhárom replika a megfelelő címzettnek és összeggel igazolta a 0, 3, 10, 13, 20, 23, 27 és 30 azonosítójú utalásokat. Az ismételt visszajátszás mind a 21 esetben változatlan eredményt adott.
- **Újabb megszakítás.** A `split` esetben az első pótló példány tartós mentése után ismét leállítottuk a folyamatot. Mindhárom változatban sikerült a következő helyreállítás.
- **Hibás állapot.** A három `split` próbában összesen 21 módosított állapotot utasított el a rendszer továbbítás előtt. Vizsgáltuk az előző sorrend hibáját, az eltérő előzményt, a megkezdett kört, a halasztott szavazatot, az idegen azonosítót, a hibás aláírást és az elveszett kérelmet. A [három rövid teszt](../../experiments/system_address/test_admission_recovery.py) külön lefedi a teljes hiányt, a jó mellett talált hibás másolatot és az összes pótlóüzenet elvesztését követő újrapróbálást.

A labor ismeri a várt köteg összetételét és hozzáfér mindhárom ép tárolóhoz. A futtató új ellenőrzési naplókba játszik vissza. Jelző nélküli régi futásnál három üres sorból nem állapítható meg, hogy a beküldés már elindult-e. A próba folyamatleállást modellez. Az áramkimaradás, tárolóvesztés, tartós hálózati szakadás, változó köteg és a tárca saját újraküldési megoldása külön feladat. A 720-as terhelési beállítás névjegylekéréseket jelöl. A megszakított lekérések folytatását itt nem mértük.

## English summary

The notice-enabled laboratory marks a submission before sending packets. A marker prevents automatic client signing after a process stop even when all packets were lost. It cannot authorize settlement. Older runs without a marker cannot distinguish this case from a fresh submission.

The runner checks all available copies, the previous order and the absence of votes or a new settlement window. For a known fixed batch, every holder of an incompletely replicated request can relay its original signed envelope through the existing L2 receiver. The runner reloads all three stores and applies the previous full-queue checks before voting. Settlement still requires a verified order. A pre-admission request carries no certified hold.

The first five rows deliberately restrict deliveries. The last two stop ordinary traffic at the first complete union or the eighth durable copy. All stops occurred during third-batch settlement with two journal entries committed. In 12 runs the network recovered unaided. In nine, the previous settlement finished but the fourth batch retained its original queues and started no vote. Only then did an external test client resend the missing signed envelopes to one replica. The driver forbids signing payments again.

All 21 completions and repeat replays matched the uninterrupted order, economic state, balances and eight distinct verified credits with four rejections. All three second stops after the first recovered copy also passed. All 21 altered states were rejected before transmission. Three small tests cover total loss, an invalid duplicate next to a valid copy and retry after losing all relay messages.

This simulation assumes a fixed batch, three intact readable stores and fresh audit journals. The lab checks the combined membership directly. It does not demonstrate autonomous discovery under partition, power-loss durability, a Wallet retry feature or resumption of interrupted profile queries. The burst profile schedules 720 contact-card lookups alongside 12 payment requests.

## Korábbi eredmények ellenőrzése / Regression checks

Mind a 197 közös teszt és a blokkterjesztés négy külön tesztje sikerült. A 24 gazdasági futás, a 33 értesítési eset és a hat részlegesen mentett sorrend összesített JSON-fájljai bájtról bájtra egyeztek a referenciafájlokkal. A félbeszakadt szavazás 21 korábban mentett leállási állapotából újra lefuttattuk a helyreállítást és az ismétlést. Az eredményfájl ennél a próbánál is azonos maradt.

All 197 shared tests and four publication tests passed. The 24 economic runs, 33 notice scenarios and six partial-certificate cases reproduced their reference files byte for byte. Recovery and replay from the 21 previously saved pre-certification stops also matched the original JSON. The commands below regenerate those stops as well.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/0644cae393c266c35862bfe42026ced30f073e8b) · Python 3.12 · NetworkX 3.4.2

Új kimeneti útvonalakat használj a dokumentumot tartalmazó verzió gyökeréből. Run from the repository root at this revision with fresh output paths.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/admission_recovery.py admission-run --workers 2
cmp experiments/system_address/admission_recovery.json admission-run/admission_recovery.json
python -B -m unittest discover -s experiments/system_address -p test_admission_recovery.py -v
python -B -m unittest discover -s experiments/system_address -p test_publication_overlap.py -v
python -B experiments/system_address/unfinished_order.py round-control --workers 2
cmp experiments/system_address/unfinished_order.json round-control/unfinished_order.json
python -B experiments/system_address/partial_order.py partial-control --workers 2
cmp experiments/system_address/partial_order.json partial-control/partial_order.json
python -B experiments/hold_notice/integrated.py notice-control
cmp experiments/hold_notice/integrated.json notice-control/integrated.json
python -B ucsn.py suite --out admission-control
cmp simulations/computational/system_lab/evidence/comparison.json admission-control/summary.json
```
