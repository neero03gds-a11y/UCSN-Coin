# S04 · Önálló SHA-256d és egyesített bányászat

2026-12-15 · [English](#english) · [Sprint](../../docs/prototype/SPRINTS.md#s04) · [Q15–Q19](../../docs/prototype/QUESTIONS.md#q15) · [Kiinduló állapot](https://github.com/neero03gds-a11y/UCSN-Coin/tree/0ca9ded42b2cba42bc6729dcae9f74591a5ca994)

**A projektgazda az első helyen rangsorolt páros vizsgálatát fogadta el.** A három prototípus külön bekapcsolható laborváltozatában mindkét bizonyítékkal sikerült blokkot elfogadni és helyreállítani. Az algoritmus végleges kiválasztása, az éles bekapcsolás és a blokk jutalomjogosultságának szabálya nyitott.

## Mit csinál a kód?

A `s04-dual-v1` profil, a tesztlánc azonosítója és a rögzített célérték bekerül a genezis lenyomatába. A két bányászati mód között ugyanazon a teszthálózaton lehet váltani. A [futtató](../../simulations/computational/system_lab/run.py) a blokk előállítójának adja meg, melyik módot próbálja ki. A fogadó mindkét bizonyítékot ismeri. A profil nélküli kísérletek továbbra is a korábbi szabályokkal futnak.

A [blokk előállítója](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_serialized_stage.py) az aláírt jelöltet köti a munkához. A bizonyíték a blokk részeként, a meglévő hálózati keretekben utazik. A [helyi ellenőrző](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py) a mentés előtt vizsgálja a bizonyítékot. A [helyreállítás](../../simulations/computational/system_lab/checkpoint.py) ezt az ellenőrzést megismétli. A tárca aláírása és az L2 fizetési sorrend változatlan. Az L2 elszámolás a laborban megelőzi a blokk közzétételét.

- **Önálló munka.** A [korábbi eljárás](work.py) 120 bájtos fejlécét és 8 bájtos keresési értékét használjuk.
- **AuxPoW.** A [helyi teszt](auxpow.py) Bitcoin-formátumú 80 bájtos szülőfejlécet, rögzített szerkezetű coinbase tranzakciót és két Merkle-ágat használ. Az ellenőrző visszaépíti az UCSN-feladat helyét a gyermekláncok fájában, ellenőrzi a coinbase tartalmát, majd abból a szülőfejléc Merkle-gyökerét. A szülőfejléc dupla SHA-256 lenyomatát a helyi UCSN-célértékhez méri.
- **Korlát.** A szülőadatok mesterségesek. Az ellenőrző a labor saját bizonyítékformátumát fogadja el. A Bitcoin láncán való megjelenést, a teljes Bitcoin-blokk érvényességét, az általános poolkapcsolatot és az ASIC-ot nem teszteltük. Az AuxPoW elfogadása önmagában nem jelent BTC-jutalmat.

## Mért eredmények

A [24 futás](dual_results.json) mindegyikében egy fizetéseket tartalmazó és egy kizárólag névjegyet hordozó blokk készült. Mindhárom prototípuson négy sorrendet futtattunk normál és hibaszimulációs beállítással. A táblázat a két blokk együttes szimulációs időréseit mutatja. A számpárok első tagja a normál, a második a hibás környezet mérése. A bányászati keresés valós ideje nincs beépítve az időrésekbe.

| Változat / Variant | Önálló / Direct | AuxPoW | Direct → AuxPoW | AuxPoW → Direct |
|---|---:|---:|---:|---:|
| R2-P9 v1 | 728 / 790 | 731 / 793 | 728 / 790 | 731 / 793 |
| R2-P9 v2 | 374 / 418 | 377 / 421 | 374 / 418 | 377 / 421 |
| DAG-2 | 725 / 787 | 731 / 793 | 728 / 790 | 728 / 790 |

- A 48 blokk 64 szimulált végpontja összesen 3072 helyi elfogadást végzett. A 24 önálló és 24 egyesített bizonyítékot az OpenSSL külön is visszaigazolta. A feltöltött blokk JSON-mérete rendre 115 és 583 bájttal nőtt.
- A [három helyi CPU-mérésben](verify_cost.py) az önálló ellenőrzés mediánja 3,04–22,56 µs, az egyesítetté 12,15–43,69 µs volt. Mérésenként hét ismétlés, ismétlésenként 4800 már beolvasott bizonyíték. A futtató terhelése eltért. Ez a próba az ellenőrző kódot méri, a hardverválasztás az S07-ben lesz.
- Minden futásban azonos volt a pénzügyi eseménysor, a végső egyenleg és a visszaállított állapot. A [külön ismétlési próbában](test_dual.py) mindhárom prototípus mindkét blokkjára előállítottunk egy második, érvényes bizonyítékot a másik móddal. Azonos bájtok ismétlésekor duplikációt jelzett a program. Az ugyanarra a helyre érkező eltérő bizonyítékot elutasította, a tárolt állapot változatlan maradt. Hat újrahitelesített, hibás munkabizonyítékú napló visszajátszása megállt az érintett blokk mentése előtt.
- A próbában egy előállító és előre adott sorrend szerepelt. A különböző sorrendben érkező, versengő blokkok közös kiválasztása és a csak névjegyet hordozó blokk jutalma továbbra is Q18/Q33. A korábbi laborjutalmat kontrollként tartottuk meg.

## Q17 · Külső kapacitás érkezése és kiesése

A [külön modell](capacity.py) öt szakaszban egyenként 10 000 blokkot szimulált 402-es véletlenmaggal. A helyi bányászok összesített sebessége 1, egy külső forrásé 9. Független exponenciális várakozási időket és azonos értékű blokkhelyeket feltételeztünk. A nehézséget kézzel léptettük. A szakaszok hossza nem javasolt beállítási ablak.

| Szakasz / Phase | Relatív nehézség / Difficulty | Átlagos blokköz / Mean interval | Külső nyertes / External wins |
|---|---:|---:|---:|
| Önálló / Direct | 1 | 1.00366 | 0 |
| Belépés / Join | 1 | 0.10008 | 8978 |
| Korrekció / Adjusted | 10 | 1.00503 | 8998 |
| Kiesés / Exit | 10 | 10.09823 | 0 |
| Visszaállítás / Restored | 1 | 0.99833 | 0 |

A [mért arányok](capacity.json) a kiinduló blokköz egységében értendők. A kiesés után a 95. percentilis 30,36 egységre nőtt. A nehézség a blokközt korrigálhatja, miközben a külső forrás a belépés után továbbra is a blokkok közel 90%-át nyeri. Következő feladat az automatikus szabályok összevetése azonos terheléssel, tartós szünettel és újraindítással, a végleges blokköz előzetes rögzítése nélkül.

<a id="english"></a>
## English

**Q15 authorizes the combined experiment.** Final selection and activation remain open. The opt-in `s04-dual-v1` genesis binds the profile, test chain ID and local target. Both modes share that network. Legacy scenarios retain their earlier rules. The producer selects a proof for a signed candidate. Every simulated peer receives the proof in the ordinary block frames and checks it before storage. Recovery repeats the check. L2 settlement precedes publication in this lab.

Direct work uses the existing 120-byte job and eight-byte nonce. The [synthetic AuxPoW fixture](auxpow.py) verifies the child position and commitment, a fixed-format stripped coinbase, its path to the parent Merkle root and the double SHA-256 of an 80-byte parent header against the local UCSN target. It does not check Bitcoin chain inclusion or full parent validity. No live pool, ASIC or BTC payout was tested.

The first table gives normal / fault simulation ticks for one payment block followed by a profile-only block. Hash search time is outside the simulated clock. In [24 runs](dual_results.json) across three variants, 48 blocks generated 3,072 local acceptances. OpenSSL checked 24 direct and 24 merged proofs. JSON overhead was 115 and 583 bytes respectively. Three CPU measurements gave median verification times of 3.04–22.56 and 12.15–43.69 microseconds per decoded proof under varying host loads, each using seven samples of 4,800 verifications. Hardware selection remains in S07.

All financial events, balances and restored states agreed. In six additional replay cases an identical submission was a duplicate, and an alternative valid proof for the occupied position failed without changing the stored state. Six corrupted proofs with fresh test attestations stopped replay before the affected write. Cross-peer ordering of competing blocks and eligibility of profile-only blocks remain open under Q18/Q33. The producer and order were scripted.

The second table gives a [separate capacity model](capacity.json) in units of baseline block time. Seed 402, 10,000 blocks per phase, independent exponential waiting times, direct rate 1 and one external source at rate 9. Difficulty was set manually. The external source kept close to 90% of wins after adjustment. Its exit raised the mean interval to 10.10 and the 95th percentile to 30.36 before correction. These hypothetical rates and phase lengths are not network settings. Q17 should compare automatic adjustments including prolonged pauses and restarts.

## Források és futtatás / Sources and reproduction

[Bitcoin header and Merkle tree](https://developer.bitcoin.org/reference/block_chain.html) · [Coinbase format](https://developer.bitcoin.org/reference/transactions.html) · [Namecoin AuxPoW checks](https://github.com/namecoin/namecoin-core/blob/master/src/auxpow.cpp) · [Test design](dual_trial.py) · [Checks](test_dual.py)

```sh
cd experiments/mining
python -B -m unittest -v test_work test_dual
python -B check_vectors.py
python -B verify_cost.py
python -B capacity.py
```
