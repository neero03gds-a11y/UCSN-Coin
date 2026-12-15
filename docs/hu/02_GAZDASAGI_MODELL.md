# Gazdasági modell

[8 tizedesjegy](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference)

**2026-12-15 · [A jutalék és az aktivitási kibocsátás szétválasztása](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)**

A jutalék a normál és az aktivitási keret együttes kifutásáig teljes egészében a jogosult felhasználóké. A kifutás után 33% a bányászoké és 67% a jogosultaké. Az aktivitási kibocsátás az első lépcsőtől 33/67 arányú. A 10%-os feltétel és az eltolás csak az aktivitási lépcsőkre vonatkozik.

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

- Az M06 újrabányászás utáni jogosultságát a december 15-i pontosítás rögzíti.
- A puszta értékküszöböt G09 módosította; M06 három elszámolási módja és december 9-i tartozásalapú, részleges, időablakos kiosztás PROPOSED. [Gazdasági konszenzusok](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md), [SIM-013](../../simulations/2026-12-08_SIM-013_master_simulation_requirements.md).
- Az M08 kiinduló ciklusa 210 000 blokk, szorzója 1,33. Az M06 saját 30 napos ciklust használ.
- M05: nincs tárcaplafon/minimum; 30 nap inaktivitás. M02/M03 gördülő referencia és forgalomarányos kizárás. [M01–M10](../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md).
