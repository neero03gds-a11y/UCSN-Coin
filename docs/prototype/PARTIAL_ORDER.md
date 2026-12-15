# S02 · Q10 · Sorrendi tanúsítványok pótlása / Restoring order certificates

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q10](QUESTIONS.md#q10) · [Előzmény / Baseline](PUBLICATION_OVERLAP.md) · [Megvalósítás / Implementation](../../simulations/computational/system_lab/hold_notices.py) · [Futtató / Driver](../../experiments/system_address/partial_order.py) · [Eredmények / Results](../../experiments/system_address/partial_order.json)

**Későbbi kiegészítés / Follow-up.** A [hálózati szakadás próbája](PARTITION_RECOVERY.md) külön kezeli a szavazás előtt leválasztott replikát és a már mentett javaslatot. The [partition trial](PARTITION_RECOVERY.md) distinguishes a replica isolated before voting from one with a saved proposal.

## Miért lehet elég egy mentett példány?

A sorrendi tanúsítvány már két különböző replika aláírt, azonos értéket igazoló szavazatát tartalmazza. Ha a terjesztés közben leáll a folyamat, ettől még csak egyetlen példány lehet lemezen. A korábbi [futtató](https://github.com/neero03gds-a11y/UCSN-Coin/blob/05ced5d16635c3624f723f969f9a184c89febe21/simulations/computational/system_lab/hold_notices.py) ilyenkor megállt. Ezt a v1-en egy és két példánnyal is megismételtük.

Az értesítéseket használó közös labor most a következő lépésekkel folytatja a már igazolt sorrendet.

1. Az új folyamat új naplókba játssza vissza az eredeti bemenetet, és az előző kötegig ellenőrzi a sorrendet. A hiányos terjesztés javítása csak a következő pénzügyi ablak megnyitása előtt engedélyezett.
2. A futtató ellenőrzi az összes mentett példányt. A szavazatoknak, az előző sorrend azonosítójának, a köteg sorszámának, a kérelmeknek és a díjaknak egyezniük kell az ellenőrzött bemenettel. A különböző replikák ugyanazt a döntést eltérő érvényes szavazatpárokkal is igazolhatják.
3. Ellenőrzi a replikák mentett állapotát és az eddig feldolgozott kérelmeket. A lemaradt replikák függő sorában a tanúsítványban szereplő összes eredeti, aláírt kérelemnek ott kell lennie. Eltérés esetén továbbítás előtt megáll.
4. Minden teljes példányt őrző replika a meglévő [L2 üzenetkezeléssel](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) továbbítja a tanúsítványt. A címzettek a szokásos ellenőrzés után mentik a döntést. A már meglévő példány ismételt kézbesítése nem módosítja a sorrendet. A futtató az összes helyi állapot visszaellenőrzése után engedi tovább az elszámolást.

A labor egy folyamatban látja a három adatbázist. A replikák a szimulált hálózaton cserélik a tanúsítványokat. A mérés nem igazolja a folyamatos működést elérhetetlen adatbázissal vagy hálózati szakadás alatt.

## Leállítási pontok / Process stops

A [korábbi terjesztési próba](../../experiments/system_address/publication_overlap.json) sűrű terhelését használtuk. Négy kötegben 12 fizetési kérelem szerepelt. A harmadik köteg első igazolt foglalásakor indult a két blokkot pótló olvasó és 720 névjegylekérés. A negyedik köteg sorrendjét a harmadik blokk terjesztése alatt igazolták. A gyermekfolyamatot közvetlenül az első vagy második SQLite-mentés után állítottuk le az `os._exit` hívással. Mindhárom pénzügyi napló a második kötegnél tartott. A negyedik pénzügyi ablak még nem létezett.

| Változat / Variant | Replikák a leálláskor / Holders | Időrés / Tick | Pótolt példány / Copies restored |
|---|---|---:|---:|
| R2-P9 v1 | 1 | 507 | 2 |
| R2-P9 v1 | 1, 2 | 509 | 1 |
| R2-P9 v2 | 0 | 272 | 2 |
| R2-P9 v2 | 0, 2 | 272 | 1 |
| DAG-2 | 1 | 507 | 2 |
| DAG-2 | 1, 2 | 509 | 1 |

A replikák számozása nullától indul. Az időréseket a harmadik köteg első igazolt foglalásától számoljuk. A v2-n két külön adatbázis-mentés történt ugyanabban az időrésben. A leállást a mentések száma vezérelte.

## Eredmények

- **Hat újraindítás.** Minden futásban az eredeti sorrend, gazdasági állapot és egyenlegek álltak helyre. A 0, 3, 10, 13, 20, 23, 27 és 30 azonosítójú fizetés teljesült, négy másik kérelem elutasítást kapott. Mindhárom replika végleges jóváírásait az azonosító, a címzett és az összeg alapján ellenőriztük.
- **Hat ismételt visszajátszás.** Az új tulajdonosi aláírás és az új sorrendi szavazás indítását a próba hibának tekinti. Az ismétlés után a sorrendi állapotok változatlanok, a jóváírások egyszeriek maradtak. Új foglalási értesítés sem indult.
- **Hat hibás bemenet mind a hat esetben.** Egyetlen szavazat, hibás aláírás, korábbi köteg tanúsítványa, eltérő előzményazonosító, hiányos függő sor és sérült feldolgozási lista. A 36 vizsgálat másolt állapotokkal futott. Mindegyik továbbítás előtt leállt. A tárolt sorrendi állapot változatlan maradt.
- **Három újabb folyamatleállás a javítás közben.** Az egy példányból indított javítást megszakítottuk, amint az első lemaradt replika mentett. Ekkor a 0. és az 1. replikán volt meg a tanúsítvány, a pénzügyi naplókban pedig három lezárt köteg szerepelt. Új folyamatban a harmadik példány pótlása után mindhárom prototípuson pontosan az eredeti pénzügyi eredményt kaptuk.
- **Korábbi próbák.** A 197 közös teszt és a négy célzott blokkterjesztési teszt sikerült. A [33 értesítési próba](../../experiments/hold_notice/integrated.json) eredményfájlja bájtra pontosan egyezett. A [24 normál és kieséses futás](../../simulations/computational/system_lab/evidence/comparison.json) minden összehasonlított mezője változatlan maradt.

**Hatókör.** Az új folyamat az ép mentések másolatából, azonos forgatókönyvvel és friss auditnaplókkal indul. Az eredeti naplókat megőrizzük. A vizsgálat a fizetések folytatására terjed ki. A félbeszakadt névjegyforgalmat és a hálózati sorokat nem állítja helyre. A kényszerített folyamatleállásból nem következik áramkimaradás vagy lemezhiba elleni védelem.

**Következő próba.** Állítsuk le a futást a részben beérkezett szavazatoknál, mielőtt bármelyik replika mentett volna egy teljes tanúsítványt. Külön ellenőrizzük a már tárolt aláírt kérelmek és a folyamatban lévő szavazási kör folytathatóságát. A hiányzó döntést nem szabad teljesített fizetésnek tekinteni.

## English

The previous runner stopped when only some replicas held the next order. A single stored certificate already contains matching signed votes from two distinct replicas. The threshold is unchanged. Before the financial window opens, the notice-enabled runner validates every available certificate, its parent, epoch, request membership and fees. It also checks the local order histories and the original signed pending requests. Each holder relays the existing proof through the normal L2 transport. Recipients validate and persist it using their usual message handler. Financial execution requires all three order stores to agree.

The table reports actual process exits immediately after the first or second SQLite commit for order four, during propagation of block three. Replica IDs start at zero. Time is measured in simulation ticks since the first certified hold in batch three. On v2 both commits occurred in tick 272. All journals were at height two. The workload had four batches, twelve payments and a burst of 720 profile requests.

All six fresh processes restored the reference order, economic state and balances with eight successful transfers and four rejections. Six additional replays kept identical order stores and unique credits by transaction, recipient and amount. The driver fails on any new owner signature or ordering round. Six altered inputs per case were rejected before dispatch, covering a single vote, invalid signature, stale certificate, wrong parent, missing pending request and altered processing history. Each variant also survived a second hard exit during repair. Replicas 0 and 1 held the certificate after the first missing copy was restored. With three journal entries already committed, the next process recovered the last copy and matched the financial control.

All 197 shared tests and four publication tests passed. The 33 notice scenarios reproduced their archived JSON byte for byte. All comparison fields from 24 default runs with and without faults matched the reference.

The lab can inspect all three stores. Recovery reopens copies of intact data with the original scenario and fresh audit journals. In-flight profile queries and network queues are outside the replay. Power loss, storage failure and network partitions remain untested here. Next, stop during voting before any complete certificate has been saved.

## Megismétlés / Reproduction

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/05ced5d16635c3624f723f969f9a184c89febe21) · Python 3.12 · NetworkX 3.4.2

Új kimeneti útvonalakat használj a dokumentumot tartalmazó verzió gyökeréből. Use fresh output paths from the repository root at this revision.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/partial_order.py order-run
cmp experiments/system_address/partial_order.json order-run/partial_order.json
python -B -m unittest discover -s experiments/system_address -p test_publication_overlap.py -v
python -B experiments/hold_notice/integrated.py notice-control
cmp experiments/hold_notice/integrated.json notice-control/integrated.json
python -B ucsn.py suite --out order-control
```
