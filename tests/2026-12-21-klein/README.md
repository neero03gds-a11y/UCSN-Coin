# UCSN · Tömör Klein-palack adaptív térfogati növekedése
2026-12-21 · Külön kutatási modell; a futó v2-t és a blokkkonszenzust nem módosítja.

## Topológiai modell
A tömör Klein-palack a D² × [0,1] hengertérfogat két záródiskjának tükrözéssel történő azonosítása; határfelülete Klein-palack, maga nemorientálható 3-sokaság. Forrás: [Carter, How Surfaces Intersect in Space — A Non-orientable Solid](https://webhomes.maths.ed.ac.uk/~v1ranick/papers/cartert.pdf#page=190), [Solid Klein bottle](https://en.wikipedia.org/wiki/Solid_Klein_bottle). A modell nem állítja, hogy a teljes test önmetszés nélkül beágyazható a hétköznapi háromdimenziós térbe.
A négy keresztmetszeti vertex egy négyzet (topológiai disk), a szomszédos szeletek prizmáit 6 tetraéderre bontjuk; a varratnál u,v koordinátát felcseréljük. A négyzet átlós triangulációját a tükrözés megőrzi. Az ellenőrzés minden natív lapot 1 vagy 2 cellához tartozónak talál, a tetraéderek affin rangja 3. 64 node: 96 tetraéder (128 határlap és 128 belső lap), 216: 324 tetraéder (432+432), 512: 768 tetraéder (1024+1024). A cellák térfogatot reprezentálnak, nem a blokk elődhivatkozásaira vagy kibocsátására vonatkoznak. Egy node egy logikai kommunikációs pont, nem egy blokk.
A modell négy dimenzióban tárolja a geometriai koordinátát (a félfordulással változó keresztirány a 4. koordinátát is használja); az offline nézet ennek vetülete. Az eltérő ciklusok geometriai közelségéből csak a szabály szerint választott élek jönnek létre. A genezis-kör geometriai horgony, nem egy központi peer.

## Növekedés és adaptív választás
64/216/512 node esetén 4/9/16 ciklus, azonos 268/1044/2648 irányítatlan élkerettel. Az eredeti 64-node-os v2 kontroll és a skálázott FCC kontroll, továbbá a korábbi 10° Möbius hibrid a [korábbi próba](../2026-12-21-mobius/README.md) kódján alapul. A Klein-ciklusok a genezis körül növekednek, mindig csak egy új ciklust adunk hozzá; az előző ciklusok élei és koordinátái változatlanok. A geo- és shortcut-keretek a növekedési lépésekre egyenletesen, egészértékű maradékelosztással vannak felosztva. A hibrid verzió pontosan N/4 darab legalább 3 ugrással elválasztott végpontok közötti, előző és új ciklus közti távoli élnek tart fenn helyet azonos teljes élkeretből; egy növekedési lépésen belül a végpontok diszjunktak, a későbbi lépésekben újra használhatók. A geometriai élek kiválasztása legközelebbi 4D párok alapján, fokszámplafonnal történik. Az FCC maximális fokszámát nem lépjük túl. Az egyedi fokszámeloszlás nem kényszerített egyezés.
Az adaptív ciklus előtt a relatív szögjelöltek 10°,30°,45°,60°,90°,120°,137°,137.5°,180°. A már foglalt horgonyszögtől <2,5°-ra eső jelölteket kizárjuk (a fix kontrollok ismételhetnek horgonyt, így pl. a 180°-os fixed kontroll csak két irányban halmoz; ezt nem tekintjük azonos térbeli lefedettségű alternatívának). A választás egy lokális növekedési döntés, nem teljes globális optimalizáció, jövőbeli ciklusok ismerete nélkül. J=átlagos ugrás+0,25·P95 ugrás+0,1·átmérő+0,15·fokszám-szórás. A terhelésérzékeny változat ezen felül 3·csúcs-kihasználtsági becslést ad hozzá, fix független tanítási párok és legrövidebb utak alapján; a 64 node-ig minden rendezett párt, nagyobb gráfokon 8·N véletlen párkísérletet használ, a külön csomagforgalmi magokat nem ismeri. A modell nem a teljes T05 dinamikus gyorsél-vezérlés és nem S05 pénzügyi protokoll.

## Átlagos ugrás / átmérő (minden pár, terhelés nélkül)
| Modell | 64 | 216 | 512 |
|---|---:|---:|---:|
| FCC v2 | 2.476 / 5 | 3.274 / 6 | 3.855 / 7 |
| Möbius hibrid 10° | 2.439 / 4 | 3.299 / 6 | 3.938 / 7 |
| Klein adaptív geometriai | 2.687 / 5 | 3.646 / 7 | 4.668 / 9 |
| Klein adaptív hibrid | 2.429 / 4 | 3.259 / 6 | 3.794 / 7 |
| Klein terhelésérzékeny geometriai | 2.690 / 5 | 3.755 / 7 | 4.843 / 11 |
| Klein terhelésérzékeny hibrid | 2.489 / 5 | 3.200 / 6 | 3.899 / 7 |
| Klein fix 10° | 2.687 / 5 | 4.212 / 10 | 6.179 / 15 |
| Klein fix 45° | 2.761 / 5 | 4.086 / 8 | 5.157 / 10 |
| Klein fix 90° | 2.741 / 5 | 4.146 / 8 | 5.274 / 10 |
| Klein fix 137.5° | 2.681 / 5 | 3.671 / 7 | 4.606 / 9 |
| Klein fix 180° | 2.893 / 6 | 3.920 / 7 | 4.919 / 10 |
| Klein hibrid 10° | 2.429 / 4 | 3.330 / 6 | 4.009 / 7 |
| Klein hibrid 45° | 2.511 / 5 | 3.356 / 6 | 4.024 / 8 |
| Klein hibrid 90° | 2.489 / 4 | 3.332 / 7 | 3.897 / 7 |
| Klein hibrid 137.5° | 2.516 / 5 | 3.232 / 6 | 3.798 / 7 |
| Klein hibrid 180° | 2.466 / 5 | 3.140 / 5 | 3.730 / 7 |

## Adaptív hibrid relatív szögek

- 64 node · Klein adaptív hibrid: 10°, 10°, 10°
- 64 node · Klein terhelésérzékeny hibrid: 10°, 137°, 10°
- 216 node · Klein adaptív hibrid: 180°, 45°, 137.5°, 137°, 90°, 60°, 60°, 180°
- 216 node · Klein terhelésérzékeny hibrid: 10°, 10°, 180°, 90°, 45°, 30°, 10°, 137°
- 512 node · Klein adaptív hibrid: 10°, 10°, 180°, 120°, 10°, 45°, 137°, 90°, 45°, 60°, 10°, 10°, 180°, 137.5°, 10°
- 512 node · Klein terhelésérzékeny hibrid: 10°, 120°, 45°, 120°, 137°, 10°, 10°, 45°, 120°, 137°, 90°, 10°, 30°, 137°, 90°

## Forgalom · 64 node, P95 ms
A három futás (701,702,703) P95 értékeinek mediánja, az eredeti csomagmodell 64 csomag/időrés, 150 időrés, 10 ms logikai tick, irányonként 2 csomag/él, 4 adás és 4 vétel/node/tick, három tick távoli megfigyelési késés. Az élkiesés a futás előtt véletlenszerű 10%-os eltávolítás. Ez modellidő, nem valós foglalás vagy végleges fizetés.
| Modell | Normál | Élvesztés |
|---|---:|---:|
| FCC v2 | 100 | 120 |
| Möbius hibrid 10° | 90 | 100 |
| Klein adaptív geometriai | 460 | 600 |
| Klein adaptív hibrid | 130 | 160 |
| Klein terhelésérzékeny geometriai | 700 | 880 |
| Klein terhelésérzékeny hibrid | 140 | 160 |
| Klein fix 10° | 460 | 600 |
| Klein fix 45° | 1060 | 1290 |
| Klein fix 90° | 920 | 1100 |
| Klein fix 137.5° | 790 | 850 |
| Klein fix 180° | 1190 | 1200 |
| Klein hibrid 10° | 130 | 160 |
| Klein hibrid 45° | 150 | 260 |
| Klein hibrid 90° | 150 | 180 |
| Klein hibrid 137.5° | 180 | 260 |
| Klein hibrid 180° | 120 | 150 |

## 216 node · egy független, 704 magos érzékenységi próba
| Modell | P95 54/tick | P95 216/tick | Átlag 216/tick |
|---|---:|---:|---:|
| FCC v2 | 50 | 370 | 148.1 |
| Möbius hibrid 10° | 50 | 390 | 159.6 |
| Klein adaptív hibrid | 50 | 480 | 191.4 |
| Klein terhelésérzékeny hibrid | 50 | 380 | 143.7 |

## Célzott élkiesés: a legnagyobb közvetítői centralitású 10% él eltávolítása
| Modell | 64 elérés / max ugrás | 216 elérés / max ugrás | 512 elérés / max ugrás |
|---|---:|---:|---:|
| FCC v2 | 100.0% / 8 | 100.0% / 15 | 100.0% / 21 |
| Möbius hibrid 10° | 100.0% / 5 | 100.0% / 11 | 100.0% / 17 |
| Klein adaptív geometriai | 100.0% / 7 | 100.0% / 10 | 100.0% / 12 |
| Klein adaptív hibrid | 100.0% / 7 | 100.0% / 10 | 100.0% / 12 |
| Klein terhelésérzékeny geometriai | 100.0% / 7 | 100.0% / 9 | 100.0% / 12 |
| Klein terhelésérzékeny hibrid | 100.0% / 8 | 100.0% / 8 | 100.0% / 12 |

## Értékelés
Az útvonal-alapú adaptív hibrid Klein az átlagos legrövidebb ugrásszámban mindhárom vizsgált méreten kismértékben jobb a v2 kontrollnál. Nagy terhelés mellett azonban 64 node-on 130 vs 100 ms P95, 216 node-on egy mintában 480 vs 370 ms. A terhelésbecslésre érzékeny szögválasztás 216 node-on 380 ms P95-re javul, közel v2-höz, de 64 node-on 140 ms, és 512 node-on statikus átlagútban nem jobb a v2-nél. A hibrid szerkezetek emellett a célzott 10% élkiesésben 100% elérhetőséget tartanak és 512 node-on 12 ugrásra korlátozzák a véges legnagyobb távot a v2 21 ugrásával szemben. Ez előzetes topológiai eredmény, egy topológiai maggal; nem bizonyítana éles hálózati gyorsulást. A fix 180°-os kontroll szögismétléssel két horgonyba sűríti a ciklusokat, ezért a jó átlagút nem azonos a változatos térbeli lefedettséggel.
Összesen 48 topológia-konfiguráció, 2880 véletlen kiesésminta (node/él), 104 csomagpróba, 1,083,600 felkínált csomag, 1,083,600 kézbesítve. A 216 node-os forgalmi próba egy mag; 512 node-on topológiai és szakadáspróba, nem terheléses csomagpróba. A célzott törlés minden topológiában a saját kezdeti élrangsort használja. Az eredményeket nem kapcsoltuk be a v2-be.

## Reprodukálhatóság és mellékletek
- [Offline 3D/4D vetület, elforgatható és növekedési csúszkával](ucsn-klein-3d.zip?raw=1). Kibontás után a HTML-t böngészővel nyisd meg.
- [Topológia](topology.csv), [forgalom](traffic.csv), [terhelésérzékeny topológia](load_topology.csv), [terhelésérzékeny forgalom](load_traffic.csv), [216-node-os forgalom](scale_traffic.csv).
- [Szögválasztási napló](angle_decisions.json), [terhelésérzékeny napló](load_angle_decisions.json).
- [Szimulátor](simulate_klein.py), [terhelésérzékeny futás](load_test.py), [nagyobb forgalmi futás](scale_traffic.py). A függőségek a [korábbi próba](../2026-12-21-mobius/README.md) szerint.
```sh
python simulate_klein.py
python load_test.py
python scale_traffic.py
python build_report.py
```
