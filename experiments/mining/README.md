# S04 · Bányászat és munkabizonyíték

2026-12-15 · [English](#english) · [K01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/hu/06_KOMPATIBILITASI_KUTATAS.md) · [Sprint](../../docs/prototype/SPRINTS.md#s04) · [Q15–Q19](../../docs/prototype/QUESTIONS.md#q15) · [Mérési alap](https://github.com/neero03gds-a11y/UCSN-Coin/tree/861e11966331caf6d7cc8c2d4c88b8dd1b0d323c)

**[Elfogadott és elvégzett közös próba](DUAL.md).** Az önálló és az egyesített munkát 24 futásban ellenőriztük blokkmentés előtt és helyreállításkor. A Bitcoin-formátumú szülőadatokat helyben állítottuk elő. A korábbi mérés alább kontrollként marad meg.

[Három bányászati mód és a BTC-pool belépésének, kiesésének próbája](Q15_MULTI.md) · [Three-mode proof and pool-capacity trial](Q15_MULTI.md#english)

<a id="rangsor"></a>
## Q15 · Bányászati lehetőségek sorrendje

**2026-12-15 · Rögzített irány.** A projektgazda kérésére az egyesített bányászat (merged mining) mindegyik változatban megmarad. A Bitcoinhoz kapcsolódó [AuxPoW](https://www.namecoin.org/2018/07/01/electrum-nmc-auxpow.html) révén ugyanaz a munka igazolhat egy szülőhálózati és egy UCSN-blokkjelöltet. A bányász választhatná az önálló UCSN-bányászatot is. A pool több bányász munkáját szervezi, és mindkét módban használható. A pool elszámolása a [Q19](../../docs/prototype/QUESTIONS.md#q19) kérdése.

**Javasolt vizsgálati sorrend.** Elsőbbséget kap a szülőhálózattól független működés és a külön hardverkvóták nélküli ellenőrizhetőség. Ezután a meglévő otthoni gépek és GPU-parkok bevonhatósága, majd a megvalósítás és ellenőrzés költsége számít. Az algoritmusválasztás és az aktiválás ideje nyitott. A rangsor műszaki becslés, hardvermérés az S07-ben lesz.

| Hely | Önálló mód a Bitcoin-AuxPoW mellett | Előny | Korlát |
|---|---|---|---|
| 1. | SHA-256d | Egy hashfüggvény, két bizonyítékforma. A meglévő laboreredmények használhatók kontrollként. | A nagy SHA-256d kapacitás mellett az otthoni gépek részesedése kicsi lehet. A közvetlen ASIC-kompatibilitást mérni kell. |
| 2. | [KAWPOW](https://ravencoin.org/about/) | Fogyasztói GPU-kra tervezték. Az otthoni videokártyák és korábbi GPU-parkok miatt ez a legerősebb alternatíva. | A GPU-s és a SHA-256d munka relatív súlyát külön szabályozni kell. A GPU-k versenyképessége mérendő. |
| 3. | [RandomX](https://github.com/tevador/RandomX) | Általános célú CPU-kat céloz. Külön videokártya nélkül is vizsgálható. | Kevésbé szolgálja a GPU-parkok bevonását. Mérendő a memóriaigény és a node többi feladatára jutó kapacitás. |
| 4. | Ethash vagy Etchash | Régi GPU-parkok hasznosíthatók, ha a memória és a szoftver megfelel. | [Mindkettőhöz létezik ASIC](https://support.bitmain.com/hc/en-us/articles/17663380855833-E9-Pro-Specifications). A második algoritmus bevezetése önmagában kevés előnyt ígér a kis GPU-knak. |

Ha a GPU-s részvétel kap elsőbbséget, a 2. változatot érdemes előre venni. A 2–4. változat mindegyikében két eltérő algoritmus versenyezne. A nyers hash/s értékeket nem lehet közvetlenül összeadni. A külön nehézségállítás céljai közvetve meghatározhatják a blokkarányokat. Az alacsony induló nehézség azonos algoritmuson belül minden résztvevő esélyét emeli próbálkozásonként, a lassabb gép relatív hátránya megmarad.

**Az első próba terve.** Az [önálló referencia](work.py) 120 + 8 bájtos bemenetét a 12 vektoron ellenőriztük. A [Bitcoin bányászati felülete](https://developer.bitcoin.org/devguide/mining.html) 80 bájtos fejlécet használ. Azonos hashfüggvény mellett is külön ellenőrzendő a [szülőblokk és az UCSN-jelölt kapcsolata](https://github.com/namecoin/namecoin-core/blob/master/src/auxpow.cpp), valamint az UCSN saját célértéke. A két út tényleges számítási és ellenőrzési költségét külön mérjük.

A [közös próbában](DUAL.md) mindhárom prototípus ugyanazokat az önálló, egyesített és vegyes eseteket kapja. Legyen köztük hibás szülőbizonyíték, másik hálózathoz tartozó blokk, két bizonyíték ugyanarra a jelöltre, valamint a külső kapacitás hirtelen belépése és kiesése. Az elfogadás előtt ellenőrizzük a bizonyítékot. Egy jogosult blokkért egyszer járhat UCSN-jutalom, a meglévő keretből. Mérjük a blokközt, a helyreállást, az ellenőrzési költséget és a jutalmak koncentrációját. A Bitcoin-bányászok részvétele és a két hálózat gazdasági hatása mérendő feltételezés.

## Eddigi SHA-256d próba

A [közös futtató](../../simulations/computational/system_lab/run.py) először a változatlan pénzügyi, blokkellenőrzési és helyreállítási utat járja végig. A [mérőprogram](trial.py) ezután a három replika saját naplójából, csak olvasással állítja elő a munkát. Az első blokk fizetéseket, a második kizárólag aláírt névjegyet tartalmaz. A normál és a hibaszimulációs futások végső pénzügyi állapota mind a hat esetben azonos. A munkabizonyíték egyelőre nem feltétele a blokk elfogadásának. Nem módosítja a sorrendet, a tárcaegyenleget vagy a jutalmat.

## Eredmény / Results

Az első megfelelő keresési értékek tízes számrendszerben. A különböző blokktartalmak miatt az értékekből nem lehet sebességre vagy architektúraelőnyre következtetni.

| Változat / Variant | Normál fizetés / Payment | Normál névjegy / Profile | Hibamód, fizetés / Faults, payment | Hibamód, névjegy / Faults, profile |
|---|---:|---:|---:|---:|
| R2-P9 v1 | 707 | 824 | 5866 | 8591 |
| R2-P9 v2 | 2903 | 343 | 2817 | 905 |
| DAG-2 | 6579 | 10473 | 2467 | 3002 |

A 12 bizonyítékot mindhárom replika adataival ellenőriztük. A 36 egyező eset sikerült, a 132 másik feladathoz párosított bizonyítékot az ellenőrző elutasította. Egy, két és hét keresési tartományból ugyanaz a legkisebb megoldás adódott. A tartományokat egy folyamat járta be. Az OpenSSL külön újraszámolta a 12 eredményt.

## Pontos formátum

A [labor meglévő kódolása](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_wallet_replica.py) adja a hálózati leíró és az elfogadott, aláírt blokk bájtjait. A leíró a genezist és a változatot is tartalmazza. A blokk szülőlenyomatai, előállítója és igazolásai így a munkához kötődnek. A [gráf eredeti nonce mezője](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py) változatlan.

- A fejléc sorrendje az ASCII `UCSN-S04-LAB-SHA256D-v1`, egy nulla bájt, a leíró és a blokk külön SHA-256 lenyomata, majd a 32 bájtos célérték.
- A [kereső](work.py) a fejléc mögé 8 bájtos előjel nélküli egész számot ír. Minden szám legnagyobb helyi értékű bájtja áll elöl. A kétszeres SHA-256 eredménye legfeljebb a helyben meghatározott célérték lehet. A mérésben a cél 2²⁴⁴ − 1, a keresési tartomány 0–65 535.
- A 40 bájtos bizonyíték a fejléc egyszeres SHA-256 lenyomatából és a keresési értékből áll. Az ellenőrző a saját feladatából indul ki. Az ismételt ellenőrzés azonos választ ad. Az ismételt jutalom kizárása és a lejárat kezelése további feladat.

**A korábbi próba határa.** Ez a kontroll csak egyféle bizonyítékot értelmez. Az ismeretlen szerkezet elutasítása nem igazolja az AuxPoW ellenőrzését. A protokollba építés előtt a blokkjelöltet minden résztvevő számára azonos bájtokkal kell előállítani. A végleges kódolás, a nehézség és a blokköz, a versengő és csak névjegyet hordozó blokkok jutalma, a közös bányászat és a hardverválasztás továbbra is nyitott.

<a id="english"></a>
## English

<a id="ranking"></a>
**[Approved joint trial completed](DUAL.md#english).** The opt-in profile checked both paths before storage and during recovery in 24 runs with synthetic Bitcoin-format parents. The earlier post-publication experiment below remains a control.

### Q15 · Mining options in order of investigation

[Earlier compatibility plan](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/en/06_COMPATIBILITY_RESEARCH.md) · [Infrastructure](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/en/04_INFRASTRUCTURE.md)

**2026-12-15 · Owner direction.** Retain merged mining in every option. [AuxPoW](https://www.namecoin.org/2018/07/01/electrum-nmc-auxpow.html) allows the same work to cover a Bitcoin parent candidate and a UCSN candidate. The proposal keeps independent UCSN mining available. Pools can organize miners in either mode. Pool accounting belongs to [Q19](../../docs/prototype/QUESTIONS.en.md#q19).

**Proposed priority.** Independent operation and verification without hardware quotas come first, followed by access for households and existing GPU farms, then implementation and verification costs. Algorithm choice and activation timing are open. Hardware tests belong to S07.

| Rank | Independent mode alongside Bitcoin AuxPoW | Benefit | Limitation |
|---|---|---|---|
| 1 | SHA-256d | One hash function, two proof formats. Reuse the lab baseline. | Large miners may leave little work share for home devices. Direct ASIC compatibility needs testing. |
| 2 | [KAWPOW](https://ravencoin.org/about/) | Targets consumer GPUs. Strongest alternative for home graphics cards and former GPU farms. | Requires a relative work rule between GPU and SHA-256d paths. GPU competitiveness needs measurement. |
| 3 | [RandomX](https://github.com/tevador/RandomX) | Targets general-purpose CPUs without a dedicated GPU. | Less suitable for GPU farms. Measure memory demand and contention with node tasks. |
| 4 | Ethash or Etchash | May reuse existing farms with suitable memory and software. | [ASICs exist for both](https://support.bitmain.com/hc/en-us/articles/17663380855833-E9-Pro-Specifications). The extra algorithm brings limited assurance for small GPU miners. |

If GPU access takes priority, test option 2 first. Options 2–4 each mix two algorithms. Their raw hash rates cannot be summed meaningfully. Separate difficulty targets can indirectly allocate block shares. Lower initial difficulty improves the odds per attempt for every miner on the same algorithm and preserves the relative disparity.

**First proposal to test.** All 12 standalone vectors use 120 + 8 bytes. [Bitcoin mining](https://developer.bitcoin.org/devguide/mining.html) uses an 80-byte header. Verify the [parent commitment to the UCSN candidate](https://github.com/namecoin/namecoin-core/blob/master/src/auxpow.cpp) and the UCSN target independently. Measure the actual work and verification costs of each path.

Test standalone, merged and mixed work on all three prototypes. Include invalid parent proofs, foreign networks, two proofs for the same candidate and sudden arrival and loss of external capacity. Verify before acceptance. An eligible block may earn only one UCSN reward from the existing budget. Compare intervals, recovery, verification cost and reward concentration. Bitcoin miner participation and economic effects on both networks remain hypotheses.

### Existing SHA-256d experiment

After ordinary validation, posting and recovery, [trial.py](trial.py) reads three local journals per run. Each holds a payment block and a signed profile-only block. All six final economic states match. Work does not gate block acceptance or change order, balances or rewards. The table shows first successful nonces. Different headers preclude speed comparisons. All 36 matching journal checks passed, and all 132 mismatched vector pairs failed. One, two and seven disjoint lanes, evaluated sequentially, produced the same minimum. OpenSSL independently recalculated the 12 results.

The header concatenates ASCII `UCSN-S04-LAB-SHA256D-v1`, one zero byte, separate SHA-256 hashes of the lab-encoded network manifest and signed block, and a 32-byte local target. This binds genesis, variant, parents, producer and proofs without changing the existing graph nonce. Append an unsigned eight-byte search nonce. All integers use big-endian order. Accept a double SHA-256 result at or below the local target. The experiment uses 2²⁴⁴ − 1 and nonces 0 through 65,535. The 40-byte proof contains SHA-256 of the header and the nonce. Rechecking is pure, with no payout logic.

Rejecting an unknown format does not validate AuxPoW. Before integration, all participants must reconstruct identical candidate bytes. Final encoding, expiry, difficulty, interval, competing and profile-only block eligibility, duplicate reward protection, pools and hardware choice remain open.

## Futtatás / Reproduction

[12 tesztvektor / 12 vectors](vectors.json) · [Tesztek / Tests](test_work.py) · Python 3.12 · NetworkX 3.4.2 · OpenSSL 3.5.10

```sh
cd experiments/mining
python -B -m unittest -v test_work
python -B check_vectors.py
```

A tesztsor újragenerálja a vektorokat, és összeveti a mentett értékekkel. Az OpenSSL ellenőrzéshez csak a Python szabványos könyvtára és az openssl parancs szükséges.

The suite regenerates the vectors and compares them with the stored values. The separate OpenSSL check requires only the Python standard library and the openssl command.
