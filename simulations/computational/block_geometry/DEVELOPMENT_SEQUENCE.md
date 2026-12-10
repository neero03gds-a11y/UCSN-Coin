# UCSN — Fejlesztési sorrend / Development sequence

2026-12-10 · Elfogadott kutatási irány / Approved research direction

## Magyar

A funkcionalitás, pénzügyi konzisztencia és hálózati élőképesség elsőbbséget élvez a további általános sebességoptimalizálással szemben. Az R2-P9 elsődleges geometriai kutatási jelölt, a szabad DAG-2 azonos fejlesztéseket és erőforráskereteket kapó kontroll. Ez nem végleges protokollválasztás.

### Sorrend

1. A meglévő T01–T04.1 és I01–I05.1 eredmények megőrzése.
2. T05: régióközi atomi teljesítés, elosztott foglalás és commit/abort, hibakezelés.
3. T06: nettósított állapotfrissítés, az eredeti tranzakciók, jutalékok és aktivitás megőrzésével.
4. T07–T09: hitelesített állapotbizonyítás, időkapcsolati szinkronizáció, elosztott tárolás és helyreállítás. A T05–T06 után a gazdasági motor fejlesztése ezekkel párhuzamosan is megkezdhető.
5. A teljes UCSN gazdasági motor integrálása az elfogadott gazdasági szabályok és a még nyitott gazdasági kutatási kérdések figyelembevételével. Kibocsátás, jutalék, visszaosztás, referenciaforgalom, aktivitás, jogosultság és üzemeltetési díj.
6. T10: integrált R2-P9 / DAG-2 összehasonlítás, teljes gazdasági terhelés, azonos konszenzus- és rendelkezésreállási feltételek, azonos erőforráskeretek; tartós üzem, kiesések, helyreállás és skálázás.
7. Célzott optimalizálás a mért szűk keresztmetszetek alapján: CPU, memória, hálózati forgalom, tárhely, késleltetés és energiaigény.

### Menet közben felmerülő kérdések

Minden új hibát, ötletet vagy szűk keresztmetszetet értékelni kell, majd külön dönteni a kezelés időzítéséről. A helyes működést vagy a következő lépés érvényességét akadályozó hibákat előbb kezeljük. A pusztán teljesítményt javító, nem blokkoló változtatásokat indokolt esetben dokumentáljuk és elhalasztjuk az integrált mérések utánra. Új kutatási hipotézis nem válik automatikusan elfogadott protokoll- vagy gazdasági szabállyá. A korábbi mérési állományok változatlanok, az összehasonlító kontrollok megmaradnak.

Következő lépés: T05. A jelen dokumentum nem állítja, hogy a T05 vagy a teljes gazdasági integráció elkészült.

## English

Prioritize functionality, financial consistency and network liveness over further general performance tuning. Preserve R2-P9 as the primary geometric research candidate and free DAG-2 as the equally equipped control; this is not a production protocol decision.

Complete T05 (atomic cross-region settlement and distributed reservation/commit/abort), T06 (net state updates retaining original transaction and fee records), and T07–T09 (authenticated state proofs, temporal synchronization, distributed storage and recovery). Economic engine development may proceed in parallel with T07–T09 after T05–T06. Integrate the complete UCSN economic engine before T10, then compare both systems under matched resources, settlement and availability assumptions, sustained workloads, failure/recovery and scaling tests. Optimize measured CPU, memory, network, storage, latency and energy bottlenecks afterwards.

Evaluate emerging issues individually and decide when to address them. Fix correctness or dependency blockers before relying on affected results; document and defer non-blocking performance work where appropriate. New hypotheses are not automatically adopted rules. Preserve earlier experiments and controls. T05 is next, not yet completed.

## Kapcsolódó kutatás / Related research

- [R2 kiválasztása / R2 selection](R2_SELECTION.md)
- [I01 összehasonlítás / comparison decision](I01_R2_DAG2_integrated/COMPARISON_DECISION.md)
- [T04.1 többes foglalás / multiple reservations](T04_1_multiple_reservations/README.md)
- [I04.1 P9 optimalizálás / exact optimization](I04_1_exact_P9/README.md)
- [I05.1 CPU és blokk-összevonás / CPU and batching](I05_1_capacity_and_batch/README.md)

- [DAG kibocsátási méretezés és oszthatóság / DAG emission scaling and divisibility](DAG_ECONOMIC_SCALING.md) — PROPOSED research dependency: T07–T09 consensus clock and emission units; parameter comparison before economic integration; no change to T05–T06 order or existing accepted economic rules.


## Integrált regressziós követelmény / Integrated regression requirement (2026-12-10)

A projektgazda kérése szerint az új mechanizmus célzott ellenőrzése után minden további fejlesztési szakaszban kötelező az addig megvalósított teljes technológiai rendszer közös szimulációja. A T05–T10 sorrend változatlan. Az R2-P9 és DAG-2 azonos tranzakciókat, fizetési szándékokat és erőforráskereteket kap. A kommunikáció, adaptív útvonalvezérlés, regionális feldolgozás, fedezetfoglalás, hitelesítés, blokképítés és terjesztés közös CPU/port/élkapacitásból fogyaszt; csak az aktuálisan valóban implementált modulok számítanak integráltnak. A különálló pilotok egység- és hibakeresési tesztként megmaradnak, de nem igazolják a teljes rendszer teljesítményét. Az orákulumos elszámolás kontroll, nem végleges protokoll vagy hitelesített véglegesség. A rendszerfizetési kapacitás 0/1/2 egységes, megosztott és használaton kívül kölcsönözhető változatai, valamint az útvonal-diverzitás külön összehasonlítandók; ez nem végleges erőforrás-foglalási vagy gazdasági jogosultsági szabály.

Following the project owner's request, each new mechanism must be tested both locally and within the accumulated implemented technology. Keep the T05–T10 sequence. R2-P9 and DAG-2 receive matched workloads and resource budgets; communication, adaptive routing, regional processing, holds, verification, block construction and dissemination share CPU/link/port capacity. Isolated pilots remain diagnostic tests, not whole-system evidence. Oracle settlement is a control, not finality. Compare borrowable 0/1/2-unit system-payment capacity reservations and route diversity, without changing economic entitlements or finalizing a resource policy.

Kísérleti ág / experimental branch: [integrált ütemezés és regressziós kapuk / integrated scheduling and regression gates](https://github.com/neero03gds-a11y/UCSN-Coin/tree/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling). Az ág kísérleti, nincs a main-be egyesítve / not merged into main.
