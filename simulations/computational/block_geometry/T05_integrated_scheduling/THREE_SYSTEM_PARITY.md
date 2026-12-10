# UCSN — Three-system functional parity and calibrated-cost gate
# Háromrendszeres funkcionális paritás és költségkalibráció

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
