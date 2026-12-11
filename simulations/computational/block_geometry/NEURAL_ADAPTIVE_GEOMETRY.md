# N-SN — Local adaptive geometry and cost-aware long-range links
# Lokális adaptív térszerkezet és költségtudatos távoli összeköttetések

2026-12-11 · PROPOSED research hypothesis, based on the project owner's request. Not a finalized protocol, not yet implemented or simulated.

## Magyar

A projektgazda kiegészítése: az N-SN három kommunikációs üzemmódja maradjon meg, rögzített útvonal-/kapcsolatszám nélkül; a tanulás vegye figyelembe a tényleges erőforrás- és fenntartási költségeket. A hálózat fejlődésekor ne az egész gráf válasszon egyetlen 2D/3D/4D szerkezetet: a szükséges csomópontok körül lokálisan változhasson a kapcsolati mintázat, és a rendszer szükség esetén távoli pontokat kössön össze.

### Két elkülönített döntés

1. **Logikai tér-idő geometria:** a projektgazda pontosítása szerint 2D = (x,y), 3D = (x,y,z), 4D = (x,y,z,k), ahol k a blokk létrejöttének közös protokoll-időablaka, nem negyedik térbeli koordináta és nem forgalmi tengely. Az azonos ablakban létrejött blokkok ugyanahhoz az időréteghez tartoznak, térbeli távolságuktól függetlenül. A 4D mód a meglévő R2 időbeli távoli előd kutatására épít, de az azonos időablakú csoportosítás új, külön vizsgálandó hipotézis. Az eltérő lokális térbeli nézetek határán a csomópontazonosító és a tényleges szomszédlista érvényes; az időréteg nem módosítja automatikusan az élhalmazt.
2. **Tényleges overlay-topológia:** az eredeti összefüggő stabil kapcsolatok és eredeti gyorsélek megmaradnak. A tanulás megengedett új rövidítéseket javasolhat, szükség szerint akár földrajzilag távoli végpontok között. Külön vizsgálandó a 2D/3D térbeli rácsszerű lokális mintázat és 3D+idő (4D) blokkcsoportosítás, a szabad élválasztás és a vegyes szerkezet; egy új él önmagában nem bizonyít dimenziónövekedést. A geometriai embedding és az élhalmaz hatását kontrollok választják szét. Csak az újonnan felépített extra élek visszabontása vizsgálandó, folyamatban lévő csomagok biztonságos kiürítésével.

### Azonos időablakú blokkok — a 4D mód pontosítása (2026-12-11)

Javasolt formális modell: k(b)=floor((t(b)-t0)/Δ), ahol Δ a vizsgált ablak hossza, t0 a közös referencia, t(b) pedig a protokoll szerint elfogadható blokkidő. Azonos k esetén a blokkok egy időrétegben vannak. A közös idő referencia, óraeltérés, későn érkező blokk, ablakhatár és réteg lezárás T07–T09 kutatási függőség. Sem a helyi falióra, sem a nyers DAG blokkszám önmagában nem igazolt konszenzusidő. Δ nincs véglegesítve; a korábbi R2 gördülő 30 s-os ablak reprodukciós kontroll, nem automatikusan azonos az új diszkrét időréteggel.

Az időréteg tagsága nem kauzális elődhivatkozás és nem véglegességi bizonyíték. A blokk csak már ismert és érvényes, kauzálisan korábbi elődöt hivatkozhat, akár azonos időrétegen belül is; kölcsönös/előre mutató él nincs, múltbeli blokk nem íródik át. A párhuzamos, még egymásról nem tudó blokkok időbeli csoportosítását külön index vagy későbbi hitelesített összefoglaló kezelheti. A távoli, egy időrétegben aktív térbeli környezetek közti kommunikációs gyorsél külön, költség alapján vizsgálható overlay-döntés. Az azonos időablak önmagában nem indokol új él építését. Nem változik a három kommunikációs mód és a fizikai erőforráskeret.

Kontroll: 3D időcsoportosítás nélkül vs ugyanaz a 3D overlay és blokkpolicy időréteg-indexszel; külön időréteg-alapú távoli elődjavaslat (csak érvényes elődök), külön időréteg-alapú overlay javaslat. Mérni: index CPU/memória/bájt, óraeltérés, késői érkezés, blokkpropagáció, oksági elérhetőség, net cost. A pénzügyi szabályok és determinisztikus érvényesség változatlanok.

### Költségszabályozás

Minden döntés mért, múltbeli lokális és megengedett szomszédos telemetriából becsülhető. Javasolt pontszám egy közös normalizált költségegységben:

benefit = avoided latency/deadline penalties + avoided hop-byte and CPU cost + measured availability benefit
cost = setup + maintenance/keepalive + additional memory/telemetry + routing and learning CPU + port contention + migration cost
net = benefit - cost.

Az eltérő mértékegységeket nyilvános, kísérleti súlyokkal kell közös költségegységre hozni; nem összeadni közvetlenül ms-t, bájtot és CPU-t. Építés csak tartós pozitív becsült nettó haszonnál, mindkét végpont hozzájárulásával és fizikai kapacitásának betartásával. Törlés csak tartósan negatív mért nettó haszonnál, hiszterézis/dwell után és drain ellenőrzéssel. A három M1 osztály (user/system/block), megosztott port/él/CPU-keret és kölcsönözhető kvóta marad; nincs ingyenes sávszélesség a több él vagy dimenzió miatt. Fizikai RTT, packet loss és távolságfüggő átviteli költség külön mérendő. Modellvesztés esetén determinisztikus fallback az eredeti összefüggő hálózaton.

### Kutatási mátrix

- G0: jelenlegi NSN_OPEN (szabad első-hop, add-only, nincs dimenzióválasztás).
- G1/G2/G3: rögzített 2D/3D, illetve 3D+időablak (4D) lokális geometriai policy, azonos kiinduló overlay/él-, port- és költségkeret.
- G4: lokális geometria-választó, 2D/3D/3D+időablak (4D) vagy szabad gráf javaslati üzemmóddal; változatlan élhalmaz első ablation.
- G5: G4 + költség alapján tanuló távoli élépítés és biztonságos extra-él visszabontás; G0 kontrollhoz képest azonos erőforrás és azonos input/fault trace.
- G6: tanulás kikapcsolt, determinisztikus költségalapú élépítés, G5-tel azonos lehetőségekkel; megmutatja, ad-e pluszt a neurális tanulás.

Mérendő: kézbesítési P95/P99, all-peer blokkpropagáció, route stretch és kézbesítési arány, átlagos és csúcs portterhelés, hop-byte, CPU, memória, telemetria, setup/keepalive, energia, nettó működési költség, új él tényleges hasznosulása, topológiaváltás gyakorisága, kiesés/újraindulás. Hosszabb terhelés és vándorló régióközi forgalmi gócpontok szükségesek; a 60 tickes korábbi rövid kísérlet nem igazolt új lokális gyorsél-aktiválást. Egyetlen globális optimalizáló ne legyen működési feltétel; lokális döntés, egyeztetett végpont, determinisztikus guard és külön megfigyelő. A gazdasági és konszenzus-szabályok, eredeti élek és R2-P9/DAG2/NSN_CLOSED/NSN_OPEN kontrollok változatlanok. Nem követelmény, hogy magasabb dimenzió legyen jobb; az olcsóbb, egyszerűbb megoldás maradjon, ha azonos funkciókat teljesít.

### Kutatási támpontok

- J. Kleinberg: The Small-World Phenomenon: An Algorithmic Perspective, 2000, https://www.cs.cornell.edu/home/kleinber/swn.d/swn.html — lokális rács és távoli kapcsolatok, többdimenziós decentralizált navigáció adott modellfeltételek mellett.
- M. S. Roberson, D. ben-Avraham: Kleinberg navigation in fractal small-world networks, 2006, https://doi.org/10.1103/PhysRevE.74.017101 — eltérő effektív dimenzió és navigálhatóság; nem igazol UCSN teljesítményt.
- Greedy routing optimisation in hyperbolic networks, 2023, https://www.nature.com/articles/s41598-023-50244-8 — virtuális embedding és útválasztási siker, külön a tényleges topológiától.

## English

Owner-requested hypothesis: retain three communication classes, remove fixed path/link counts in N-SN and account for setup, maintenance, learning and network costs. Allow local neighborhoods to select 2D, 3D, or 4D (three spatial coordinates plus a shared logical block-creation time window), or a free graph. The fourth coordinate is time, not an extra spatial or traffic axis. Blocks created within the same protocol window share a temporal layer regardless of spatial distance. Proposed k(b)=floor((t(b)-t0)/Δ); window length and consensus-time semantics remain open T07–T09 dependencies. Preserve the prior R2 rolling 30-second remote causal-parent window as a distinct control. Layer membership is not a causal edge or proof of finality; parents must already be known and valid, including causally earlier parents within the same window. Concurrent blocks may be grouped by a separate index or later authenticated summary, never by rewriting old blocks or cyclic references. Temporal grouping may inform a separately cost-gated long-range overlay proposal; it does not itself create a physical shortcut or bandwidth. Preserve original stable/shortcut links; consider retirement only of newly learned edges, after safe draining. Use node IDs and actual adjacency across local coordinate boundaries. Optimize normalized measured net benefit, with both endpoint capacity/consent, hysteresis and deterministic fallback. Compare fixed dimensions, mixed dimensions with unchanged edges, mixed geometry plus cost-aware edge adaptation, and a deterministic non-neural control with identical freedoms. Match workloads, failures, budgets, consensus and economic rules; account for full connection/telemetry/CPU/memory costs. No claimed superiority or implemented local dimensional switching yet. See the references above and retain all prior measurements.


## Projektgazda által meghatározott cél / Owner-defined objective (2026-12-11)

Az N-SN célfüggvénye a **költség kontra teljesítési idő** optimalizálása. Minden megengedett térbeli/időbeli elődjavaslat, kommunikációs egyszerűsítés, gyorskapcsolat és később a koordinációs munkamegosztás e két cél szerint vizsgálandó. A pénzügyi motor és determinisztikus érvényesség kemény korlát, nem tanulható cél. Az első közös költség/idő policy-k megvalósítása külön kísérleti ágon: [NEURAL_COST_TIME.md](https://github.com/neero03gds-a11y/UCSN-Coin/blob/research/t05-integrated-scheduling/simulations/computational/block_geometry/T05_integrated_scheduling/NEURAL_COST_TIME.md). A 2D/3D/4D/free jelenleg blokk-elődjavaslati üzemmód, nem valódi overlay embedding átépítés. A diszkrét időréteg, teljes lokális geometria- és peer-egyeztetés, valódi költségmérés és koordinációs tanulás még nyitott. A G0–G6 tiszta geometria/élhalmaz kontrollokat megőrizzük; a költség/idő pilot kombinált kiegészítés, nem azok teljes kiváltása. / Cost vs completion time governs admissible adaptation, never money or validity. The first combined experimental implementation is linked above; geometry here means proposal modes, not completed dynamic overlay geometry. Keep G0–G6 ablations and shared functional gates.
