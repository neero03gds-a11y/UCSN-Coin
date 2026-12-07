# UCSN Coin – Történeti adatokra épülő gazdasági szimulációs kutatási terv

**Azonosító:** SIM-013 · **Verzió:** 0.1 · **Dátum:** 2026-12-07  
**Státusz:** PROPOSED – dokumentált kutatási sorrend; nem futtatott szimuláció, nem INTEGRATED.  
[English](2026-12-07_SIM-013_historical_replay.md) · [M01–M10 v0.1](../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) · [Filozófiai tanulmány](../docs/hu/01_FILOZOFIA.md)

## 1. Kiinduló probléma és módszer

A szintetikus gazdasági pályák előtt a Bitcoin 2009. január 3-i genezisblokkjától egy rögzített, ellenőrizhető záróblokkig terjedő valós történeti adatokat használjuk kontrollként. Először a BTC tényleges működését kell rekonstruálni, ellenőrizni és reprodukálhatóvá tenni; csak ezután illesztjük rá az UCSN M01–M10 gazdasági motorját. Az adatbázis, a BTC kontroll és az UCSN motor egymástól elkülönül. A technológiai protokoll kiválasztása nem előfeltétel. A kutatás a rendeltetésszerű gazdasági működésre összpontosít.

```mermaid
flowchart TD
    A["S01 – BTC történeti adatgyűjtés"] --> B["S02 – Feldolgozás és eseményrekonstrukció"]
    B --> C["S03 – BTC kontroll és validáció"]
    B --> D["S04 – UCSN M01–M10 gazdasági motor"]
    C --> E["S05 – Reprodukálható szimulációs környezet"]
    D --> E
    C -. "Kötelező validációs kapu" .-> D
    E --> F["S06 – Összehasonlító kutatás és kifutás utáni forgatókönyvek"]
    F --> G["S07 – Filozófiai értékelés és matematikai korrekció"]
    G --> H["S08 – Technológiai követelmények és kiválasztás"]
```

## 2. Kutatási lépcsők és elfogadási kapuk

| ID | Feladat | Eredmény, továbblépési feltétel |
|---|---|---|
| S01 | Adatforrások, séma, kapacitás; genezistől záróblokkig archivált BTC | Forrásverzió, láncazonosító, záróblokk magassága/hash-e, ellenőrzőösszegek, lefedettség; megszakítás után folytatható betöltés |
| S02 | Blokkok, tranzakciók, UTXO-k, díjak és időrend feldolgozása; külső piaci és költségadatok elkülönítése | Reprodukálható eseménysor, teljes adategyezés, hiányzó adatok jelölése, cím/szereplő becslések dokumentálása |
| S03 | BTC kontrollrendszer visszajátszása | Kibocsátás, tényleges coinbase, díjak, UTXO-k és készletállapot ellenőrzése független referenciaadatokkal; eltérések feloldása |
| S04 | M01–M10 verziózott, moduláris UCSN motor | Egységtesztek, készletmegmaradás, ciklushatárok, jogosultság, oszthatóság és külön készletek ellenőrzése; nyitott szabályok paraméterezése |
| S05 | Azonos bemenetű BTC/UCSN futtatások | Konfiguráció, adatverzió, kódcommit, seed (ha szükséges), futtatási napló; kényszerített forgalmi és egyenlegalapú futtatás külön jelölve |
| S06 | Gazdasági összehasonlítás, paramétersöprés, normál és teljes készletkifutás | Metrikák, táblázatok, ábrák; eltérő gazdasági pályák, érzékenységvizsgálat és bizonytalanságok |
| S07 | Filozófiai és matematikai értékelés | Eredmények, eltérések, korrekciós javaslatok; csak külön elfogadással válik új konszenzussá |
| S08 | Gazdasági követelményekből technológiai kutatás | Összehasonlított technológiai alternatívák, kompatibilitás és prototípus külön szakaszban |

## 3. Adatforrások és tárolás

Elsődleges javaslat: nem prunolt Bitcoin Core archívum, blokk- és tranzakciószintű adatokkal. A nyers lánc változatlanul megőrzendő; a normalizált események és az egyes modellek eredményei külön tárolandók. A BTC konszenzus szerinti blokk- és tranzakciósorrend elsődleges; az időbélyegek UTC-ben, a ciklushatárok szabálya explicit módon rögzítendő. Újraszerveződés esetén a kiválasztott záróblokkhoz kötött pillanatképet ellenőrizni kell.

| Adat | Követelmény |
|---|---|
| Blokkok | Magasság, hash, előző hash, idő, nehézség, tranzakciós sorrend |
| Tranzakciók | Txid, input outpoint, output index, script/cím (ha képezhető), érték satoshiban, coinbase jelölés, díj |
| Láncállapot | UTXO-k, cím-/scriptalapú egyenlegek és forgalom, kibocsátás, tényleges coinbase-jutalom |
| Gazdasági becslések | Visszajáró, belső mozgatás és szereplőklaszterek elkülönítése, több forgalmi becslés |
| Külső adatok | Árfolyam, hashrate, energiaköltség és létfenntartási referencia; forrás, időbeli lefedettség és hiány jelölése |

A nagy adatarchívum nem kerül Gitbe. A GitHub dokumentációt, kódot, sémát, konfigurációt, ellenőrzőösszegeket, adatjegyzéket, kis tesztmintákat és összesített eredményeket tárol. A nyers láncot, feldolgozott adatokat, checkpointokat és nagy futtatási eredményeket külön helyi vagy objektumtárolóban tartjuk. Javasolt, még nem kiválasztott formátum: eredeti Bitcoin Core blokkok + partícionált Parquet (tömörítve) + DuckDB lekérdezések; a visszajátszáshoz szükséges UTXO- és szereplőállapot külön, tartós kulcs-érték tárolóban. Az archívumhoz mentési és helyreállítási terv szükséges, legalább a nem újra előállítható adatokra és metaadatokra.

2026-12-06-i referencia: 788,22 GB nyers blokklánc indexek nélkül. Tervezési becslés: indexek/láncállapot 50–200 GB; feldolgozott adatok 200–600 GB; kontroll checkpointok 50–150 GB; UCSN futtatások 100–500 GB. Együttesen kb. 1,2–2,3 TB, mentés és további ideiglenes munkaterület nélkül. Javasolt 4 TB használható SSD-tárhely; 2 TB csak korlátozott/optimalizált kezdeti futtatáshoz. A kapacitást mintafeldolgozás és szabad tárhely felmérése alapján kell véglegesíteni. A meglévő Lubuntu gép és a MacBook fejlesztőkörnyezet felhasználása lehetőség, nem meghozott telepítési döntés; a futó kereskedőrendszer erőforrásait nem szabad terhelésvizsgálat nélkül igénybe venni.

Források: [Bitcoin láncméret](https://www.blockchain.com/explorer/charts/blocks-size), [2026-12-06-i érték](https://ycharts.com/indicators/bitcoin_blockchain_size), [Bitcoin Core tárhely és pruning](https://bitcoin.org/en/full-node), [GitHub repository limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) (ellenőrizve: 2026-12-07).

## 4. Matematikai alap és ellenőrző példa

A rögzített M01–M10 v0.1 tanulmány az első futtatások referenciája; az elfogadott elvek nem változnak automatikusan. M01: J=Tr, K=T(1+r)+U (U=0 külön vizsgálati irány). M06: J_n=ΣT_i r_i; a közösségi hányad csak J_n>J_(n−1) esetén aktiválódik, a következő 30 napos ciklus időarányosan újrabányászható készletéből. M08: 210 000 blokkonként W_j>W_(j−1), siker esetén a következő ciklusban a soron következő aktivitási lépcső aktiválódik; az első ciklus referencia, az első lehetséges kibocsátás a harmadik ciklusban. A két időalap elkülönül. M10: B·P_UCSN≥C_H szükséges, de nem elégséges feltétel. A teljes eredeti készlet minden időpontban megmarad az M01–M10 12. fejezetének elkülönített készletállapotai szerint; az újrabányászás nem új kibocsátás.

Egyszerű teszt (nem történeti eredmény): 30 napos forgalom 1 000 000 egység, r=0,5%, előző jutalék 4 000, új jutalék 5 000; teljes újrabányászás esetén a következő ciklus A modellje 2 500/2 500, B modellje 1 650/3 350 bányászati/közösségi egység. Ha az előző jutalék legalább 5 000, a teljes 5 000 a bányászoké. A teszt ellenőrzi a késleltetést és a szigorú növekedési feltételt.

## 5. Alternatívák, mérőszámok és korlátok

A BTC kontroll nem azonos a BTC árfolyamának vagy felhasználói viselkedésének UCSN-előrejelzésével. Elsőként összesített, változatlan exogén forgalmi pályán mérhető a három gazdasági motor mechanikus hatása (M06–M10 és M01). Az egyenlegszintű visszajátszás csak explicit cím-/szereplőleképezéssel, visszajáró-kezeléssel, forgalom-normalizálással és fedezethiány esetére rögzített szabállyal indulhat; negatív egyenleg vagy rejtett pénzteremtés nem megengedett. A díjválasztás, az UCSN miatti magatartásváltozás, a közösségi létfenntartási adatközlés és az adományok célja nem figyelhető meg közvetlenül a BTC láncából; csak jelölt forgatókönyvként vagy külső forrás alapján modellezhető. A BTC cím nem azonos személy vagy tárca; több becslési eljárás és nyers forgalmi felső korlát összevetendő. A BTC árfolyam és bányászati költség csak referencia/forgatókönyv, nem UCSN-ár vagy költség előrejelzése. A készletkifutás utáni időszak nem történeti adat, hanem explicit extrapoláció.

Vizsgálandó változatok: 70–30 és 80–20 készletarány; 1,33-as aktivitási szorzó és lépcsőszám; 0,25%/0,5% és dinamikus kulcs (képlet még nyitott); 50–50 és 33–67 megújuló elosztás; külön üzemeltetési díj és U=0; eltérő jogosultsági és kedvezményes részarányok. Mérendő: normalizált forgalom, pénzforgási sebesség, kibocsátás és készletállapot, 30 napos és blokkszám-alapú aktiválások, bányászati bevétel és fedezeti arány, egyéni és teljes közösségi jövedelem, cím-/becsült szereplői koncentráció, vásárlóerő forgatókönyvek, újra nem teljesülő tranzakciók. Az ágensalapú mesterséges gazdaság második kutatási irány, a BTC-alapú kontroll után.

## 6. Összefésülés az első filozófiai tanulmánnyal

| Fejezet | Művelet | Vizsgálat |
|---|---|---|
| 1–3, 11, 25–27 | Megőrzés | Szuverenitás, tulajdonosi szabadság; nincs kényszerített költés vagy vagyonelvonás |
| 4–7, 24, 28–30 | Kiegészítés | Nyilvános források, ellenőrizhető és reprodukálható kutatás; gazdasági eredmény nem bizonyítja önmagában a decentralizációt |
| 8–10, 12–14, 18 | Kiegészítés | Készletmegmaradás, jutalékkörforgás és fenntartási fedezet mérése |
| 13, 15–17, 23, 32, 34 | Kiegészítés | Önkéntes díjválasztás, egyenlő jogosulti részesedés, kollektív aktiválás, egyéni és közös érdek |
| 19–22, 31, 33, 35–36 | Egyeztetendő | Közvetlen segélyezés és hitelesítés külön jelölt forgatókönyvekben; BTC nem igazolja a résztvevők identitását vagy adománycélt |

## 7. Döntések és nyitott kérdések

Dokumentált sorrend: történeti adatgyűjtés → feldolgozás → validált BTC kontroll → UCSN motor → közös futtatási környezet → összehasonlítás → filozófiai/matematikai értékelés → technológia. A nyers adat és a repó elkülönítése tervezési alap; a konkrét gép, tároló, formátum és költség nincs véglegesítve. Nyitott: a záróblokk, adatforrások és licencek, tárhely és erőforrások, időbélyeg-szabály, gazdasági tranzakció azonosítása, normalizálás, fedezethiány, hiányzó árak és költségek, nyitott M01–M10 paraméterek. A következő feladat S01 részletes adatgyűjtési terve és kapacitásfelmérése. Adatgyűjtés, telepítés, kódfuttatás és szimulációs eredmény még nincs; a jelen dokumentum nem módosítja a kanonikus filozófiai vagy matematikai szabályokat.
