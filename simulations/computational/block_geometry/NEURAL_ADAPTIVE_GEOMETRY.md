# N-SN — Local adaptive geometry and cost-aware long-range links
# Lokális adaptív térszerkezet és költségtudatos távoli összeköttetések

2026-12-11 · PROPOSED research hypothesis, based on the project owner's request. Not a finalized protocol, not yet implemented or simulated.

## Magyar

A projektgazda kiegészítése: az N-SN három kommunikációs üzemmódja maradjon meg, rögzített útvonal-/kapcsolatszám nélkül; a tanulás vegye figyelembe a tényleges erőforrás- és fenntartási költségeket. A hálózat fejlődésekor ne az egész gráf válasszon egyetlen 2D/3D/4D szerkezetet: a szükséges csomópontok körül lokálisan változhasson a kapcsolati mintázat, és a rendszer szükség esetén távoli pontokat kössön össze.

### Két elkülönített döntés

1. **Logikai geometria:** egy csomópont vagy átfedő környezete 2, 3 vagy 4 virtuális koordinátával, illetve geometria nélküli gráfmodellel írhatja le az ismert szomszédságot. A negyedik koordináta nem fizikai dimenzió, hanem lehetséges kapcsolati/forgalmi tengely. Az eltérő dimenziójú környezetek saját lokális nézetet használnak; határon a közös csomópontazonosító és a tényleges szomszédlista érvényes, nem hasonlítunk össze közvetlenül eltérő koordinátarendszerbeli távolságokat. A koordinátaváltás nem változtatja meg automatikusan a fizikai vagy logikai éleket.
2. **Tényleges overlay-topológia:** az eredeti összefüggő stabil kapcsolatok és eredeti gyorsélek megmaradnak. A tanulás megengedett új rövidítéseket javasolhat, szükség szerint akár földrajzilag távoli végpontok között. Külön vizsgálandó a 2D/3D/4D rácsszerű lokális mintázat, a szabad élválasztás és a vegyes szerkezet; egy új él önmagában nem bizonyít dimenziónövekedést. A geometriai embedding és az élhalmaz hatását kontrollok választják szét. Csak az újonnan felépített extra élek visszabontása vizsgálandó, folyamatban lévő csomagok biztonságos kiürítésével.

### Költségszabályozás

Minden döntés mért, múltbeli lokális és megengedett szomszédos telemetriából becsülhető. Javasolt pontszám egy közös normalizált költségegységben:

benefit = avoided latency/deadline penalties + avoided hop-byte and CPU cost + measured availability benefit
cost = setup + maintenance/keepalive + additional memory/telemetry + routing and learning CPU + port contention + migration cost
net = benefit - cost.

Az eltérő mértékegységeket nyilvános, kísérleti súlyokkal kell közös költségegységre hozni; nem összeadni közvetlenül ms-t, bájtot és CPU-t. Építés csak tartós pozitív becsült nettó haszonnál, mindkét végpont hozzájárulásával és fizikai kapacitásának betartásával. Törlés csak tartósan negatív mért nettó haszonnál, hiszterézis/dwell után és drain ellenőrzéssel. A három M1 osztály (user/system/block), megosztott port/él/CPU-keret és kölcsönözhető kvóta marad; nincs ingyenes sávszélesség a több él vagy dimenzió miatt. Fizikai RTT, packet loss és távolságfüggő átviteli költség külön mérendő. Modellvesztés esetén determinisztikus fallback az eredeti összefüggő hálózaton.

### Kutatási mátrix

- G0: jelenlegi NSN_OPEN (szabad első-hop, add-only, nincs dimenzióválasztás).
- G1/G2/G3: rögzített 2D/3D/4D lokális geometriai policy, azonos kiinduló overlay/él-, port- és költségkeret.
- G4: lokális geometria-választó, 2/3/4D vagy szabad gráf javaslati üzemmóddal; változatlan élhalmaz első ablation.
- G5: G4 + költség alapján tanuló távoli élépítés és biztonságos extra-él visszabontás; G0 kontrollhoz képest azonos erőforrás és azonos input/fault trace.
- G6: tanulás kikapcsolt, determinisztikus költségalapú élépítés, G5-tel azonos lehetőségekkel; megmutatja, ad-e pluszt a neurális tanulás.

Mérendő: kézbesítési P95/P99, all-peer blokkpropagáció, route stretch és kézbesítési arány, átlagos és csúcs portterhelés, hop-byte, CPU, memória, telemetria, setup/keepalive, energia, nettó működési költség, új él tényleges hasznosulása, topológiaváltás gyakorisága, kiesés/újraindulás. Hosszabb terhelés és vándorló régióközi forgalmi gócpontok szükségesek; a 60 tickes korábbi rövid kísérlet nem igazolt új lokális gyorsél-aktiválást. Egyetlen globális optimalizáló ne legyen működési feltétel; lokális döntés, egyeztetett végpont, determinisztikus guard és külön megfigyelő. A gazdasági és konszenzus-szabályok, eredeti élek és R2-P9/DAG2/NSN_CLOSED/NSN_OPEN kontrollok változatlanok. Nem követelmény, hogy magasabb dimenzió legyen jobb; az olcsóbb, egyszerűbb megoldás maradjon, ha azonos funkciókat teljesít.

### Kutatási támpontok

- J. Kleinberg: The Small-World Phenomenon: An Algorithmic Perspective, 2000, https://www.cs.cornell.edu/home/kleinber/swn.d/swn.html — lokális rács és távoli kapcsolatok, többdimenziós decentralizált navigáció adott modellfeltételek mellett.
- M. S. Roberson, D. ben-Avraham: Kleinberg navigation in fractal small-world networks, 2006, https://doi.org/10.1103/PhysRevE.74.017101 — eltérő effektív dimenzió és navigálhatóság; nem igazol UCSN teljesítményt.
- Greedy routing optimisation in hyperbolic networks, 2023, https://www.nature.com/articles/s41598-023-50244-8 — virtuális embedding és útválasztási siker, külön a tényleges topológiától.

## English

Owner-requested hypothesis: retain three communication classes, remove fixed path/link counts in N-SN and account for setup, maintenance, learning and network costs. Allow different local neighborhoods to select 2D, 3D, 4D virtual embeddings or a free graph, and learn useful long-range links around active nodes. Distinguish coordinate dimension from actual adjacency: a fourth virtual coordinate does not create bandwidth or a physical shortcut; arbitrary long-range edges are possible even in 2D. Preserve original stable/shortcut links; consider retirement only of newly learned edges, after safe draining. Use node IDs and actual adjacency across local coordinate boundaries. Optimize normalized measured net benefit, with both endpoint capacity/consent, hysteresis and deterministic fallback. Compare fixed dimensions, mixed dimensions with unchanged edges, mixed geometry plus cost-aware edge adaptation, and a deterministic non-neural control with identical freedoms. Match workloads, failures, budgets, consensus and economic rules; account for full connection/telemetry/CPU/memory costs. No claimed superiority or implemented local dimensional switching yet. See the references above and retain all prior measurements.
