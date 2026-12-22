# Forráságak és változásnapló · Source branches and change log

[Magyar rendszerleírás](README.md) · [English guide](README.en.md) · [Ellenőrzőprogram / Checker](check_sources.py)

Az első oszlop mindig az ág aktuális állapotára mutat. A második az összehasonlítás rögzített alapja. A program ebből a táblázatból olvassa ki a verziókat. A kiinduló állapot rögzítése nem jelenti minden korábbi tanulmány jóváhagyását.

The first column follows each branch. The second pins the baseline used by the checker. Recording a baseline does not endorse every historical study.

| Élő ág / Live branch | Alap / Baseline | Szerep / Purpose |
|---|---|---|
| [main](https://github.com/neero03gds-a11y/UCSN-Coin/tree/main) | [c9ba66fa](https://github.com/neero03gds-a11y/UCSN-Coin/tree/c9ba66fada6bc00f6749adb5a85beadf3e6bcd69) | Elfogadott elvek és aktuális döntések / Accepted rules and decisions |
| [research/t05-integrated-scheduling](https://github.com/neero03gds-a11y/UCSN-Coin/tree/research/t05-integrated-scheduling) | [549ea843](https://github.com/neero03gds-a11y/UCSN-Coin/tree/549ea8431b0d9026f9d0ff62cff482d083e3c8b7) | Integráció és hálózati mérések / Integration and network experiments |
| [sim-013/daily-simulator-v0](https://github.com/neero03gds-a11y/UCSN-Coin/tree/sim-013/daily-simulator-v0) | [32f7fb8f](https://github.com/neero03gds-a11y/UCSN-Coin/tree/32f7fb8f210ff706e622390860e6e5b651e2e299) | A napi modell eredete / Daily model methodology |
| [research/ucsn-system-lab](https://github.com/neero03gds-a11y/UCSN-Coin/tree/research/ucsn-system-lab) | [6d8decba](https://github.com/neero03gds-a11y/UCSN-Coin/tree/6d8decba541307b9a78e9daaa7940d3a073dbbe9) | Az integrált labor előzménye / Earlier integrated lab |

## Hol keresd az indoklást? · Where to find the rationale

| Kérdés / Question | Élő dokumentumok / Live documents |
|---|---|
| Melyik döntés érvényes? / Which decision applies? | [Forrástérkép](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/09_AKTUALIS_FORRASOK.md) · [Source map](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/09_CURRENT_SOURCES.md) · [Gazdasági konszenzusok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) · [Economic consensus](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md) |
| Készlet, kerekítés és ösztönzők / Supply, rounding and incentives | [Matematikai koncepció](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) · [Kaspa](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/kaspa-tech/README.md) · [DAG méretezés / Scaling](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md) · [8 tizedesjegy](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [Latest allocation](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) |
| Miért ez a blokkszerkezet? / Why these blocks? | [Fejlődési sorrend / Sequence](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/DEVELOPMENT_SEQUENCE.md) · [R2](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/R2_SELECTION.md) · [P9](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/I04_1_exact_P9/README.md) · [R2 / DAG-2](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/I01_R2_DAG2_integrated/COMPARISON_DECISION.md) |
| Mit veszünk át a hálózati ágból? / Integration scope | [I1–I7](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) · [Állapot / Checkpoint](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/DEVELOPMENT_CHECKPOINT.md) · [Újrahasznosítás / Reuse](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/REUSE_REGISTER.md) · [Hangolás / Tuning](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/TUNING_REGISTER.md) · [C6](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) |
| Miből indult a gazdasági modell? / Economic model origins | [SIM-013](https://github.com/neero03gds-a11y/UCSN-Coin/blob/sim-013/daily-simulator-v0/simulations/computational/daily_simulator/README.md) · [Terv / Plan](https://github.com/neero03gds-a11y/UCSN-Coin/blob/sim-013/daily-simulator-v0/simulations/computational/daily_simulator/PLAN.md) · [P01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/sim-013/daily-simulator-v0/simulations/computational/daily_simulator/P01_WARMUP_REPORT.md) · [Jelenlegi kód / Current implementation](../../simulations/computational/daily_simulator/economy.py) |
| Melyik laborverziót mérjük? / Which lab version? | [Korábbi ág / Predecessor](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/ucsn-system-lab/simulations/computational/system_lab/README.md) · [Korábbi összevetés / Earlier comparison](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/ucsn-system-lab/simulations/computational/system_lab/evidence/comparison.md) · [Jelenlegi teszt / Current suite](../../simulations/computational/system_lab/suite.py) · [24 futás / Trials](../../simulations/computational/system_lab/evidence/comparison.md) |

## Eltérések kezelése · Reconciling differences

- A `main` legfrissebb, az adott kérdésre vonatkozó elfogadott döntése az irányadó. Az eredeti tanulmány feltételezéseit a korábbi mérés reprodukálásához őrizzük meg. Az új kód tényleges működését a `prototype` forrása és az azonos verzióhoz tartozó teszt igazolja. Ha eltérnek, rögzítsd külön az elvárt és a tapasztalt viselkedést.
- Use the latest applicable accepted decision on `main`. Preserve historical assumptions for replay. Describe observed behaviour using `prototype` code and tests for the same version. Record any gap between expected and observed behaviour.

| Forrás / Source | Alkalmazás / Interpretation |
|---|---|
| [Korai pontosság / Early precision](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/kaspa-tech/README.md) | Az egytizedes kiindulást felülírta a nyolc tizedesjegy. A 180 milliárd kutatási referencia. / Eight decimals supersede the earlier single decimal. 180 billion is a research reference. |
| [M06–M09](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) | A 10%-os feltétel a későbbi aktivitási lépcsőkre vonatkozik. A jutalékot újra elosztjuk. / The 10% gate applies to later activity stages. The levy redistributes existing funds. |
| [P01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/sim-013/daily-simulator-v0/simulations/computational/daily_simulator/P01_WARMUP_REPORT.md) | A két véletlenmaggal mért bemelegítés nem igazolt konvergenciát. / Warm-up with two seeds did not establish convergence. |
| [15](../../simulations/computational/system_lab/evidence/README.md) · [24](../../simulations/computational/system_lab/evidence/comparison.md) · [720](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) | A 15 és a 24 külön mérés futásszáma. A 720 a C6 kérelmeinek száma. / 15 and 24 count runs in separate suites. 720 counts requests in C6. |

## Ellenőrzés · Check

A [GitHub-ellenőrzés](../../.github/workflows/ucsn-prototype-docs.yml) minden `prototype` ágra érkező feltöltéskor lefut. Két feltöltés között helyben is indítható teljes klónból, a repó gyökeréből.

The [GitHub check](../../.github/workflows/ucsn-prototype-docs.yml) runs on pushes to `prototype`. Between pushes run it locally from the root of a full clone.

```bash
git fetch origin --prune
python docs/prototype/check_sources.py
```

A program a `docs/` és `decisions/` teljes tartalmánál és az [ismert dokumentumkiterjesztéseknél](check_sources.py) mind a négy ágon jelzi a hozzáadást, módosítást és törlést. A forráság önálló módosítása a következő ellenőrzéskor jelenik meg. Az eltérés figyelmeztetés, a hiányzó ág vagy olvashatatlan verzió hiba. A program nem másol át fájlokat, és nem fogad el döntéseket.

The checker reports added, modified and deleted documents on all four branches. It covers all of `docs/` and `decisions/` plus [recognized document extensions](check_sources.py) anywhere. A change confined to a source branch appears at the next check. Differences produce a warning. A missing branch or unreadable revision fails the check. The checker neither copies files nor approves decisions.

<a id="updates"></a>

## Bővítés és napló · Updates and log

1. A változáskor frissítsd a két rendszerleírás érintett részét, és az alábbi minta szerint tegyél felülre új bejegyzést. / Update both guides and prepend an entry using the template below.
2. Közös funkciót ugyanazon bemenettel mérj mindhárom változaton. A kihagyott vagy hibás futást is jelöld. / Exercise shared features on the same input across all variants. Record skipped and failed trials too.
3. Forrásváltozásnál vizsgáld meg a különbséget. Csak az értékelés és az esetleges eltérés rögzítése után frissítsd az érintett sor nyolcjegyű címkéjét és a linkben a teljes commitazonosítót. / Review source changes and document any gaps before updating the affected row's eight-character label and full commit ID in its link.

```text
Dátum, funkció, állapot / Date, feature, status
Cél és döntés forrása / Purpose and decision link
Érintett modul, verzió / Module and revision
Bemenet, parancs, bizonyíték / Input, command and evidence
R2-P9 v1  …
R2-P9 v2  …
DAG-2     …
Korlát, eltérés és következő ellenőrzés / Limit, gap and next check
```

### 2026-12-17 · Q68/Q69 · Rögzített 50/50 / Fixed 50/50
[Magyar döntés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-fixed-half) · [English decision](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-fixed-half) · [main commit](https://github.com/neero03gds-a11y/UCSN-Coin/commit/c5d26edc4421aa1220520bce74bbdb9bb1ceca69). A v2 Q69 labor kizárja a többi arány végrehajtását, nyolc helyi teszt sikeres; a változó arány és M01 csak aritmetikai kontroll. / The v2 Q69 lab rejects other splits, eight local tests passed; variable shares and M01 are arithmetic controls only. Rounding and the remaining Q68 rules are open; no distributed integration.

### 2026-12-17 · Q68 · Elfogadott részlet / Accepted detail

[Magyar döntés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-recipient-deduction) · [English decision](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-recipient-deduction) · [main commit](https://github.com/neero03gds-a11y/UCSN-Coin/commit/0c0fd2f78df46152c05a5ff0e2fc042a9cc71610). A fogadói saját jutalékrész az utalásból levonható, külön előzetes fedezet nélkül. / The recipient's agreed contribution may be deducted from the incoming amount without separate prior funding. A Q69 labor már ezt a módot vizsgálta; a többi szabály és a hálózati integráció nyitott. / The Q69 lab already exercises this funding method; other rules and network integration remain open.

### 2026-12-17 · S06 Q27/Q28/Q25/Q67 és Q69 / Rotating partitions, costs and shared levy research

- R2-P9 v2: [forgó szakadás és tárca](S06_ROTATION.md) · [rotating partitions and wallet](S06_ROTATION.en.md) · [első mérés / first run](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092155792) · [bővített mérés / expanded run](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50093035381). Mindkettő sikeres / both passed. [Naplóösszesítés / log summary](../../experiments/testnet/evidence/s06-rotation-20261217.json). Három Linux-névtér, öt utalás, 720 aláírt alkalmazáskérés / three Linux namespaces, five payments, 720 signed application requests.
- Q69: [külön gazdasági labor / isolated laboratory](../../experiments/shared_levy/README.md) · [kód / code](https://github.com/neero03gds-a11y/UCSN-Coin/commit/f215de34ed92620bab7f04e39c8aab8ca436855d) · [CI](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092819789). Helyi/Linux/macOS/Windows sikeres / local/Linux/macOS/Windows passed. Kísérleti hipotézis, Q68 döntés és hálózati integráció nélkül / hypothesis, no Q68 decision or network integration.
- R2-P9 v1, DAG-2: a fenti TCP-node próbák nem futottak ezeken; a Q69 csak elkülönített főkönyv / these TCP-node trials did not run on the other variants; Q69 is an isolated ledger.
- Következő / Next: fizikai S06/S07, tartós terhelés, Cake közös próba, Q68 döntés / physical S06/S07, sustained load, Cake trial and Q68 decision.

### 2026-12-17 · S06 Q24/Q54 és S05 Q25 / Rolling upgrade and wallet economy

- R2-P9 v2: [két közzétett csomag gördülő frissítése és offline mentés / published-kit rolling upgrade and offline backup](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50083791277), sikeres / passed Linux; [kód / code](https://github.com/neero03gds-a11y/UCSN-Coin/commit/33035f194611024aa7b7432f9cde284377367640).
- R2-P9 v2: [gazdasági tárcafelület](S05_NODE.md#wallet-economy) · [wallet economy interface](S05_NODE.en.md#wallet-economy) · [kód / code](https://github.com/neero03gds-a11y/UCSN-Coin/commit/53cceef799664754956a10cda40e0ef9ff41d273). Külön tesztgenezis, 25 bázispont, igazolt állapotgyökér / Separate test genesis, 25 basis points and certified state root. [Kiadási futás / release run](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706362): Linux, Windows, macOS sikeres / passed.
- R2-P9 v1, DAG-2: a fenti önálló node próbák nem futottak ezeken / these standalone node trials were not run on these variants.
- Következő / Next: fizikai teszt, Q27/Q28 forgó szakadás, Q25 Cake bizonyíték-ellenőrzés, Q67 mérés. ECO-R004 Q68/Q69 továbbra is külön, nem jóváhagyott integráció / still a separate, unapproved integration.

### 2026-12-16 · S04 · Q15 · Hárommódú v2 és Bitcoin Core / Three-proof v2 and Bitcoin Core

[Magyar mérési leírás](../../experiments/mining/Q15_MULTI.md#v2) · [English results](../../experiments/mining/Q15_MULTI.md#v2-en) · [Reproducible tests](../../experiments/mining/test_q15_v2.py).

### 2026-12-16 · S04 · Q19 · Kétbányászos poolpróba / Two-miner pool trial

[Mérési leírás / Results](../../experiments/mining/Q19_POOL.md) · [Megismételhető próbák / Reproducible checks](../../experiments/mining/test_q19_pool.py) · [Elveszett nyugta, eredeti nehézség és munkasúly / Lost receipt and original work weight](../../experiments/mining/Q19_POOL.md#nyugta) · [TCP tests](../../experiments/mining/test_q19_link.py) · [Két külön kliens és lemezes helyreállítás / Independent clients and disk replay](../../experiments/mining/Q19_POOL.md#kliens).

### 2026-12-16 · S04 · Q17 · V2 célérték és helyreállítás / V2 target and recovery

[Magyar mérési leírás](../../experiments/mining/Q17_RESTART.md#v2) · [English results](../../experiments/mining/Q17_RESTART.md#v2-en) · [Per-block comparison and process restarts](../../experiments/mining/test_q17_retarget.py).

### 2026-12-16 · S04 · Q18 · A bányászdíj kifizetése / Miner fee payout

Az R2-P9 v2 szimulált főkönyve a hitelesített U díj nagyobbik felét az első blokk előállítójának könyveli. A második rész legkésőbb a következő végleges lezárásban elkölthető. A késői blokk, az ismételt beadás, a leállítás utáni folytatás és a félbeszakadt írás próbája kiterjed a replikák egyenlegeire. [Döntés és próbák](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees)

R2-P9 v2 posts a signed operating fee in finalized order. The remaining half is payable by the next final checkpoint. Tests check actual balances after late delivery, duplicate submission, restart and interrupted settlement. [Test evidence and command](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees-en)

### 2026-12-15 · S04 · Q15, Q17, Q18 · Közös laborpróba / Combined lab trial

[Coin 0ca9ded4](https://github.com/neero03gds-a11y/UCSN-Coin/tree/0ca9ded42b2cba42bc6729dcae9f74591a5ca994) · [Wallet e9e4d480](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/e9e4d4808f69c3d214899572bc61641fc14ca16d) · [Mérés és korlátok / Evidence and limits](../../experiments/mining/DUAL.md) · [Adatok / Data](../../experiments/mining/dual_results.json)

A projektgazda az első páros vizsgálatát hagyta jóvá. A külön genezisű labor az önálló és a szimulált Bitcoin-AuxPoW bizonyítékot a blokk mentése előtt és visszaállításkor ellenőrzi. Az R2-P9 v1, az R2-P9 v2 és a DAG-2 nyolc-nyolc futása azonos pénzügyi eredményt adott. A kézi nehézségváltás külön vizsgálata indokolja a Q17 folytatását. A tényleges Bitcoin-pool, a különálló gépek és a versengő blokkok közös kiválasztása hátravan. A Wallet Linux-próbája külön ágon halad, a fizetési felület változatlan.

The owner approved testing the first pair. A distinct lab genesis enables direct and synthetic Bitcoin AuxPoW checks before block storage and during recovery. R2-P9 v1, R2-P9 v2 and DAG-2 ran eight cases each with identical financial results. A separate manual difficulty experiment motivates Q17. Live pools, separate machines and agreement on competing blocks remain open. The Wallet Linux trial proceeds separately with no change to the payment interface.

224 + 38 + 7 + 3 sikeres teszt, 12 korábbi és 48 új OpenSSL-ellenőrzés / passing tests, 12 earlier and 48 new OpenSSL checks

```sh
python -B ucsn.py test
python -B -m unittest discover -s experiments/system_address -v
python -B -m unittest discover -s experiments/equal_capacity -v
python -B -m unittest discover -s docs/prototype -v
python -B experiments/mining/check_vectors.py
```

### 2026-12-15 · S04 · Q15 · Egyesített bányászat / Merged mining

[Coin 9f3071f8](https://github.com/neero03gds-a11y/UCSN-Coin/tree/9f3071f8f5eec77b89ec03d9914422801793f9cf) · [Wallet 3f947e12](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/3f947e122af163b7b5e4ce5d9f821eddfe5f5f45/docs/hu/09_HELYI_FIZETESI_PROBA.md) · [Rangsor](../../experiments/mining/README.md#rangsor) · [Ranking](../../experiments/mining/README.md#ranking)

A projektgazda kéri az egyesített bányászat megtartását. Az első javaslat az önálló SHA-256d és a Bitcoin-AuxPoW együttes vizsgálata. A rangsor nyitott, a sprint sorrendje változatlan. Az R2-P9 v1, az R2-P9 v2 és a DAG-2 négy-négy önálló vektora újra előállt. Az AuxPoW és a hardverkompatibilitás továbbra is mérendő. A Wallet helyi fizetési próbája külön futott.

The owner retained merged mining. The proposal prioritizes testing standalone SHA-256d alongside Bitcoin AuxPoW. Ranking is open and sprint order is unchanged. R2-P9 v1, R2-P9 v2 and DAG-2 reproduced four standalone vectors each. AuxPoW and hardware compatibility remain untested. The Wallet payment trial ran separately.

6 + 3 sikeres teszt, 12 OpenSSL-egyezés / 6 + 3 passing tests, 12 OpenSSL matches

```sh
(cd experiments/mining && python -B -m unittest -v test_work && python -B check_vectors.py)
python -B -m unittest discover -s docs/prototype -v
```

### 2026-12-15 · S04 · Q15–Q16 · Munkabizonyíték / Proof of work

[Coin 861e1196](https://github.com/neero03gds-a11y/UCSN-Coin/tree/861e11966331caf6d7cc8c2d4c88b8dd1b0d323c) · [Wallet 763f2ee0](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/763f2ee0951f0a1dab58f6fc63cbdec550dd8060/docs/hu/08_CAKE_KOMPATIBILITAS.md) · [Mérés és parancsok / Results and commands](../../experiments/mining/README.md) · [Vektorok / Vectors](../../experiments/mining/vectors.json)

A SHA-256d jelöltet a már elfogadott blokkokon mértük, így a gráf nonce mezője és a pénzügyi szabályok változatlanok. R2-P9 v1, R2-P9 v2 és DAG-2 egyenként négy vektort adott. A Q15 döntés, az AuxPoW vizsgálata és a hardvermérés nyitott. A Wallet új kompatibilitási jelentése az S05 felületét érinti. A bányászati próba nem módosítja a tárcakapcsolatot.

Each of R2-P9 v1, R2-P9 v2 and DAG-2 supplied four vectors. Testing SHA-256d on accepted blocks preserves the graph nonce and monetary rules. Q15, AuxPoW research and hardware measurements remain open. The updated Wallet compatibility review concerns the S05 interface, which this experiment leaves unchanged.

6 bányászati, 9 kapcsolódó rendszer- és 3 dokumentációs teszt sikerült. Az OpenSSL 12 eredményt igazolt. / 6 mining, 9 system and 3 documentation tests passed. OpenSSL verified 12 results.

```sh
(cd simulations/computational/system_lab && python -B -m unittest -v test_wallet_baseline test_s021 test_system_address)
python -B -m unittest discover -s docs/prototype -v
```

### 2026-12-15 · Q14 és a Wallet alapváltozata / Q14 and the Wallet base version

[Coin b6e68cb6](https://github.com/neero03gds-a11y/UCSN-Coin/tree/b6e68cb66ef62dbb63b06c3322ae79bf60ee1105) · [Wallet 45c2a17a](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/45c2a17ad6cf20fe2ebae81e60512e31516f6942/docs/hu/07_CAKE_INTEGRACIOS_SPRINT.md#coin) · [Próba / Test](../../simulations/computational/system_lab/test_wallet_baseline.py)

A projektgazda az S03 azonos erőforrású mérése után az R2-P9 v2-t fogadta el elsődleges fejlesztési jelöltnek. A [Q14](QUESTIONS.md#q14) szerinti végleges választás az S07 után következik. A [W08.3 és S05](SPRINTS.md#s05) összekapcsolásához egy normál utalás eredményét rögzítettük. A bányász külön számlát használ. A és B egyenként 90 000 000 atommal indul. Az utalás 100 000 atom, a jutalék 500 atom, a laborban U = 0. Mindhárom replikán a tárolt bizonyítékból pontosan egy jóváírást olvastunk vissza. A labor saját kulcsaival ír alá. A tárca helyi fejlesztése indulhat, a külső beküldést és a Cake alkalmazást még nem teszteltük együtt.

After the equal-resource S03 comparison the owner approved R2-P9 v2 as development lead. The final [Q14](QUESTIONS.en.md#q14) choice follows S07. To support [W08.3 and S05](SPRINTS.en.md#s05), the test isolates a normal payment from mining rewards. A and B start with 90,000,000 atoms each. The transfer is 100,000 atoms with a 500-atom levy and lab U = 0. Each replica returned exactly one certified credit from storage. The lab signs internally. Local Wallet development can begin. External submission from Cake remains untested.

| Változat / Variant | Normál / Normal · A, B | Hibamód / Fault mode · A, B |
|---|---|---|
| R2-P9 v1 | 89 899 500, 90 100 000 | 89 899 500, 90 100 000 |
| R2-P9 v2 | 89 899 500, 90 100 000 | 89 899 500, 90 100 000 |
| DAG-2 | 89 899 500, 90 100 000 | 89 899 500, 90 100 000 |

Python 3.12 · 9 + 38 + 3 sikeres teszt / passing tests

```sh
(cd simulations/computational/system_lab && python -B -m unittest -v test_wallet_baseline test_s021 test_system_address)
python -B -m unittest discover -s experiments/system_address -v
python -B -m unittest discover -s docs/prototype -v
```

### 2026-12-15 · S03 · Azonos erőforrások / Equal resources

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/3ee9ecd8c73d33f65f49eafef6ae6ec457fbddd7) · [Kód és adatok / Code and data](https://github.com/neero03gds-a11y/UCSN-Coin/tree/399b47111bb9bdcd014dcc034938d1d33b20f0fd/experiments/equal_capacity) · [Jelentés és reprodukció / Report and commands](../../experiments/equal_capacity/S03.md) · [Sprint](SPRINTS.md#s03) · [Wallet](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/0937dbbaf5a699aba476d0ddccc6768fa0950545)

Az S02 terhelését a korábbi sávkorlátozóval futtattuk. A kapcsolatok elrendezése, a terhelés, az induló állapot és az üzenettípusok hatását külön vizsgáltuk. A telítési kontroll külön ellenőrzi a kiosztható és a ténylegesen használt portkeretet. A Wallet profil- és szavazási döntéseihez itt csak forgalmi próba tartozik.

We reused the S02 workload with the existing capacity limiter. Graph, arrival, opening and message effects were measured separately. Saturation checks distinguish achievable and observed port use. Wallet profile and voting decisions are represented only as traffic here.

### 2026-12-15 · S02 · Korlátozott befogadás és laboreredmény / Bounded admission and lab results

[Kód és adatok / Code and data](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d6cea666935370eb5569d47e13b8bc72c05e317d/experiments/system_address) · [Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/bfb744b94419f1498ca709b4e3c5ce289a0a962a) · [Mérés, parancsok, határok / Results, commands and scope](BOUNDED.md) · [Sprint](SPRINTS.md#s02)

A 96 kérelmes roham alatt a korábbi korlátlan sor helyett replikánként 12 függő helyet vizsgáltunk. Az eredetiek a kliensnél várták az újraküldést. Mindhárom változat mindkét módban egyezett a kontrollal. Az S03 azonos erőforrásokkal folytatódik. / We limited each receiver to 12 pending places during the 96-request burst. The client kept deferred originals for retry. Both modes matched their controls on all three variants. S03 will compare equal resource budgets.

[Wallet main · f9430cb9](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/f9430cb968c2b8e0c4bce034a18a73633a17718b) · A mérés közben frissült a profilok és a gazdasági jogosultságok dokumentációja. A W04.5–6 szerinti indítás és az egyszeri teljesítés változatlan. Az S02 csak a profilüzenetek forgalmát vizsgálja. / Wallet profile and entitlement documentation changed during measurement. W04.5–6 launch and once-only settlement are unchanged. S02 models profile traffic only.

### 2026-12-15 · S02.4 · Q06–Q10 · Tartós terhelés / Sustained load

[Alap / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/4c10ead20c5fc52c0713e8cdb9849e802ef3c98a) · [Kód, mérések és reprodukció / Code, results and reproduction](SUSTAINED.md) · [Sprint](SPRINTS.md#s02-4)

Az R2-P9 v1, az R2-P9 v2 és a DAG-2 futtatón háromféle ütemezés mellett azonos volt a 720 kérelem sorrendje és eredménye. Az alapértelmezett futtató díjai és a háromtagú kör szavazási szabálya megmaradtak. A sorok méretkorlátját külön kell mérni. / The same 720 requests produced identical orders and outcomes on each variant across three schedules. Fee policy and quorum rules are unchanged. Bounded queues remain to be tested.

### 2026-12-15 · S02.3 · Q10 · Elszámolás hálózatszakadás alatt / Settlement during isolation

[Kiindulás / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/9626192dc564c208c93719ccb68d64d12dedbf93) · [Kód, bemenet, parancs és adatok / Code, workload, commands and evidence](PARTITION_SETTLEMENT.md) · [Q10](QUESTIONS.md#q10)

Az R2-P9 v1, az R2-P9 v2 és a DAG-2 külön-külön 5 korai elszámolást, 4 várakozást és 3 sikeres újraindítást adott. A közzététel a felzárkózás után történt. Következik a tartós terhelés. / Each variant recorded five early L2 settlements, four waits and three successful restarts. Publication followed catch-up. Sustained load is next.

A [main változásai](https://github.com/neero03gds-a11y/UCSN-Coin/compare/97b06f756029ae133096ccf4108b9a081f4e977a...c9ba66fada6bc00f6749adb5a85beadf3e6bcd69) a két tárcakapcsolati leírást és az ellenőrzési nyilvántartást érintik. A W04.6 szerinti teljesítési kötelezettség és az elkölthető jóváírás külön állapot. A névjegy, a szavazás és a közvetlen adományozás szabályai ettől függetlenek. / Reviewed both Wallet integration guides and their tracking change. W04.6 separates the obligation to complete a payment from spendable final credit. Profile, voting and direct donation rules remain separate.

### 2026-12-15 · S02 · Q10 · Hálózati szakadás / Network partition

[Egy sorrendképző replika leválasztása, felzárkózás, ismételt megszakítás / Isolating one ordering replica, catch-up and repeated interruption](PARTITION_RECOVERY.md).

S10 · [Q51](QUESTIONS.md#q51) · [W03.19–22 HU](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/ec06e4d21966bfbdb204e9af3b4119cdd6d6ae72/docs/hu/01_OTLETJEGYZEK.md#w03-19) · [EN](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/ec06e4d21966bfbdb204e9af3b4119cdd6d6ae72/docs/en/01_IDEA_REGISTER.md#w03-19). Szervezeti azonosítók és állami névjegy a teszttervben / Organizational identifiers and State card in the test plan.

### 2026-12-15 · S02 · Q10 · Megszakított befogadás / Interrupted admission

[Aláírt kérelmek pótlása, kliensoldali újraküldés és ismételt megszakítás / Signed request recovery, client retries and repeated interruption](ADMISSION_RECOVERY.md).

S10 · [Q51–Q52](QUESTIONS.md#q51) · [W03.17–19 HU](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/cd67c6f92a2164af633355802a637244ca780046/docs/hu/01_OTLETJEGYZEK.md#w03-17) · [EN](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/cd67c6f92a2164af633355802a637244ca780046/docs/en/01_IDEA_REGISTER.md#w03-17). Magánszemélyek és szervezeti források a teszttervben / Individual profiles and organizational sources in the test plan.

### 2026-12-15 · Q51 · W03.16

A [Q51](QUESTIONS.md#q51) és az [S10](SPRINTS.md#s10) követi az elfogadott egyidejű státuszkorlátot. A tárca kódja nem változott. [Q51](QUESTIONS.en.md#q51) and [S10](SPRINTS.en.md#s10) now reference the accepted single-status rule. No Wallet code changed.

### 2026-12-15 · S02 · Q10 · Félbeszakadt szavazás / Unfinished voting

[Leállítás az első tanúsítvány előtt, késő válaszok, ismételt megszakítás és kontrollok / Stops before certification, delayed responses, repeated interruption and controls](UNFINISHED_ORDER.md).

### 2026-12-15 · Q52 · W03.13–15

A [kérdésjegyzék](QUESTIONS.md#q52) és az [S10](SPRINTS.md#s10) követi az elfogadott tárcadöntéseket. Az S02 próbáiban a szavazatok csak terhelést modelleznek. The [register](QUESTIONS.en.md#q52) and [S10](SPRINTS.en.md#s10) now reference accepted Wallet decisions. The S02 vote fixture only models traffic.

### 2026-12-15 · S02 · Q10 · Sorrendi tanúsítványok pótlása / Restoring order certificates

[Hat folyamatleállás, három ismételt megszakítás, elutasítási próbák és kontrollok / Six process exits, three repeat interruptions, rejection checks and controls](PARTIAL_ORDER.md).

### 2026-12-15 · S02 · Q06, Q10, Q62 · Szavazás blokkterjesztés közben / Voting during block dissemination

[27 mérés, megszakított naplóírás, visszajátszás és kontrollok / 27 trials, interrupted posting, replay and controls](PUBLICATION_OVERLAP.md).

### 2026-12-15 · S02 · Q06, Q07, Q62 · Fizetések befogadása elszámolás közben / Admission during settlement

[36 futás, a mérési hibák javítása, kontrollok és következő ellenőrzés / 36 trials, instrumentation fixes, controls and next check](PAYMENT_OVERLAP.md).

### 2026-12-15 · Q62 olvasói felzárkózás / Reader catch-up

[18 futás, bemenet, hatókör és megismétlés / 18 trials, inputs, scope and reproduction](READ_REPLICA_CATCHUP.md).

### 2026-12-15 · W03.12 és S01 / W03.12 and S01

[A geneziscím megvalósítása és megismételhető próbái / Genesis addressing and tests](GENESIS_SYSTEM_ADDRESS.md) · [Elfogadott offline értesítési szabály / Accepted offline notification rule](../../experiments/hold_notice/INTEGRATED.md). Mindhárom változaton mértük. / Exercised on all three variants.

### 2026-12-15 · S01 értesítés a közös futtatóban / Integrated hold notices

[33 célzott mérés és ismétlési parancsok / 33 trials and commands](../../experiments/hold_notice/INTEGRATED.md) · [Nyers adatok / Data](../../experiments/hold_notice/integrated.json). A három változat eredménye egyezett a pénzügyi kontrollal. A régi 24 futás mind a négy profil összesített adatait reprodukálta. Nyitott a nyugtázatlan értesítés sorsa a végleges jóváírás után (Q03/Q05). / All variants matched their financial controls. The 24 legacy runs reproduced all four profile comparisons. Retirement of an unacknowledged notice after final credit remains open.

### 2026-12-15 · Q09 helyesbítés / Q09 correction

- [S02](SPRINTS.md#s02) · [English](SPRINTS.en.md#s02) · [Q02](QUESTIONS.md#q02) · [Q09](QUESTIONS.md#q09) · [S01](../../experiments/hold_notice/COMMITMENT.md). A vezetőválasztásra utaló korábbi szöveg téves volt. A közös L2 önállóan működő replikákat használ. A külön próba kijelölt értesítésküldője nem pénzügyi vezető. / Removed the incorrect election requirement. L2 replicas operate independently. The experiment’s fixed notifier has no financial leadership role.
- [I1](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49014110145), [I4b1](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49176690289), [I4b2a](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49195797347) és a [három változat eredményei](../../simulations/computational/system_lab/evidence/comparison.json) továbbra is érvényesek a mért körben. Dokumentációs javítás, új hálózati futás nélkül. / Existing evidence remains valid within scope. Documentation correction only.

### 2026-12-15 · Kötelező teljesítés / Mandatory settlement

- [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-6) · [S01](SPRINTS.md#s01) · [Q01–Q02](QUESTIONS.md#q01) · [Próbák, forrás és korlátok / Trials, source and limits](../../experiments/hold_notice/COMMITMENT.md).
- Az indítás utáni kötelezettség elfogadva, a korábbi nyitott garanciakérdés helyén két ellenőrzés marad. / Commitment after launch accepted, two implementation checks remain.
- R2-P9 v1, R2-P9 v2, DAG-2. 15/15 újraindítás ép tartós adatokkal, a két futás eredményfájlja egyezik. / 15/15 restarts with intact storage. Two runs yielded identical results. Production integration pending.

### 2026-12-15 · S01 párhuzamos indítás / Concurrent launch

- [W04.5](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-5) · [S01](SPRINTS.md#s01) · [Q01](QUESTIONS.md#q01) · [Q03](QUESTIONS.md#q03) · [Kód, eredmény és futtatás / Evidence and commands](../../experiments/hold_notice/PARALLEL.md).
- R2-P9 v1, R2-P9 v2, DAG-2. 21/21 külön próba. 504/504 azonos időrésben ütemezett értesítés és terhelés. A 16 és 21 időréses határ kísérleti. / 21/21 isolated trials, 504/504 simultaneous enqueue events. Both timeouts are experimental.
- A [POST-R001 2.3](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/hu/2026-12-14_mukodokepes_verzio_utani_integraciok.md#provider-api-extensibility) szerinti opcionális külső API nem előfeltétele a fizetésnek. / External provider APIs remain optional and outside the payment path.

### 2026-12-15 · Tárca és hálózat / Wallet and network

- [Coin ↔ Wallet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [English](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [W03–W08](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md) · [Forrás / Source](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/56844402887a867220435c0a08fa62beb09ea394).
- S01–S03, S05, S07–S08, S10 és Q25, Q39, Q45, Q49, Q52–Q53 pontosítva. Új tételek Q61–Q72. M10/G12 mérési feltétel átvéve. A díjképlet és az ECO-R004 nyitott. / Updated the listed sprints and questions, added Q61–Q72 and aligned M10/G12 measurement scope. Fee formula and ECO-R004 remain open.
- A két main ágon külön [Coin](https://github.com/neero03gds-a11y/UCSN-Coin/actions/workflows/ucsn-peer-docs.yml) és [Wallet](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/workflows/ucsn-peer-docs.yml) ellenőrzés figyeli a másik tárolót. A négy helyi forráság követése megmarad. / Cross-repository checks on both default branches complement the four local source checks.
- Tervezés, új hálózati futás nélkül. A három változat kontrollja változatlan. / Planning only. Three controls unchanged, no new network run.

### 2026-12-15 · C6 azonos kerettel / C6 with matched capacity

- [S03](SPRINTS.md#s03) · [Mérés és parancsok / Report and commands](../../experiments/equal_capacity/README.md) · [kód / code](https://github.com/neero03gds-a11y/UCSN-Coin/commit/42e59bfb95a6480efc8c24ea3b869fac66b4a1b3) · [adatok / data](../../experiments/equal_capacity/c6.json) · [ellenőrző / verifier](../../experiments/equal_capacity/verify_c6.py)
- [C6 kontroll / controls](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) és [új v2 / matched v2](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747). Sikeres / passed. 720 kérelem / requests, 649 teljesítés / successes, 71 elutasítás / rejections. Azonos sorrend és egyenlegek. / Same order and balances.
- R2-P9 v1 205 955, R2-P9 v2 94 241, DAG-2 205 955. Szimulált idő, külön C5 és C6 szakasz, eltérő útvonalak és hibahelyek. Egyidejű ismétlés az S02 után. / Simulated ticks, separate C5 and C6 stages, different paths and fault locations. Repeat under concurrent load after S02.

### 2026-12-15 · Tíz sprint és azonos összkapacitás / Ten sprints and equal aggregate capacity

- [S01–S10](SPRINTS.md) · [English](SPRINTS.en.md) · [Q01–Q60](QUESTIONS.md) · [English](QUESTIONS.en.md). A sorrend elfogadva, a lezárási feltételek munkatervként szerepelnek. / Sequence approved, completion criteria proposed.
- [S03 előzetes mérés / preliminary comparison](../../experiments/equal_capacity/README.md) · [kód / code](../../experiments/equal_capacity/compare.py) · [adatok / evidence](../../experiments/equal_capacity/short.json). 56/56. DAG8, hibamentes / clean, 1 072 kerethely / frame opportunities. R2-P9 v1 8 866, R2-P9 v2 4 566, DAG-2 8 866. Azonos sorrend és gazdasági állapot. / Matching order and economic state.
- A [korábbi C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) lezárult. A [módosított C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747) külön vizsgálat. / Original C6 completed. The matched C6 is a separate experiment.
- Következő ellenőrzés az S01–S02 közös terhelése alatt, hardverköltség az S06–S07 során. / Repeat with S01–S02 integrated traffic, measure hardware cost during S06–S07.

### 2026-12-15 · Nyugta és tartalékút / Acknowledgement and failover

A [49f81cde](https://github.com/neero03gds-a11y/UCSN-Coin/commit/49f81cde37b32945976d000e5e55936351a053e9) verzió foglalási kísérletét a [nyugtázott kézbesítéssel](../../experiments/hold_notice/FALLBACK.md) bővítettük. R2-P9 v1 **12/12**, R2-P9 v2 **12/12**, DAG-2 **12/12** eset teljesítette a várt feltételeket, a szándékos kézbesítési hibákkal együtt. Két futtatás [összesítése](../../experiments/hold_notice/fallback.json) bájtra azonos. A korábbi 21 mérés változatlan. Következő kérdés a valós kapcsolatvesztés és a változó terhelés hatása.

[Replay and audit](../../experiments/hold_notice/compare_fallback.py) covered 12 cases on each variant, including expected delivery failures. Both runs produced identical summaries. The earlier 21 trials also reproduced. Actual link outages and variable loads remain open.

### 2026-12-15 · Foglalási értesítés / Hold notice

A [külön kísérlet](../../experiments/hold_notice/README.md) azt méri, hogy a fogadó korábban értesülhet-e az igazolt foglalásról, és az üzenete helyreállíthatja-e egy lemaradt replika állapotát. R2-P9 v1 **7/7**, R2-P9 v2 **7/7**, DAG-2 **7/7**. Két független futtatás [eredménye](../../experiments/hold_notice/summary.json) bájtra azonos volt. A javasolt garancia nincs elfogadva véglegességi szabályként.

The [experiment](../../experiments/hold_notice/README.md) tested early confirmation of a hold and recovery of a lagging replica from the recipient's proof. Two runs of seven modes per variant produced identical summaries. A payment guarantee on receipt remains a proposal.

### 2026-12-15 · Erőforrásigény / Resource use

A [24 futás egységköltségei](RESOURCES.md) a fenti három változat teljes hálózati forgalmát és modellezett CPU-munkáját vetik össze sikeres utalásonként. A mérés alapja a [rögzített eredmény](https://github.com/neero03gds-a11y/UCSN-Coin/blob/d46a60ade471e9ab73e466417a640d65d461b889/simulations/computational/system_lab/evidence/comparison.json). A tényleges energia- és tárhelyigényt külön kell mérni.

The [24-trial breakdown](RESOURCES.md) compares link traffic and modelled CPU work per successful transfer for all three variants. Energy and storage measurements remain open.

### 2026-12-15 · Közös kiindulópont / Shared baseline

A [d125989a](https://github.com/neero03gds-a11y/UCSN-Coin/commit/d125989a4d322e729c0ecd1526e980746ed57bfd) verzió [közös tesztjében](../../simulations/computational/system_lab/suite.py) a cél a pénzügyi eredmény megőrzése útvonal- és blokkválasztás mellett. A `python ucsn.py suite --out ucsn-check` négy profilt vizsgál két üzemmódban. R2-P9 v1 **8/8**, R2-P9 v2 **8/8**, DAG-2 **8/8**. A [mérési adatok](../../simulations/computational/system_lab/evidence/comparison.json) profilon belüli egyezést igazolnak. Azonos fizikai kapacitású mérés még szükséges.

The goal at this revision was to preserve financial outcomes across routing and parent selection changes. All three variants passed eight trials each across four profiles and two modes. [Results](../../simulations/computational/system_lab/evidence/comparison.md) establish agreement within each profile. Matched physical capacity remains to be tested.

### 2026-12-15 · Q17 · Poolkapacitás / Pool capacity

[A hárommagos mérés és ismétlési parancs / Three-seed trial and reproduction](../../experiments/mining/Q17_TELEMETRY.md) · [JSON](../../experiments/mining/q17_telemetry.json). Az elkülönített modell a korai jelzés idejét és forgalmát, a késés okozta téves jelzést és a blokkalapú igazítást méri. Standalone model of warning latency, traffic, delivery delays and block-only retargeting.

### 2026-12-15 · Q17 · Szomszédfigyelés / Neighbor monitoring

[H3-próba és ismétlési parancs / H3 monitor trial and reproduction](../../experiments/mining/Q17_NEIGHBOR_PROBE.md) · [Adatok / Results](../../experiments/mining/q17_neighbor_probe.json). Három véletlenmag, kilenc párosított eset és egyetlen, gyanúra indított kérés epizódonként. Three seeds, nine paired cases and at most one alternate-path query per episode.

### 2026-12-16 · Q17 · V2 rendszerútvonal / V2 system route

[A kétirányú Q17 bekötése és terhelése / Q17 round trip and load](../../experiments/mining/Q17_V2_LOAD.md) · [Adatok / Results](../../experiments/mining/q17_v2_load.json). Azonos észlelések, három változat, öt forgalmi profil, 180 futás. Paired H3 queries across three variants and five traffic profiles, including competing payment-protocol messages.

### 2026-12-16 · Q17 · Csomóponti CPU / Endpoint CPU

[V2 CPU-mérés / V2 CPU trial](../../experiments/mining/Q17_CPU.md) · [Adatok / Results](../../experiments/mining/q17_cpu_trial.json). Kilenc változat, tizenkét párosított bemenet, az eredeti FIFO kontroll egyezésével. Nine policies over twelve matched v2 traces, including per-class delivery and block dissemination delays.

### 2026-12-16 · Q17 · Egyidejű poolgyanú / Concurrent pool checks

[Többpoolos mérés / Multipool trial](../../experiments/mining/Q17_MULTIPOOL.md) · [Q17 és kézbesítések / Q17 and ingress](../../experiments/mining/q17_multipool.json) · [Jóváírási idő / Settlement timing](../../experiments/mining/q17_payment_timing.json). A rögzített 6,25% közös csomóponti keretben 24 párosított bemenetet vizsgáltunk. Each of 24 traces uses one shared 6.25% node allocation across pool identities.

### 2026-12-16 · Q17 · Kapacitás-visszatérés / Capacity return

[Blokkidők és helyreállás / Block timing and recovery](../../experiments/mining/Q17_HASH_RETURN.md) · [Measurements](../../experiments/mining/q17_hash_return.json).

### 2026-12-16 · Q17 · Fizetések a visszatérési hullámban / Return-wave settlement

[64-node v2 / 24 párosított futás](../../experiments/mining/Q17_RETURN_PAYMENTS.md) · [Paired block schedules and settlement times](../../experiments/mining/q17_return_payments.json).

[A fogadóoldali könyvelés ideje / Receiver credit timing](../../experiments/mining/Q17_RETURN_PAYMENTS.md#fogado) · [Per-replica timestamps](../../experiments/mining/q17_receiver_credit.json).

[Fogadói értesítés / Recipient hold notice](../../experiments/mining/Q17_HOLD_DELIVERY.md) · [Paired timings](../../experiments/mining/q17_hold_delivery.json).

[V2 fizetési várakozás és útválasztás / Payment barriers and fourth route](../../experiments/mining/Q17_PAYMENT_ROUTE.md) · [Paired timings](../../experiments/mining/q17_payment_route.json).

[Q17 teljes leállás / Full mining pause](../../experiments/mining/Q17_RESTART.md) · [Results and controls](../../experiments/mining/q17_restart.json).

[Q15/Q17 v2 · 48 bányászott blokkos aktivitási ablak / 48-block activity window](../../experiments/mining/Q15_WINDOWS.md#v2) · [Paired capacity measurements](../../experiments/mining/q15_active48_capacity.json).

### 2026-12-22 · S05 · Wallet–Coin

A [Coin-módosítások kompatibilitási próbája](../../.github/workflows/wallet-compatibility.yml) a Wallet 7bfeb962 verziójának kötelező S05 eseteit használja. Az eredményben mindkét forrásverzió szerepel. [Állapot és hiányzó integrációk](SPRINTS.md#sprint-status).

The Coin candidate now runs against the Wallet S05 contract pinned to 7bfeb962. The report identifies both revisions. [Status and outstanding integrations](SPRINTS.en.md#sprint-status).
