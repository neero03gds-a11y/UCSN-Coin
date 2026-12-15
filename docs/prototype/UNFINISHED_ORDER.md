# S02 · Q10 · Félbeszakadt szavazás / Unfinished voting

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q10](QUESTIONS.md#q10) · [Előzmény / Prior work](PARTIAL_ORDER.md) · [Megvalósítás / Implementation](../../simulations/computational/system_lab/hold_notices.py) · [Próba / Driver](../../experiments/system_address/unfinished_order.py) · [Eredmények / Results](../../experiments/system_address/unfinished_order.json)

## Mi változott?

Ha a negyedik köteghez még egyetlen teljes sorrendi tanúsítványt sem mentettek, a [korábbi futtató](https://github.com/neero03gds-a11y/UCSN-Coin/blob/3a730a7475b320975c8a8d476f80928804319da8/simulations/computational/system_lab/hold_notices.py) újra beküldte volna a kérelmeket. Ezt a v2 B szakaszában megszakított futással ellenőriztük. Az új tulajdonosi aláírást tiltó próba megállította a régi futtatót.

Az értesítéseket használó közös labor most felismeri a mentett függő kérelmeket és a megkezdett sorrendi szavazást. Az előző kötegek visszajátszása után, a pénzügyi ablak megnyitása előtt ellenőrzi mindhárom replika sorrendi előzményét, a függő kérelmek azonosítóit, aláírásait, díjait és a mentett szavazás adatait. A próba rögzített kötege minden replikán azonos. Hiányos vagy eltérő függő sor esetén a folytatás leáll.

- Ahol a szavazás még nem kezdődött meg, a replika a saját tartós sorából indítja el.
- Ahol már van megkezdett kör, a replika megőrzi a javasolt sorrendet, a szakaszt, a rangot és a korábbi R/A/B állapotot. A [meglévő L2-kód](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) új azonosítóval ismétli meg az adott szakasz kérését. A replika küldés előtt menti az új azonosítót és az üres válaszlistát. A korábbi kérésre érkező válaszok nem számítanak bele az új összesítésbe.
- A köteg pénzügyi végrehajtása csak a rendes tanúsítvány-ellenőrzés után indulhat. Egy már mentett teljes tanúsítvány esetén továbbra is az [előző lépésben vizsgált pótlás](PARTIAL_ORDER.md) érvényes.

## Leállítási pontok / Stop points

Az R2-P9 v1, az R2-P9 v2 és a DAG-2 ugyanazt a [terhelést](PUBLICATION_OVERLAP.md) kapta. Négy kötegben 12 fizetési kérelem szerepelt. A harmadik köteg első igazolt foglalásakor indult a két blokkot pótló olvasó és a 720 névjegylekérés. A negyedik köteg mindhárom fizetési kérelme már mindhárom replikán megvolt. A harmadik blokk terjesztése alatt a teszt az `os._exit` hívással állította le a gyermekfolyamatot. A pénzügyi naplók ekkor két lezárt köteget tartalmaztak.

| Pont / Cut | Mentett állapot | Persisted state | Siker / Passed |
|---|---|---|---:|
| pending | A kérelmek megvannak, még nincs szavazási kör | All requests stored, no local round yet | 3/3 |
| opening | Egy replika megnyitotta a kört | One replica opened its round | 3/3 |
| R | Az első R-válasz után | First R response stored | 3/3 |
| first_A | Egy replika már A-ban, a többiek R-ben | One replica in A, others in R | 3/3 |
| A | Az első A-válasz után | First A response stored | 3/3 |
| first_B | Egy replika már B-ben, a többiek A-ban | One replica in B, others in A | 3/3 |
| B | Az első B-válasz után, a tanúsítvány előtt | First B response stored, no certificate yet | 3/3 |

Az R, A és B a meglévő L2-szavazás egymást követő szakaszai. A JSON `phases` listája a 0., 1. és 2. replika állapotát mutatja. A `null` érték azt jelenti, hogy az adott replika még nem nyitotta meg a kört.

## Ellenőrzések

- **21 helyreállítás és 21 újabb visszajátszás.** Mindig ugyanaz a nyolc utalás teljesült és négy kérelem maradt elutasítva. A sorrend, a gazdasági állapot és az egyenlegek egyeztek a megszakítás nélküli kontrollal. Mindhárom replikán ellenőriztük a végleges jóváírások azonosítóját, összegét és címzettjét. Az új tulajdonosi aláírás a próbát azonnal megszakítaná.
- **21 késő válasz.** A teszt közvetlenül az új kérésazonosító mentése után visszaadta a régi, aláírt válaszokat a replikáknak. Egyik sem változtatta meg a tartós állapotot vagy indított válaszüzenetet.
- **174 elutasítási próba.** Minden esetben külön ellenőriztük a hibás előzményazonosítót, az eltérő feldolgozási listát, a hiányos függő sort és a hibás aláírást. Megnyitott körnél a hibás szakaszt, azonosítót, döntési jelzőt, javaslatot és szavazási előzményt is. A módosított állapotmásolatokat a futtató az első küldés ütemezése előtt elutasította.
- **Három ismételt leállás.** A B szakaszból induló helyreállítást az első új kérésazonosító mentése után ismét megszakítottuk. Még nem volt tanúsítvány. A következő indítás mindhárom prototípuson a kontrollal azonos eredményt adott.
- **Korábbi próbák.** A 197 közös teszt és a négy célzott blokkterjesztési teszt sikerült. A [33 értesítési eset](../../experiments/hold_notice/integrated.json), a [részlegesen mentett tanúsítványok próbái](../../experiments/system_address/partial_order.json) és a [24 gazdasági kontrollfutás](../../simulations/computational/system_lab/evidence/comparison.json) eredményfájljai bájtra pontosan egyeztek a korábbiakkal.

**Hatókör.** A futtató az ép állományok másolatából, azonos forgatókönyvvel és friss auditnaplókba dolgozik. A három helyi adatbázis elérhető. A vizsgálat nem állítja vissza a félbeszakadt névjegylekéréseket. A változó kötegtartalom, eltérő szavazási javaslatok, hálózati szakadás, tárhelyvesztés és a 720 fizetéses terhelés külön vizsgálatot igényel.

**Következő próba.** A leállás a befogadás közben történjen. Vizsgáljuk, hogyan pótolható egy helyben hiányzó, de máshol már tartósan tárolt aláírt kérelem. Külön eset, ha egyetlen példány sem maradt fenn.

## English

The old runner attempted to sign the payments again after a v2 stop in phase B. The notice-enabled lab now detects pending requests and unfinished rounds. It validates all three histories, the complete pending sets and their original signatures and fees. A replica without a local round starts from its durable queue. An active replica preserves its proposal, rank, phase and R/A/B history. The existing L2 broadcast refreshes the request token and clears the old responses. The replica saves this change before transmission. Financial execution still requires the regular order certificate. A saved quorum certificate uses the existing repair path.

Each of the seven cuts above ran on all three prototypes while block three was propagating. In the fixed four-batch scenario the reader had fallen two blocks behind and the workload included 720 profile requests. All three replicas had admitted the three payments in batch four. The test stopped a child process without cleanup and checked two committed journal entries, no fourth financial window and no certificate for batch four. The `phases` list is in replica order. A null means that a replica had yet to open its round.

All 21 recoveries and 21 further replays matched the uninterrupted order, economic state and balances with eight successful transfers and four rejections. Every replica returned exactly the expected credit IDs, recipients and amounts. The driver forbids signing payments again. Reinjecting 21 old replies after token renewal caused no state changes or new messages. All 174 altered-state checks failed before scheduling. Stopping again after the first token renewal in B also recovered correctly on all three variants.

All 197 shared tests and four publication tests passed. The 33 notice scenarios, partial-certificate recovery suite and 24 default economic runs reproduced their respective reference files byte for byte.

The runner uses copies of intact stores, the same scenario and fresh audit journals. It does not resume interrupted profile queries. Changing batch membership, competing proposals, partitions, data loss and sustained 720-payment testing remain open. Next, interrupt admission before all three queues hold the full batch. Distinguish requests retained by another replica from those with no surviving signed copy.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/3a730a7475b320975c8a8d476f80928804319da8) · Python 3.12 · NetworkX 3.4.2

Új kimeneti útvonalakat használj a dokumentumot tartalmazó verzió gyökeréből. Use fresh output paths from the repository root at this revision.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/unfinished_order.py round-run
cmp experiments/system_address/unfinished_order.json round-run/unfinished_order.json
python -B experiments/system_address/partial_order.py partial-control
cmp experiments/system_address/partial_order.json partial-control/partial_order.json
python -B -m unittest discover -s experiments/system_address -p test_publication_overlap.py -v
python -B experiments/hold_notice/integrated.py notice-control
cmp experiments/hold_notice/integrated.json notice-control/integrated.json
python -B ucsn.py suite --out round-control
```
