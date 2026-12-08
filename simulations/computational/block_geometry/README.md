# Geometriai blokkháló / Geometric block-DAG

**2026-12-08 · v0.1 · PROPOSED / EXPLORATORY** — különálló technológiai kutatás, nem elfogadott UCSN-protokoll. / Standalone technology research, not an approved UCSN protocol. Provisional identifier: block_geometry (no formal research ID assigned).

## Magyar

Cél: a lineáris referencia, a síkbeli szabályos háromszögrács és a térbeli lapközepes köbös (FCC) rács összehasonlítása. Az első két blokk indítási kivétel; minden további blokk legalább egy új szabályos háromszöget zár le, és az összes már létező közvetlen rácsszomszédjára hivatkozik.

- A növekedés determinisztikus, szekvenciális: az érvényes szabad pozíciók közül a Genesishez legközelebbi, egyezéskor lexikografikusan első koordináta nyer.
- 2D: egész axiális koordináták (q,r), négyzetes távolság q²+qr+r²; egységnyi él. 3D: egész FCC-koordináták (x,y,z), páros koordinátaösszeg, négyzetes normalizált távolság (x²+y²+z²)/2; egységnyi él a normalizált térben.
- A blokkhash SHA-256 a dimenzió, a rögzített szélességű koordináták és a rendezett elődhashek összefűzéséből.
- A kapcsolatok az újabb blokktól a régebbi felé mutatnak; a geometriai háromszög nem körkörös hash-függőség.

### Futtatás

Python 3, külső függőségek nélkül, a mappából:

```sh
python ucsn_geometry_sim.py --sizes 1000 10000 100000 --csv reproduced_results.csv
```

[Forráskód](ucsn_geometry_sim.py) · [Eredeti mérési eredmények](ucsn_geometry_results.csv)

100 000 blokk esetén:

| Mért érték | Lineáris | 2D | 3D FCC |
|---|---:|---:|---:|
| Élek | 99999 | 298851 | 582390 |
| Háromszögek | 0 | 198852 | 765032 |
| Tetraéderek | 0 | 0 | 189422 |
| Szabad érvényes pozíciók | 1 | 846 | 8796 |
| Leghosszabb hash-függőségi út (élekben) | 99999 | 421 | 119 |

Korlátok: nincs párhuzamos blokképítés, PoW, konszenzus, pozícióütközés-kezelés, fizikai hálózat, tranzakció vagy gazdasági motor. A szabad pozíciók száma nem áteresztőképesség, a gráf mélysége nem véglegesítési idő. Az FCC és a kompakt, középponttól kifelé növekedés vizsgálati feltételezés. A szimuláció nem módosítja a korábbi gazdasági szabályokat. Az első filozófiai tanulmánnyal való teljes összefésülés és a technológiai alkalmasság igazolása későbbi kutatási feladat; ez nem lezárt döntés.

## English

Purpose: compare a linear reference with a regular 2D triangular lattice and a 3D face-centered cubic (FCC) lattice. Except for the first two bootstrap blocks, each new block closes at least one regular triangle and references every already occupied immediate lattice neighbor.

Growth is deterministic and sequential: choose the eligible unoccupied coordinate nearest genesis, with a lexicographic tie-break. In 2D the squared distance is q²+qr+r²; in 3D the FCC lattice uses integer coordinates with even coordinate sum and normalized squared distance (x²+y²+z²)/2. SHA-256 commits to the dimension, fixed-width coordinates and sorted parent hashes. Hash references point backward to existing blocks.

Run the Python 3 command above from this directory; no external dependencies. The committed CSV contains the original nine measurements; the table above summarizes the 100,000-block runs.

Limitations: no parallel block creation, proof of work, consensus, position collision resolution, physical network, transactions or economic engine. Eligible positions are not throughput and graph depth is not finality latency. FCC and compact outward growth are experimental assumptions. Existing economic rules remain unchanged. Full reconciliation with the original philosophical study and validation of technological suitability are pending; this is not an approved design decision.
