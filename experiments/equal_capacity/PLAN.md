# S03 · Előzetes mérési terv / Measurement plan

2026-12-15 · [S03](../../docs/prototype/SPRINTS.md#s03) · [Q14](../../docs/prototype/QUESTIONS.md#q14) · [S02](../../docs/prototype/BOUNDED.md)

Az S03 mérésekben minden mutatót külön közlünk. Nincs összesített pontszám vagy súlyozás. Az alapértelmezett architektúra kiválasztása előtt a projektgazda dönt a Q14 szerinti súlyokról és kizáró okokról. Mindhárom prototípus megmarad.

A mérés érvényességi feltételei előre rögzítettek. Azonos bemeneten egyeznie kell az igazolt sorrendnek, minden fizetés eredményének, az egyenlegeknek és a gazdasági állapotnak. Elveszett vagy megkettőzött fizetés, hibás helyreállítás, ki nem ürült sor vagy kerettúllépés esetén a próba hibás. A hibát dokumentáljuk. A gyorsaság nem ellensúlyozhatja a hibát.

- Mindhárom változaton ugyanaz a 720 kérés, S02 korlátozott befogadás, normál és kieséses üzem. A v2 húsz külön kapcsolatát a korábbi 1072 kerethelyből fedezzük. Időrésenként 4 küldés, 4 fogadás és 8000 modellezett CPU-egység jut egy végpontra. A kapcsolatok elrendezése eltér.
- Külön érzékenységi próbákban változtatjuk a gráfot, az induló állapotot és az érkezési ütemet. A rövid üzenetpróbákban azonos fizetések mellett mérjük a kikapcsolt, egyenként engedélyezett és együttes üzenetek költségét.
- Külön mérőszám az átvitel, a várakozás, a teljes és az utólagos feldolgozási idő, a medián, a p95, a p99, a forgalom, a modellezett CPU, a tárolás és a helyreállítás. A fizikai költségekhez gépi mérés kell.

Report raw metrics independently. No weighted score or default selection. Q14 requires owner-approved weights and exclusions before ranking. Reject a trial for unequal orders, per-ID outcomes, balances or economic state on equal inputs, missing or duplicate transfers, failed recovery, unfinished queues or excess resource use. Retain the failure record.

Run the bounded S02 workload in both modes on all variants with 1,072 directed frame opportunities, four sends and four receives per node and 8,000 modelled CPU units per node per tick. Charge the twenty additional v2 links against this total. Probe graph, initial state and arrival sensitivity separately. Measure message costs individually and together against a common control. Report throughput, queues, total time, drain, latency percentiles, traffic, model CPU, storage and recovery separately. Physical costs require hardware tests.
