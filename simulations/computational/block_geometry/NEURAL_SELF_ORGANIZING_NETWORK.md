# N-SN — Neural Self-organizing Network / Neurális önszerveződő hálózat

2026-12-10 · OWNER-REQUESTED third research direction; architecture proposal v0.1, NOT implemented or validated. N-SN is a provisional working name, not a coin rename.

## Magyar

A projektgazda három egyenrangú integrált kutatási irányt kér: R2-P9, DAG-2, valamint önálló neurális öntanuló/önszabályozó architektúra. A harmadik modell kidolgozása az asszisztens tervezési feladata az eddig elfogadott UCSN alapelvekből és funkciókból. Nem követelmény előre igazolni fölényét: mérni kell; az egyszerűbb megoldás maradjon, ha azonos funkcionalitással kedvezőbb.

### Javasolt v0.1 architektúra
1. Változatlan közös determinisztikus gazdasági és érvényességi motor (M01–M10, T05–T09 funkcionalitás, T04.1 foglalások, idempotencia, pénzmegmaradás, azonos véglegességi és rendelkezésreállási feltétel). A tanulás nem módosíthat egyenleget, díjat, kibocsátást, quorum-szabályt vagy múltbeli blokkot.
2. Saját adaptív, irányított aciklikus esemény-/blokkszerkezet: az új blokkok készítője lokális elfogadott jelöltekből rangsorolhat elődöket a megtanult várható elérhetőség, lefedettség, redundancia és validálási költség alapján. Nem kötelező FCC-koordináta és nem előre rögzített R2-P9 rangsor. Első kísérletben azonos előd-/bájtkeret a kontrollokkal; változó elődszám külön költségazonos ablation. A blokk explicit elődazonosítókat hordoz, a determinisztikus szabályok vizsgálják a függőséget, aciklikusságot, elfogadott állapotot és hitelesítést. Azonos tanuló súlyok nem szükségesek a validáláshoz. A választás nem írhat át múltbeli élt; a biztonságos és élő konszenzus pontos szabálya még T05–T09 funkcionális függőség, nem megoldottnak tekintendő.
3. Stabil, összefüggő kommunikációs alapgráf, plusz tanulható gyorskapcsolatok és lokális súlyok. Az alapgráf nem bontható a tanuló vezérlés által. Az új élek létrehozása és visszabontása lokális megfigyeléseken, determinisztikus erőforráskorlátokon és hiszterézisen alapul. 8+1+1 kommunikációs funkciók és a közös fizikai költségek megmaradnak.
4. Csomópontonként saját könnyű tanuló állapot: késleltetés, sorhossz, terhelés, továbbítási sikeresség, elérhetőség, helyi számítási és I/O-költség. A modell helyi jelekből és nyugtákból tanul; nincs feltételezett globális megfigyelő vagy jövőbeli forgalomismeret. Koordinációra teljesítmény alapján javasolhat jogosult elsődlegest, alacsonyabb rangú csak tartalék; a quorum és a szavazati súly nem tanulható.
5. Önszabályozás: port/CPU/memória/sávszélesség-keret, döntési korlát, tanulási ráta, változtatási gyakoriság, stabil fallback. Bemenet és modellállapot elvesztésekor determinisztikus alapvezérlésre tér vissza. A lokális tanulás nem lehet működési vagy konszenzus-előfeltétel. Modellmentés, visszajátszás és kompatibilitás később külön vizsgálat.

### Kutatási sorrend (javasolt, nem elfogadott protokollparaméter)
N0: közös motor interfésze, R2-P9 és DAG-2 reprodukciós kontrollok; azonos T05–T09 és gazdasági szabályok.
N1: könnyű lokális online tanulás és mérhető visszacsatolás (EWMA/Q-routing kontroll, egyszerű kontextuális modell); kapcsolatépítés és forgalmi döntés, nem blokkvalidáció.
N2: tanuló blokk-elődrangsorolás elkülönített, determinisztikus validáló adapterrel; összevetés rögzített rangsorral, azonos bájt-, CPU- és elődkerettel.
N3: kis neurális modell (lokális feature MLP vagy message-passing GNN) az N1/N2 kontrollokkal; először shadow mode, elkülönített tanítás és kiértékelés, majd korlátozott döntési jogosultság; a tanulási/inference/telemetria/IO költség beterhelése. Nem feltételezzük, hogy a neurális modell szükséges vagy gyorsabb.
N4: együttes önszabályozás, stabil alapgráf, új élek és koordinátorterhelés, fallback és újraindítás; hibatűrés és üzemeltetési költség.
N5: három integrált architektúra összehasonlítása minden funkcionális kapunál, majd T10; teljes gazdasági motor, eltérő terhelés, heterogén hardver, kiesés, tartós üzem, új topológia és skálázás.

### Mérési szerződés
Egyező workload, gazdasági jogosultságok, atomikus egység/érték-normalizálás, hiba-folyamat, rendelkezésreállás és véglegességi feltétel. Minden variáns azonos fizikai CPU/port/él/memória/IO keretben; a tanítás, inference, telemetria, új kapcsolat és több előd ára nem ingyenes. T05 korábbi orákulumos vagy részleges helyi replay nem éles véglegesség. R2-P9/FCC, DAG-2/FCC, R2-P9/free, DAG-2/free faktoriális kontroll továbbra is megmarad, neurális variáns esetén kikapcsolt tanulással és azonos gráfkerettel is mérni kell a tanulás hozzájárulását. P95/P99, sikeres végleges TPS, hop-byte, blokkeljutás, CPU/IO, memória, hálózatépítési költség, hiba utáni állapot, pénzmegmaradás, tanulás stabilitása és konvergencia. Nem pusztán sebesség: csak azonos helyesség és funkcionális szint mellett értelmezhető rangsor. Kezdeti súly, modellarchitektúra, reward, megfigyelési ablak, kapcsolatkeret és fallback paraméterei TUNE; determinisztikus szabályok és tényleges megosztott kapacitás BLOCKER; az eredeti kontrollok érintetlenek. Nincs végleges protokollválasztás.

## English

The owner requests a third independent integrated candidate, a neural self-learning/self-regulating network, beside R2-P9 and DAG-2. N-SN is a provisional research name. Proposed v0.1: preserve deterministic economic, validation and settlement rules; use adaptive proposal-time parent ranking with an explicitly encoded immutable DAG, not learned validity; start with a connected stable overlay plus learnable bounded shortcuts; learn from local observations and acknowledgements, with no global/future-state oracle. Retain M1 communication functions and performance-ranked eligible coordinators with unchanged quorum/vote weights. Never learn balances, issuance, fee entitlements or finality. Fallback to deterministic execution if the model fails. Research sequence N0 common interfaces and reproduction, N1 lightweight local learning, N2 independent adaptive parent ranking, N3 compact MLP/GNN in shadow mode then bounded action, N4 integrated self-regulation and recovery, N5 matched three-candidate tests. Charge training, inference, telemetry, topology changes and parent bytes; compare learned-off ablations and existing factorial controls. Same correctness, finality, fault and economic rules before performance comparison. No claim of implementation, superiority or finalized consensus. Register tuning at each gate.


## v0.2 — Filozófiai követelmények és nyílt technológiai alap / Philosophy and open technology foundation

2026-12-10 · A projektgazda kifejezett kérése: szabadon használható technológiák felhasználásával önálló, a filozófiai tanulmányból kiinduló fizetési architektúra. A [filozófiai tanulmány](../../../docs/hu/01_FILOZOFIA.md), [M01–M10 szintézis](../../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md), [működési modell](../../../docs/hu/03_MUKODESI_MODELL.md) és [infrastruktúra](../../../docs/hu/04_INFRASTRUKTURA.md) egyeztetése kötelező. Az eredeti és újabb gazdasági dokumentum eltérő díj- és visszaosztási alternatívái nem olvadnak össze önkényesen.

| Filozófiai pont / Principle | Műszaki követelmény / Technical invariant |
|---|---|
| I/1–3,6; V/25–27 | Tulajdonosi aláírás, önkéntes részvétel, azonos szabályok; nincs külső terhelés, nincs felhasználói erkölcsi/érték-rangsorolás; csak tulajdonosi automatizálás. / Owner authorization, equal rules, no third-party spending or personal scoring. |
| I/4,7; IV/19–22 | Ellenőrizhető gazdasági események és önkéntes szerepköri igazolások; személyes adatok nem nyers nyilvános ledger-adatok. / Verifiable transfers and voluntary credentials; data minimization. |
| II/8–13; IV/23 | Véges eredeti készlet, kibocsátás csak előírt szabályok alapján; tulajdon és megtakarítás nem büntethető. Jutalék és díj M01–M10 szerint; a tanulás egyiket sem alakíthatja. / Capped issuance, no holding penalty, deterministic fees. |
| III/14–18 | Közösségi puffer és megújuló jutalékmechanizmus fedezett, egyenlő és díjmentes közösségi kiosztás; 30/365 napos időfüggések, eredeti tranzakciók megőrzése. / Backed, equal fee-free distribution, preserve original events. |
| V/24,28–30 | Nincs központi AI, alapítói privilegizált vezérlés vagy külső okosszerződés; független validálás, determinisztikus fallback. / No central AI, privileged founder or external smart contracts; independently verifiable. |
| VI/31–34 | Közvetlen segélyezés és mindennapi fizetés ugyanazon gazdasági jogokkal. / Same economic rights for aid and everyday payments. |

### Nyílt technológiai jelöltek / Open technology candidates

Források és licenctípusok ellenőrizve 2026-12-10. Verziók és teljes tranzitív licencjegyzék (SBOM/SPDX, NOTICE) a konkrét implementációs kapunál ellenőrzendők. Csak kutatási jelöltek, nem mind beépített komponensek.

| Technológia / Technology | Szerep / Role | Licenc vagy szabvány / License or standard |
|---|---|---|
| Python + [NetworkX](https://github.com/networkx/networkx/blob/main/LICENSE.txt) | Reprodukálható gráfszimuláció, meglévő közös motor | BSD-3-Clause (NetworkX) |
| [SQLite](https://www.sqlite.org/copyright.html) | Tartós wallet/hold/outbox, eseménynapló; már a pilot része | Public domain, core; joghatósági eltérések lehetségesek |
| [rust-libp2p](https://github.com/libp2p/rust-libp2p/blob/master/LICENSE) + [QUIC RFC 9000](https://www.rfc-editor.org/rfc/rfc9000.html) | Jövőbeli többgépes P2P overlay, felfedezés, stream és kapcsolatmigráció; alkalmazási szintű idempotencia továbbra is szükséges | MIT (rust-libp2p), IETF szabvány (QUIC) |
| [libsodium](https://github.com/jedisct1/libsodium/blob/master/LICENSE) | Tulajdonosi és protokollaláírások, modern kulcskezelési alap; HMAC pilot helyett külön integráció | ISC |
| [CometBFT](https://github.com/cometbft/cometbft) | Determinisztikus replikált állapotgép / BFT összehasonlító alap, nem automatikus PoW-helyettesítő | Apache-2.0 |
| [PyTorch](https://github.com/pytorch/pytorch/blob/main/pyproject.toml) / [ONNX Runtime](https://github.com/Microsoft/onnxruntime/blob/main/LICENSE) | Opcionális GNN tanítás, hordozható inference, CPU-only kontroll; az első tiny modell nem függ tőlük | BSD-3-Clause főprojekt (PyTorch; csomag további licenceket tartalmaz), MIT (ONNX Runtime) |
| [Q-routing](https://proceedings.neurips.cc/paper/1993/hash/4ea06fbc83cdd0a06020c35d50e1e89a-Abstract.html), [RouteNet-Fermi](https://arxiv.org/abs/2212.12070) | Lokális tanulás, hálózati előrejelzés kutatási inspiráció; nem másolt kód | Publikáció, nem automatikus kódlicenc |

A korábbi ellenőrzéskor a LICENSE hiányzott. A projektgazda 2026-12-10-én megerősítette a szabad felhasználhatóságot; az UCSN-Coin és az N-SN saját kódja és kapcsolódó dokumentációja MIT licenc alatt érhető el. A nyílt komponensek kiválasztása nem garantálja a teljes rendszer biztonságát, fenntarthatóságát vagy költségmentességét.

### Első futtatható prototípus — N-SN parent policy

A kísérleti ágban a neural_parents.py 64 egymástól független, 4 bemenetű, 6 rejtett tanh-egységű, sigmoid kimenetű, 37 tanítható paraméteres MLP-t hoz létre (összesen 2368 súly/eltolás). Saját helyi elfogadási eseményekből és producer-előzményekből tanul; becsült célváltozó a megfigyelt blokkeljutási késés 200 ticknél vágott normalizált értéke. Egy proposal alkalmával max 16 új mintából tanul, max 16 elfogadott jelöltből két különböző explicit elődöt választ; új lefedettség, mélység, tip-státusz és korlátozott becsült késés alapján. A tanulás tényleges SGD, de a címke helyi proxy, nem a teljes hálózat jutalma; nem tanul hitelesítést. Az örökölt DAG-2 validáló/terjesztési adapter és T05/H0/H2 közös motor szolgálja az első integrációt: ez önálló elődválasztási politika, nem teljesen új konszenzus. A stabil hálózat, M1 8+1+1, add-only, tartós helyi posting, H2 actor-replay és újraküldés változatlan. A tanulás kikapcsolt NSN_OFF kontroll ugyanazt a rangsoroló szabályt használja állandó 0,5 késleltetési becsléssel.

Mérési mátrix: 4 jelölt (R2, DAG2, NSN_OFF, NSN) × 3 profil × H0/H2, 60 tick, 1 seed, azonos FCC overlay. Az örökölt 0,5 ms absztrakt selection-charge minden karban azonos, tényleges Python selector process CPU külön mérve; ez csak első funkcionális összehasonlítás, nem teljesen kalibrált tanítási költség vagy éles véglegességi TPS. N-SN jelenleg max két előd, R2-P9 esetleg harmadik temporális előd; bájtköltség mérendő. További N1/N4 lokális útvonal/többletkapcsolat/koordinációs tanulás és modellmentés még nincs implementálva. H3–H5, fizikai node-kiesés, teljes M01–M10 integráció mindhárom jelöltnél nyitott. A modell elvesztésekor szükséges determinisztikus fallback külön funkcionális kapu. A kísérlet nem változtat gazdasági vagy konszenzusszabályt.

English: reconcile explicitly with first study §§1–34 and newer M01–M10 synthesis; preserve ownership, equality, capped issuance, backed fee-free equal distribution, voluntary aid/identity and privacy. Open technology candidates have permissive licenses or are open standards; inspect pinned dependency licenses and SBOM before distribution. The owner has explicitly requested free reuse; the repository now includes a root MIT license for project-owned materials. First prototype is a local online 37-parameter MLP per node, limited sample/candidate budget, two explicit accepted DAG parents, deterministic validity retained. Compare learned-off, DAG2 and R2 under identical inherited engine and fixed virtual selection charge; measure actual selector CPU separately. Neural routing, topology and recovery policies, full consensus and economics remain open. No superiority or production readiness claim.


### Első ellenőrzött háromirányú eredmények / First verified three-way results

[Actions 48665165431](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48665165431), head a275e2019982d33b8b98be2a62b70c7dbc6dfe2e. Mind a 12 job (24 konfiguráció) és a három célzott egységteszt sikeres. [Nyers adatok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/neural_first_summary.jsonl). 34560 ismételt szintetikus kérelem, azonos párosított pénzügyi állapot; N-SN aktív kar 2691 blokkproposal, 38337 tényleges lokális SGD-frissítés és 83221 költségkeret miatt kihagyott minta. A saját tanulás valóban működik, de előnye nem általános. Egy mag, három profil, két recovery-feltétel; az absztrakt 0,5 ms selector CPU-charge azonos minden karban. A tényleges host CPU külön mérve.

| Profil / recovery | Oksági elérhetőség R2-P9 / DAG2 / NSN_OFF / NSN (%) | Selector CPU R2-P9 / DAG2 / NSN_OFF / NSN (ms/blokk) |
|---|---|---|
| local75 / H0 | 32,64 / 20,60 / 31,81 / 32,81 | 0,470 / 0,125 / 0,209 / 0,356 |
| local75 / H2 | 54,88 / 41,36 / 50,98 / 50,14 | 0,491 / 0,223 / 0,345 / 0,455 |
| hotspot / H0 | 81,43 / 64,47 / 70,50 / 73,11 | 0,511 / 0,160 / 0,282 / 0,801 |
| hotspot / H2 | 84,90 / 66,59 / 74,45 / 76,62 | 0,537 / 0,238 / 0,331 / 0,839 |
| corridor / H0 | 85,92 / 60,09 / 76,69 / 79,20 | 0,386 / 0,117 / 0,278 / 0,816 |
| corridor / H2 | 88,82 / 71,06 / 78,56 / 80,95 | 0,463 / 0,149 / 0,328 / 0,921 |

Oksági elérhetőség = az új blokkok közötti irányított leszármazási kapcsolatok száma az összes lehetséges időrend szerinti párhoz viszonyítva; nem tranzakciós véglegességi vagy fizikai hálózati elérhetőségi mutató. NSN mind a 6 esetben magasabb értéket ér el DAG2-nél, 5/6 esetben az NSN_OFF-nál, de R2-P9-nél csak local75/H0 esetben magasabb. Az NSN_OFF is számottevően javít, így a többlet nagy része a determinisztikus coverage-rangsorból eredhet. A valódi neurális CPU 4/6 esetben meghaladja a 0,5 ms virtuális díjat; azonos fizetési P95 és hop kB minden négyes csoportban nem igazol valós sebességi paritást. A H2 rendszer P95 local75 4890 ms, hotspot 9280 ms, corridor 10480 ms mindegyik karban; teljes blokkeljutás közel azonos. Külön charge-calibrált, azonos hardveres, hosszú és többmagos mérés szükséges. A pilot tanuló súlyai nem tartósak, a valódi lokális telemetria és tanuló overlay/koordináció még nincs integrálva. A 3D geometriai főkönyv és szabad DAG2 kontroll megmarad.

English: all 24 cases completed, 34,560 repeated synthetic requests, matched financial hashes, 38,337 actual local SGD updates. NSN causal reach exceeded DAG2 in all six paired conditions and NSN_OFF in five; only one condition exceeded R2. The deterministic coverage policy explains part of the improvement. Actual neural selector CPU exceeded the common 0.5 ms virtual charge in four cases, so equal simulated latency/traffic is not evidence of cost-adjusted speed. Calibrate CPU, use longer held-out workloads and explicit learned-off controls; neural overlay, durable model, consensus and complete economics remain open.

2026-12-10 · OPEN SOURCE: [MIT license](../../../LICENSE), both main and active research branch; external component licenses and exact-version SBOM remain separate requirements. / MIT licenc, a fő és aktív kutatási ágon; külső függőségek licencellenőrzése továbbra is szükséges.
