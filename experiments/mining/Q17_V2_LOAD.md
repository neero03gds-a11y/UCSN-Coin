# Q17 · A poolpróba a v2 külön rendszerútvonalán

2026-12-16 · [English](#english) · [Szállítási adapter](q17_system_transport.py) · [Mérőprogram](q17_v2_load.py) · [Nyers adatok](q17_v2_load.json) · [Korábbi H3 próba](Q17_NEIGHBOR_PROBE.md)

Az előző Q17 kísérlet H3 figyelője ugyanazt a 45 bájtos kérést adja át a hálózati adapternek, amelyet az első gyanúnál előállít. Egy sikeres ellenőrzés négy tényleges SYSTEM üzenetet továbbít: kérdező → második szomszéd → pool, majd pool → szomszéd → kérdező. A három szerep a labor bejegyzett 0, 1, 2 végpontja. A második szomszéd csak kérésre keresi fel a poolt. A poolhoz érkezés után elérhető első megfelelő, újabb feladathoz tartozó aláírt AuxPoW-részmunkát használjuk. A kérelmet és a választ a Mesh saját kódolója, darabolója, CPU-sora, port- és élütemezője továbbítja. A fogadó újra ellenőrzi a választ. A siker határideje a kérés elküldésétől számított 120 natív laboridőrés, beleértve a megfelelő részmunkára várást.

A v2 minden egyes SYSTEM-lépésnél ellenőrizte a külön élt, a USER és BLOCK osztály pedig az alapgráfon maradt. Egy teljes kérés–válasz kilenc különböző élt használt a húszból. A v1 és DAG-2 ugyanazokat a logikai köztes állomásokat köti össze az 536 alapélen. A három változat együtt szerepel a mérésben. A v2 eredeti 556 éles konfigurációját használtuk, az összes fizikai kerethely kiegyenlítése nélkül.

## Terhelés és eredmény

Profilonként három véletlenmaggal négy-négy H3-észlelést játszottunk vissza. Egy páros mérésben azonos az észlelés ideje, kérése, a pool számára elérhető részmunkák teljes idősora és a felajánlott háttérforgalom. Késve érkező kérés miatt a pool későbbi mintát választhat. A forgalom a kérés előtt 48 időréssel indul, és a 120. időrésben is kap új bemenetet (169 beadási időpont). Ezután minden sor kiürül, így a már feladott, de elkésett válasz is elkülöníthető a válasz nélkül lejárt kéréstől. A határon történt beérkezés időben teljesítés.

| Profil | Utalásbeadás / blokkismétlés / további L2 üzenet | V2 időben | V2 medián / maximum, időrés | V1 és DAG-2 időben (külön-külön) |
|---|---:|---:|---:|---:|
| Üres kontroll | 0 / 0 / 0 | 12/12 | 39,5 / 77 | 12/12 |
| Vegyes | 57 / 6 / 0 | 12/12 | 41 / 79 | 12/12 |
| Nagy | 85 / 15 / 0 | 12/12 | 73 / 119 | 0/12 |
| Nagy + fizetési egyeztetés | 85 / 15 / 296 | 0/12 | – | 0/12 |
| Túlterhelés | 169 / 22 / 0 | 0/12 | 267 / 267 | 0/12 |

A tranzakcióoszlop aláírt utalási kérelem beadásait számolja, egyenként három címzettel. Minden blokkismétlés 17 keretben terjed a 64 csomópontú fán, 1071 kerettovábbítással. Az előkészítés a repó eredeti forgatókönyvének első fizetési kötegéből kiadott és 64 csomóponton elfogadott blokkot, valamint annak hitelesített bemeneteit használja. A terhelési futások ezeket a bájtokat ismétlik. A teljes elszámolás és a blokk létrehozása az előkészítő futásban történik. Az L2-es profil egy tényleges laborfutás fizetési protokollüzeneteinek feladási időpontjait és tartalmát is visszajátssza ugyanabba a SYSTEM osztályba. Azonos küldőt és címzettet, valamint helyi kézbesítéseket is megőriz. Ez meghatározott egyidejű terhelés; a futás nem állítja, hogy minden megismételt utalást újrakönyveltek vagy minden blokkismétlés új blokk.

A nagy terhelésnél a v2 mediánja 73, a leglassabb válasz 119 időrés volt. A közös hálózatokon mind a 12 válasz elkésett (medián 127,5; maximum 149). Az azonos nagy terhelés mellé adott 296 L2 rendszerüzenet azonban a v2-ben mind a 12 kérelmet késleltette. A kérés a poolhoz a 214–231. időrésben ért el, ezért lejárat előtt válasz sem indulhatott. Ebben a profilban a Q17-keretek natív élre sorolása és továbbítása között a maximális várakozás 0 időrés volt. A terhelt közös csomóponti CPU-sor a következő hálózati lépés vagy kézbesítési callback előtt várakoztatta őket. A Q17 ugyanazt a CPU-ütemezést kapta, mint a többi üzenet.

A 169 utalásbeadásból és 22 blokkterjesztésből álló túlterhelésnél a v2 négy igazolt válasza 267 időrés után érkezett meg, nyolc kérés válasz nélkül lejárt. A táblázat mediánja és maximuma az érkezett válaszokra vonatkozik. A bizonytalan vagy késői ellenőrzésből a rendszer nem állapít meg poolleállást, és nem módosít nehézséget.

**Ellenőrzés.** A futtató a teljes háttérforgalom beérkezését, az osztályok élhasználatát, a Q17 és az L2 lépésszámát és a port/él korlátokat is ellenőrzi. Azonos bemenet mellett a v1 és DAG-2 szállítási kontrolljának minden mérőszáma megegyezett. A célzott tesztek a régi/idegen részmunkát, az oda-vissza utat, a késést, a lejáratot, a USER/BLOCK élkorlátozást és a gyanú nélküli működést vizsgálják.

Futtatás a repó gyökeréből Python 3.12.16, NetworkX 3.4.2 és cryptography 50.0.0 környezetben:

```bash
python -B ucsn.py q17_load > q17-results.json
python -B -m unittest discover -s experiments/mining -p test_q17_system_transport.py
```

A mérés a Q17-kérés feladásától a válasz ellenőrzéséig tart. A célblokköz 240 időrés. Ezek mérési egységek, kalibrált másodpercérték nélkül. Az értesítés okát és a pool munkáját szintetikus minta adja. Az aláírás és a munkabizonyíték ellenőrzése fut, de nincs hozzá külön, hardveren kalibrált CPU-költség. A végpontok és a hálózati topológia rögzítettek. A 12 ismétlés a konkrét terhelésen belüli változást mutatja. Más fizikai hardverre vagy éles válaszidőre ebből nem adható garancia.

<a id="english"></a>

## English

The existing H3 suspicion now hands its original Q17 request to a Mesh SYSTEM adapter. Both legs in each direction use the native v2 registry. A full exchange uses nine of twenty dedicated directed edges. USER ingress and block multicast stay on the base graph. The v1 and DAG-2 controls use shared edges. A request requires a new locally recognized mining job and a verified signed share. One alternate neighbor contacts the pool on demand. Time is measured in native simulation slots, with a 120-slot inclusive deadline.

The table reports on-time counts out of 12 per profile and median/max latency for replies that arrived, including late arrivals. Background traffic replays signed payment ingress and frames of a block originally accepted by all 64 lab peers. The heavy L2 case additionally replays recorded payment-protocol SYSTEM traffic. Inputs are paired across transports, with four work traces for each of seeds 402–404. All ingress copies, multicast fragments and injected control messages must drain. The benchmark measures transport and modelled CPU contention, not live mining, repeated financial settlement or wall-clock latency. Reproduce with the commands above. See the JSON for individual stages and late or unresolved outcomes.
