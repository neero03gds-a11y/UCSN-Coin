# S02.3 · Q10 · Elszámolás hálózatszakadás alatt

2026. december 15. · [English](#english) · [Sprint](SPRINTS.md#s02-3) · [Q10](QUESTIONS.md#q10) · [Előző próba](PARTITION_RECOVERY.md) · [Mérési adatok](../../experiments/system_address/partition_settlement.json)

**Mikor fejezheti be a fizetést két replika?** A tesztben a két összekapcsolt tag akkor számolt el, ha együtt megvolt a rögzített köteg minden eredeti, aláírt kérelme. Mindketten ellenőrizték a teljes köteget, majd igazolták a sorrendet és az egyes pénzügyi műveleteket. Az eredeti háromtagú körben továbbra is két különböző tag aláírása kell. Ha egyetlen eredeti hiányzott, a páros a szavazással is várt.

A 27 próbából **15-ben** a két tag már a szakadás alatt lezárta a negyedik köteg pénzügyi műveleteit. A 27-es és 30-as utalást teljesítették, a 33-as megbízást elégtelen fedezet miatt elutasították. **12 esetben** egy hiányzó eredeti miatt a visszakapcsolás után indult a végrehajtás. A teljes négyköteges futás mind a 27 esetben nyolc különálló jóváírással és négy elutasítással végződött.

**Mit láthat a címzett?** A két replika által igazolt L2-jóváírás a pénzügyi végrehajtás része. A blokkot csak a harmadik replika felzárkózása után tettük közzé. Az elkölthető végleges jóváírást továbbra is az igazolt könyvelés támasztja alá. A [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/3c1cf34cbf1cf856f524798edc938bb6f6f23fb3/docs/hu/01_OTLETJEGYZEK.md#w04-6) szerinti kötelezettség fennmarad nyugta nélkül is. A tárca kódja és a gazdasági szabályok változatlanok.

## Hogyan működik a helyreállítás?

1. A [futtató](../../simulations/computational/system_lab/run.py) az előző köteg igazolt könyvelése és a negyedik időegyeztetése után alkalmazza az előírt szakadást. Az előző [befogadási kísérlet](ADMISSION_RECOVERY.md) megszakításait újra előállítjuk az [S02.1](S02_1.md) aláírásaival. A teszt tiltja az új tulajdonosi aláírást.
2. A [sorrend és az értesítések kezelője](../../simulations/computational/system_lab/hold_notices.py) a páros tagjain nyit tárcatárolót. A helyi újraindítási jelölő azonosítja a köteget, a lemaradt tagot és a sorrend lenyomatát. A folytatáshoz mindkét tag igazolt sorrendje szükséges. A jelölő önmagában semmilyen pénzügyi műveletre nem jogosít.
3. A két tag a [közös pénzügyi végrehajtást](../../simulations/computational/system_lab/network.py) használja. Az [önálló ellenőrzés](../../simulations/computational/system_lab/checkpoint.py) az előző egyenlegekből mindkét tag bizonyítékaival újraszámolja a műveleteket. A visszatérő tag először a hiányzó kérelmeket és a sorrendi tanúsítványt kapja meg.
4. A lemaradt replika a helyi tárcaállapotból határozza meg a következő műveletet. Megkapja és ellenőrzi a hozzá tartozó tanúsítványt. Nem kezd új szavazást, nem küld új foglalási értesítést és nem másolja át társa adatbázisát. Az ismételt kézbesítés után a teljes helyi tárcaállapotnak változatlanul kell maradnia.
5. Mindhárom állapot egyezése és az összes foglalás lezárása után következik a blokk közzététele, a naplózás és az igazolt jóváírások visszaolvasása. Az ismételt futás az ép mentésekből új ellenőrző naplót készít. A tárcákban nem keletkezik újabb jóváírás.

## Mérések / Measurements

A hármasok a 0., 1., 2. replika leválasztását mutatják. Az időrések szimulációs munkát mérnek. A gondolatjel azt jelenti, hogy a szakadás alatt még nem indulhatott elszámolás. Az elszámolási idő a sorrend igazolását követő pénzügyi feldolgozást és az értesítések továbbítását tartalmazza. A felzárkózás két oszlopa külön méri a sorrend helyreállítását és a tárcatanúsítványok átvételét az ismétlésekkel együtt.

Each triplet isolates replica 0, 1 and 2 in turn. Values count simulated ticks. A dash means settlement waited until rejoin. Financial execution includes notice delivery after order certification. Order repair and wallet catch-up including duplicate deliveries are measured separately.

| Változat / Variant | Eloszlás / Cut | Korai / Early | Elszámolás / Settlement | Sorrend / Order repair | Tárcák / Wallet repair |
|---|---|---:|---|---|---|
| R2-P9 v1 | split | 0/3 | — | 113, 113, 113 | — |
| R2-P9 v2 | split | 0/3 | — | 62, 62, 62 | — |
| DAG-2 | split | 0/3 | — | 113, 113, 113 | — |
| R2-P9 v1 | pairs | 3/3 | 361, 389, 423 | 50, 44, 51 | 154, 140, 154 |
| R2-P9 v2 | pairs | 3/3 | 174, 174, 175 | 24, 22, 24 | 70, 70, 70 |
| DAG-2 | pairs | 3/3 | 361, 389, 423 | 50, 44, 51 | 154, 140, 154 |
| R2-P9 v1 | covered | 2/3 | 361, —, 423 | 52, 109, 51 | 154, —, 154 |
| R2-P9 v2 | covered | 2/3 | 174, —, 175 | 28, 63, 24 | 70, —, 70 |
| DAG-2 | covered | 2/3 | 361, —, 423 | 52, 109, 51 | 154, —, 154 |

- `split` · Mindegyik tag másik eredeti kérelmet kapott. One distinct original per member.
- `pairs` · Minden tagnál két kérelem van. Bármely párosnál együtt megvan mindhárom. Two originals per member, complete coverage in any pair.
- `covered` · Az első teljes együttes lefedettség. A 27-es kérelem csak az 1. tagon van meg. First complete union, with only member 1 holding request 27.

A v2 a vizsgált esetekben kevesebb időrést használt. A v2 külön rendszerüzenet-kapcsolatokat használ, ezért ebből önmagában nem következik azonos erőforrások melletti előny. A pénzügyi szakasz megelőzi a blokképítést. Azonos v1 és DAG-2 időértékből nem lehet a két blokkstruktúra teljesítményére következtetni.

## Ellenőrzések

- **27 helyreállítás és 27 ismétlés.** Az egyenlegek, gazdasági események, sorrend és állapot minden változaton egyeztek a saját megszakítás nélküli kontrollal. Mindhárom példányban egyezett a jóváírások azonosítója, címzettje és összege. A [korábbi próba](../../experiments/system_address/partition_recovery.json) pénzügyi eredménye és sorrend-helyreállítási ideje is megmaradt. A régi és új aláírási formátum sorrendlenyomata eltér.
- **105 alkalmazott és 105 megismételt tanúsítvány.** A 15 korai eset mindegyikében két foglalást, két terhelést, két jóváírást és egy elutasítást vett át a lemaradt replika. A második kézbesítés soha nem módosította a tárcaállapotot.
- **9 külön folyamatleállás.** A `pairs` eloszlásnál mindhárom változaton külön gyermekfolyamat állt le az első terhelés tartós mentése után (0. tag leválasztva), a páros teljes elszámolása után, visszakapcsolás előtt (1. tag), illetve a harmadik átvett művelet mentésekor (2. tag). Az utóbbi esetben a hátralévő négy műveletet kellett átvenni. Az újraindítás nem igényelt új sorrendi szavazást.
- **[Hét új célzott teszt](../../experiments/system_address/test_partition_settlement.py).** Hiányos köteg és egytagú csoport, hiányzó sorrendpéldány, eltérő jelölő, engedély nélkül megnyitott ablak, sérült pénzügyi bizonyíték, elveszett tanúsítvány, elmaradó nyugta.
- **Korábbi működés.** A 210 közös, 22 célzott és 3 dokumentációs teszt sikerült. A [24 gazdasági futás](../../simulations/computational/system_lab/evidence/s021.json) összesítője és a [33 értesítési eset](../../experiments/hold_notice/integrated.json) eredményfájlja bájtra egyezett a referenciával. A [15 korábbi megszakítás](../../experiments/hold_notice/commitment.py) eredménye az S02.2 futáséval egyezett. A régebbi archivált változathoz képest a sorrend és a bizonyítékok azonosítói az S02.1 óta eltérnek. A 27 új próbát friss adatokból ismételve azonos JSON-fájlt kaptunk.

## Hatókör

A mérés a sorrendképző és pénzügyi végpontot választja le. A kísérlet tiltja a leválasztott tag sorrendi állapotának használatát, pénzügyi tárolójának megnyitását és a hozzá irányuló pénzügyi kézbesítést. Az útválasztó hálózat működik. A labor előre ismeri a köteg összetételét, az elérhető tagokat és a visszatérés időpontját. A korábbi tárolók épek. A mért idő nem tartalmaz valós kiesési időt. A fizikai gépkiesés, az automatikus felismerés, a végleges adatvesztés és a több kötegen át tartó kapcsolatvesztés további mérést igényel.

<a id="english"></a>
## English

The laboratory isolated one ordering and wallet endpoint after clock agreement for the fourth batch. The connected pair followed the existing two-of-three rule. It could settle at L2 only with the full set of signed originals. In 15 of 27 trials it settled transfers 27 and 30 and rejected 33 before rejoin. In 12 trials one original was unavailable and the pair waited without voting. Block publication and confirmation of spendable final credit followed catch-up.

A local restart marker identifies the batch, absent member and order root. Both surviving signed orders are required. The runner independently checks both sets of financial proofs against opening balances. The returning wallet applies only the next authenticated dependency in local order, without voting or issuing fresh hold notices. All 105 repeated deliveries left state unchanged. All 27 recoveries and 27 repeat runs matched fresh controls, with eight unique credits and four rejections across the four batches. The earlier order digest differs because the signature format changed in S02.1.

Each variant also recovered from three hard process exits after the first durable debit, just before rejoin, and after the third repaired command. The last case resumed with four commands left. Seven new focused tests cover absent originals or quorum, missing paired orders, bad markers, ordinary partial orders with open wallets, modified proofs, lost delivery and absent receipts.

All 210 common, 22 focused and three documentation tests passed. The 24 economic comparisons, 33 notice scenarios and 15 earlier restart checks matched the previous lab revision. Regenerating all 27 trials from fresh inputs produced byte-identical JSON.

The simulation assumes known participants, fixed batch membership and intact stores. Routing and the shared lab process remain available. No physical outage duration, automatic failure detection, permanent storage loss or multi-batch partition was measured. The v2 network has additional system links. The timing table does not establish performance at equal capacity.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/9626192dc564c208c93719ccb68d64d12dedbf93) · [Futtató / Driver](../../experiments/system_address/partition_settlement.py) · Python 3.12.16 · NetworkX 3.4.2

A dokumentumot tartalmazó verzió gyökeréből, új kimeneti útvonalakon. Run from the revision containing this document with fresh output directories.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/partition_settlement.py s023-run --workers 4
cmp experiments/system_address/partition_settlement.json s023-run/partition_settlement.json
python -B -m unittest discover -s experiments/system_address -v
python -B ucsn.py suite --out s023-control
python -B experiments/hold_notice/integrated.py s023-notices
python -B experiments/hold_notice/commitment.py s023-stops
```
