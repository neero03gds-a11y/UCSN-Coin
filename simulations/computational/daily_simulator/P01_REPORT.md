# SIM-013 P01 · Tárcapopuláció és terhelési próba

Az opcionális `actors.calibrate_activity` beállítás a napi célpopulációt az egyenleggel rendelkező BTC-címek számából és a konfigurált kapacitásból számítja. Az aktív cél a napi aktív címek arányának transzformációja a reprezentatív populációra. Pozitív forgalomhoz legalább két résztvevő kell, így ennek a kényszernek a hatása külön látszik az aktív cél és a ténylegesen kiválasztott résztvevők oszlopában. A maggal determinisztikus napi rotáció kizárólag a keresletben való részvételt modellezi. Az M05 jogosultságát továbbra is az adott tárca tényleges, sikeres tulajdonosi aktivitása és kizárása határozza meg.

A tárcák egyenlő képviseleti súlyúak. A napi implicit címsúly a megfigyelt egyenleges címszám osztva a modellezett populációval, amelyet az export rögzít. Ez értelmezési mutató. Az egyenleget, a jutalékot és a közösségi követelést sosem szorozzuk vele. A célpopuláció csökkenése megtartja az állapotot és a korábbi tárcákat. A napi export megkülönbözteti az új, a megmaradt, a visszatérő, a kilépő és az aktuálisan inaktív résztvevőket. A visszatérő mutató korábban létrehozott és az előző napi résztvevők közé nem tartozó tárcát jelent.

A 2026.05.17–23. közötti hét nap megfigyelt BTC-bemenetével négy elkülönített, nulla kezdőegyenlegű kísérlet futott. A blokk- és készlettörténet a próba elején szintetikus. Minden esetben ugyanaz volt az összkereslet, mag, szabályrendszer és napi 24 reprezentatív igénykorlát. Egyetlen alacsony prioritású Windows folyamat dolgozott, a napok között beiktatott várakozással.

| Kapacitás | Tényleges tárcák | Utolsó napi résztvevők | CPU (s) | Falióra (s) | Python csúcs (bájt) |
|---:|---:|---:|---:|---:|---:|
| 16 | 16 | 2 | 0,094 | 0,971 | 193 768 |
| 64 | 64 | 2 | 0,141 | 1,019 | 213 797 |
| 256 | 256 | 3 | 0,328 | 1,223 | 593 337 |
| 1024 | 1024 | 10 | 1,062 | 2,165 | 2 105 487 |

A 16-os futás a kért érték 8,12%-át teljesítette, a három nagyobb konfigurációban nulla teljesült. A Gini-mutató az utolsó napon közel 0,054, 0,125, 0,257 és 0,508 volt. A rövid, hidegindítású kísérletben a nagyobb populáció eredményei nem mutattak gazdasági konvergenciát. Ez a próba az egyenleg kezdeti megoszlására és a résztvevőválasztásra érzékeny. A teljes idővonal lefutási ideje és a hosszú távú konvergencia nem állapítható meg ebből.

25 teszt sikerült, köztük a determinisztikus kiválasztás, az aktív cél, a populációcsökkenés, a megtartott készlet és a visszatérés próbája. A következő méréshez fokozatos történeti bemelegítés és több mag szükséges.
