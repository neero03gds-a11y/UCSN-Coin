# Gazdasági modell

> **Dokumentációs aktualitás – 2026-12-14.** Az alábbi eredeti szöveg történeti koncepció; a későbbi elfogadott döntések és az igazolt megvalósítások nem olvashatók ki kizárólag ebből. Lásd: [Aktuális forrástérkép](09_AKTUALIS_FORRASOK.md). Az eltérések jelölése nem új gazdasági vagy technológiai döntés.

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Pénzkibocsátás, használati jutalék, pufferelés, visszaosztás és mérföldkövek.

[Angol változat](../en/02_ECONOMIC_MODEL.md)

## Elfogadott alapelvek – 2026. december 4.

A készlet véges; a kollektív gazdasági és közösségi teljesítmény szabályozott többletkibocsátást tehet lehetővé, a teljes készlet felső határának növelése nélkül. A bányászok és a jogosult hálózati résztvevők kollektíven részesülhetnek a többletből. Nem szükséges előre kibocsátott, zárolt tartaléktárca.

A normál kibocsátás felezéssel csökken. A kollektív kibocsátás külön szabályozott görbéje a tartós használatot ösztönzi; a pontos készletarány, görbe és végállapot még nyitott.

## Két független díj

- Tranzakciós díj: a blokktermelés és hálózatfenntartás ellenértéke; a bányászati korszakban a bányászok, az esetleges konszenzusváltás után a hitelesítők szolgálatát finanszírozza.
- Rendszerhasználati jutalék: a közösségi puffer forrása. A puffer teljes egészében, egyenlő jogosultsági feltételekkel, díjmentesen kerül visszaosztásra. A kiosztást a felhalmozott érték küszöbe váltja ki, nem naptári dátum. Fenntartási díjat a pufferből nem vonunk le.

A protokoll nem minősíti a szabályos forgalom mögötti szándékokat. A mesterséges forgalom is jutalékot termel; hatását a matematikai modellben terhelési és gazdasági forgatókönyvként vizsgáljuk. Az érvénytelen tranzakciók elutasítása ettől független.

## Matematikai kutatási modell (nem végleges)

J = r × F, ahol F a jutalékköteles forgalom, r a jutalékráta; a 0,25% vizsgált érték. A kumulált jutalék a puffer egyenlegétől független mérőszám lehet. A normál és kollektív kibocsátás összege nem haladhatja meg a készletet. Vizsgálandó a 30 milliós egységes készlet és legfeljebb 9 milliós előrehozás, illetve a külön normalizált 70/30 és 80/20 kibocsátási görbe. A 42 milliós példa gondolatkísérlet, nem döntés. A kumulatív mérföldkő-teljesítés továbbvihető; a fel nem használt kibocsátási lehetőség kezelése és a két görbe lezárása még nyitott.

Fenntartási bevétel = tranzakciószám × átlagos tranzakciós díj. A tényleges fedezetet a hitelesítői infrastruktúra költségével, a Coin értékével és a biztonsági követelményekkel kell összevetni. A fedezet nem igazolt.


## Aktualitási és eltérési megjegyzések – 2026-12-14

- A „Két független díj” és a teljes közösségi puffer történeti modell: M01/G14 díjválasztás mindenkinek, M06/M10 megújuló készlet és egyetlen jutalék mint kutatási irány; 50/50 és 33/67 összehasonlítandó. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- A puszta értékküszöböt G09 módosította; M06 három elszámolási módja és december 9-i tartozásalapú, részleges, időablakos kiosztás PROPOSED. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md).
- M07–M09: 210 000 blokkos kiinduló ciklus, 1,33 aktivitási szorzó, eltolás összevonás nélkül, normál készlet kifutása utáni speciális szabályok. M06 ettől elkülönített 30 napos ciklus. [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
- M05: nincs tárcaplafon/minimum; 30 nap inaktivitás. M02/M03 gördülő referencia és forgalomarányos kizárás. [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
