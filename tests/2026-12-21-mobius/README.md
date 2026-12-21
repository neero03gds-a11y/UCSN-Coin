# UCSN · Möbius-ciklusok és FCC v2 kommunikációs összehasonlítása
2026-12-21 · Kutatási próba, nem elfogadott konszenzusmódosítás.

## Modell és reprodukálhatóság

A v2 64-node-os kontroll pontos forrása a [mai T05 export](../2026-12-21-v2/route-events.json) (401-es mag, 268 irányítatlan él); az eredeti T01 generátor eredményével élről élre egyezik. A 216 és 512 node-os kontroll az FCC primitív vektorainak és a diszjunkt távoli élek N/4 arányának extrapolációja, nem ténylegesen futó S05 node-hálózat. A kommunikációs node nem egyenlő egy blokkal.

A Möbius-modell egy R=3 egység sugarú, logikai genezis-körből kiinduló, A=1,8 sugarú függőleges hurokközépvonalakat épít. Az egyes ciklusok k·α szöggel elforgatva, két keresztirányú sávot tartalmazó háromszögelt szalagokként zárnak vissza; a varratnál a sávok felcserélődnek. A genezis nem központi router: a varrat-node-ok az alapkör sorrendjében szomszédos élekkel kapcsolódnak. A szalag nem teljes 3D tetraéderes cellakomplexum. A térbeli közelség alapján választott ciklusközi élek az FCC-vel egyező összélkeretet töltik ki, az FCC maximális fokszámát nem lépik át. Nem követelmény az egyedi fokszámok azonossága. Az időirányú blokk-elődhivatkozásokat ez a kísérlet nem változtatja és nem is szimulálja.

Az α=0° degenerált kontroll: minden szalag azonos pozícióba esik; nem javasolt fizikai felépítés. A 180° és más racionális szögek ismétlődő irányai szintén fedhetik egymást. A közelség topológiai kapcsolatok létrehozására szolgál; nem rendeltünk földrajzi távolságot vagy fizikai késleltetést a koordinátákhoz.

A hibrid érzékenységi próba ugyanebből az összélkeretből N/4 kapcsolatot foglal le legalább 3 ugrással elválasztott párokra, diszjunkt végpontokkal. A geometriai részben fokszámhelyet tart fenn a gyorsélek számára (FCC maximum mínusz egy). A mag 401. Ha a seeded greedy kiválasztás kevesebb élt adna, a maximális párosítás biztosítja a keretet. Ezek statikus távoli élek, nem a teljes T05 dinamikus gyorsélvezérlő futtatása.

A tényleges T05 OpenPaths szabályát követve minden elérhető első ugrásra egy legrövidebb egyszerű suffixet képezünk; a közös, T01 jellegű csomagszimulátor 10 ms szimulációs időrés, irányonként 2 csomag/él/időrés, ugyanazon node-on 4 küldés és 4 fogadás/időrés. Adaptív útvonal költsége: az él, küldő és fogadó várakozási aránya; az első él egress adata aktuális, a távoli állapot 3 tickkel késleltetett. A kísérlet felhasználói csomagforgalmat modellez. Egyenletes véletlen forgalom, 150 időrés, magok 701,702,703; 64 node-on 16 illetve 64 csomag/tick. A hibrid magas terhelésre és magas terhelés + 10% előre eltávolított él esetre fut. Nincs hálózati szintű szavazás, konszenzus, tényleges foglalás, elszámolás, végleges nyugta vagy dinamikus gyorsél-építés/bontás. A modellidő nem azonos a fizetés véglegesítési idejével.

Az összes pár legrövidebb útja alapján mérjük az átlagot és az átmérőt. 30 véletlen 10%-os élkiesés és 30 véletlen 10%-os node-kiesés mintánként; a node-próba csak a túlélő végpontokat számolja. A célzott 10% élkiesés az eredeti élek betweenness-rangsorának tetejét veszi ki. Ilyenkor az elérhető párok százalékát és az azon belüli legnagyobb véges távolságot adjuk meg; a megszakadt párok nem tűnnek el az elérhetőségi nevezőből. A csomagpróbában a hibás gráf az indítás előtt alakul ki, nem egy már folyamatban lévő pénzügyi tranzakciót szakítunk meg.

## Átlagos ugrásszám és átmérő (átlag / maximum)
| Változat | 64 | 216 | 512 |
|---|---:|---:|---:|
| v2 FCC | 2.476 / 5 | 3.274 / 6 | 3.855 / 7 |
| Tiszta 0° | 2.880 / 5 | 4.209 / 8 | 5.518 / 10 |
| Tiszta 10° | 2.868 / 5 | 4.373 / 9 | 6.110 / 13 |
| Tiszta 30° | 2.836 / 6 | 4.330 / 9 | 6.145 / 14 |
| Tiszta 45° | 2.850 / 6 | 4.324 / 10 | 7.653 / 16 |
| Tiszta 60° | 2.828 / 6 | 4.750 / 10 | 9.554 / 21 |
| Tiszta 90° | 2.840 / 6 | 6.578 / 15 | 8.434 / 19 |
| Tiszta 120° | 3.004 / 7 | 6.177 / 13 | 7.795 / 17 |
| Tiszta 137° | 2.882 / 6 | 4.338 / 9 | 6.254 / 14 |
| Tiszta 137.5° | 2.887 / 6 | 4.358 / 10 | 6.123 / 14 |
| Tiszta 180° | 3.679 / 9 | 6.016 / 15 | 7.794 / 19 |
| Hibrid 0° | 2.450 / 5 | 3.207 / 6 | 3.760 / 7 |
| Hibrid 10° | 2.439 / 4 | 3.299 / 6 | 3.938 / 7 |
| Hibrid 30° | 2.535 / 5 | 3.380 / 6 | 4.116 / 8 |
| Hibrid 45° | 2.483 / 5 | 3.453 / 7 | 4.225 / 7 |
| Hibrid 60° | 2.510 / 5 | 3.573 / 8 | 4.264 / 7 |
| Hibrid 90° | 2.500 / 5 | 3.600 / 6 | 4.061 / 7 |
| Hibrid 120° | 2.572 / 5 | 3.523 / 7 | 3.939 / 7 |
| Hibrid 137° | 2.513 / 5 | 3.384 / 7 | 4.064 / 8 |
| Hibrid 137.5° | 2.547 / 5 | 3.405 / 7 | 4.051 / 8 |
| Hibrid 180° | 2.593 / 5 | 3.340 / 6 | 3.926 / 7 |

## 64-node-os csomagterhelés · P95 ms (a három futás P95-ének mediánja)
| Szög | Tiszta 16/tick | Tiszta 64/tick | Tiszta 64/tick + élszakadás | Hibrid 64/tick | Hibrid 64/tick + élszakadás |
|---|---:|---:|---:|---:|---:|
| v2 FCC | 40 | 100 | 120 | — | — |
| 0 | 50 | 120 | 160 | 100 | 110 |
| 10 | 50 | 120 | 170 | 90 | 100 |
| 30 | 50 | 140 | 150 | 100 | 130 |
| 45 | 50 | 160 | 220 | 100 | 120 |
| 60 | 50 | 230 | 370 | 100 | 130 |
| 90 | 50 | 190 | 250 | 80 | 100 |
| 120 | 50 | 1210 | 1210 | 200 | 320 |
| 137 | 50 | 440 | 440 | 100 | 100 |
| 137.5 | 50 | 450 | 550 | 110 | 140 |
| 180 | 90 | 2790 | 2790 | 170 | 190 |

## Célzott 10% élkiesés · elérhető párok (%)
| Szög | Tiszta 64 | Tiszta 216 | Tiszta 512 | Hibrid 64 | Hibrid 216 | Hibrid 512 |
|---|---:|---:|---:|---:|---:|---:|
| v2 FCC | 100.00 | 100.00 | 100.00 | — | — | — |
| 0 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 |
| 10 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 |
| 30 | 100.00 | 100.00 | 74.13 | 100.00 | 100.00 | 100.00 |
| 45 | 100.00 | 72.99 | 100.00 | 100.00 | 100.00 | 100.00 |
| 60 | 100.00 | 65.68 | 16.65 | 100.00 | 100.00 | 17.03 |
| 90 | 82.74 | 24.03 | 24.85 | 100.00 | 25.58 | 24.85 |
| 120 | 100.00 | 33.02 | 33.46 | 100.00 | 33.02 | 33.46 |
| 137 | 77.78 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 |
| 137.5 | 77.78 | 89.46 | 100.00 | 100.00 | 100.00 | 100.00 |
| 180 | 49.21 | 50.39 | 49.90 | 49.21 | 50.39 | 49.90 |

## Értékelés

A tiszta, geometriai szomszédokat előnyben részesítő Möbius-modell egyik méreten sem előzi meg az FCC kontrollt átlagos ugrásszámban. A rövid távolságokhoz koncentrált új élek és az ismétlődő irányok szűk keresztmetszetet okozhatnak. A hibrid távoli átkötések azonos élkeretben érdemben javítanak; a 10°-os hibrid 64 node-on kisebb átmérőt ad, de ezt nem sikerül minden méreten megismételni. A 0° degenerált kontrollt külön kezeljük. Nem igazolt általános v2-leváltás vagy éles hálózati késleltetés. A következő kísérlet a kapcsolatonkénti valós költség, több topológiai mag, teljes T05 gyorskapcsolat-vezérlés és S05 foglalás/jóváírás futtatását vizsgálhatja.

Összesen 63 topológia-konfiguráció, 3780 véletlen kiesésminta és 159 csomagfutás. Felkínált csomagok: 1,288,800; kézbesítve: 1,288,184; elérhetetlen: 616. A futások ellenőrzik a csomagmérleget és a node/élkapacitásokat. Az el nem ért csomagok nem szerepelnek a késleltetési percentilisben; a kézbesítési hányad a nyers CSV-ben külön megmarad.

## Fájlok
- [Offline forgatható 3D nézet ZIP](ucsn-mobius-3d.zip?raw=1) — kibontás után a HTML fájlt böngészővel nyisd meg.
- [Topológia eredmények](topology_results.csv), [hibrid topológia](hybrid_topology.csv)
- [Forgalom eredmények](traffic_results.csv), [hibrid forgalom](hybrid_traffic.csv)
- [Szimulátor](simulate.py), [hibrid kísérlet](hybrid.py), [T01 referencia](t01_reference.py), [v2 export](v2_route.json).

Reprodukció: Python 3.12; networkx 3.7, numpy 2.3.5, scipy 1.17.0. Innen futtatva:
```sh
python -m pip install networkx==3.7 numpy==2.3.5 scipy==1.17.0
python simulate.py --workers 4
python hybrid.py
```

Önálló kutatási eredmény: a v2 működő kódja, konszenzusa és gazdasági szabályai változatlanok.
