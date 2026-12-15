# Erőforrás és adatforgalom · Resource use and traffic

[Azonos összkapacitású összevetés / Equal capacity comparison](../../experiments/equal_capacity/README.md) · [S03](SPRINTS.md#s03) · [S07](SPRINTS.md#s07)

[Magyar](README.md) · [English](README.en.md) · [Rögzített adatok / Pinned data](https://github.com/neero03gds-a11y/UCSN-Coin/blob/d46a60ade471e9ab73e466417a640d65d461b889/simulations/computational/system_lab/evidence/comparison.json) · [Mérés / Counters](../../simulations/computational/system_lab/network.py)

[Gyors értesítés és helyreállítás költsége külön kontrollal / Hold notice and recovery with a separate baseline](../../experiments/hold_notice/README.md)

[Nyugtázás és tartalékút · 36 futás / Acknowledgements and failover · 36 trials](../../experiments/hold_notice/FALLBACK.md)

## 2026-12-15 · Rövid összehasonlítás / Short comparison

A `dag8` normál próbában a v2 a v1-hez viszonyítva **48,74%-kal kevesebb időrést, 41,67%-kal kevesebb modellezett CPU-munkát és 47,08%-kal kevesebb adatforgalmat** igényelt. Kiesés mellett a csökkenés rendre 48,62%, 40,83% és 45,93%. A DAG-2 adatigénye a v1-hez közeli. A v2 556 irányított élt használ, a v1 és a DAG-2 536-ot.

In the clean `dag8` test, v2 used **48.74% fewer ticks, 41.67% less modelled CPU work and 47.08% less traffic** than v1. With faults the reductions were 48.62%, 40.83% and 45.93%, respectively. DAG-2 traffic was close to v1. The v2 configuration uses 556 directed edges, compared with 536 for v1 and DAG-2.

**Mi okozhatja a különbséget?** A normál `dag8` próbában a rendszerüzenetek élről élre történő továbbításainak száma 54 432-ről 20 412-re csökkent a v2-ben. Ez 62,5%-os csökkenés. A felhasználói forgalom 332, a blokkforgalom 14 994 továbbítást igényelt mindhárom változaton. Az útvonalak és az összkapacitás hatását azonos erőforrású próbával lehet szétválasztani.

**Where did the counts change?** Clean `dag8` system traffic fell from 54,432 transmissions across individual links to 20,412 in v2, a 62.5% drop. All three variants recorded 332 user and 14,994 block transmissions. A matched-capacity test is needed to isolate the effect of routing from that of extra capacity.

### Egységek / Units

- **N** = normál / clean, **F** = kiesés / fault. Futásonként 14 blokk, 28 sikeres utalás és 14 elutasítás. / Each trial covers 14 blocks, 28 successful transfers and 14 rejections.
- **CPU** = `cpu_used`, modellezett munka msu egységben. **B** = `hop_bytes`, az összes élen továbbított bájt. Ugyanaz a csomag minden érintett élen újra beleszámít. / Simulated CPU work in msu and bytes summed across links. Each hop counts separately.
- **TX** = sikeres utalás / successful transfer. A teljes futás ráfordítását osztjuk 28-cal, az elutasítások és a protokoll forgalmát is beleértve. / Divide total work and traffic by 28, including rejection and protocol overhead. 1 MB = 1 000 000 B. A táblázatban pont a tizedesjel. / Decimal separator is a point.
- A tényleges üzemeltetési költséghez mérni kell a gépenkénti energiafogyasztást, a számlázott adatforgalmat és a tartós tárhelyigényt. A küldő jutaléka külön gazdasági tétel. / Actual operating costs require measured per-host energy, billable traffic and persistent storage. The sender's levy is a separate economic entry.

| Profil / Profile | Mód / Mode | Rendszer / Variant | Időrés / Ticks | CPU (msu) | B | 10⁶ msu / TX | MB / TX |
|---|---|---|---:|---:|---:|---:|---:|
| dag8 | N | R2-P9 v1 | 8866 | 326581600 | 54252064 | 11.664 | 1.938 |
| dag8 | N | R2-P9 v2 | 4545 | 190501600 | 28708156 | 6.804 | 1.025 |
| dag8 | N | DAG-2 | 8866 | 326579360 | 54167896 | 11.664 | 1.935 |
| dag8 | F | R2-P9 v1 | 9056 | 304033600 | 50510258 | 10.858 | 1.804 |
| dag8 | F | R2-P9 v2 | 4653 | 179905600 | 27310966 | 6.425 | 0.975 |
| dag8 | F | DAG-2 | 9056 | 304031360 | 50427098 | 10.858 | 1.801 |
| standard | N | R2-P9 v1 | 8866 | 326581600 | 54252064 | 11.664 | 1.938 |
| standard | N | R2-P9 v2 | 4545 | 190501600 | 28708156 | 6.804 | 1.025 |
| standard | N | DAG-2 | 8866 | 326579360 | 54167896 | 11.664 | 1.935 |
| standard | F | R2-P9 v1 | 9056 | 304033600 | 50510258 | 10.858 | 1.804 |
| standard | F | R2-P9 v2 | 4653 | 179905600 | 27310966 | 6.425 | 0.975 |
| standard | F | DAG-2 | 9056 | 304031360 | 50427098 | 10.858 | 1.801 |
| threshold | N | R2-P9 v1 | 8866 | 326581600 | 54168832 | 11.664 | 1.935 |
| threshold | N | R2-P9 v2 | 4545 | 190501600 | 28662028 | 6.804 | 1.024 |
| threshold | N | DAG-2 | 8866 | 326579360 | 54084412 | 11.664 | 1.932 |
| threshold | F | R2-P9 v1 | 9056 | 304033600 | 50432166 | 10.858 | 1.801 |
| threshold | F | R2-P9 v2 | 4653 | 179905600 | 27266314 | 6.425 | 0.974 |
| threshold | F | DAG-2 | 9056 | 304031360 | 50347746 | 10.858 | 1.798 |
| compressed | N | R2-P9 v1 | 8866 | 326581600 | 54251812 | 11.664 | 1.938 |
| compressed | N | R2-P9 v2 | 4545 | 190501600 | 28708156 | 6.804 | 1.025 |
| compressed | N | DAG-2 | 8866 | 326579360 | 54167896 | 11.664 | 1.935 |
| compressed | F | R2-P9 v1 | 9056 | 304033600 | 50510258 | 10.858 | 1.804 |
| compressed | F | R2-P9 v2 | 4653 | 179905600 | 27310966 | 6.425 | 0.975 |
| compressed | F | DAG-2 | 9056 | 304031360 | 50426846 | 10.858 | 1.801 |

### Következő mérések / Future comparisons

Az összevetés előtt ellenőrizd a bemenet, a sorrend és a pénzügyi eredmény egyezését. Külön sorba kerüljön minden profil és üzemmód. Az egy sikeres utalásra jutó értékekhez a tényleges sikerszámot használd. Nulla siker esetén az egységköltség nem értelmezhető.

Check input, order and financial parity first. Keep each profile and fault mode separate. Divide totals by the actual success count. Unit cost is undefined at zero successes.

A [720 kéréses C6](../../simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) külön végrehajtási szakaszánál a [három eredménysor](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) `ticks`, `cpu_used_msu`, `shared_served_bytes` és `success` mezőit használd. A teljes hálózati számláló már tartalmazza a protokoll-, blokk- és felhasználói forgalmat. A C5 konszenzus és a C6 végrehajtás külön mérés. A GitHub-feladat időtartama a futtatógép idejét is tükrözi.

For the separate C6 execution stage, compare `ticks`, `cpu_used_msu`, `shared_served_bytes` and `success` from each arm. The [traffic total](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_serialized_wire.py) already includes protocol, block and user bytes. Keep C5 consensus and C6 execution separate. GitHub job duration also reflects runner performance.
