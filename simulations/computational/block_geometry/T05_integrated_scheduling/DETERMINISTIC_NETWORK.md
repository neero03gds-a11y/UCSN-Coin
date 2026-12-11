# Deterministic network organizer for R2-P9 and DAG-2
# Közös determinisztikus hálózatszervezés

2026-12-11 · OWNER-APPROVED research integration · MIT.

## Magyar

A projektgazda az R2-P9 és az integrált DAG-2 elsődleges, párhuzamos fejlesztési irányát fenntartja. Az N-SN kutatás eredményeiből a determinisztikus hálózatszervezési technológiát hasznosítjuk. Az N-SN és valamennyi korábbi kontroll, mérés megmarad kutatási mellékágként. Nem változtatunk a pénzügyi motoron, a konszenzus-érvényességi feltételeken, az R2-P9 geometriai elődválasztásán vagy a DAG-2 kételődös szabályán.

Átvett mechanizmusok:
- CostGrowthGate: megfigyelt forrás–célrégió aktivitás, költség–idő becslés, porttartalék; nincs fix +8 extra él vagy egy extra él/végpont korlát, de közös fizikai port/CPU/él keret változatlan. Csak az új élek bonthatók vissza, nulla in-flight foglalás után.
- Nyitott első-hop routing: minden elérhető első szomszédhoz egy hurokmentes suffix, nem az összes egyszerű út felsorolása. Három M1 kommunikációs osztály, közös fizikai erőforrás és az eredeti logikai blokkterjesztési fa megmarad. Költség–idő rangsor és egzakt alsókorlátos pruning. A route MLP kikapcsolt, nulla inference és SGD; a korábbi OFF observer és modellobjektumok még jelen vannak a közös kísérleti builderben, nem végeznek neurális előrejelzést. Ezek későbbi egyszerűsítése külön mérendő.
- Közös eredeti helper policy, 2-path estimate. Az R2-P9 exact audit és a DAG2 eredeti validáló adapter változatlan.

| Kar | Blokképítés | Hálózatszervezés |
|---|---|---|
| r2 | R2-P9 | Eredeti M1 + GrowthGate |
| dag2 | DAG-2 | Eredeti M1 + GrowthGate |
| r2_growth | R2-P9 | M1 + CostGrowthGate |
| dag2_growth | DAG-2 | M1 + CostGrowthGate |
| r2_open | R2-P9 | Nyitott determinisztikus routing + CostGrowthGate |
| dag2_open | DAG-2 | Nyitott determinisztikus routing + CostGrowthGate |

A külön runner a már ellenőrzött structural-factorial buildet használja, a kilenckaros korábbi kísérlet forrását nem írja felül. A jelöltregisztert csak saját folyamatában állítja át, ST parent policy nélkül. A validátor minden karban ellenőrzi a nulla route MLP inference/SGD-t, a P9 auditot, az eredeti 268 él és 16 gyorsél fennmaradását, a teljes korábbi pénzügyi/CPU/port/hop invariánst. Azonos input hash és determinisztikus végállapot csoportonként. Költségkalibráció azonos runneren, külön seed401 és held-out seed402. Mérendő: sikeres fizetési P95, system P95, all-peer P95, oksági elérhetőség (nem véglegesség), CPU, hop kB, élépítés/használat/retirement/élettartam és normalizált cost/request. Hat kar, 12 konfiguráció az első rövid corridor/H0 ellenőrzésben. [Első futás 48777839726](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48777839726). Csak ellenőrzött siker után következhet külön hosszabb mérés. Nem indítunk párhuzamos új N-SN kutatást.

A korábbi 108/108 szerkezeti konfigurációból az ST+cost-growth+open OFF régióközi előnye ismétlődött, de nem bizonyította azonos nyitott routing hatását az eredeti R2 és DAG2 blokkpolitikákon. Ez az új, közös integráció ezt a konkrét hiányt zárhatja. Az első rövid smoke nem igazol teljes gyorsél-életciklust; hosszabb kohorsz kell. A költségszámítás szintetikus proxy; tényleges setup/keepalive forgalom, heap, telemetria, energia, IO és fizikai RTT még nyitott. H3–H5, T06–T09 és teljes M01–M10 mindkét fő architektúra közös függőségei. A kísérleti ág nem éles hálózat és nem végleges protokollparaméter.

## English

Owner-approved return to the two primary architectures. Reuse deterministic cost-aware regional link creation/retirement and open pruned routing from N-SN, without neural inference/training or changing the R2-P9 or DAG2 parent rules. Preserve earlier experiments and finance/validation. Six arms isolate legacy growth, cost-aware growth, and open deterministic routing on both original ledger policies. The runner reuses the structural factorial builder with a process-local candidate registry; the inherited OFF observer and model objects remain but execute no neural predictions or SGD. Shared physical resources, original edges and full H2 invariants stay unchanged. A single short smoke (12 configurations) precedes any longer comparison; no new parallel N-SN investigation. Real-world cost, full consensus/recovery and economic integration remain open. No result or production readiness claim before verification.


## 2026-12-11 — Verified smoke / Ellenőrzött első mérés

GitHub Actions 48777839726, job 149958232515: success, 12/12 calibration/evaluation rows archived in [deterministic_smoke_verified.jsonl](deterministic_smoke_verified.jsonl). Evaluation: 1,440 offered, 1,274 successful payments per arm, equal financial state hash a4b3ca87a96232a3044b3701e867a31c809e63ac9221de431e3d9513da2d653b, zero route inference. All assertions passed. Each cost-growth arm built and retired one extra edge; original stable edges preserved.

| Arm | Successful payment P95 (ms) | Model cost/request |
|---|---:|---:|
| r2 | 5540 | 68.307019 |
| r2_growth | 5760 | 68.876314 |
| r2_open | 5200 | 69.879552 |
| dag2 | 5630 | 68.471225 |
| dag2_growth | 5560 | 68.286259 |
| dag2_open | 5180 | 69.249086 |

Short smoke establishes feasibility, not general superiority; R2 open latency -6.14%, cost +2.30%; DAG2 open latency -7.99%, cost +1.14%. Model costs are not actual energy or monetary costs.

## Aktuális lépcső / Current gate

Owner authorization 2026-12-11: proceed sequentially toward T10, record verified results; check running tests hourly, continue only after verifying the previous gate, stop at unexpected correctness/dependency blockers. No new parallel research direction. [Long corridor H0 comparison](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48801614285), 180 evaluation ticks, 60 calibration ticks, six arms, 12 rows, launched after successful smoke. Single comparison job. Status at launch: queued. Archive and evaluate actual logs before advancing. Preserve original controls; if open routing gives no universal advantage, retain as an optional research configuration rather than force it as baseline. Next functional gate after DNET validation: T05 H3, then H4, H5; thereafter T06, T07–T09, M01–M10, T10. No production deployment or irreversible financial operation authorized.


## 2026-12-11 16:19 CET — VERIFIED long corridor/H0 / Ellenőrzött hosszú mérés

[Actions 48801614285](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48801614285), job 150040835374, all steps successful; PASS 12, 6 arms × 2 phases. Raw archive [deterministic_long_corridor_h0_48801614285.jsonl](deterministic_long_corridor_h0_48801614285.jsonl), commit 504bf6a89a223104b4e8ae806cb89a1482294548. Independent calibration seed401/60 ticks; evaluation seed402/180 ticks. Each phase has equal input and financial state hashes across all arms; evaluation 4320 offered, 3761 success, 559 rejected, 7522 atomic postings, durable_balance_match true. All runner assertions passed; zero neural inference/updates, 268 original edges preserved, final edge count reconciled with activations and retirements, R2 exact audit count equals blocks. Evaluation state hash 921f7b4721d1425d8fbdb514875c6eed2e975547305e5dbe741e5dbfb98d5378.

| Arm | Payment P95 ms | Model cost/request | System P95 ms | All-peer P95 ms | Extra edges created/retired |
|---|---:|---:|---:|---:|---:|
| r2 | 27930 | 72.515224 | 28590 | 28320 | 7/0 |
| r2_growth | 27990 | 72.371164 | 28640 | 28380 | 7/7 |
| r2_open | 22990 | 69.785274 | 23560 | 23350 | 5/5 |
| dag2 | 27860 | 72.010944 | 28500 | 28260 | 6/0 |
| dag2_growth | 28000 | 72.314604 | 28640 | 28430 | 7/7 |
| dag2_open | 22770 | 69.748686 | 23360 | 23100 | 7/7 |

HU: Az eredeti R2-P9-hez képest a nyitott determinisztikus változat P95-e 17.69%-kal, a modellezett költsége 3.76%-kal csökkent; DAG-2-nél 18.27% és 3.14% a csökkenés. A puszta cost-growth nem gyorsított ebben a mérésben; a nyitott útválasztás hozzáadása mindkét blokkpolitikán egyértelműen kedvező az adott kohorszban. A runner Pareto-halmaza: dag2_open. A rövid smoke eltérő költségirányt adott, ezért nem általános fölény és nem végleges protokollválasztás. A költség proxy, helyi és H2/hosszabb hibás forgalom, setup/keepalive/energia/IO/heap továbbra is nyitott hangolási feladat. A nulla neural inference nem jelenti a modellobjektumok teljes eltávolítását. DNET corridor/H0 kapu sikeres; a nyitott determinisztikus konfiguráció mindkét adapteren megtartandó kutatási változatként, legacy kontrollal. Következő: T05 H3 közös funkcionális integráció; a további DNET teljesítményhangolást a későbbi integrált vizsgálatokra halasztjuk.

EN: Open deterministic routing plus adaptive link lifecycle improved P95 by 17.69% / 18.27% and model cost by 3.76% / 3.14% on R2 / DAG2 relative to their original arms in this single longer cohort. Growth alone did not improve latency. Successful financial state parity, actual extra-link use and retirement, no route inference. This is a corridor H0 result, not a proof of universal benefit or real-world cost. Keep matched legacy controls and open configuration, proceed to H3 functional integration before further generic tuning.
