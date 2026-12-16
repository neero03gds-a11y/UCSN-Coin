# Q15 · BTC-AuxPoW, KAWPOW és RandomX egy hálózaton

2026-12-16 · [English](#english) · [Meglévő kontroll](DUAL.md) · [Q15](../../docs/prototype/QUESTIONS.md#q15) · [Aktivitási ablakok összehasonlítása / Activity-window comparison](Q15_WINDOWS.md)

Az algoritmusonkénti nehézségállítás a vizsgált környezetben megőrizte a kiválasztott hosszú távú blokkarányokat. Az egyenlő harmadok és az aktivitást figyelő 64 blokkos ablak kísérleti értékek. A próba nem választ éles algoritmust, jutalékszabályt vagy egyesített bányászati partnert.

## Mit futtattunk?

A [bizonyítékpróba](q15_multi_proofs.py) három egymásra épülő helyi blokkfeladaton egyszerre indította a meglévő szintetikus Bitcoin-AuxPoW előállítót, a Ravencoin KAWPOW referenciafüggvényét és a RandomX CPU-megvalósítását. Mindhárom feladathoz mindhárom bizonyíték elkészült és ellenőrizhető volt. A következő feladathoz szándékosan mindig másik mód bizonyítékát választottuk. Két külső referenciavektor egyezett. A kilenc más feladathoz rendelt és kilenc módosított bizonyítékot az ellenőrző elutasította. [Bizonyítékok](q15_multi_proofs.json)

A KAWPOW referencia CPU-n futott, a RandomX könnyű ellenőrző módban, a szülőblokk mesterséges adatokkal. A mérés egy helyi feladat- és bizonyítékkezelő programban futott. A hárommódú teljes node-integráció, a fizikai GPU/ASIC, a Windowsos együttes terhelés, a fogyasztás, az élő pool, az átviteli késés, a több egyidejű érvényes blokk és az egyenlegkönyvelés kívül esik ezen a mérésen. A lenti blokkidők kizárólag a külön hálózati modellből származnak.

## Blokkidő és blokkarány

A [modell](q15_multi_capacity.py) a tárolt [kézi igazításos kontrollt](capacity.json) a 402-es maggal pontosan reprodukálja. Az alábbi új összevetés automatizált, Q17-jellegű igazítást alkalmaz a kétmódú kontrollon és mindhárom algoritmuson is. A közös szabályt azonos véletlenszámokkal futtattuk. A két- és hárommódú változat minden megfigyelési ablakban azonos otthoni összarányt és blokkidőt adott.

| Szabály | Pool előtt (T) | Pool mellett, beállva (T) | Otthoni blokkok a belépés első 8 blokkjában | Otthoni blokkok beállva | Kiesés utáni első blokk (T) | Tartós kiesés (T) |
|---|---:|---:|---:|---:|---:|---:|
| Önálló SHA-256d + AuxPoW, közös nehézség | 1,000 | 1,002 | 10,30% | 10,04% | 10,05 | 1,002 |
| Három algoritmus, közös nehézség | 1,000 | 1,002 | 10,30% | 10,04% | 10,05 | 1,002 |
| Külön nehézség, állandó ⅓-os célarányok | 1,500 | 1,003 | 8,69% | 66,68% | 1,51 | 1,504 |
| Külön nehézség, célarány az aktív ágak között | 1,000 | 1,003 | 11,96% | 66,68% | 1,51 | 1,003 |

T a megcélzott átlagos blokköz. Az időoszlopok átlagok. Az aktív ágakra számoló változatban a beállt megoszlás BTC 33,32%, GPU 33,33%, CPU 33,35%. Az alkalmazott blokkarány algoritmusra vonatkozik. A hardver tulajdonosa és a gép típusa a bizonyítékból nem derül ki. Az „otthoni” a modellben szereplő helyi résztvevők együttes blokknyerése. A futás nem mér energiaarányos díjazást, pénzügyi megtérülést vagy garantált blokkarányt rövid időszakokra.

**Módszer.** Négy véletlenmag, magonként 192 független pálya. Pályánként 512 blokk pool nélkül, 512 bekapcsolt poollal, majd 512 pool nélkül. A szakaszok blokkhatáron váltanak. A beállt értékek az adott szakasz utolsó 256 blokkjának adatai (196 608 blokk változatonként és szakaszonként). Az első blokk átlaga 768 eseményből származik. A találatok független Poisson-folyamatok. Azonos kiinduló célértékek mellett az otthoni effektív találati intenzitás 0,6 GPU + 0,4 CPU, a poolé 9. Ezek közös referencia-nehézségre megadott, feltételezett találati ráták, nem nyers hash/s mérések.

**Igazítás.** Közös célértéknél bármely blokk frissíti a közös nehézséget. Külön célnál egy ág következő blokkjának célértékét csak az adott ág elfogadott blokkjai frissítik. A számítás az adott ág elvárt blokközében méri az eltérést, 8 ilyen intervallumos felezési idővel és időközkorláttal, 1/256 oktávos lépésekkel. Ez lebegőpontos eseménymodell. A kísérleti adaptív változatban az előző 64 hálózati blokkban legalább egyszer látott ágak súlyaival normálunk. Egy visszatérő ág azonnal küldhet munkát. Ritkán találó aktív ágat az ablak átmenetileg távollévőnek tekinthet; ez a paraméter még vizsgálandó.

**Érzékenység.** Állandó harmadolással a beállt otthoni arány 3×, 9× és 27× belépő poolnál egyaránt 66,7% körül maradt. A belépés első nyolc blokkjában ugyanez rendre 20,4%, 8,7% és 3,1% volt. A 20% BTC, 40% GPU, 40% CPU célarány külön próbájában a helyiek beállva 80,0%-ot értek el, folyamatos BTC-kiesésnél az átlagos blokköz 1,25 T lett. Azonos harmadok és 90:10 helyi referencia-kapacitás mellett is körülbelül egy-egy harmadot ért el a GPU és a CPU. [Teljes eredmények, szórási hibák és 95. percentilisek](q15_multi_capacity.json)

<a id="v2"></a>
## R2-P9 v2 blokkfogadás és Bitcoin Core regtest

A választható `q15-multi-v2-lab-v1` profilban az érvényes blokkhoz az aláírt UCSN-jelölt, a genezishez kötött hálózatazonosító és a helyi célérték alapján ellenőrzött bizonyíték kell. A három mód neve `aux`, `kawpow` és `randomx`. Minden fogadó a saját blokktárolójába írás előtt ellenőriz, és az üres adatbázisból induló helyreállítás újra elvégzi ezt az ellenőrzést. A próba az előző háromalgoritmusos labor rögzített, könnyű célértékét használja (2²⁵⁵ − 1). A KAWPOW referencia CPU-n fut a nulladik epochban, az aláírt blokk sorszámával. A RandomX könnyű ellenőrzőmódjának kulcsa a hálózati manifest SHA-256 lenyomata. A hálózati nehézség és az ágarányok külön mérés tárgyai.

Két menetben három egymást követő, különböző termelőhöz tartozó blokk készült. Az egyik menet szintetikus BTC-szülőt használt, a másikban külön bányászfolyamat a Bitcoin Core 28.1 helyi regtest-csomópontjától kapott sablont. A bányász az UCSN-feladatot az első, kizárólag coinbase tranzakciót tartalmazó szülőblokkba kötötte. Ugyanaz a fejléc teljesítette a Bitcoin sablonjának és az UCSN-feladatnak a célértékét. A `submitblock` után az aktív regtest-láncról visszaolvasott teljes blokk bájtra egyezett az UCSN-ben ellenőrzött fejléccel és coinbase-zal. A szülőtranzakció nulla értékű kimenete miatt nem történt BTC-kifizetés.

| Elfogadott UCSN-blokk | Eredeti bizonyíték | Ugyanahhoz a blokkhoz beadott másik érvényes bizonyíték | Alapjutalom |
|---|---|---|---:|
| 1. | BTC-AuxPoW | KAWPOW | 50 UCSN |
| 2. | KAWPOW | RandomX | 50 UCSN |
| 3. | RandomX | KAWPOW | 50 UCSN |

A három szavazó és a két egyező naplóból felépített negyedik node ugyanazt a három blokkot fogadta el. Az ismételt beadás és az ugyanarra a blokkra adott eltérő érvényes bizonyíték után is egyszer járt alapjutalom: menetenként összesen **150 UCSN**. A naplórekordok és a végső egyenlegek egyeztek. A módosított coinbase-t, KAWPOW mixet és RandomX lenyomatot az ellenőrzők elutasították. Új tesztaláírásokkal ellátott hibás naplónál a helyreállítás az érintett blokk könyvelése előtt leállt. A külön Python-folyamatban újranyitott három replika Bitcoin RPC nélkül is ugyanazt a lezárást igazolta.

A regtest szülőblokkja `56f787d9d85daf6cf6427f8c8580c11c6ce4a841664eae9b0ba1feedd9f9f9c6`, a harmadik v2-lezárás `e1a3fe5f59d0f36455b4a757921dc92303e21faf8082124123eda9ba0cbb6ecf`. A szintetikus kontroll külön naplóláncot és azonos pénzügyi eredményt adott. A Bitcoin-próba friss, elkülönített regtest-adatkönyvtárban fut, külső társak nélkül.

[Blokkellenőrző](q15_v2_work.py) · [Regtest-bányász](q15_parent.py) · [Három mód, nyugtázott Bitcoin-blokk, jutalom és helyreállítás](test_q15_v2.py)

## Reproduction

Run in this directory using Python 3 and NumPy (tested with NumPy 2.3.5). The native smoke test uses x86-64 Linux, GCC/G++, two pinned source checkouts and no external mining endpoint.

```sh
python q15_multi_capacity.py > /tmp/q15-capacity.json
git clone https://github.com/tevador/RandomX /tmp/q15-randomx
git -C /tmp/q15-randomx checkout 102f8acf90a7649ada410de5499a7ec62e49e1da
git clone https://github.com/RavenProject/Ravencoin /tmp/q15-ravencoin
git -C /tmp/q15-ravencoin checkout 6d48ae0175b10283248146ae3080e2ba70966739
bash q15_native/build.sh /tmp/q15-randomx /tmp/q15-ravencoin /tmp/q15-native
python q15_multi_proofs.py /tmp/q15-native > /tmp/q15-proofs.json
cmp /tmp/q15-proofs.json q15_multi_proofs.json
cmp /tmp/q15-capacity.json q15_multi_capacity.json
```

<a id="english"></a>
## English

The proof harness concurrently created three proofs for each of three linked local jobs. Nine proofs passed, eighteen negative checks passed, and both upstream vectors matched. KAWPOW used the CPU reference implementation, RandomX used a real CPU in light mode, and Bitcoin parent data were synthetic. No GPU, ASIC, public pool or three-algorithm full node was benchmarked.

With nine times the reference home finding capacity, a shared retarget gave the pool approximately 90% of settled wins in both the dual control and three-mode model. Equal per-algorithm target shares gave local GPU and CPU lanes approximately one third each. Immediately after the pool left, the first interval averaged 1.51 T compared with 10.05 T in the shared control. Fixed weights kept the network at 1.50 T while the pool was absent. Renormalizing weights using the preceding 64 accepted blocks restored 1.00 T after settling. The 64-block window, lane weights and numerical retarget are research parameters. Block shares measure algorithm participation under assumed rates; hardware ownership, profitability, energy use and per-person fairness require separate evidence.


<a id="v2-en"></a>
## R2-P9 v2 block validation and Bitcoin Core regtest

The opt-in `q15-multi-v2-lab-v1` genesis accepts `aux`, `kawpow` and `randomx` on signed v2 candidates. Each verifier recomputes the work against the local manifest and fixed lab target. KAWPOW uses the CPU reference at the signed block index in epoch zero. RandomX uses the light VM with a manifest-derived key. The producer process obtained an empty-mempool template from local Bitcoin Core 28.1, mined a coinbase-only block meeting both targets, submitted it and read the complete accepted block back from the active regtest chain. Node validation and replay only need the enclosed proof. The canonical lab coinbase carries the child commitment and claims no BTC subsidy.

For both synthetic-parent and real-regtest runs, three voters and a node rebuilt from two journals agreed on the three blocks and their final balances. Each distinct block earned one 50 UCSN base subsidy. Resending the same block or another valid proof for it earned zero additional subsidy. Modified proofs were rejected even in re-attested test journals. A cold Python restart verified the same checkpoint without Bitcoin RPC. The table above lists the alternative proof mode used for each duplicate test and the regtest hashes identify the actual run.

Run from the repository root after building the pinned native libraries with the instructions above. Supply Bitcoin Core's two executables to include the regtest run. The test starts and stops its own isolated daemon. Check that the native and Core tests report `ok`.

```sh
export UCSN_Q15_NATIVE=/tmp/q15-native
export BITCOIND=/path/to/bitcoind
export BITCOIN_CLI=/path/to/bitcoin-cli
python -B -m unittest discover -s experiments/mining -p test_q15_v2.py -v
```
