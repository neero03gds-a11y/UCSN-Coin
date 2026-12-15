# Q17 · Szomszédfigyelés és egyszeri részmunka-lekérés

2026-12-15 · [English](#english) · [Futtató](q17_neighbor_probe.py) · [Adatok magonként](q17_neighbor_probe.json) · [Előző mérés](Q17_TELEMETRY.md) · [H3 passzív szomszédfigyelő](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_neighbor_passive.py)

## Mit futtattunk?

Az eredeti H3 `PassiveMonitorServices` osztály `observe_wire`, `monitor_tick` és `monitor_work` metódusai feldolgozták a modellben célhoz ért csomagokat és a helyi kimenő sort. A monitor saját mintavétele, lejárata és gyanújelzése működött. A kis teszthálózat négy résztvevője a pool, az elsődleges továbbító, a második szomszéd és a lekérdező csomópont. A teszt saját eseményütemezőjében a monitor CPU-feladatai sorrendben, további várakozás nélkül futnak. A teljes integrált M1 fizetési terhelést és az internetes poolkapcsolatot külön kell mérni.

**Mi indít kérést?** A H3 a közvetlen kapcsolat tartós csendjére és a sorban álló kimenő üzenetre együtt jelezhet. A teszt azokat a csomópontokat is figyeli, amelyek már normál üzemben kapnak részmunkát a megfigyelt pooltól. Ezeknél külön gyanújel, ha egy 120 időréses ablakban legfeljebb 5 igazolt minta érkezett. Az ablak véletlen fázisú. A minták itt csak a külső poolhoz tartoznak, így normál üzemben átlagosan 18 várható ablakonként. Új folyamatos jelentési csatornát a kísérlet nem nyit.

**Mi számít válasznak?** A kérés a pool kulcsát, egy kérésazonosítót és a megengedett legkorábbi bányászfeladatot tartalmazza. A második útvonal egy, a kéréskor ismertnél újabb helyi feladathoz tartozó aláírt részmunkát küldhet vissza. A fogadó ellenőrzi a kérésazonosítót, a hosszt, a pool Ed25519-aláírását, a helyi feladatot és az eredeti S04 AuxPoW-ellenőrzővel a szintetikus szülőbizonyítékot. Negatív próbák: régebbi és még nem ismert feladat, másik kérelem, megváltoztatott válasz, másik futás feladata. A könnyített célérték és a determinisztikus feladatsor laboradat. Éles frissességigazoláshoz a kérelem után ténylegesen kiadott és előre nem kiszámítható feladat vagy külön friss kihívás szükséges.

**Idő és forgalom.** Egy célblokköz (T) 240 szimulált időrés. Egy irányú hálózati lépés 4 időrés, a válasz határideje 120. A munka normál esetben átlagosan 36 mintát ad T-nként, Poisson-érkezéssel. A helyi feladat 40 időrésenként frissül, kivéve a befagyasztott kontrollt. A 240 időréses bemelegítést követően az első másfél T alatt indulhat egy kérés, amelyre további fél T áll rendelkezésre. Epizódonként legfeljebb egy kéréssel vizsgáltuk az első gyanút. A három véletlenmag 402, 403 és 404. Minden esetben ugyanazt a 300 véletlen bemenetet használtuk. A késleltetett mintaút az észlelési időtartamon végig elérhetetlen. A rendes alkalmazásüzenetek külön is továbbhaladhatnak.

## Eredmények

| Eset | H3 kapcsolatgyanú | Kérés | Igazolt friss válasz | Határidőig tisztázatlan | Többletbájt / epizód |
|---|---:|---:|---:|---:|---:|
| Normál működés | 0 | 0 | 0 | 0 | 0,0 |
| A pool bányászata teljesen leáll, a továbbítók élnek | 0 | 300 | 0 | 300 | 45,0 |
| Csak az elsődleges út részmunkái késnek | 0 | 300 | 300 | 0 | 568,7 |
| Az elsődleges szomszéd teljes kapcsolata megszakad | 300 | 300 | 300 | 0 | 568,7 |
| Mindkét út részmunkái késnek | 0 | 300 | 0 | 300 | 45,0 |
| A pool saját kapacitásának 10%-ával folytatja | 0 | 300 | 228 | 72 | 443,1 |
| Az első út késik, a második él, a feladat nem frissül | 0 | 300 | 0 | 300 | 45,0 |
| A megfigyelőhöz eleve nem érkeznek részmunkák | 0 | 0 | 0 | 0 | 0,0 |
| Első út késik, második út csak kérésre hoz mintát | 0 | 300 | 300 | 0 | 1137,5 |

Minden darabszám 300 epizódra vonatkozik. A bájtok a kérés és válasz sorosított alkalmazási adatainak összegei az érintett kapcsolatokon. Egy kérés 45 bájt kapcsolatonként. Egy válasz az aláírt részmunkát teljes egészében tartalmazza. Az egylépéses próba meglévő részmunka-forgalmat feltételez a pool és a második szomszéd között. Az igény szerinti kétlépéses változatban a második szomszéd csak akkor kér a pooltól, ha az első csomópont megkeresi. Az alapforgalom, a hálózati csomagfejlécek, az útvonalkeresés és a hardveres ellenőrzés ideje nincs a többletbájtokban. A költségek a rögzített, rövid labor AuxPoW-kódoláshoz tartoznak.

A részmunkák egyoldalú késésénél a jelzés mediánja 149 időrés volt a változástól. Ettől a kéréstől számítva a már mintákat kapó második szomszéd medián 33, az igény szerint a poolhoz forduló szomszéd 33 időrés múlva adott igazolt választ. A teljes elsődleges kapcsolat megszakadásánál 205 esetben a H3 kapcsolatgyanú indította az ellenőrzést és 95 esetben a ritkuló munka. A változatlan H3 szomszédkezelés 14 egységtesztje átment.

A teljes poolleállás és a mindkét útvonalat érintő részmunkakésés azonos eredményt adott a kérdezőnél. Amíg a pool a szokásos kapacitása tizedével tovább dolgozott, képes volt érvényes friss részmunkát adni. Ez az eredmény a működést mutatja, a névleges kapacitás rendelkezésre állását nem igazolja. Az új bányászfeladat elmaradása külön oka lehet a bizonytalan eredménynek. Ha a megfigyelő eleve semmilyen részmunkát nem szokott látni és a kapcsolat egyébként él, nincs miből ilyen kérést indítania.

**Következtetés.** A gyanúra indított egyszeri lekérés egy használható második útvonalon pozitívan ellenőrizheti, hogy a pool még dolgozik. Az időtúllépés eredménye „nem ellenőrizhető”. A vizsgált lekéréshez nincs szükség a genezis-rendszercím megírására vagy új blokkra. Nem vezet be nehézségállítást. A második útvonal függetlenségét és a feladatfrissítés elérhetőségét a valós hálózati próbában külön kell megmérni.

<a id="english"></a>

## English and reproduction

Run `python -B experiments/mining/q17_neighbor_probe.py` from the repository with Python 3.12, NetworkX and cryptography installed (tested with 3.12.16, 3.4.2 and 50.0.0). The runner uses the repository H3 passive neighbor monitor and S04 AuxPoW verifier in a four-node event harness. It tries a single alternate-path request per suspicion episode and compares nine paired cases over 300 generated traces. No new continuous status channel is enabled. The additional sparse-work trigger applies only when the observer has already seen pool samples. Traditional application traffic can keep the native neighbor monitor live after mining stops.

An accepted reply must match the pending request and demonstrate that the expected pool signed valid work for a locally known job newer than the one at request time. Candidate issuance, routing, latency and the easy share target are fixtures. The result cannot establish an external pool's capacity from one share. Silence, common-path delays and a frozen job are inconclusive. The extra bytes count actual encoded payload at each hop and exclude headers and ambient traffic. The secondary relay is tested both with ambient samples and with samples fetched only in response to a request. No live pool, full M1 workload or consensus change is involved.
