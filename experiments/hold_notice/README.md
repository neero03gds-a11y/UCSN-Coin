# Igazolt foglalás és helyreállítás · Hold notice and recovery

2026-12-15 · [Prototípusok](../../docs/prototype/README.md) · [English guide](../../docs/prototype/README.en.md) · [Kísérlet / Experiment](notice.py) · [Ellenőrzés / Audit](compare.py) · [Adatok / Results](summary.json)

[Következő kísérlet · Nyugta, tartalékút és 36 mérés / Next experiment · Acknowledgements and failover](FALLBACK.md)

**A fogadó már a jóváírás előtt ellenőrizheti és megőrizheti a foglalás igazolását.** A három hálózaton a közvetlen kézbesítés bizonyult a leggyorsabbnak. A v2 elkülönített útvonala a többi rendszer azonos útvonalánál gyorsabb volt, de az átjáró és a fogadó közötti utolsó szakasz megmaradt.

**The recipient can verify and retain the reservation proof before credit.** Direct delivery was fastest on all three meshes. The dedicated v2 system path beat the other systems' relay routes but still required a final hop sequence from gateway to wallet.

## A javaslat és a mérés határa / Proposal and scope

A javasolt fizetési garancia kezdőpontja a fogadó által ellenőrzött és tartósan rögzített igazolás. A kísérletben ekkor „Igazolt foglalás, jóváírásra vár” állapot jelezhető. A címzett elkölthető egyenlegét csak a rendes CREDIT növeli. Az azóta elfogadott [kötelező teljesítés](COMMITMENT.md) az igazolt foglaláshoz és indításhoz kötődik. Külön igazolást igényel a tartós zárolás, a kézbesítés visszaigazolása és a végleges teljesülés hosszan tartó hálózati szakadás után is.

The proposed guarantee would begin on verified, durable receipt. This experiment supports a pending status. Only the normal CREDIT increases spendable funds. The subsequent [mandatory settlement decision](COMMITMENT.md#english) applies after certified hold and launch.

1. A 0. replika a két hiteles szavazattal igazolt HOLD után az eredeti aláírt kérelmet, a teljes foglalási tanúsítványt és az aktuális L2-sorrend gyökerét hitelesített borítékban továbbítja. A tranzakcióazonosító önmagában kevés a helyreállításhoz. A sorrendgyökér és a tárca előző állapotának lenyomata adja a kontextust. Külön falióra-időbélyeg nincs.
2. A fogadó ellenőrzi a címzettet, a díjakat, az összeget, az eredeti kérelmet, az aláírásokat és az adott köteghez tartozást. A helyi SQLite-adatbázisba ugyanaz a döntés egyszer kerülhet be. A fogadó a laborban ismeri a hiteles köteget és a tesztkulcsokat.
3. A helyreállítási próbában a 2. replika minden sikeres foglalásnál elveszíti a döntéshez szükséges B válaszokat. Az eredeti két replika megőrzi a bizonyítékot. A fogadó bezárja, újranyitja és kiolvassa az adatbázist, majd az üzenetet visszaküldi. A lemaradt replika ellenőrzi, hogy pontosan ez a következő művelete, és a meglévő [catch_up](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_replica.py) eljárással pótolja a hiányzó foglalást. A terhelés és a jóváírás a normál úton folytatódik.
4. A próbában a visszaküldést a hibaforgatókönyv azonnal indítja. A hibafelismerés, az időtúllépés és a nyugtázás hálózati költsége nincs benne. A teljes hálózat vagy a már igazolt sorrend elvesztését nem vizsgáltuk.

Replica 0 sends the signed request, two-vote HOLD certificate and batch root. The recipient checks the envelope, owner, destination, amount, charges, order membership and certificate before committing once to SQLite. In repair trials replica 2 loses its B responses for each successful hold. The recipient returns the proof from a reopened database. The lagging replica checks its next command and installs the missing hold with the existing catch-up method before normal debit and credit. The harness triggers recovery immediately. It assumes retained quorum state, known batch context and public fixture keys. Failure detection, timeouts, acknowledgements and recovery from total state loss are outside the measurement.

## Módszer / Method

A [rögzített laborverzió](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d5d899c3fc25e2c06e0df145e5c0e24cceea1ee3/simulations/computational/system_lab) `dag8` bemenetét két ponton módosítottuk. A 0. tárca 10 UCSN-ről indul, a 0. utalás 5 UCSN az 1. tárcának, 0,025 UCSN jutalékkal. Azonos kontrollt futtattunk minden változaton. Mag 402, 64 blokkfogadó, három tárcareplika, futásonként 14 blokk, 28 sikeres utalás és 14 tervezett elutasítás. A C6 külön terhelés.

The matched `dag8` fixture changes wallet 0's opening balance to 10 UCSN and transaction 0 to 5 UCSN for wallet 1 with a 0.025 UCSN levy. Seed 402, 64 block peers, three wallet replicas, 14 blocks, 28 accepted and 14 rejected requests per run. C6 is separate.

| Mód / Mode | Útvonal és hiba / Route and fault |
|---|---|
| off | Értesítés nélküli kontroll / No notice, no fault |
| direct | Közvetlen USER út a fogadóhoz a hálózat legrövidebb útvonalán / Shortest USER path to the recipient |
| system | SYSTEM 0 → 1, majd USER a tárcáig / System relay to gateway 1, then USER to wallet |
| peer | Hiányzó foglalás pótlása közvetlenül egy másik replikától, értesítés nélkül / Same fault, peer certificate over SYSTEM, no wallet notice |
| recover | SYSTEM értesítés és a fogadótól visszaolvasott bizonyíték az átjárón keresztül / Relayed notice and return via gateway |
| direct_recover | Közvetlen értesítés és közvetlen visszaküldés a 2. replikának / Direct notice and direct proof return to replica 2 |
| lost | Az összes értesítés elveszik a fogadónál tárolás előtt / All relayed notices dropped before storage |

## 21 futás / 21 trials

A B az éleken összesen továbbított bájt, a CPU a szimulált msu. A két százalékos oszlop a saját `off` állapothoz képest mutatja a változást. A kézbesítés a HOLD és a fogadó tartós mentése között eltelt időrések mediánja. Az előny az azonos elszámolási ablak kezdetétől számított, értesítés nélküli kontroll CREDIT időpontja mínusz a mentés ideje. Így az értesítés okozta lassulás nem növeli a kimutatott előnyt. A táblázatban pont a tizedesjel.

B counts bytes across every link. CPU is simulated msu. Percentages use each variant's `off` totals. Delivery is the median ticks from HOLD to durable receipt. Lead is the median paired difference between control CREDIT and receipt time, relative to each settlement window's start. The control prevents delayed settlement from inflating the benefit.

| Rendszer / Variant | Mód / Mode | Ticks | B | CPU | Δ B | Δ CPU | Kézbesítés / Delivery | Előny / Lead |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | off | 8866 | 54270532 | 326581600 | 0.00% | 0.00% | – | – |
| R2-P9 v1 | direct | 8984 | 54522576 | 328581600 | 0.46% | 0.61% | 5 | 126.5 |
| R2-P9 v1 | system | 9247 | 55101040 | 332341600 | 1.53% | 1.76% | 14 | 112.5 |
| R2-P9 v1 | peer | 9146 | 54823816 | 330053600 | 1.02% | 1.06% | – | – |
| R2-P9 v1 | recover | 9684 | 55931044 | 338213600 | 3.06% | 3.56% | 14 | 105 |
| R2-P9 v1 | direct_recover | 9132 | 54701708 | 330277600 | 0.79% | 1.13% | 5 | 124 |
| R2-P9 v1 | lost | 9247 | 55101040 | 332229600 | 1.53% | 1.73% | – | – |
| R2-P9 v2 | off | 4545 | 28719112 | 190501600 | 0.00% | 0.00% | – | – |
| R2-P9 v2 | direct | 4652 | 28971156 | 192501600 | 0.88% | 1.05% | 6 | 52 |
| R2-P9 v2 | system | 4758 | 29157624 | 194021600 | 1.53% | 1.85% | 9 | 46.5 |
| R2-P9 v2 | peer | 4629 | 28903372 | 191957600 | 0.64% | 0.76% | – | – |
| R2-P9 v2 | recover | 5055 | 29596892 | 197653600 | 3.06% | 3.75% | 9 | 41.5 |
| R2-P9 v2 | direct_recover | 4800 | 29149280 | 194197600 | 1.50% | 1.94% | 6 | 49.5 |
| R2-P9 v2 | lost | 4758 | 29157624 | 193909600 | 1.53% | 1.79% | – | – |
| DAG-2 | off | 8866 | 54187120 | 326579360 | 0.00% | 0.00% | – | – |
| DAG-2 | direct | 8984 | 54438660 | 328579360 | 0.46% | 0.61% | 5 | 126.5 |
| DAG-2 | system | 9247 | 55017376 | 332339360 | 1.53% | 1.76% | 14 | 112.5 |
| DAG-2 | peer | 9146 | 54739900 | 330051360 | 1.02% | 1.06% | – | – |
| DAG-2 | recover | 9684 | 55847128 | 338211360 | 3.06% | 3.56% | 14 | 105 |
| DAG-2 | direct_recover | 9132 | 54618044 | 330275360 | 0.80% | 1.13% | 5 | 124 |
| DAG-2 | lost | 9247 | 55017376 | 332227360 | 1.53% | 1.73% | – | – |

### A helyreállítás külön költsége / Incremental recovery cost

A 28 sikeres utalás mindegyikénél ugyanazt a hibát idéztük elő. Az első két különbség az azonos útvonalú tiszta értesítéshez, az utolsó három az azonos hibát másik replikától javító `peer` futáshoz viszonyít. A negatív szám megtakarítás. Az esetek 100%-os hibaaránya terhelési próba.

All 28 accepted transfers encounter the fault in each recovery trial. The first two deltas compare with the matching notice-only route. The last three compare with peer repair under the same fault. Negative numbers indicate savings. The 100% fault rate is a stress case.

| Variant | Mode | Δ B vs notice | Δ msu vs notice | Δ B vs peer | Δ msu vs peer | Δ ticks vs peer |
|---|---|---:|---:|---:|---:|---:|
| R2-P9 v1 | recover | 830004 | 5872000 | 1107228 | 8160000 | 538 |
| R2-P9 v1 | direct_recover | 179132 | 1696000 | -122108 | 224000 | -14 |
| R2-P9 v2 | recover | 439268 | 3632000 | 693520 | 5696000 | 426 |
| R2-P9 v2 | direct_recover | 178124 | 1696000 | 245908 | 2240000 | 171 |
| DAG-2 | recover | 829752 | 5872000 | 1107228 | 8160000 | 538 |
| DAG-2 | direct_recover | 179384 | 1696000 | -121856 | 224000 | -14 |

Az 5 UCSN-es v2 esetben a közvetlen értesítés a 114. időrésben létrejött foglalásról a 120. időrésben érkezett meg. A jóváírás a 178., a blokkterjesztés vége a 261. időrésben volt. A kontrollban a jóváírás a 172. időrésre esett. A közvetlen javításnál ugyanezek a lépések 119, 125, 188 és 271, a foglalás helyreállítása 130. A 28 teljes értesítés tárolt tartalma összesen 50 668 bájt, SQLite-többlet nélkül.

For the v2 5 UCSN direct trial, hold, receipt, credit and block completion occurred at ticks 114, 120, 178 and 261. Control credit occurred at 172. With direct recovery these times were 119, 125, 188 and 271 with repair at 130. The 28 stored messages total 50,668 bytes excluding database overhead.

## Ellenőrzések és korlátok / Checks and limits

- A 21 futás sorrendje, pénzügyi eredménye és helyreállított egyenlege megegyezett. A tanúsítványok és a teljes naplók lenyomata változhat. Az üzenetből végzett 168 javítás mindegyike sikerült. A második alkalmazás nem módosította az állapotot. Az elvesztett 84 értesítés mellett a jóváírások rendben lezárultak. Az elutasított kérelmekhez nem készült foglalási igazolás.
- A kontrollok ellenőrzik a hibás összeget, címzettet, sorrendet, köteggyökeret, aláírásokat, hiányos szavazást és ismételt mentést. Az ismételt helyi ellenőrzések külön tesztek, többletcsomag nélkül.
- A [labor](../../simulations/computational/system_lab/network.py) töredezési, port-, él- és CPU-korlátait használjuk. Az ellenőrzés és mentés együtt 4000 msu, az újraolvasás és a helyreállítás további 4000–4000 msu a csomagkezelésen felül. Ezek feltételezett egységárak. A szakaszok között a labor kiüríti a várólistákat. A mérés egy topológiára és fix átjáróra érvényes. Fizikai energiafogyasztás, forintköltség és éles véglegesség nem következik belőle.
- Javasolt következő próba a közvetlen alapút és kieséskor az elkülönített tartalékút összevetése több átjáróval, folyamatos terheléssel. A mért eredmények alapján a normál működésben a közvetlen kézbesítés kedvezőbb.

All 21 trials matched in order, financial outcomes and restored balances. Witness and journal hashes can differ. All 168 recipient-based repairs succeeded. Reapplying the certificate did not change state. All 84 lost notices left credit intact. Negative controls cover malformed or mismatched proofs, quorum, destination, batch, signatures and duplicate storage. The existing lab's framing, port, link and CPU limits apply. Verification plus storage costs one model job of 4,000 msu, reopening and installing a proof add one job each, beyond packet transport. The runner drains queues between phases. A single topology and fixed gateway cannot establish live finality, electricity use or monetary cost. A direct primary path with relay fallback remains to be tested under sustained load.

## Megismétlés / Reproduction

Python 3.12 · NetworkX 3.4.2 · új kimeneti mappa / fresh output directory

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/hold_notice/compare.py notice-results
python -B experiments/hold_notice/compare.py notice-results --audit-only
```

A `notice-results/summary.json` tartalma összevethető a [mentett eredménnyel](summary.json). A `row.json` fájlok az összes tranzakció időpontjait tartalmazzák. / Compare the generated summary with the [recorded result](summary.json). The per-run `row.json` files retain timing for every successful transaction.
