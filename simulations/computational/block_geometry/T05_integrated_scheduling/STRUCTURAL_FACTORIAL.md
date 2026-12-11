# N-SN structural factorial — block construction × regional link adaptation
# Blokképítés és régióközi kapcsolatszervezés elkülönített, párosított vizsgálata

2026-12-11 · OWNER-REQUESTED experimental comparison · MIT. Keep previous controls and the deterministic financial/validation engine.

## Magyar

A projektgazda kérdése nem pusztán a USER útvonal-M﻿LP aktiválása, hanem az adaptív/tanuló régióközi kapcsolás és a szabadon választható blokképítés önálló és együttes előnye az R2-P9 és a teljes eddig integrált DAG-2 felett. A korábbi CT6 javulás (corridor/H0/w.25: -19,58% sikeres P95, -4,64% modellezett cost az R2-höz képest) kombinált mechanizmusból származott; nem bizonyította az egyes komponensek hozzájárulását. A SELECTIVE első vizsgálata csak a USER routing MLP-t kapcsolta, ezért nem felel meg önmagában ennek a kérdésnek.

### Elsődleges 3 × 2 faktoriális kontroll

| Arm | Blokk | Régióközi extra él | Útvonal és helper |
|---|---|---|---|
| r2 | eredeti R2-P9 | eredeti GrowthGate | közös M1 |
| dag2 | eredeti DAG-2 | eredeti GrowthGate | közös M1 |
| st_base | választható 2D/3D/4D/free, tanuló | eredeti GrowthGate | közös M1 |
| r2_growth | eredeti R2-P9 | CostGrowthGate | közös M1 |
| dag2_growth | eredeti DAG-2 | CostGrowthGate | közös M1 |
| st_growth | választható 2D/3D/4D/free, tanuló | CostGrowthGate | közös M1 |

Az eredeti GrowthGate +8 és egy új él/végpont korláttal, add-only policy. A CostGrowthGate lokálisan megfigyelt forrás–célrégió aktivitásból becsül, költség/port guard, fix darabszámkorlát nélkül épít és csak a saját extra éleit bonthatja vissza. Ez a jelenlegi implementációban megfigyelésalapú adaptív determinisztikus szabály, nem önálló MLP-alapú élépítés; a szimulátor közös gráfnézete és arbiter még megmarad. A 6 alapkar **azonos M1 routing és helper algoritmust** használ, az elérhető tényleges gráf a growth következtében természetesen eltérhet. A CostGrowthGate karoknál OPEN_MODE=2 kizárólag a numerikus élcap kikapcsolásának meglévő engine jelzője; COST_MODE=3 mellett a tényleges routing az eredeti M1 és a neural route hookok ki vannak kapcsolva. A 6 karban blokkok közötti hivatkozás eltérhet, de a pénzügyi tranzakciók érvényességi szabályai és a determinisztikus pénzügyi végállapot közösek.

A space-time parent policy a producer logikai koordinátái alapján választhat síkot, térbeli közelséget, azonos 40 tickes (400 ms) szimulációs blokk-létrehozási időablakú távoli elődöt vagy szabad gráfot; minden blokk pontosan két, már helyben elfogadott kauzális elődöt kap. Nem valódi dinamikus fizikai 2D/3D overlay átrendeződés, és az idő nem igazolt konszenzusidő. R2-P9 az eredeti két térbeli és opcionális harmadik távoli elődöt, DAG-2 az eredeti két szabad elődöt használja. Az eltérő blokkfejléc és terjesztési költség valós része a modellezett architekturális összehasonlításnak.

### Három további kontroll

- st_open_off: st_growth + nyitott első-hop routing és cost/time pruning, USER MLP ki.
- st_open_remote: st_open_off + USER MLP csak régióközi végpontok esetén. Ez a teljes vizsgált kombináció, nem a korábbi NSN_COST pontos reprodukciója: a helper policy itt mindenkinek az eredeti közös policy.
- st_all_off: st_open_off + parent MLP ki; a determinisztikus tér-idő választás, nyitott útvonal és adaptív cost-growth megmarad.

Így a nyitott routing, a régióközi route MLP és a parent MLP külön összevethető. Mindhárom kommunikációs osztály megmarad. Csak a USER route MLP kap tanuló aktiválást; system/block költség-optimalizálása determinisztikus. A baseline blokk terjesztési fa és a három osztály kvótája változatlan. Az új él össz- és végpontonkénti cap eltávolítása nem növeli a fizikai port/CPU kapacitást. Az eredeti 268 él minden karnál megmarad; a kapcsolati életciklus, route policy és parent policy külön faktorok. A CostGrowthGate csak régióközi USER/SYSTEM forrás–cél megfigyeléseket használ.

### Mérési kapu

[Actions 48757288101](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48757288101), runner run_structural_factorial.py, elemzés structural_effects.py. Először corridor/H0 60 tick smoke, 9 kalibráció + 9 független értékelési kar. Csak siker esetén 5 külön hosszú kohorsz, max-parallel 1: corridor/H0, local75/H0, hotspot/H2, corridor/H2 seed402; corridor/H0 seed403 reprodukciós terhelés. A hosszú 180 tick értékeléshez 60 tick seed401 CPU kalibráció, külön mért selector, három route class, SGD, growth/retirement és helper, observer feedback CPU terhelve. 108 tervezett konfiguráció összesen, nem állítjuk befejezettnek induláskor. A rövid kalibráció alulbecsülheti a hosszú keresési/IO/CPU költséget, ezért a tényleges CPU és charge arányt külön kell ellenőrizni. A helper kiválasztási algoritmus és két útvonalas estimate minden karnál azonos. Közös 64 node, 1024 wallet, azonos fizikai CPU/port/él keret, T04.1/Q1/P1/H0–H2, M1 három osztály. Párosított azonos input/financial hash, supply/fees, hold, durable posting, ACK, port/hop/CPU invariáns, pontos P9 audit. 

A fő kimenetek: successful payment P95, system P95, all-peer P95, oksági elérhetőség (nem véglegesség), modellezett cost/request, CPU, hop kB, gyorsélek építése/hasznosulása/visszabontása és élettartama. A költség proxy nem tényleges pénz vagy energia: valós RTT, energia, lemez I/O, setup/keepalive csomagok, valós heap és telemetria még nem teljesen beárazott. A 4D same-window index és valódi konszenzusidő, H3–H5, T06–T09 és teljes M01–M10 mindhárom jelölt közös függőségei. A korábbi CT6 corridor/H2 megszakadt csoportot ez nem állítja utólag lezártnak.

### Hatások és interakció

Minden teljes kohorszban, külön C és T tengelyen:
- Growth hatás adott blokkpolitika mellett: M(P,CostGrowth) - M(P,LegacyGrowth).
- Blokk hatás adott growth mellett: M(ST,G) - M(R2 vagy DAG2,G).
- Kölcsönhatás: a growth hatás ST alatt mínusz ugyanaz R2/DAG2 alatt (difference-in-differences). Negatív a költség és idő esetén kedvező; reach esetén pozitív kedvező. Ez nem statisztikai szignifikancia vagy minden workloadra általános oksági bizonyíték.
- Nyitott routing: st_open_off - st_growth. Régióközi route MLP: st_open_remote - st_open_off. Parent MLP: st_open_off - st_all_off.
- Teljes kombináció vs R2 és DAG2; Pareto-frontier csak egyező pénzügyi/input állapotú teljes kohorszokban.

A hosszabb csoportok csak a rövid smoke sikere után indulnak. Nincs végleges protokollparaméter vagy architektúraválasztás. A nyers korábbi adatokat nem írjuk felül. A tanulás nem pénzügyi vagy érvényességi feltétel.

## English

Owner-requested 3×2 factorial: R2-P9, integrated DAG2 and selectable 2D/3D/3D+same-creation-window/free parent policy, each with original add-only growth and cost-aware adaptive regional edge creation/retirement. Common legacy M1 routing and helper algorithm isolate the edge-lifecycle factor. Three additional arms isolate open routing, remote-only USER MLP and parent MLP. CostGrowthGate is an observation-driven deterministic gate, not a neural link-creation model. The ST proposal uses producer coordinates and simulator time, not actual overlay geometry switching or consensus time. Match workload/financial hashes, physical budgets, common H2 payment/recovery, CPU accounting and P9 audit. Compare cost and latency, causal reach and resource metrics, then difference-in-differences and Pareto fronts. Smoke precedes sequential longer groups; 108 planned configurations. Short calibration may underrepresent long actual CPU; full physical costs and common H3–H5/economic functionality remain open. No completed result or general architectural superiority claimed until verified.
