# UCSN — Three-system functional parity and calibrated-cost gate
# Háromrendszeres funkcionális paritás és költségkalibráció

> Történeti H2-vizsgálat. [Az aktuális összevetésben R2-P9 v1, R2-P9 v2 és DAG-2 szerepel.](../../system_lab/README.md#three-systems)
>
> Historical H2 study. [Current comparison of R2-P9 v1, R2-P9 v2 and DAG-2](../../system_lab/README.en.md#three-systems).

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · User-directed matched integration.

## Magyar

A projektgazda kérése szerint az R2-P9, DAG-2 és N-SN rendszert azonos funkcionális állapoton és erőforráskereten kell összehasonlítani. A közös H2 szint az eddig ténylegesen integrált funkciókat jelenti, nem a teljes T05–T10 vagy M01–M10 megvalósulását. Az N-SN v0.2 az örökölt DAG2 validáló adapterre épülő önálló tanuló elődválasztási politika; neurális overlay, koordináció és modellhelyreállítás még nem integrált.

| Funkció | R2-P9 | DAG2 | NSN | Korlát |
|---|---|---|---|---|
| M1 8+1+1, közös port/él/CPU | igen | igen | igen | közös modell, nincs fizikai többgépes hálózat |
| T02–T03 munkamegosztás, add-only max8 | igen | igen | igen | közös kísérleti vezérlés, nem neurális overlay |
| T04.1 többes foglalás | igen | igen | igen | közös per-wallet sorrend |
| T05 Q1 2/3 bizonyítéklánc | igen | igen | igen | trusted owner, nem független replikált állapot |
| P1 tartós helyi posting és outbox | igen | igen | igen | helyi atomikusság |
| H1/H2 tartós transport és actor replay | igen | igen | igen | nem teljes fizikai node restart |
| Elődválasztás | P9 | két szabad tip | két tanuló előd | R2 max3; mérni a tényleges bájtokat és elődszámot |
| H3–H5 | nyitott | nyitott | nyitott | csak focused pilot |
| T06–T09, M01–M10, PoW/BFT finalitás | nyitott | nyitott | nyitott | nem teljes fizetési rendszer |

### A mérés

A run_three_system_parity.py ugyanabban a GitHub runner folyamatban, ugyanazzal a kódverzióval futtatja a négy kart: R2, DAG2, NSN_OFF, NSN. Mindegyik ugyanazt a 64 node, 1024 wallet, 268 eredeti élű FCC overlayt és max8 add-only gyorskapcsolati keretet, T05 Q1/P1 és H0/H1/H2 módot, 60 tick terhelést kapja. 4 port packet/tick irányonként, 2 packet/él/tick irányonként, 8 CPU egység/10 ms, 400 ms blokkflush. Az eredeti gazdasági pilot 1/10000 UCSN egysége és szintetikus díjai változatlanok, nem M01–M10 teljes integráció. A valódi workload és kezdeti élek hash-e ugyanaz minden párosított csoportban; a veszteséginjektálás seed/tx/phase szabálya azonos, az offline kézbesítések száma a végrehajtási időtől függhet.

1. Kalibráció: seed401, 0,5 ms közös absztrakt selector charge. Ugyanazon host process CPU idő mérése mind a négy selectoron, tanulás+inference az NSN esetén; P9 audit költségét külön tartjuk, nem protokollköltség.
2. Értékelés: seed402, új workload és új neurális súlyok, nincs kalibrációból átvitt tanulás. A jelölt mért átlag CPU idejét felfelé kerekítjük a milli-unit közös CPU sorba, azonos fizikai keretben. A visszamért selector CPU / charge arányt is rögzítjük, hogy lássuk az esetleges alul-/túlterhelést. A kalibráció fix átlag, nem per-proposal worst-case vagy fizikai hardvergarancia.
3. Minden csoportban ellenőrzés: azonos input hash és pénzügyi végállapot, supply/fee/ops/volume, lezárt foglalás, tartós posting/nyugta, P9 audit, eredeti élek, port és CPU elszámolás, üzenet- és hop-számlálás. Mérés: fizetési P95, átlag, határidő, blokkpropagáció, all-peer rögzítés, blokkok bájtjai és elődszáma, oksági elérhetőség, CPU és adatforgalom, régi 2500 tick kiürítési határ. Diagnosztikai limit 18000 tick, nem teljesítményjavulás.

9 csoport (3 forgalmi profil × 3 recovery mód), csoportonként 4 kalibráció + 4 független értékelési futás, összesen 72 konfiguráció. A teljes rendszerparitás feltételeit és eredményeit minden további lépcsőben frissíteni kell. Eredmények csak ellenőrzött futás után. A már meglévő fix-charge és faktoros overlay kontrollok változatlanok.

### Korlátok és későbbi hangolás
Azonos erőforráskeret nem jelenti azonos költséget: a jelöltek saját selector CPU-t fogyasztanak, a valós blokkpayload külön mért; a tanulás többlet memóriája, telemetria, topológiaépítés, SQLite I/O, tényleges aláírás/validáció és teljes helyreállítás költsége továbbra sem kalibrált. A mért host CPU VM-függő; az átlagot külön seedre extrapoláljuk. A P95 és TPS a pilot elszámolásra/rögzítésre vonatkozik, nem végleges settlement TPS. Az NSN_OFF determinisztikus coverage kontroll; a neural architecture saját lokális routing/growth/koordinációs funkciói és a determinisztikus fallback még fejlesztendők. H3–H5, T06–T09 és teljes gazdasági motor mindhárom jelölt közös funkcionális kapui. A tanulás és a gazdasági érvényesség különválasztása kötelező. Az első filozófiai tanulmány és M01–M10 továbbra is változatlan. MIT licenc; külső komponensek saját licencei.

## English

Common H2 parity gate for R2-P9, DAG2 and NSN, plus NSN_OFF ablation. Same 64 nodes, 1024 wallets, FCC overlay and resource budgets, common M1, T04.1, Q1/P1 and H0/H1/H2. H3–H5, T06–T09 and M01–M10 remain missing for all; NSN currently uses the inherited DAG2 validator with a distinct learned parent policy, not a fully independent consensus or neural overlay. Calibration seed401 measures selector process CPU on the same runner, using the common nominal charge; held-out seed402 runs with each candidate's measured mean charged to the same CPU scheduler, fresh neural models. Input and financial state hashes, supply, fees, volume, holds, postings, ACKs, resource accounting and exact P9 audit checked. Nine groups, four calibration and four evaluation cases each, 72 configurations. Record real CPU/charge ratio, block bytes/parents, latency, throughput proxies and causal reach. No finality claims: controller/IO/telemetry/memory cost and complete recovery remain uncalibrated or missing. Preserve earlier controls and all raw data; repeat at every integration gate.


## Első ellenőrzött H0 csoportok / First verified H0 groups

[Actions 48668096380](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48668096380), [24 nyers sor](parity_h0_verified.jsonl). H0 mindhárom profil teljes (12 kalibráció, 12 független értékelés), minden csoportban azonos input és pénzügyi végállapot. Seed402, mért selector CPU-díjjal futtatott értékelés, 1440 kérelem/eset.

| Profil | Mutató | R2-P9 | DAG2 | NSN_OFF | NSN |
|---|---|---:|---:|---:|---:|
| local75 | Rendszer P95 ms | 2510 | 2530 | 2530 | 2510 |
| local75 | Oksági elérhetőség % | 29,07 | 23,14 | 30,86 | 28,00 |
| local75 | Mért CPU ms/blokk | 0,420 | 0,113 | 0,206 | 0,520 |
| hotspot | Rendszer P95 ms | 5230 | 5180 | 5230 | 5320 |
| hotspot | Oksági elérhetőség % | 73,41 | 50,32 | 63,19 | 62,58 |
| hotspot | Mért CPU ms/blokk | 0,675 | 0,189 | 0,333 | 0,872 |
| corridor | Rendszer P95 ms | 5880 | 5670 | 5670 | 5880 |
| corridor | Oksági elérhetőség % | 80,32 | 60,43 | 67,80 | 71,88 |
| corridor | Mért CPU ms/blokk | 0,441 | 0,141 | 0,247 | 0,603 |

A három H0 profilban NSN elérhetőség DAG2-nél magasabb, de NSN_OFF-nál csak corridor esetben; a tanulás önálló előnye így még nem igazolt. R2 átlagosan ~2,93–2,97 elődöt használ, DAG2 és NSN pontosan kettőt. A tényleges selector CPU és kalibrált díj aránya H0 esetekben kb. 0,83–1,20: az átlagkalibráció nem tökéletes. A teljes H1/H2 mátrix az első ellenőrzéskor még fut; nem állítunk végleges rangsort. / Three H0 groups completed with matched states; neural reach improves over DAG2 but learned-off wins two of three profiles. Do not rank final systems before remaining H1/H2 and full functional gates.


## További ellenőrzött H1/H2 csoportok / Additional verified H1/H2 groups

A 48668096380 futásból további öt teljes csoport igazolt (40 konfiguráció): local75/H1, local75/H2, hotspot/H2, corridor/H1, corridor/H2. [Nyers adatok](parity_h1_h2_first_verified.jsonl). H0-val együtt 64/72 konfiguráció sikeres a lekérdezéskor; hotspot/H1 még nem zárult le. Minden lezárt csoport egyező bemenetet és pénzügyi végállapotot adott. Seed402, független kalibrált kiértékelés:

| H2 profil | R2-P9 / DAG2 / NSN_OFF / NSN rendszer P95 (ms) | Oksági elérhetőség (%) | Mért selector CPU (ms/blokk) |
|---|---|---|---|
| local75 | 5010 / 5010 / 5010 / 5010 | 57,15 / 36,97 / 51,02 / 53,30 | 0,654 / 0,273 / 0,396 / 0,882 |
| hotspot | 9310 / 9720 / 9660 / 9310 | 81,46 / 54,94 / 69,10 / 71,47 | 0,688 / 0,278 / 0,430 / 0,910 |
| corridor | 11830 / 11950 / 11520 / 11830 | 85,94 / 70,46 / 71,36 / 80,43 | 0,593 / 0,269 / 0,409 / 0,907 |

Az NSN parent-only változat a H2 három profiljában jobb oksági elérhetőséget ért el a szabad DAG2-nél, de az R2-P9 lefedettsége magasabb, és a DAG2 selector olcsóbb. Az N-SN saját tanuló overlay új, külön mérést kap ([NEURAL_OVERLAY.md](NEURAL_OVERLAY.md)), nem írja felül a paritási kontrollt. Nincs végleges teljesítményrangsor. / The five additional groups passed; 64/72 cases verified, one H1 group outstanding at this check. All three H2 profiles matched financially; distinct neural overlay is a separate ablation.


## Teljes paritási kapu / Completed parity gate

[Actions 48668096380](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48668096380) mind a 9 jobja sikeres, 72/72 konfiguráció, 103680 ismételt szintetikus kérelem. A korábbi nyolc csoport után hotspot/H1 is lezárult ([8 nyers sor](parity_h1_hotspot_verified.jsonl)), azonos pénzügyi és input hash. Held-out hotspot/H1 R2/DAG2/NSN_OFF/NSN rendszer P95 6120/6010/6230/6120 ms, oksági elérhetőség 76,18/49,20/62,93/65,40%, selector CPU 0,527/0,211/0,339/0,709 ms. A teljes H2 funkcionális alap mindhárom jelöltnél igazolt, nem teljes T05–T10 vagy véglegességi paritás. / All 72 cases completed; common H2 baseline verified, full recovery/consensus/economics remain open.
