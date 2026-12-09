# UCSN block_geometry v0.10 — equal-hop routing and traffic distribution

2026-12-09 · EXPLORATORY / PROPOSED. Selected development baseline: v0.7 `adaptive_random8_slow`. Preserve FCC geometry and eight-candidate damped shortcut selection; no link memory, utility pruning, new mining rules, consensus decisions or economic changes. This is a standalone communication-layer test, not the integrated ledger. Full reconciliation with the original philosophical study remains pending.

## Magyar összefoglaló

108 peer, 450 állandó FCC-él, legfeljebb 48 adaptív gyorskapcsolat, peer-enként legfeljebb négy extra él, 10 s minimális aktív idő és 75% becsült javulás a leváltáshoz. A v0.7 változatlan kódja a `overlay_sim.py`; a `build_routing.py` hash-ellenőrzéssel ebből generálja a `routing_sim.py`-t. A kapcsolati és feldolgozó-választási algoritmus minden karban ugyanaz. Fizikai portkapacitás nem nő új éllel. A kétszekundumos késleltetett közös állapot, fix roster és azonnali topológiaismeret örökölt egyszerűsítés.

Terhelés: 36 s három fázisban, majd 12 s regeneráció. Shift 180/620/280 tx/s, stress 180/780/280 tx/s. A gyors peer feldolgozása shift 20/20/20, stress 20/12/20 tx/s; a többi negyedakkora. Port sávszélesség shift 0,6/0,3/0,6, stress 0,3/0,1/0,3 Mbit/s. Fázisonként 24 gyors peer és változó hotspot. 12 peer offline 12–23 s között; a háttérforgalom 60 db 4000 B üzenet/s; tx 250 B. Minden adatforgalom az azonos peer-szintű ki- és bemenő portokat terheli, a 2×128 B handshake is beleszámít. Azonos külső bemenetek profil/mag szerint. Nincs blokk-gossip, telemetria-továbbítás, tényleges PoW, aláírás, konszenzus vagy véglegességi ACK.

### Útvonalválasztás

Az eredeti v0.7 súlyozott legrövidebb útja a referencia. Csak akkor keresünk alternatívákat, ha a referenciaút legalább két élből áll és maga is minimális lépésszámú. Legfeljebb nyolc, azonos lépésszámú, hurokmentes út, az eredeti becsült költségének legfeljebb 120%-ával; az eredeti mindig jelölt marad. A keresés a hop-távolság csökkentésével és súlyozott suffix alsó korláttal történik. A nyolcas útvonalkorlát NEM azonos a változatlan nyolc kapcsolati jelölttel. Nem állítjuk, hogy minden lehetséges egyenlő hosszúságú út szerepel. Ha a referencia hosszabb, de a becsült költség szerint kedvezőbb, nem kényszerítjük rövidebb hop-útra. Az út elküldéskor rögzül; nincs közbenső újratervezés. A kapcsolatok lecserélésének örökölt szabálya nem változik.

- `original`: az eredeti egyetlen súlyozott út.
- `equal_random`: egyenletes véletlen választás az alternatívák között.
- `equal_load`: a legkisebb becsült időigényű alternatíva; a forrás ugyanazon 1 s-os epochban saját elküldött csomagjainak tervezett portterhelését is számon tartja. Költség: élenként fizikai késleltetés + méretfüggő átviteli idő a kisebb portkapacitás mellett + 0,25 s-ra korlátozott késleltetett kimenő sor + max(saját tervezett kimenő, bejövő portidő). Az elküldés előtt a teljes út minden portját beszámítja. Ez heurisztikus tervezett terhelés, nem pontos kapacitásfoglalás.
- `equal_split`: ugyanaz a költségbecslés, de minden út pozitív választási valószínűséget kap: `p_i ∝ (min(T)/T_i)^2`. Egy egész üzenet egy úton halad; nincs csomagduplikáció vagy mesterséges sávszélesség. Egymást követő tx és háttérüzenetek szétosztása.
- `equal_split_shared`: ugyanez, de a tervezett portterhelést minden forrás közös, azonnali számlálókból ismeri. Idealizált információs kontroll; nincs megvalósított decentralizált foglalás vagy ennek kommunikációs költsége. Nem bizonyított felső korlát.

A forgalmi arányok a route-kéréseknél tervezett üzenetméretek összegeiből számolódnak (retry és háttérüzenet is), nem hop-bájt vagy ténylegesen kézbesített adat. Minden tx és háttérüzenet azonos szabály szerint kap útvonalat; a kapcsolatfelépítési közvetlen handshake nem kerül útvonalválasztásra. A teljes főkönyvi hálózat forgalmát nem modellezi.

### Eredmények, öt párosított mag (71–75)

| Profil | Policy | tx/s | Befejezés 48 s-ig | P95 s | Retry |
|---|---|---:|---:|---:|---:|
| shift | original | 311.64 | 94.18% | 15.11 | 110.6 |
| shift | equal_random | 309.66 | 93.39% | 15.82 | 39.4 |
| shift | equal_load | 314.82 | 95.08% | 15.57 | 101.0 |
| shift | equal_split | 311.94 | 93.96% | 15.27 | 86.8 |
| shift | equal_split_shared | 314.11 | 94.69% | 15.80 | 61.2 |
| stress | original | 258.64 | 82.66% | 23.05 | 729.4 |
| stress | equal_random | 261.65 | 82.83% | 23.05 | 998.0 |
| stress | equal_load | 260.13 | 82.06% | 22.91 | 782.4 |
| stress | equal_split | 256.98 | 81.69% | 23.16 | 870.6 |
| stress | equal_split_shared | 264.39 | 83.94% | 22.87 | 961.0 |

Az equal_load eredeti referenciához képest normál terhelésben +1,0% tx/s és +0,90 százalékpont befejezés; stresszben +0,58% tx/s, de kisebb végső teljesítés és több retry. A helyi súlyozott szétosztás nem igazol jobb működést. A közös tervezési számlálóval működő szétosztás stresszben +2,22% tx/s, +1,28 százalékpont befejezés, több retry; a koordinációs költség nem szerepel. A helyi split esetén a teljes tervezett üzenetbájtok átlagos összegének 19,11% / 23,94%-a más utat választott shift/stress alatt. A több jelölttel rendelkező route-kérések bájtjainak aránya 29,99% / 35,73%. A változatlan, közös fizikai portok jelentős korlátot jelentenek. Kis különbségek, öt mag; nincs statisztikai vagy általános fölény. A v0.7 nyolcjelöltes kontroll marad a fejlesztési alap, az alternatív routing opcionális, további integrált vizsgálat nélkül nincs alapértelmezett váltás.

Mérőszámok: tx/s a 36 s-os terhelési ablakban befejezett feldolgozások/36, completion 48 s-ig / összes érkezés, P95 csak befejezett tranzakciók, within1/within3 az összes érkezéshez mér. A háttérforgalom 4000 B-os szintetikus üzenet, nem teljes blokkszinkron. A tényleges megosztott portkorlát az örökölt szimulátorban érvényes. Folyamatban lévő kapcsolatok leváltása megszakíthatja a küldést; a v0.7 szabályzat változatlan. A megvalósítás nem jelent bizonyított fizikai CPU-, memória- vagy energiahatékonyságot, valós véglegességet vagy decentralizált teljes hálózatvezérlést. A súlyozás és jelöltkorlát kísérleti választás. A v0.5 főkönyvi integráció hátravan.

### Reproduction and verification

Python 3.13, NumPy 2.3.5, SciPy 1.17.0. All 50 main runs use seeds 71–75, two profiles, five policies. First 30 runs are `main/results.csv` (28 fields); the additional 20 split runs are `split/results.csv` (35 fields, seven new counters). Existing data retained unchanged. `main/summary.csv`, `main/paired_deltas.csv`, `split/summary.csv` and `combined_summary.csv` summarize the runs. Eight selected reruns in `split_recheck/results.csv` exactly reproduce all inherited fields (28 or 35). The extended code adds counters but preserves earlier routing decisions. `old_control/results.csv` records the six previous-seed controls, `recheck/results.csv` the two earlier repeat checks. These and pilot runs are not counted among the 50.

```sh
python -m pip install -r requirements.txt
python build_routing.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python experiment.py --workers 4 --out reproduced
```

Compare rows by profile, seed, routing; the new full run emits 35 fields for all modes. The source `overlay_sim.py` is unchanged v0.7 (Git blob `8d802698b2a5a690331c612c2e96007090327664`). The only experimental changes concern per-message path selection and counters. No external compute used.
