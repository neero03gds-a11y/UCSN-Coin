# Q17 · Egyidejű poolgyanú a v2-ben

2026-12-16 · [English](#english) · [CPU-döntés és előzmény](Q17_CPU.md) · [Többpoolos mérőprogram](q17_multipool.py) · [Kérésenkénti adatok](q17_multipool.json) · [L2 könyvelési próba](q17_payment_timing.py) · [Jóváírási idők](q17_payment_timing.json)

**Kutatási beállítás.** A projektgazda a 6,25%-os kölcsönözhető Q17 CPU-keretet választotta a v2 további próbáihoz. Csomópontonként nyolc natív időrésenként egy fél időrésnyi CPU-feladat jut a teljes Q17 osztálynak, amikor mindkét sorban van munka. A poolok ugyanazon a kereten osztoznak. Egyoldalú terhelés esetén a szabad idő kölcsönözhető.

**Bemenetek.** A korábbi 12 észlelés mellé 12 új próba került. Magok: 402–404 és 405–407, magonként négy ismétlés. A közös időpontot az első poolhoz tartozó H3-észlelés adja; a további gyanúkat szándékosan pontosan ekkor indítjuk. A különböző poolok saját Ed25519-kulcsot, kérésazonosítót és egymástól független, aláírt AuxPoW-részmunka-idősort kaptak. A normál mintázás poolonként átlagosan 36 részmunkát kínál 240 időrés alatt. A kulcsot és a feladatot a fogadó is ellenőrzi. Az első pool, a sorba állítás sorrendje és az előzőleg már bevont poolok mintái a növekvő terhelési lépcsőkön azonosak. A három bejegyzett v2 végpont a kérdező, az alternatív szomszéd és a közös poololdali átjáró. Minden pool elérhető a másik útvonalon. Új csomópontot vagy rendszerélt a mérés nem ad hozzá. Az eredmény erre a közös útvonalra és mintázási sebességre vonatkozik.

**A háttér változatlan.** Minden epizódban 85 utalásbeadás, 255 címzettoldali kézbesítés, 296 L2 rendszerüzenet és 15 teljes blokkterjesztés szerepel. Az összehasonlítás alapja minden esetben ugyanaz a futás nulla poolgyanúval, normál v2 útvonallal és azonos CPU-ütemezővel. A 6,25%-os keret ilyenkor teljesen kölcsönözhető. Így a késésváltozások nevezője eltér a korábbi FIFO-kontrollos CPU-tanulmányétól. Egyetlen poolra mind a 12 korábbi esetben egyezett az összes Q17 szakasz ideje, az állapot, a CPU-feladatszám, a gyanú időpontja és a sorok kiürülési ideje az archivált eredménnyel.

## A 120 időréses határ

| Poolok | Minden válasz időben (epizód) | Időben lévő egyedi válasz | Legkésőbbi válasz | Utalás beadásának többlete | L2 üzenet többlete |
|---:|---:|---:|---:|---:|---:|
| 0 | kontroll | – | – | +0,00 | +0,00 |
| 1 | 24/24 | 24/24 | 104 | +2,35 | +1,68 |
| 2 | 13/24 | 37/48 | 126 | +4,48 | +3,13 |
| 3 | 0/24 | 24/72 | 165 | +6,26 | +4,35 |
| 4 | 0/24 | 20/96 | 204 | +7,51 | +5,35 |
| 5 | 0/24 | 0/120 | 248 | +7,71 | +5,48 |
| 6 | 0/24 | 0/144 | 263 | +7,98 | +5,71 |

Egy sikeres epizódhoz **minden** megkérdezett pooltól igazolt válasznak kell beérkeznie a közös indítástól számított 120. időrés végéig. Az egyedi időben/összes arány ettől külön mérőszám. A legkésőbbi érkezés a késői érvényes válaszokat tartalmazza; a válasz nélkül lejárt kérésnek nincs érkezési ideje. Az utalás oszlopa azt méri, mikor kapta meg a kérelmet mindhárom címzett. Az L2 oszlopa az egyes egyeztető üzenetek kézbesítését méri. Mindkét érték a nulla gyanús kontrollhoz mért párosított átlagos többlet időrésben. A JSON külön tartalmazza mind a 255 egyedi kézbesítés, a 85 teljes beadás, a 296 L2 üzenet és a 15 blokk adataiból számolt átlagot, mediánt, p95-öt és maximumot.

**Kapacitáshatár.** Egy pool minden esetben belefért. Két poolnál a korábbi 12 bemenetből 5, a további 12-ből 8 esetben fért bele mindkét válasz. A 48 kérés közül 11 késői választ kaptunk, a leglassabbat a 126. időrésben. Három poolnál már egyik futásban sem teljesült az összes határidő. A késői és megválaszolatlan kérésből nem következik poolleállás.

## Végigkönyvelt tesztutalás

A kiegészítő próba ugyanahhoz a háttérhez egy új utalást ad a gyanúk időpontjában. A saját hold–debit–credit egyeztetésének forgalma hozzáadódik a háttér 296 L2 üzenetéhez. Ez külön mérés, nem része a kapacitáshatár táblázatának. A valódi laborprotokoll sorrendet hitelesít, foglal, terhel és jóváír. A mérés az utalás indításától a három replika egyező könyvelésének és a jóváírás bizonyítékának ellenőrzéséig tart. Az átutalt összeg 100 000 atom, a küldő díja 500 atom. A fogadó ugyanazt az összeget kapja minden futásban. A labor szakaszhatárain a protokoll megvárja a hálózati sorok kiürülését. Ezt a teljesítési időt nem lehet a keretenkénti kézbesítési késések összeadásával megkapni.

| Poolok | Utalások | Átlagos teljesítési idő | Átlagos eltérés a kontrolltól | Legnagyobb egyedi többlet |
|---:|---:|---:|---:|---:|
| 0 | 24/24 | 665,25 | 0 | 0 |
| 1 | 24/24 | 665,042 | -0,208 | 0 |
| 2 | 24/24 | 665,042 | -0,208 | 1 |
| 3 | 24/24 | 665,167 | -0,083 | 0 |

Mind a 96 többletutalás teljesült. A teljesítési idő mediánja minden lépcsőben 665 időrés volt. A párosított medián többlet mindegyiknél nulla; a legnagyobb többlet egy időrés volt két poolnál.

A hálózati és CPU-idők szimulációs időrések. A tartósan ismétlődő kérések, a külön átjárókra osztott poolok, a valós poolteljesítmények és a hardveres feldolgozás eltérő eredményt adhatnak.

```bash
python -B ucsn.py q17_pools > pools.json
python -B ucsn.py q17_payment > payment.json
python -B -m unittest discover -s experiments/mining -p 'test_q17*.py'
```

<a id="english"></a>

## English

The selected v2 Q17 reservation is 6.25% per node, shared by every pending pool check. With 85 background transfer submissions, 296 payment-protocol messages and 15 complete multicasts, we tested zero through six simultaneous probes across 24 paired traces. Each synthetic pool uses a distinct signing key, request ID and work stream. They share the original observer, alternate neighbor and pool-side gateway. All 24 single-pool replies arrived within 120 slots (maximum 104). Only 13 of 24 two-pool bursts completed both replies in time, maximum arrival 126. From three through six pools, no burst met every deadline. This is an observed bound for the tested topology and workload. Table columns show individual and burst outcomes, last arrival and paired mean changes in full transfer-ingress and L2-message delivery relative to the zero-probe control. The supplementary test measures an additional live certified L2 payment, including actual settlement on the three lab replicas under the same background load.
