# Q17 · Bányászok visszatérése / Return of mining capacity

2026-12-16 · [English](#english) · [Futtató / Runner](q17_hash_return.py) · [Adatok / Results](q17_hash_return.json) · [Korábbi blokkmodell / Prior block model](Q17_TELEMETRY.md)

A korábbi Q17 blokkmodell két felezési idejét vizsgáltuk 90% kapacitásvesztéskor. A kiesés egy elfogadott blokk után indul. A bányászok vagy távol maradnak, vagy pontosan 8, illetve 64 célblokköz elteltével egyszerre visszatérnek. Egy T egy célblokköz. Az időpontot a szimulációs óra adja, így két blokk között is változhat a kapacitás. A még hátralévő munkát az új sebességgel végezzük el. A következő blokkig ugyanaz a nehézség marad érvényben.

| Forgatókönyv és mérőszám | Fix nehézség | 8T felezési idő | 32T felezési idő |
|---|---:|---:|---:|
| Tartós kiesés után az első blokkig, átlag | 10,05 T | 10,05 T | 10,05 T |
| Tartós kiesés után a célsáv eléréséig, medián a megerősített esetekben | – | 41,52 T | 169,08 T |
| 8 T kiesés után blokkok száma az első 8 T-ben, átlag | 7,99 | 11,54 | 8,97 |
| 64 T kiesés után az első blokkig, átlag a visszatéréstől | 1,00 T | 0,11 T | 0,35 T |
| 64 T kiesés után blokkok száma az első 8 T-ben, átlag (95. percentilis) | 7,98 (13) | 28,29 (34) | 21,51 (28) |
| 64 T kiesés után a célsáv eléréséig, medián a visszatéréstől | 0 T | 16,51 T | 54,77 T |
| Teljes kapacitású kontrollban blokkok száma az első 8 T-ben, átlag | 7,99 | 7,57 | 7,86 |

A célsáv 0,8–1,2 T a következő blokk feltételesen várható idejére. A táblázat a sávba lépés időpontját adja, ha a két következő blokk után beállított nehézséggel is a sávban marad. Tartós kiesésben 256 T végéig a 8T-s futások 100%-ában, a 32T-sek 99,24%-ában, fix nehézségnél 0%-ban teljesült ez a feltétel. Minden visszatéréses esetben 100% volt az arány. A nulla azt jelenti, hogy a visszatéréskor érvényes nehézség már megfelelt a feltételnek.

A 8T-s szabály gyorsabban alkalmazkodott mindkét irányban. Hosszabb kiesés alatt jobban könnyített a bányászaton. Emiatt amikor ugyanarra a nehézségre hirtelen visszatért a teljes kapacitás, sűrűbben jöttek a blokkok. A következő csomóponti próbához ez a változat adja az erősebb terhelési esetet. A mérés ideális blokkórát, valós értékű célt és azonnali blokkelfogadást használ. A tényleges blokkterjesztés, az elágazások és a fizetési késés hatása itt még nyitott.

## English

The idealized block-only Q17 target is 2^((elapsed/T − height)/half_life), relative to the starting target and updated only at accepted blocks. The clock starts on a block at equilibrium. With capacity reduced from 1 to 0.1, the next block still took 10.05 T on average (95th percentile 30.04 T) under every rule. Holding capacity at 0.1, median time to the target band among confirmed paths was 41.52 T with the 8T half-life and 169.08 T with 32T. Respectively 100% and 99.24% confirmed within 256 T. A fixed target never reached the band after permanent loss.

After a return to full capacity at 8 T, the two rules produced 11.54 and 8.97 blocks on average over the following 8 T. A return at 64 T produced 28.29 and 21.51 blocks (95th percentiles 34 and 28). Median times to the band after this later return were 16.51 T and 54.77 T. The faster adjustment is a candidate for a block-propagation load trial. This simulation measures ideal block production only.

Reproduce from the repository root with Python and NumPy using `python experiments/mining/q17_hash_return.py`. Each scenario uses 60,000 paths with the same per-height exponential work samples across rules and scenarios (20,000 each from seeds 402, 403, 404). At a mid-block return the miner completes the remaining work at full capacity and the anchor stays fixed. The recovery statistic records entry into a band of 0.8–1.2 T in conditional expected next-block time, confirmed at the following two block tips. It can start at the transition itself. The JSON reports pooled and per-seed estimates, with confirmation rates and medians among confirmed paths through 256 T after the transition.
