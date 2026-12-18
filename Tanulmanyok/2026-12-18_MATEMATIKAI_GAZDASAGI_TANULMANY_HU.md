# Matematikai és gazdasági koncepciótanulmány

United Civilization of Sovereign Nations

2026. december 18. • Magyar változat • Jóváhagyott állapotjelentés

## A tanulmány érvényessége és célja

Jelen tanulmány az UCSN-Coin fejlesztésének a keltezéséig meghozott, dokumentált és továbbra is érvényes döntései, kutatási eredményei és dokumentált fejlesztési eredményei alapján készült. Nem végleges rendszerspecifikáció. A nyitott kérdések nyitva maradnak; az elfogadott elvek, a kutatási paraméterek, a megvalósított funkciók és a teszteredmények nem azonos státuszúak. A cél olyan decentralizált gazdasági körforgás kialakítása, amelyben a tulajdonosi szabadság mellett a közösségi értékteremtés és a hálózat fenntartása is érvényesülhet. A fenntarthatóság még nem igazolt.

## M01 – Tranzakciók és jutalékelszámolás

A normál, kedvezményes és önkéntesen emelt közösségi jutalék közötti választás tranzakciónként történhet. A kedvezményes kulcs időarányos jogosultsági kizárással jár, a többlethozzájárulás nem keletkeztet többletjogot. A 0,50% és 0,25% kutatási kiindulóérték, nem végleges éles paraméter. A normál fizetésben a küldő viseli a jutalékot és az esetleges külön üzemeltetési díjat; a fogadó a neki szánt összeget kapja.

**J = T × r; K = T + J + U**

T a küldött összeg, r a jutalékkulcs, J a közösségi jutalék, U az esetleges külön üzemeltetési díj, K a teljes terhelés. Például 10 000 UCSN és 0,50% esetén J = 50 UCSN, K = 10 050 + U. Kedvezményes 0,25%-nál J = 25 UCSN.

A december 17-i részleges ECO-R004 döntés szerint a közösen vállalt jutalék rögzített 50/50 arányú, mindkét fél előzetes jóváhagyásával. A fogadó része levonható a beérkező összegből. A bruttó/nettó ajánlat jelentése, a díjkulcs, az U viselője, a páratlan atom maradéka, a jogosultsági következmények és a hálózati integráció nyitottak. A közösségből önként kilépett tárca közösségi jutaléka nulla; az esetleges üzemeltetési díj megmarad.

## M02 – Gördülő referenciaforgalom

A kedvezményes utalás következménye a szereplő saját forgalmához igazodik. Az első jóváírástól számított tényleges referenciaidőszak legalább egy, legfeljebb 365 nap; ezt követően gördülő ablak működik. A beérkező gazdasági forgalom elsődleges, hiányában a kimenő forgalom számít, az aktuális utalással együtt. A kettő nem adódik össze. Ha mindkettő kifut, az első új gazdasági tranzakció új időszakot indít.

**F = F_be, ha F_be > 0; egyébként F = F_ki**

A gazdasági jóváírások, adományok, normál bányászati jutalmak és fenntartási munkajövedelmek a beérkező referencia részei; a közösségi visszaosztás és a közösségi aktivitási jutalom nem. A kimenő forgalom a címzettnek szánt összegekből áll, díjak nélkül. A megújuló jutalék bányászati részének besorolása külön megerősítendő.

## M03 – Időarányos jogosultsági kizárás

A kedvezményesen utalt Tₖ összeg, az F referenciaforgalom és az N referenciaidőszak alapján a kizárás napokban:

**D = Tₖ × N / F**

100 000 UCSN referenciaforgalom, 365 nap és 10 000 UCSN kedvezményes utalás esetén D = 36,5 nap. Újabb kedvezményes utalásnál a fennmaradó kizáráshoz hozzáadódik az új idő. A már megszerzett részesedés nem vonható vissza, a tulajdonosi rendelkezés sértetlen. Az időfelbontás technikai részlete nyitott.

## M04 – Közösségi létfenntartási index

Az index egy ember egynapi alapvető élelmezésének UCSN-ben kifejezett költségét vizsgálja. A dokumentált modell szerint önkéntes, díjmentes, ciklusonként egy adatközlés történhet, egyenlő súllyal. A medián körüli ±50%-os tartományba eső adatok átlaga adja a következő referenciaértéket.

**M = medián(X); X′ = {x : 0,5M ≤ x ≤ 1,5M}; L = átlag(X′)**

A korábbi tanulmány példájában 82 adat mediánja 9 UCSN; 73 adat marad a 4,5–13,5 tartományban, átlaguk 645/73 ≈ 8,8356 UCSN. Új adat hiányában az utolsó érvényes referencia marad; induláskor nincs mesterséges érték. Az index nem jogosultsági küszöb vagy garantált juttatás. Az üres szűrt halmaz kezelése nyitott.

## M05 – Aktivitásalapú jogosultság

Az érvényes dokumentált modellben nincs minimális egyenlegfeltétel. A 30 napos tulajdonosi inaktivitás a közösségi jogosultságot szünetelteti, nem a vagyont. Új tulajdonosi aktivitás helyreállítja a jogosultságot, ha nincs fennmaradó kizárás. Automatikus közösségi jóváírás önmagában nem tulajdonosi aktivitás. Az önkéntes közösségi részvétel megszüntetése külön állapot.

**E = 1, ha aktív részvétel, a < 30 nap és d = 0; egyébként E = 0**

a az utolsó tulajdonosi aktivitás óta eltelt idő, d a fennmaradó kizárás. Az aktivitási események pontos definíciója és az induló állapot még konkretizálandó.

## M06 – Megújuló bányászható jutalékkészlet

A már kibocsátott UCSN-ben beszedett jutalék 30 napos hálózati ciklusban gyűlik, majd a következő 30 nap során időarányosan válik újrabányászhatóvá. Ez nem új pénzkibocsátás. A felszabadítás időalapú, tényleges felhasználása érvényes blokkhoz kötött. Blokktermelési szünetben a már felszabadítható érték felhalmozódik.

**Jₙ = Σ Jᵢ; Fₙ(t) = Jₙ × t / 30 nap**

A december 15-i döntés szerint a normál és aktivitási készlet együttes kifutásáig a jutalék 100%-a a jogosult felhasználóké. A kifutás után 33% a bányászoké, 67% a jogosultaké. A jutalék visszaosztásának nincs 10%-os növekedési feltétele. A prototípus a beszedéskori állapot alapján különíti el a rendeltetést.

**B = ⌊0,33 × J_szezon_után⌋; C = J − B**

A képlet egész atomokban értendő. Például 4400 UCSN beszedett jutalékból 2100 UCSN szezon utáni rész esetén 693 UCSN a bányászati, 3707 UCSN a közösségi hányad. A közösségi hányad díjmentes, egyenlő és időarányos. Az elfogadott alapmodell a tárcalétrehozástól számított eltolt 30 napos esedékesség és az arányos oszthatóság. A közvetlen blokkonkénti jóváírás, a kumulatív elszámolás és a tartozásalapú részleges, sorrendi, időablakos kifizetés dokumentált kutatási alternatívák, nem végleges szabályok. A maradvány és a jogosult nélküli időszak pontos elszámolása nyitott.

## M07 – Normál bányászati kibocsátás

A normál kibocsátás véges, felezési mechanizmusú. A megújuló jutalékkészletre nem vonatkozik felezés. A történeti BTC-referencia 30 millió UCSN teljes készletből 21 millió normál és 9 millió aktivitási keretet, 210 000 blokkos ciklust használ. A DAG kutatási referencia 180 milliárd UCSN, 126 milliárd normál és 54 milliárd aktivitási keret, 1 260 000 000 blokkos ciklus. Ezek nem végleges éles készletparaméterek.

**Rₖ = R₀ / 2ᵏ**

Mindkét referencia kezdeti jutalma 50 UCSN. A nyolc tizedesjegy elfogadott: 1 UCSN = 100 000 000 atom. A DAG-referencia 18 × 10¹⁸ atom, amely meghaladja az előjeles 64 bites tartományt. A dokumentált pontossági próba a 126 milliárdos normál keretet pontosan elérte, de az utolsó ciklus maradványelosztása átmeneti jutalomemelkedést okozott; a monoton csökkenés megoldása nyitott.

## M08 – Kollektív aktivitási kibocsátás

Az aktivitási készlet külön véges keret. Az első lépcső azonnal indul, nulla aktivitás mellett is; a felhasználói első lépcső minden létező tárcára vonatkozó külön indulási szabályt követ. A későbbi lépcsők feltétele az előző azonos hosszúságú blokkszámciklus jutalékának legalább 10%-os meghaladása. A második ciklus végén lehet először új lépcsőt aktiválni. Sikertelenség esetén a hátralévő sorozat eltolódik, dupla aktiválás nélkül.

**Jₖ ≥ 1,10 × Jₖ₋₁**

A nulla bázis után a prototípus pozitív jutalékot követel. Az aktivitási kibocsátás az első lépcsőtől 33% bányászati és 67% közösségi hányadú. A dokumentált 1,33-as növekedési szorzó kutatási kiindulóérték; a lépcsők száma, normalizálása és végső készletarány nyitott.

**Aₖ₊₁ = 1,33 × Aₖ (kutatási alap)**

## M09 – Kibocsátási ciklusátmenetek

A normál felezési ciklus, az aktivitási lépcsők blokkszámciklusa, a hálózati 30 napos jutalékgyűjtés és az egyéni 30 napos esedékesség külön mechanizmus. A bányászszezon csak mindkét eredeti keret kifutásakor ér véget. A blokktermelés ezután is folytatódik. A prototípus az utolsó kibocsátó blokk tranzakcióit még a szezonhoz sorolja. A normál készlet kifutása önmagában nem oldja fel az aktivitási feltételt.

## M10 – Gazdasági önfenntartás

A cél a tényleges gazdasági forgalomból származó fenntartási bevétel és közösségi részesedés egyensúlya. A december 15-i elfogadott kutatási feladat szerint a teszthálózaton mérni kell a tranzakciók és adatcsomagok tényleges feldolgozási, továbbítási, tárolási, energia- és hardverköltségét. Ha a szezon utáni 33%-os bányászati hányad nem elegendő, külön kiegészítő üzemeltetési díj vizsgálandó, a 67%-os közösségi hányad csökkentése nélkül.

**H = max(0, C − R) (szemléltető fedezeti modell)**

C a fenntartási költség, R a rendelkezésre álló közvetlen bányászati bevétel azonos időszakban és pénzegységben. A képlet kutatási javaslat, nem elfogadott díjalgoritmus. Az állandó és dinamikus kulcsok összehasonlítása, a díjkorlátok, a nulla forgalom és a szezon alatti esetleges bevételi résidőszakok vizsgálata hátravan. A tesztérme nominális értéke nem piaci ár.

## Fejlesztési állapot és korlátok

A december 17-i sprintdokumentáció célzott laborpróbákat rögzít a három bányászati módra, nehézségállításra, pool-elszámolásra és csomóponti helyreállításra. Az S05 próbák a foglalás, terhelés, jóváírás és egyszeri könyvelés működését vizsgálták. Ezek nem igazolják a teljes M01–M10 integrációt vagy az éles hálózat gazdasági fenntarthatóságát. A jelen összefoglaló nem önálló kódaudit, és nem tartalmaz új szimulációs futást. A segélyezés részletes gazdasági integrációja, a készlet, a díjak és a közösségi elszámolás végleges paraméterei további vizsgálatot igényelnek.

## Irányadó források

- [M01–M10, 2026. december 7.](../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md)
- [Gazdasági konszenzusok (a december 15-i és 17-i felülírásokkal)](../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md)
- [Fejlesztési sprintek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.md)
- [Filozófiai tanulmány v2.0](2026-12-18_FILOZOFIA_V2.md)

## Szimulációs dokumentáció és eredmények

A SIM-001–012 rekordok elméleti modellek, nem futtatott szimulációk. A történeti, felülírt változatok nem érvényes protokollszabályok. A SIM-013 adatbeszerzési eredménye nem igazolt teljes történeti szimuláció.

- [SIM-001–012 – elméleti modellek és státuszuk](../simulations/theoretical/README.md)
- [SIM-013 – történeti visszajátszás terve](../simulations/2026-12-07_SIM-013_torteneti_visszajatszas.md)
- [SIM-013 – napi BTC-adatok egyesítésének eredménye](../simulations/results/2026-12-08_BTC_daily_input_integration.md)
- [Szimulációs eredmények jegyzéke](../simulations/results/README.md)
- [DAG gazdasági skálázás](../simulations/computational/block_geometry/DAG_ECONOMIC_SCALING.md)
