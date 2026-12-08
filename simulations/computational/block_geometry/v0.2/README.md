# UCSN geometric block-DAG — technology experiment v0.2

Date: 2026-12-08. Status: EXPLORATORY / PROPOSED, not an accepted UCSN architecture. This package is independent from the economic engine and changes none of its rules. The name v0.2 denotes the experimental software package, not a formal decision ID. Reconciliation with the first philosophical study and a final technology decision remain pending.

## Magyar összefoglaló

A v0.1 geometriai motorra építve a párhuzamos háromszögzárást, a helyi blokképítést, a sávszélesség- és késleltetésfüggő P2P terjedést, az egyszerűsített elszámolást és egy külön, valódi kriptográfiával működő szekvenciális prototípust vizsgáltuk. A szabályos 2D háromszögrács és 3D FCC rács mellett lineáris és 3/6 elődhivatkozásos szabad DAG-kontrollokat használtunk. Minden új geometriai blokk az előzőleg ismert szomszédokhoz kapcsolódik, és az első két indítóblokk kivételével legalább egy valódi hash-kapcsolatokkal lezárt háromszöget hoz létre. A szimultán létrejött blokkok egymásra nem hivatkoznak.

### Eredmények

45 szinkron körös teszt, 80 hálózati alap- és skálázási teszt, 60 pozícióválasztási érzékenységi teszt (ebből 10 ismétli a hálózati alapfeltételeket), 9 kriptográfiai futás: összesen 194 rögzített futás, nem mind független. A hálózati 80 futás determinisztikus eredményei az ismételt futásban egyeztek, a futtatási idő kivételével. A kriptográfiai futások mindegyikében 240 blokk, 1904 ténylegesen aláírt és ellenőrzött tranzakció; minden maghoz mindhárom topológián azonos végső UTXO-állapot. 27 szándékosan hibás blokk (módosított fejléc, érvénytelen aláírás, ismételt input) elutasítva, állapotmódosítás nélkül.

Magas terhelés, 12 csomópont, 240 ajánlat, 3 mag: FIFO esetén mindegyik modell ~87–92 utólag elszámolt egyedi tranzakció/s. A csomópontonként eltérő tranzakciópreferencia alkalmazásával a lineáris 90.89, DAG-3 280.18, DAG-6 280.24, 2D 246.33, 3D 274.32 tranzakció/s. A bemenet 300 tranzakció/s.

Magas terhelés, 48 csomópont, 600 ajánlat, 2 mag, eltérő tranzakciópreferencia:

| Modell | Megmaradó blokk (%) | Egyedi tx/s |
|---|---:|---:|
| Lineáris | 12.92 | 51.77 |
| DAG-3 | 100.00 | 266.80 |
| DAG-6 | 100.00 | 266.67 |
| 2D | 40.42 | 156.21 |
| 3D | 75.75 | 250.24 |
| 3D, pozíciópreferencia (bucket) | 84.00 | 261.51 |

A 48 csomópontos 3D bucket változatban a közvetlen pozícióütközés futásonként átlagosan 85-ről 50-re csökkent; az elutasított elődöktől függő blokkok 60.5-ről 46-ra csökkentek. A 3D bucket+0.6s guard 83.25% megtartást és 262.11 tx/s-ot ért el. A 2.5s korpreferencia rontotta a teljesítményt. A preferált pozíciók kiválasztása rögzített csomóponttagságot feltételez; nem kész nyílt hálózati megoldás.

### Korlátok / döntési helyzet

A hálózati kísérlet közös tranzakció-beérkezést (nem külön tranzakciógossipot), megbízható kézbesítést, állandó kapcsolati gráfot és Poisson blokkajánlatokat feltételez. Az elfogadás determinisztikus, a teljes kézbesítés utáni elszámolás; nincs online véglegességi garancia, valódi PoW a hálózati modellben, aláírás vagy általános UTXO-rendszer. A DAG-kontrollok minden függőségileg érvényes blokkot megtartanak, így nem Bitcoin/Kaspa implementációk. A geometriai rács és a P2P kommunikációs gráf különböző. Az egyedi tx/s nem végleges TPS; a P95 inclusion nem finality; az idő és az adatméret kísérleti. A külön kriptográfiai prototípus szekvenciális, nincs P2P/elosztott konszenzus, és csak egész, egy-input/egy-output átutalásokat kezel, díj/kibocsátás nélkül. A szimulátor faliórája nem valós csomópont-költség; a helyi kriptográfiai CPU-mérés nem valós hálózati teljesítmény. Energiafogyasztás nem mért. Szándékosan nem modelleztünk visszaélést vagy támadásokat; a hibás blokkok elutasítása alapvető helyességi ellenőrzés. Nincs elfogadott konszenzus, biztonsági modell, nyílt tagság vagy UCSN gazdasági integráció.

## English: methods and reproduction

- `ucsn_geometry_sim.py`: original v0.1 sequential compact growth, retained unchanged. `parallel_frontier.py`: 1,000 occupied positions for each spatial model, 100 synchronized rounds, 8/32/128 proposals per round, three seeds. Compact (same coordinate) versus uniform independent choice; only pre-round parents are referenced. Linear reference permits one winning block per round. This is a feasibility/occupancy test, not a mining benchmark.
- `network_sim.py`: event-driven flooding over a connected ring with neighbors at offsets ±1 and ±2 (four links per node); independent directed link latencies uniform over [0.5, 1.5] times the scenario base latency, per-directed-link serialization queue, all deliveries reliable. Same seed gives each model the same network and exogenous proposal schedule. Poisson aggregate proposals 4/s (low) or 20/s (high); base per-link latency 20 or 150 ms; link bandwidth 5 or 1 Mbit/s; synthetic offered transactions 60 or 300/s; capacity 20 transactions per block. Modelled block bytes = 80 + 32*max(0, parents-1) + 8*coordinate_dimension + 250*transaction_count. This is a size assumption, not the crypto prototype wire format. Two shared bootstrap blocks. Locally known parent closure required. Geo models enforce unique sites and a linked pair of unit-distance parents; all currently selected local adjacent parents are referenced. Geometric settlement processes (depth, hash) in ascending order, keeps first coordinate occupant, rejects descendants of rejected parents. The linear control picks the deepest chain with deterministic hash tie-break. Free DAG-3 and DAG-6 prefer tips, then recent known accepted blocks, cap their parents and retain all dependency-valid blocks. These are idealized controls, not security-equivalent protocols. No coordination of mining or global shared block view for local selection. After drainage all peers independently replay the complete delivered set; same accepted block set and transaction-state hash are asserted. Transaction IDs model pre-funded independent inputs, duplicates applied only once; no actual signature checks in this simulation. FIFO versus `stripe` prioritization by input ID modulo fixed peer count. Unique tx/s = distinct post-drain applied IDs / proposal-window duration; no finality claim. P95 inclusion = time of canonical inclusion minus release time (not time to finality); propagation = time until all peers first receive a block. Network bytes include duplicate forwarded block messages. Rollback metrics compare local selected sets only at successive proposal observations and post-drain. Measured runtime is simulator execution time only.
- `position_experiments.py`: same high-load model and striped tx policy, uniform vs `bucket` SHA-256(position representation) modulo peer count with fallback; optional all-parent age preference 0, 0.6 or 2.5 seconds with fallback. Known fixed roster, not permissionless membership. These are policy sensitivity tests, not optimized production rules.
- `crypto_prototype.py`: separate sequential cryptographic proof of concept. Real SHA-256d PoW with 8 zero leading bits (toy difficulty), actual signed secp256k1 ECDSA transfers, Merkle root, exact header bytes, parent/geometry validation, single-input/single-output UTXOs, atomic ledger updates, independent replay. All initial units fixed (256,000), no fees, subsidy, or UCSN economic engine. Same initial ledger and deterministic transaction inputs per seed. Synthetic test keys only; NEVER use them for real funds. CPU timings apply only to this shared Python environment and code; no physical energy measurement. Neither model proves real-time finality or security.

Reference comparison, three seeds each, 240 blocks / 1904 signed transfers per run:

| Model | Mean serialized header bytes | Mean validated tx / process CPU second |
|---|---:|---:|
| Linear | 97.87 | 2313.14 |
| 2D | 166.40 | 2332.44 |
| 3D | 235.20 | 2274.03 |

Header serialization is custom experimental, not Bitcoin-compatible. These differences are small in local signature-dominated validation and cannot establish a network advantage. The 3D topology is promising relative to 2D and linear in this controlled simulation; it has not beaten the free DAG controls and does not establish a safe protocol.

Run from this directory (Python 3.13.5 was used; network and frontier use standard library only; crypto uses `cryptography==46.0.4`):

```sh
python parallel_frontier.py --csv parallel_results.csv
python network_sim.py --csv network_results.csv
python network_sim.py --csv network_scale_results.csv --attempts 600 --peers 48 --seeds 2 --scenarios high
python position_experiments.py --csv position_results.csv
python -m pip install -r requirements.txt
python crypto_prototype.py --csv crypto_results.csv
```

CSV files contain all recorded runs. Timing columns naturally vary between reproductions. Do not treat repeated conditions as independent evidence. Further local research is possible on collision rules, permissionless position selection, variable membership, transaction propagation and candidate finality mechanisms. A production decision requires a specified and justified consensus, peer diversity/latency and churn models, real multi-host testnet and hardware/power measurements. No economic rules have been changed.
