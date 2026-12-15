# S04 · A munkabizonyíték első próbája

2026-12-15 · [English](#english) · [Sprint](../../docs/prototype/SPRINTS.md#s04) · [Q15–Q19](../../docs/prototype/QUESTIONS.md#q15) · [Mérési alap](https://github.com/neero03gds-a11y/UCSN-Coin/tree/861e11966331caf6d7cc8c2d4c88b8dd1b0d323c)

**Döntési javaslat.** Az első zárt próbában önálló SHA-256d munkabizonyítékot használjunk. Így a három változat azonos eljárással, külső szülőhálózat nélkül mérhető. Az egyesített bányászat (AuxPoW) külön [K01 kutatási kérdés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/hu/06_KOMPATIBILITASI_KUTATAS.md). A [korábbi koncepció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/hu/04_INFRASTRUKTURA.md) egyik lehetőséget sem véglegesítette. A próba nem mérte a két megoldás relatív teljesítményét.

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

**Nyitott határ.** A laborban csak egyféle bizonyítékot értelmezünk. Az ismeretlen szerkezet elutasítása nem igazolja az AuxPoW ellenőrzését. A protokollba építés előtt a blokkjelöltet minden résztvevő számára azonos bájtokkal kell előállítani. A végleges kódolás, a nehézség és a blokköz, a versengő és csak névjegyet hordozó blokkok jutalma, a közös bányászat és a hardverválasztás továbbra is nyitott.

<a id="english"></a>
## English

**Proposal for Q15.** Use standalone SHA-256d for the first closed trial. All three variants can use the same procedure without a parent network. Keep merged mining (AuxPoW) in [K01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/en/06_COMPATIBILITY_RESEARCH.md). The [earlier concept](https://github.com/neero03gds-a11y/UCSN-Coin/blob/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69/docs/en/04_INFRASTRUCTURE.md) left selection open. This trial did not compare the two approaches.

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
