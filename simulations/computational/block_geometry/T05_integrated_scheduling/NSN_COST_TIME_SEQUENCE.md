# N-SN sequential cost/time architecture
# Költség–teljesítési idő szerinti önszerveződés, hat egymásra épülő kapu

2026-12-11 · EXPERIMENTAL / KÍSÉRLETI · MIT. Owner-directed objective, sequential gates, preserve every prior control. This is not a production-ready payment system.

## Magyar

A projektgazda kérése: az N-SN minden megengedett végrehajtási lehetőséget a költség és teljesítési idő közötti kompromisszum alapján optimalizáljon; síkban, térben, időben, távoli gyorskapcsolatokkal és egyszerűsített kommunikációval. A negyedik dimenzió három térbeli koordináta plusz azonos blokk-létrehozási időablak. A pénzügyi motor és érvényességi szabályok determinisztikusak, változatlanok. Nem építünk új gazdasági jogosultságot a tanulásba. A hat fejlesztési lépcső külön ellenőrzéssel halad.

| Kapu | Megvalósítás | Ellenőrzés |
|---|---|---|
| 1 Költség–idő | cost_time_objective.py: Resources, Prices, Objective, Pareto; külön normalizált költség- és időreferencia | [4 célzott teszt, sikeres](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677434832) |
| 2 Gyorsélek | cost_growth.py: regionális aggregált helyi forgalom, várható hop/idő megtakarítás, setup és edge lifetime költség, porttartalék; csak extra élek drain-safe visszabontása | [4 célzott teszt, sikeres](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677758348) |
| 3 Tér-idő | spacetime_parents.py: lokálisan elfogadott két előd, 2D/3D/3D+azonos időablak/free javaslat, neurális késésproxy | [3 célzott teszt, sikeres](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48677942718) |
| 4 Kommunikáció | cost_modes.py: hop vs sorbanállási idő, korlátozatlan első-hop jelöltek, egzakt alsó-korlátos pruning | [3 célzott teszt, sikeres](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678171010) |
| 5 Önszabályozás | neural_regulation.py: terhelés/hiba alapján mintavétel, helyi modell snapshot/fallback, jogosult koordinátorjelöltek rangsora és pre-processing placement | [4 célzott teszt, sikeres](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678397786) |
| 6 Integráció | run_cost_time_integration.py: közös H2 motor, R2/DAG2/NSN_OPEN/NSN_COST_OFF/NSN_COST; rövid smoke után hosszú mérések | A futás eredményét ellenőrzés után rögzítjük |

### Matematikai modell

C = p_h hops + p_cpu cpu + p_e edge_ticks + p_s setup + p_tel telemetry + p_m memory_ticks. Referenciaárak kutatási, normalizált egységek: (1, 0.5, 0.04, 8, 1, 0.0001). Nem UCSN, nem árfolyam, nem mért energiaár. J=(1-w) C/C_ref + w T/T_ref, 0<=w<=1; teljesítési idő és költség önálló Pareto-tengelyek. Az érvényesség, pénzmegmaradás és teljesíthetőség kemény feltétel; nem javítható a célfüggvény hibás pénzügyi állapottal. A szimulátorban külön eredménymutató a sikeres fizetések P95, rendszerfizetési P95, összes blokkpropagáció, teljes drain, CPU és hop-byte. A döntési proxyk különböző feladatoknál saját mértékegységű referenciaértékeket használnak; egységes cél, nem igazolt globális optimum.

A korábbi NSN_OPEN 60/60 konfigurációja lezárult ([H0](neural_open_h0_verified.jsonl), [H2](neural_open_h2_verified.jsonl)); a régi mérésekből csak a hop + CPU részleges költség számítható. A stage1 részleges Pareto (az adott árhipotézissel) local75/H0 és H2: R2; hotspot/H0: DAG2, R2; hotspot/H2: NSN_OPEN_ROUTES, DAG2, R2; corridor/H0: NSN_OPEN, DAG2; corridor/H2: NSN_OPEN, NSN_OPEN_ROUTES, DAG2, R2. Ez nem végleges rangsor.

### Mechanizmusok és erőforrások

1. A gyorsél építése a ténylegesen megfigyelt forrás–célrégió terhelésből és az utolsó epoch ismert topológiájából becsül. Két tartós epoch, várható három epoch haszna, költségterhelés és porttartalék; nincs +8 vagy +1/végpont cap. A már meglévő 268 él sértetlen. Az extra él a negatív becsült nettó haszon három epochja után, legalább három epoch élettartammal, nulla lefoglalt/úton lévő útvonalhasználat esetén bontható. A becsült megtakarítás hop-proxy, nem garantált end-to-end idő. A szimulátor közös arbiter és gráfnézete továbbra is szükséges, nem valódi elosztott peer-negotiation.
2. 2D: producer logikai koordinátája alapján azonos z-sík. 3D: lokális 3D Manhattan-környezet. 4D: közeli és távoli, ugyanazon diszkrét blokk-létrehozási időablakban már elfogadott előd; t//window, alap 40 tick, nem végleges konszenzusidő. Free: nincs térbeli kényszer. Két explicit kauzális előd, helyileg elfogadott jelöltek, nem ciklus, nem visszaírás. A coverage gap a későbbi szinkronizációs költség proxyja; producer koordináta nem új beágyazott ledger-koordináta. Korlátozott 32 blokkjavaslat (számítási keresési keret, nem hálózati kapcsolatszám). A tér-idő választás jelenleg a blokk-elődválasztásra vonatkozik; a lokális overlay-geometria tényleges 2D/3D újrarendezése külön nyitott N4 feladat.
3. Három M1 kommunikációs osztály és dinamikusan kölcsönözhető kvóta; azonos fizikai CPU/port/él keret. Minden elérhető első hop jelölt, egy legrövidebb hurokmentes suffix. A költség-idő score alsó korlátja a hopok száma; csak bizonyíthatóan nem jobb jelölt marad ki. A teszt 5 súly × 20 random költségtérkép × 3 osztály (300 összehasonlítás) az egzakt teljes keresés ellen. A user MLP továbbra is helyi első-hop várakozásból tanul; system/block determinisztikus score, nem új MLP. Block logikai terjesztési fa megmarad, fizikai út detour lehetséges.
4. Mintavételi intervallum 8/16/32/64 a lokális sor és predikciós hiba alapján; a pénzügyi munka erőforrásait nem bővítjük mesterségesen. A helyi route modell snapshot hash+JSON validáció és invalid állapotban determinisztikus fallback célzott tesztben ellenőrzött; a valódi lemezre mentés, actor/full node restart során a modell, elődmodell és growth-state helyreállítása nem teljes. A snapshot jelenlegi model counter helyreállítása és a kumulatív metrika elkülönítése külön TUNE/BLOCKER. A neurális koordinátor-rangsorolás jogosult jelöltekre korlátozott célzott osztály, nem H3 quorum-választás; H2-ben csak a tényleges pre-processing placement használ költség-idő rangsort, azonos lehetséges segítségcsomópontokkal.
5. A teljes stage6 futás az azonos seed és input hash, pénzügyi hash, Q1/P1/H2 posting/ACK/hold, P9 audit, eredeti élek és teljes CPU/hop accounting alapján ellenőrzi a funkcionális paritást. A 64 node, 1024 wallet, azonos FCC kiindulás, 4 port és 2 él packet/tick irányonként, 8 CPU/10ms és 400ms flush változatlan. Az elődválasztás, három route class, SGD, growth/retirement arbiter és helper placement mért átlag CPU-ját a kalibrációs seed401 alapján a független seed402 közös CPU-sorára terheljük. A helper/growth kiválasztása a szimulátorban előre számított, az új munka továbbítása/élaktiválása várja a CPU jobot; a retirement döntés alkalmazása az epochnál történik. Az all_edge_ticks és extra_edge_ticks tényleges virtuális életidő-számlálás; 256 bájt/él metadata-hipotézis, setup aktiválásonként. A teljes fizikai energia, SQLite I/O, setup/keepalive valós csomagforgalom, telemetria, valós heap-memória nincs teljesen terhelve. Nincs teljes éles üzemeltetési költség állítás. A kalibrált átlag nem worst case és külön futásfüggő. A tanulás nélküli NSN_COST_OFF ugyanazokat az előd- és kapcsolatlehetőségeket, determinisztikus EWMA/score-vezérlést használja, valódi neurális inference/SGD nélkül.

### Nyitott kapuk

H3–H5 valódi replikált állapot és koordinátorátvétel, fizikai node-kiesés, T06–T09 és teljes M01–M10 mindhárom jelölt közös BLOCKER. Konszenzusidő, ablakhatár, késői blokk, 2D/3D tényleges lokális overlay-topológia és hitelesített time layer; elosztott kapcsolategyeztetés, link/learned-state recovery és valós setup/maintenance terhelés. A 2/3/4D blokk-előd választás nem igazolja az egész hálózat automatikus térbeli átszervezését. Költség súlyok, ablak, proxy, mintavétel, memória/CPU/IO, több seed/terhelés és eredménykülönbség TUNE. A működési filozófia és determinisztikus gazdasági szabályok változatlanok. A korábbi nyers adatokat megőrizzük.

## English

Six separate gates: normalized cost/time objective, cost-aware regional shortcut creation/retirement, adaptive 2D/3D/3D+time-window/free causal parent proposals, exact lower-bound route pruning, pressure-aware neural learning and local model fallback/eligible coordinator ranking, and common H2 integration. All first five focused tests succeeded. Preserve stable topology, three communication classes, deterministic monetary rules, and earlier R2/DAG2/NSN_OPEN controls. The 4D axis is shared logical block-creation time, not extra space. The stage3 proposal uses producer overlay coordinates, not a fully adaptive physical geometry. Stage5 coordinator ranking is not actual quorum election; only pre-processing placement is integrated in H2. Model prices and memory per edge are hypotheses. Charge measured selector, class routing, training, growth and placement CPU to the shared budget; count edge lifetime/setup; actual physical energy, IO, maintenance packets, telemetry and heap remain open. No production finality, full financial engine or whole-node recovery claims. Long tests start only after short integrated smoke; publish verified data and tuning needs separately.


## Ellenőrzött CT6 smoke / Verified integrated smoke

[Actions 48678789531](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678789531), head 9857c7d58300370ed5bcd58076ca2ea536e2c282. Mind az 18 célzott egységteszt és 10/10 rövid integrált konfiguráció sikeres (5 kalibráció, 5 független értékelés, hotspot/H0, 60 tick, w=0.5). [Nyers adatok](cost_time_smoke_verified.jsonl). Minden párosított eset input/financial hash egyezik; held-out 1440 kérelem, 1282 siker mind az öt karban. A hosszabb csoportok csak smoke után indultak, max 2 párhuzamos job.

| Mutató | R2 | DAG2 | NSN_OPEN | NSN_COST_OFF | NSN_COST |
|---|---:|---:|---:|---:|---:|
| Sikeres fizetés P95 ms | 4950 | 5010 | 5250 | 5150 | 5260 |
| Rendszer P95 ms | 5660 | 5740 | 5960 | 5870 | 5980 |
| All-peer P95 ms | 5320 | 5350 | 5570 | 5490 | 5600 |
| Hop kB/kérelem | 43.793 | 43.883 | 46.192 | 45.692 | 45.483 |
| Modellezett CPU egység | 28441.585 | 28344.973 | 30464.707 | 29968.241 | 30535.508 |
| Élettartam összes él-tick | 185456 | 187868 | 192692 | 188672 | 191084 |
| Normalizált modellezett költség/kérelem | 62.117 | 62.283 | 65.548 | 64.692 | 64.791 |

NSN_COST 389 proposal: 161 sík, 148 tér, 64 azonos időablakú távoli 4D, 16 free; 223 proposalnál legalább egy időablakos távoli jelölt elérhető. NSN_COST_OFF 389 proposal: 122/153/81/33. Neurális route SGD 1449, interval_8/16/32/64=11149/0/1183/2766. Pruning user 37940/125680, system 16584/33007, block 148050/330644; összesen 202574/489331 (41.40%) jelölt részletes kiértékelése elhagyva. 1440 helper placement job minden karban. NSN_COST az NSN_OPEN-hez képest kb. -1.15% modellezett költség, +0.19% sikeres P95; NSN_COST_OFF mindkét tengelyen jobb az NSN_COST-nál ebben a rövid mérésben; R2 az adott profil/árhipotézis Pareto-nyertese. Ez **nem** általános architektúrafölény. A rövid futásban 0 új gyorsél minden karban, 0 retirement; CT2 pozitív tesztet nem tekintjük integrált aktiválásnak. A valódi teljesítményköltség hiányzó részei és a hosszabb H2/eltérő súlyok vizsgálata változatlan. / All 18 focused tests and ten integrated smoke configurations passed; N-SN COST reduces normalized modeled cost relative to OPEN but remains slower/more costly than R2 and DAG2. Deterministic ablation also outperforms learned COST in this smoke. No new links activated. Long-run groups pending at this check.


## CT6 hosszabb mérések / Long-run status (2026-12-11)

[Actions 48678789531](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48678789531): smoke + négy hosszú csoport sikeres, 50/60 konfiguráció teljes csoportban ellenőrzött; a corridor/H2/w0.5 job cancelled, log: "The operation was canceled." Pontos kiváltó ok nincs igazolva; nem állítjuk, hogy timeout vagy correctness-hiba. [40 teljes hosszú sor](cost_time_long_verified.jsonl), [8 részleges sor](cost_time_corridor_h2_partial.jsonl) elkülönítve. A megszakított csoportban öt calibration és három evaluation sor van; az utolsó két held-out DAG2/R2 kontroll és végső group assertion hiányzik. Nincs teljes rangsor e csoportból. A négy teljes hosszú csoport 172800 ismételt szintetikus kérelem, azonos input/financial hash mindegyik párosított csoportban.

| Held-out profil | Mutató | R2 | DAG2 | NSN_OPEN | NSN_COST_OFF | NSN_COST |
|---|---|---:|---:|---:|---:|---:|
| local75/H2/w.5 | Sikeres P95 ms | 12080 | 12490 | 11660 | 13360 | 12260 |
| local75/H2/w.5 | Cost/request | 77.336 | 77.974 | 82.115 | 81.342 | 82.881 |
| hotspot/H2/w.5 | Sikeres P95 ms | 27970 | 28270 | 27770 | 27800 | 27500 |
| hotspot/H2/w.5 | Cost/request | 83.847 | 84.053 | 85.861 | 84.868 | 84.785 |
| corridor/H0/w.25 | Sikeres P95 ms | 27940 | 28380 | 23180 | 22480 | 22470 |
| corridor/H0/w.25 | Cost/request | 72.088 | 72.468 | 70.523 | 68.555 | 68.743 |
| corridor/H0/w.75 | Sikeres P95 ms | 27880 | 28570 | 23090 | 22660 | 22760 |
| corridor/H0/w.75 | Cost/request | 72.285 | 72.317 | 70.918 | 69.936 | 70.455 |

NSN_COST a négy teljes held-out esetben 13 extra gyorsélt épített, mind a 13-at használta, majd visszabontotta; 22580 route SGD update. Parent mode 3290/1491/430/100 (2D/3D/4D/free). Az integrált gyorsél-építés/retirement most ténylegesen megtörtént, nem pusztán célzott teszt. A corridor/H0/w.25 NSN_COST az R2-höz képest -4.64% modellezett cost és -19.58% sikeres P95, w.75 -2.53% és -18.36%. Local75/H2 +7.17% cost, +1.49% P95; hotspot/H2 +1.12% cost, -1.68% P95. Pareto: local75/H2 NSN_OPEN/R2, hotspot/H2 NSN_COST/R2, corridor/H0/w.25 NSN_COST/NSN_COST_OFF, corridor/H0/w.75 NSN_COST_OFF. A súlyok külön kalibrált futások, közös seed, nem független replikációk. A tanulás nélküli kontroll a corridor/H0/w.75-ben mindkét tengelyen jobb; neurális hozzájárulás nem általános. A gyorsél-szabály, parent választás, route és helper eltérő együttes mechanizmus; nem tulajdonítjuk a teljes javulást egyetlen modulnak. A teljes költség proxy, fizikai energia/I/O/telemetria/valós heap/keepalive hiányzik. Következő: a hiányzó corridor/H2 csoport külön ellenőrzése és reprodukció, csak utána további közös H3–H5 integráció. / Four long cohorts passed, one cancelled with eight partial rows retained. Actual integrated link creation/use/retirement observed. Corridor H0 gains over R2 are promising but not general superiority or a proof of neural learning benefit. No production finality or full-cost claim.
