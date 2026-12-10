# UCSN I05 — CPU-költség visszacsatolása / CPU-budget feedback

2026-12-10 · **FCC részjelentés / FCC pilot results**. Nem lezárt teljes topológiai vizsgálat. A főkönyv szerkezeti szabályai és a gazdasági modell változatlanok.

## Magyar

Az I01 azonos FCC paraméterei: 64 csomópont, 8 régió, 268 kapcsolat, 1024 szintetikus tárca, 2400 kérés/s, 1,8 s terhelés + kiürítés, 40 tx/blokk, 400 ms-os flush, T04.1 multi és T03.2 vezérlés. A 36 egyedi eset 3 mag (401–403) × 3 profil × 2 blokkgráf × 2 CPU-faktor (0 és 1). R2 a P9 egzakt implementációval; DAG-2 eredeti tip-first szabály. Mindkét modell azonos névleges CPU-keretet kap.

### Kalibráció és végrehajtás

A nulla terhelésű futásban az elődválasztás process CPU-idejét megmérjük (P9 indexszinkronnal együtt); az adott mag/profil/modell átlagos ms/blokk értékét használjuk az x1 futás fix blokkonkénti CPU-terheléséhez. Egy 10 ms-os tick 8 absztrakt CPU-egységet ad, egy egység 1000 milli-egység, így 1 egység = 1,25 modell-ms. A terhelés kerekítése: max(1, round(ms * 8 * 1000 / 10 * faktor)). A blokk először a megmaradt helyi kapacitást használja, a hiányzó munka a tranzakciókkal közös FIFO-sorba kerül. A tényleges választás a munka befejezésekor ismert lokális állapotból történik. Az időzítés emiatt változtathat a gráfon; a szabály nem változik. A terhelt futásban mért tényleges idő nem módosítja visszamenőleg a kalibrált fix díjat. Az egzakt I02 audit ideje nem része a terhelésnek.

| Profil | R2 x0 tx/s | DAG-2 x0 tx/s | P9 x1 tx/s | DAG-2 x1 tx/s |
|---|---:|---:|---:|---:|
| local75 | 702.22 | 702.22 | 709.07 | 711.11 |
| hotspot | 457.41 | 457.41 | 454.26 | 451.67 |
| corridor | 392.22 | 392.22 | 391.48 | 392.04 |

Az értékek három mag átlaga, az 1,8 s-os érkezési ablakban sikeres orákulumos egyenlegmódosítások/s, nem véglegesített TPS.

| Profil | P9 őselérés | DAG-2 őselérés | P9 gráfút | DAG-2 gráfút | P9 terhelt ms/blokk | DAG-2 terhelt ms/blokk |
|---|---:|---:|---:|---:|---:|---:|
| local75 | 57.31% | 32.74% | 4.35 | 13.05 | 0.822 | 0.270 |
| hotspot | 80.59% | 45.36% | 4.62 | 18.15 | 0.674 | 0.222 |
| corridor | 82.86% | 52.64% | 4.65 | 21.18 | 0.739 | 0.268 |


### Ellenőrzés

36 teljes FCC-konfiguráció, 155520 ismételt szintetikus kérelem, 26090 létrehozott blokk. 18 x0 futásban 97/97 archivált nem-időzítési mező egyezett (a futtató ellenőrzése). Az x1 R2 futásokban 6528 egzakt választási audit, a geometria, az elődök és az RNG-állapot egyezik az I02-vel az aktuális lokális nézeten. Minden futásban pénzmegmaradás, orákulum-egyezés, nulla végső foglalás; a párosított x0/x1 és R2/DAG-2 végállapot egyezik. A CPU-költség ténylegesen levonódik a virtuális keretből. Az FCC elszámolási teljesítmények közel azonosak, az R2 rövid irányítatlan útja és nagyobb őselérése megmarad. Nem állapítható meg általános kapacitásfölény.

### Korlátok és hátralévő vizsgálatok

A kalibráció absztrakt, nem teljes csomóponti hardverbenchmark. Csak az elődválasztás (és P9 indexszinkron) terhelt; hash-ellenőrzés, telemetria, valós aláírások, I/O, memória és konszenzus többletköltsége nincs teljesen modellezve. A pénzügyi commit továbbra is orákulumos, a blokkterjesztés teljes replikációval működik. Nincs valódi véglegességi vagy stabilitási bizonyítás. A két szabad topológia és a CPU-faktor érzékenységi vizsgálata még nincs befejezve; ez a részjelentés nem tartalmaz ilyen eredményeket. A CPU-kalibráció és FIFO-ütemezés kísérleti választás. A T05 és a gazdasági szabályok változatlanok.

## English

FCC-only interim results: 36 unique cases (3 seeds × 3 profiles × 2 ledger rules × 2 CPU factors). Matched I01 resources and traffic. P9 and DAG-2 selection process CPU is calibrated on each zero-charge case and charged as fixed integer milli-units against the same 8-unit/10-ms node budget; residual work joins the transaction FIFO. Selection uses the local view at completion. Exact I02 audits pass for 6528 charged R2 selections. All zero-charge archive checks and financial invariants pass. Similar modeled settlement rates, stronger R2 graph reach and shorter undirected graph paths; no proven finality, production capacity, or general superiority. CPU calibration is experimental and excludes other node costs. The free/regional-free topology and sensitivity sweeps remain open. No geometry or economic rule changes.

## Reproduction

Extract research_package.zip. Python 3, NetworkX 3.6.1 (same I01 dependency). The engine is already patched; build_budget.py records the patch and is idempotent on this package. The runner resumes case files; use a new directory for independent reruns. CPU calibrations vary across runs.

```sh
python run_budget.py --models fcc --factors 0 1 --workers 2 --dir reproduced_cases
```

The included cases/ directory contains all 36 original records, reference/ the 18 matched FCC I01 records; summary.csv and results.csv are derived. No external compute used in the archived tests.
