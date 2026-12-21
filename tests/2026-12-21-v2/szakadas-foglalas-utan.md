# Szakadás a foglalás után · S05 v2 · 2026. december 21.

A címzett végpontjának leválasztása után mind a 18 érintett utalás automatikusan megjelent a címzettnél, miután helyreállt a kapcsolat. A címzett elkölthető egyenlege a szakadás alatt nem nőtt. A küldő foglalása a küldő node-ján a végleges terheléssel ért véget.

| Szavazói kapcsolatok | Tervezett szakadás | Tényleges szakadás | Küldő foglalásának teljes ideje | Címzett függő jóváírásának teljes ideje | Helyreállítástól a cél-node jóváírásáig | Helyreállítástól az igazolt kliensértesítésig | Azonos végleges nyugta mind a 9 node-on |
|---|---:|---:|---:|---:|---:|---:|---:|
| Helyi | 1 s | 1,005 s | 0,242 s | 1,039 s | 32 ms | 37 ms | 3/3 |
| Helyi | 5 s | 5,005 s | 0,277 s | 5,110 s | 104 ms | 109 ms | 3/3 |
| Helyi | 15 s | 15,004 s | 0,230 s | 15,065 s | 56 ms | 59 ms | 3/3 |
| Késleltetett szavazók | 1 s | 1,006 s | 1,441 s | 1,449 s | 435 ms | 440 ms | 3/3 |
| Késleltetett szavazók | 5 s | 5,005 s | 1,434 s | 5,086 s | 73 ms | 79 ms | 3/3 |
| Késleltetett szavazók | 15 s | 15,005 s | 1,432 s | 15,164 s | 157 ms | 161 ms | 3/3 |

A táblázat cellái három ismétlés mediánjai. A próba egy Linux-gépen, kilenc S05 v2 node-folyamattal futott, három szavazóval és hat replikával. A két végpont közötti legrövidebb út öt ugrás volt (0 → 1 → 3 → 4 → 5 → 6), ez egyben a topológia átmérője. Háttérben futó olvasóterhelés nem volt. A 6. node egyetlen szomszédja az 5. node volt. Egy átlátszó, helyi TCP-kapcsoló bontotta az 5–6 élen az éppen nyitott kapcsolatokat, és a szakadás alatt minden új peer-kapcsolatot visszautasított. A mérőkliens közvetlenül figyelte mindkét oldalt. Ezen a felületen állapotot és nyugtát kérdezett le, blokkot nem továbbított.

**A mérés kezdete és vége.** Minden utalás 10 000 atomot küldött, így 50 atom jutalékkal és 5 atom üzemeltetési díjjal a küldőnél 10 055 atom került foglalásba. A mérőkliens a 6. node aláírt, foglalást jelző válaszán ellenőrizte a hálózatot, a konkrét utalást, a címzettet és a foglalási szavazatokat, majd elvágta a kapcsolatot. A szakítás után és közvetlenül a visszakapcsolás előtt a címzett változatlan igazolt egyenleggel és pontosan 10 000 atom függő jóváírással rendelkezett. A szakítás során esetenként 4–74 peer-kapcsolatot utasított vissza a kapcsoló. A számlálás a fogadóoldali végleges állapot észlelése előtti, igazoltan megszakított eseteket tartalmazza.

**Foglalás és jóváírás.** A küldőnél a legalább két szavazattal igazolt, külön foglalás helyi mentésétől a végleges terhelésig mértünk. A címzettnél az ugyanilyen foglalás mentésétől a saját helyi végleges jóváírásáig tartott a függő állapot. A visszakapcsolástól külön mértük a fogadó node állapotváltozását és a címzett kliensének sikeres nyugtaellenőrzését. A monotón időbélyegek közös gépi órából származnak. A végpontok életben maradtak, az eredeti utalást csak egyszer küldtük be a teljesülés előtt. Miután a kilenc node végleges blokkja, egyenlege és nyugtája egyezett, ismét benyújtottuk ugyanazt az aláírt utalást: minden alkalommal az eredeti nyugta érkezett, új terhelés nélkül.

**Miért volt két sorozat?** A közvetlen helyi szavazói kapcsolatoknál mind a kilenc alkalommal a küldő már véglegesen terhelt, amikor a távoli kliens külön foglalási üzenete kiváltotta a vágást. A második hálózaton minden szavazóközi kérés és válasz irányonként 300 ms beállított késleltetést kapott, végig, a vágástól függetlenül. A vezérlő ismét a címzettnél ténylegesen beérkezett foglalásra reagált. Ebbe a sorozatba csak azokat a vágásokat számoltuk be, amelyek a három szavazó **legelső végleges helyi könyvelése előtt** történtek. A vágás és az első szavazói véglegesítés között 61–706 ms telt el. A helyi sorozatban 0, a szigorúbb időzítésű sorozatban 1 további, a feltételt nem teljesítő kísérlet szerepel a nyers adatokban. Mindkét sorozat önálló, friss teszthálózatról indult.

**Következtetés a fedezet mérlegeléséhez.** A szigorúbb sorozatban 9/9 esetben a küldő foglalása már a cél-node visszakapcsolása előtt végleges terheléssé vált. A címzett az igazolt foglalás összegét csak a helyi véglegesítés után költhette el. A működő szavazói többség mellett az 1–15 másodperces végponti szakadás a fogadó egyenlegének frissülését késleltette. A szavazói többség elvesztése vagy a hálózat tartós kettéválása külön eset, ezekre ez a mérés nem ad teljesítési határidőt.

[Nyers időbélyegek, egyenlegek és nyugták](szakadas-foglalas-utan.json) · [A mérőprogram és a TCP-kapcsoló](https://github.com/neero03gds-a11y/UCSN-Coin/blob/6a205030d58deb860788861e227d00566a3257b0/experiments/testnet/reader_scale/partition_after_hold.py).

A kísérlet megismétléséhez a hivatkozott prototípus repójának gyökeréből, a node függőségeivel futtathatók az alábbi parancsok.

```sh
python -B experiments/testnet/reader_scale/partition_after_hold.py --output /tmp/ucsn-local-cut.json
python -B experiments/testnet/reader_scale/partition_after_hold.py --voter-delay-ms 300 --output /tmp/ucsn-delayed-cut.json
```
