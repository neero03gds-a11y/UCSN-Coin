# N-SN local learning overlay / Lokális tanuló hálózatvezérlés

2026-12-10 · EXPERIMENTAL · common H2 + N-SN v0.2 parent selector. This is not a full consensus or production payment network.

## Magyar

A projektgazda kérése szerint az N-SN saját tanuló hálózatvezérlését az R2-P9 és DAG-2 meglévő közös motorja mellett fejlesztjük. Az M1 három kommunikációs funkciója, a stabil eredeti kapcsolatok, a regionális munkamegosztás, T04.1 foglalás, Q1/P1 helyi tartós elszámolás, H2 actor-helyreállítás és azonos gazdasági pilot változatlan. Az N-SN tanulása nem jogosultsági vagy érvényességi szabály.

### Új mechanizmusok

* Saját lokális útvonalmodellek: a korábbi 4→6→1, 37 paraméteres MLP külön példánya csomópontonként. Bemenet a saját első él aktuális sorhossza, csomópont kimenő sorhossza, korábbi élvárakozási EWMA és a forgalmi osztály indikátora (ebben a kísérletben mindig user). Tényleges első-hop sorban állási késésből tanul, a 20 ticknél vágott célértékkel. Minden 16. első-hop user csomag mintája, az eredeti enqueue jellemzőkkel, CPU-sorban végrehajtott SGD. Megengedett max8 útvonalból választ: korábbi M1 útvonalköltség + legfeljebb 2 hop-költségegységnyi neurális késésbüntetés. Az eredeti útvonalválasztás és a szabályos útvonal-ellenőrzés megmarad. A rendszerfizetési és blokkterjesztési választás nem neurális.
* Lokális kapcsolatépítés: a forráscsomópont első-hop tapasztalatából (forgalmi gyakoriság, úthossz, várakozás) forrás–cél páronként decaying EWMA súly. Két egymást követő 20 tickes epoch, legalább 4 megfigyelt üzenet, átlag legalább 2 hop és 0,5 tick várakozás; pozitív becsült haszon és két végpont szabad portkapacitása. A közös determinisztikus szimulátor-arbiter dönt a javaslatok között. Legfeljebb 8 új él, egy új él/végpont; az eredeti 268 kapcsolat érintetlen. Új él aktiválása a vezérlési CPU-job befejeződése és 3 tick setup után. Ez Hebb-szerű helyi súlymegerősítés, nem a growth-döntés MLP-je. Nincs még elosztott peer-negotiation vagy dinamikus visszabontás. A jelöltek helyi statisztikái mellett a szimulátor összesíti a portadatokat és választja a nyertes élt. Nem állítunk teljes decentralizált tanulást.
* Költség: minden karban a user útvonaltervezés a forrás közös CPU-sorában fizetett munka, a tanuló karban a mintánkénti SGD külön munka, a growth-arbiter minden epochban külön munka (a modellben node0 sorában). Az epoch javaslat előre kiszámított, az aktiválás a CPU-idő után történik. M1 system/block routing költsége továbbra is azonos, külön mérve, de nincs beárazva. A telemetria, mintagyűjtés, sor/cache memória, SQLite I/O, tényleges setup üzenetek, kriptográfia és teljes fizikai kiesés költsége még nincs teljesen modellezve.

### Összehasonlítás

| Kar | Blokkpolitika | User útvonal | Gyorskapcsolat |
|---|---|---|---|
| R2 | P9 | M1 | korábbi GrowthGate |
| DAG2 | szabad DAG2 | M1 | korábbi GrowthGate |
| NSN_PARENT | neurális előd | M1 | korábbi GrowthGate |
| NSN_ROUTE | neurális előd | lokális MLP | korábbi GrowthGate |
| NSN_FULL | neurális előd | lokális MLP | lokális megerősítés |

Az NSN_FULL név az itt vizsgált három mechanizmus együttes bekapcsolását jelenti, nem a teljes N-SN rendszer elkészültét. A korábbi NSN_OFF kontroll külön megmarad. 60 konfiguráció: 3 profil × H0/H2 × 5 kar × 2 fázis; 60 tick, FCC overlay, 64 node, 1024 wallet, azonos fizikai CPU/port/él keret. Seed401 kalibráció, seed402 független értékelés, friss súlyok. Az elődválasztás, user route, SGD és growth-arbiter átlagos tényleges process CPU-jából külön meghatározott egész milli-unit díjakat alkalmazunk az értékelésben. A kalibráció nem worst-case és nem teljes hardvermérés; mért és beárazott értékeket külön őrzünk. Kötelező pénzügyi/input hash egyezés, minden lezárt hold, posting, quorum, nyugta, P9 audit, eredeti élek és teljes CPU/port/él elszámolás.

Négy célzott egységteszt: valódi súlyfrissítés, két védett osztály megőrzése, új kapcsolat eredeti él törlése nélkül, block traffic nem vált ki új lokális élt. [Actions 48670664205](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48670664205). A teljes mérés eredményét csak ellenőrzés után rögzítjük.

### Nyitott feladatok
TUNE: első-hop proxy és végponti kézbesítési reward, mintavétel, rejtett méret, learning rate, predikciós súly, hosszabb horizont, több seed, helyi growth küszöb, kapacitás, hiszterézis, karbantartás és visszabontás, önszabályozás, tényleges telemetria és modellmentés költsége. BLOCKER: tartós vagy rekonstruálható modell, determinisztikus fallback, H3–H5 közös integráció és tényleges fizikai node-kiesés, T06–T09, teljes M01–M10. A teljesítményalapú koordináció neurális változata még nincs beépítve. Az eredeti filozófiai tanulmány és MIT projektlicenc változatlan.

## English

Extend N-SN with independent local 37-parameter route models, learning from sampled observed first-hop queue waits, and an endpoint-pair reinforcement growth policy using local flow measurements. Preserve M1 system/block routing and every original edge; candidate paths are still precomputed by the inherited simulator, endpoint port data and arbitration are shared, so this is not yet a distributed topology negotiation protocol. Growth learning is an EWMA reinforcement rule rather than a neural model. All arms charge user-route planning, SGD where applicable and growth arbitration to the same CPU scheduler, with independently calibrated mean process CPU charges on a held-out seed. Five arms isolate R2/DAG2/NSN parent-only/NSN route/NSN route+growth. 60 configurations, H0/H2 and three profiles. No finality or complete architecture claim. Full model recovery, fallback, coordinator takeover, physical failure, economic integration and uncharged infrastructure costs remain open. Update tuning register with evidence.


## Első ellenőrzött H0 eredmények / First verified H0 results

[Actions 48670664205](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48670664205), [30 nyers sor](neural_overlay_h0_verified.jsonl). A három H0 csoport mind az öt karja kalibráción és független seed402 értékelésen sikeres; a négy célzott egységteszt sikeres. Minden csoportban azonos input és pénzügyi végállapot. 1440 kérelem/eset.

| Profil | Mutató | R2 | DAG2 | NSN_PARENT | NSN_ROUTE | NSN_FULL |
|---|---|---:|---:|---:|---:|---:|
| local75 | Rendszer P95 ms | 2510 | 2540 | 2480 | 2460 | 2580 |
| local75 | Oksági elérhetőség % | 32,09 | 24,46 | 29,67 | 27,78 | 31,08 |
| local75 | Hop kB/kérelem | 41,161 | 41,517 | 41,273 | 41,373 | 41,298 |
| local75 | Összes CPU egység | 28190,617 | 28107,743 | 28198,801 | 28896,353 | 28874,197 |
| hotspot | Rendszer P95 ms | 5320 | 5260 | 5360 | 5500 | 5240 |
| hotspot | Oksági elérhetőség % | 78,10 | 55,04 | 63,14 | 68,10 | 64,56 |
| hotspot | Hop kB/kérelem | 43,514 | 43,817 | 43,900 | 43,467 | 43,481 |
| hotspot | Összes CPU egység | 28104,100 | 28010,341 | 28150,329 | 28824,429 | 28896,969 |
| corridor | Rendszer P95 ms | 5870 | 5870 | 5870 | 5800 | 5750 |
| corridor | Oksági elérhetőség % | 78,61 | 54,19 | 67,41 | 67,95 | 69,64 |
| corridor | Hop kB/kérelem | 49,245 | 49,245 | 49,245 | 49,004 | 49,128 |
| corridor | Összes CPU egység | 28314,617 | 28198,046 | 28397,742 | 29545,064 | 29495,855 |

NSN_FULL seed402 összesen 2763 route SGD-frissítés, 165 megváltozott útvonaldöntés; 45 682 user-route döntésből 0,36%. A három profilban 1781/2595/5292 helyi regionális mintát gyűjtött, de 0/0/0 exact source–destination kapcsolat érte el a két egymást követő epoch követelményt; **0 új él** épült ebben a három értékelésben. A célzott unit test a pozitív építési esetet igazolja, nem a terhelt integrált aktiválást. A 60 tickes beérkezési horizont rövid; a local growth kvalifikáció és ritka exact-pair ismétlődés vizsgálandó hosszabb forgalomban. Nem tulajdoníthatjuk a P95 eltérést új él építésének. Az NSN_FULL a DAG2-höz képest 2,73/3,17/4,60% többlet összes modellezett CPU-egységet fogyaszt (local/hotspot/corridor), az R2 oksági elérhetősége mindhárom esetben magasabb. A 60 konfigurációs mátrix H2 része az első ellenőrzéskor fut. A nyers adatokat megőrizzük; a hosszabb diagnosztika és a régiószintű helyi aggregáció külön hipotézis, nem bizonyított optimalizálás.

English: all 30 H0 calibration/evaluation cases passed, matched financial hashes. NSN_FULL actually changed 165 of 45,682 user route choices and trained 2,763 times. No local growth activation in the three held-out 60-tick cases; the unit test verifies that activation is possible under qualifying input, not that it occurred under integrated load. Do not attribute latency differences to new edges. CPU overhead remains higher; H2 matrix still pending at this check.

## H2 mátrix és lezárás / Completed H2 matrix

[Actions 48670664205](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48670664205), 6/6 job, 60/60 konfiguráció sikeres, 86400 ismételt kérelem, azonos csoportonkénti input és pénzügyi végállapot. [H2 30 nyers sor](neural_overlay_h2_verified.jsonl). Held-out H2 rendszer P95 (R2/DAG2/NSN_PARENT/NSN_ROUTE/NSN_FULL): local75 5150/5150/5150/7540/5900 ms, hotspot 9610/9140/9490/9620/9650 ms, corridor 11830/12010/12010/12110/11700 ms. NSN_FULL 4739 route SGD-frissítés, 158 megváltozott útvonal; minden tartós üzenet nyugtázva. Az NSN_FULL lokális growth mindhárom profilban 0 új élt aktivált; a hat rövid held-out eset egyikében sem igazolt új lokális gyorsél. Az eltérést nem tulajdonítjuk élépítésnek. A H2 actor fault és a teljes node-kiesés közti különbség megmarad. Az új NSN_OPEN alternatíva ([NEURAL_OPEN_MODES.md](NEURAL_OPEN_MODES.md)) külön megőrzi ezt a kontrollt. / All 60 completed; no final speed superiority and no integrated local-growth activation in the six evaluation cases.
