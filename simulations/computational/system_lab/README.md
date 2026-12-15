# UCSN-Coin • integrált kutatási prototípus

[A három prototípus működése](../../../docs/prototype/README.md) · [Forráságak és változásnapló](../../../docs/prototype/SOURCES.md)

[8 tizedesjegy](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

Ez az ág egy ismételhető helyi futásban kapcsolja össze az L2 sorrendi konszenzust, a tárcareplikákat, az eredeti blokkválasztókat és a SIM-013 gazdasági számításait. A hálózatot egy Python-folyamat szimulálja. A tesztkulcsok nyilvánosak, a tesztegyenlegeknek nincs pénzértékük. A program nem kapcsolódik külső hálózathoz.

[English](README.en.md) · [Három rendszer eredményei](evidence/comparison.md) · [Korábbi mérés](evidence/summary.json) · [Források és döntések](../../../docs/hu/09_AKTUALIS_FORRASOK.md) · [Integrációs terv](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)

Az [S02 zárómérése](../../../docs/prototype/BOUNDED.md) azonosítónként követi a torlódás miatti halasztást, az újraküldést és a könyvelést. A 12 helyes korlát a kísérletben a replikánként várakozó kérelmekre vonatkozik.

**[S02.4 · Tartós terhelés](../../../docs/prototype/SUSTAINED.md)** A külön futtató a közös gazdasági és pénzügyi kódot használja. Az elkülönített, tartós beérkezési sor és a lezárt szavazások archiválása csak a mérésben aktív. Az alapfuttatás változatlan.

**[S02.3 · Elszámolás szakadás alatt](../../../docs/prototype/PARTITION_SETTLEMENT.md)** A külön mérés az időegyeztetés után egy sorrendképző és pénzügyi végpontot választ le. A közös futtató a mentett aláírt kérelmekből indul. A tanúsítványok ellenőrzése és a lemaradt replika felzárkózása után teszi közzé a blokkot.

**[S02.2 · Idő, állapot és elosztás](../../../docs/prototype/S02_2.md)** A forgatókönyv legfelső szintjén a `"time_unit": "ms"` beállítás az összes `clock` mintát és az `opening` létrehozási időpontjait egész milliszekundumban értelmezi. Alapértelmezésben marad az egész másodperc. Az időegység a genezis része. A közös futtató kumulatívan oszt, a visszajátszás a korábbi modellt használja. Az elfogadott rendszerüzenetek állapota a helyi blokkadatbázisba kerül.

**[S02.1 · Kompatibilitás](../../../docs/prototype/S02_1.md)** A fizetési aláírás a hálózati adatokat és a jutalékkulcsot is lefedi. A forgatókönyv formátuma változatlan. Új méréshez üres értesítési állapotkönyvtárat használj. A korábbi naplók és aláírások ellenőrzéséhez tartsd meg a hozzájuk tartozó kódverziót. A napló sorszáma üres vagy teljesen elutasított kör esetén blokk nélkül is nőhet.

<a id="three-systems"></a>

## A három rendszer összehasonlítása

A fejlesztés során minden közös funkciót az **R2-P9 v1, az R2-P9 v2 és a DAG-2** változaton is ellenőrizni kell. Az összehasonlítás csak mindhárom eredményével teljes. Az [N-SN-t is vizsgáló korábbi mérés](../block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) külön kísérlet.

| Rendszer | Blokkválasztás | Rendszerüzenetek | Irányított élek |
|---|---|---|---:|
| R2-P9 v1 | R2, P9 ellenőrzéssel | közös útvonalakon | 536 |
| R2-P9 v2 | R2, P9 ellenőrzéssel | külön útvonalakon | 556 |
| DAG-2 | két előd | közös útvonalakon | 536 |

A [közös teszt](suite.py) a 180 milliárdos DAG-referenciát, a történeti 30 milliós modellt, a 10%-os aktiválási küszöböt és a gyorsított készletkifutást méri. Mindegyik próbát normál üzemben és kieséssel is végrehajtja. Profilonként azonos a bemenet, a gazdasági szabály, a tranzakciós sorrend és a hibaforgatókönyv a három rendszeren. A teszt minden blokk pénzügyi eredményét és a visszaállított egyenlegeket összeveti. Hibánál a többi változat eredménye megmarad, a teljes összehasonlítás sikertelen.

A [GitHub-ellenőrzés](../../../.github/workflows/ucsn-system-lab-comparison.yml) a `prototype` ág kódváltozásainál automatikusan lefut. A [mérési táblázat](evidence/comparison.md) és a [részletes adatok](evidence/comparison.json) a 2026. december 15-i helyi futást őrzik. Az új futások saját eredményt készítenek. A 14 blokkos próba és a [720 kéréses C6](../block_geometry/T05_integrated_scheduling/C6_RETRY.md) eltérő terhelést használ.

## DAG-referencia nyolc tizedesjeggyel

A repó gyökeréből futtatható próba a meglévő 14 blokkos tesztet használja 180 milliárd UCSN kerettel és ciklusonként 1 260 000 000 jogosító blokkal. Az alapértelmezett futás megőrzi a korábbi 30 milliós összehasonlítást. Mindkét modell egész atomokkal számol, 1 UCSN = 100 000 000 atom.

```bash
python ucsn.py run --dag8 --out dag8-fault
python ucsn.py run --dag8 --clean --out dag8-clean
python ucsn.py verify dag8-fault/33 --control dag8-clean/33
```

Az új SQLite-naplók a tárcaegyenleget 8 bájton, előjel nélkül, a legnagyobb helyi értékű bájttal kezdve tárolják. A régi nemnegatív egész egyenlegek is olvashatók. A JSON-összegeket pontos egész számként kell beolvasni. A [tesztek](test_precision.py) ellenőrzik egy atom átutalását, a jutalékot, a teljes normál keretet ciklusonként összesítve és az előjeles 64 bites tartomány feletti egyenleg visszaolvasását. A jelenlegi maradványelszámolás az utolsó ciklusban még megemelheti a jutalmat.

## Indítás

A repó gyökeréből, Python 3.11 vagy 3.12 alatt, új kimeneti könyvtárral futtasd. A tesztekhez maradjanak bekapcsolva a Python ellenőrzései. Windows alatt a python helyett a py parancs is használható.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-meres
```

A suite először négy tesztcsomagot futtat. Ezután 24 futást végez a négy profillal. Újranyitja a tartós naplókat, visszajátssza a döntéseket, ellenőrzi a kifizetéseket és a teljes készletet. Csak az összes ellenőrzés után írja ki a comparison.md és a summary.json összesítést. Az egyes lépések külön is használhatók.

```bash
python ucsn.py test
python ucsn.py run --out proba
python ucsn.py run --out kontroll --clean
python ucsn.py verify proba/33 --control kontroll/33
python ucsn.py regression --out i4b2a.jsonl
```

A verify csak olvassa a megadott mappákat. Két egyező eredeti naplóból ideiglenesen újraépíti a blokkokat és az egyenlegeket. A visszajátszás hibás aláírás, sérült előzmény, hiányzó többség vagy eltérő gazdasági eredmény esetén leáll. Az üzem közben keletkezett teljesítményszámlálókat a visszajátszás nem hitelesíti. A regression külön a repó eredeti I4b2a ellenőrzéseit futtatja.

## Mit ellenőriz a közös futás?

1. A három replika aláírt időmintát cserél. A medián határozza meg a logikai időt, a magasság az igazolt blokk után lép tovább.
2. A feladó tesztkulccsal hitelesített kérelme az eredeti L2 protokollon megy át. A helyi tárcák a hitelesített sorrendben foglalnak, terhelnek és jóváírnak. A fedezethiány külön igazolt elutasítás.
3. Az elfogadott utalásokat az eredeti R2-P9 vagy DAG-2 választó építi blokkba. A blokkot 64 külön SQLite-alapú fogadó ellenőrzi a saját szülőblokkjai és a mellékelt bizonyítékok alapján. Az R2-P9 eredményét az eredeti második kiválasztó is ellenőrzi.
4. A nettó könyvelés megőrzi az egyedi tranzakciókat, az elutasításokat, a díjakat és az aktivitást. A pénzügyi eredményt minden replikán a tárcák előző állapotából, a tanúsítványok alapján újraszámoljuk. A külön naplózott, aláírt állapot összeköti a blokkot a gazdasági eredménnyel. A következő pénzügyi ablak innen indul.
5. A kieséses próbában a kezdeti forgalom 12 szimulált időrésig szünetel. Az 1., 2. és 5. ablakban sorban másik tárcareplika esik ki a sorrend meghatározása után. A másik kettő végrehajtja a műveleteket. A visszatérő a hiányzó tanúsítványokból zárkózik fel. A program kétszer is kézbesíti ezeket, ellenőrzi az egyszeri végrehajtást, majd a második ablakban megszakít egy SQLite-írást és ellenőrzi a visszagörgetést.
6. A [competition.py](competition.py) külön két érvényes, együtt már fedezetlen foglalást küld ugyanarra a helyre. A próba mindhárom hálózaton, teljes tagsággal és felváltva egy kiesővel fut. A kiválasztott foglalás egyezését és az újranyitást ellenőrzi. Ez a teszt a foglalásig tart.

## Gazdasági értelmezés

A [konszenzusjegyzék](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) későbbi felülírásai irányadók. A [tanulmány](../../../research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) nyitott kérdései változatlanul nyitottak.

| Terület | Bekötött viselkedés |
|---|---|
| M01–M03 | Normál, kedvezményes vagy önkéntesen magasabb jutalék. Az egydíjas M06 próbában U = 0. Az igazolt T összeg számít a kimenő forgalomba. A 365 napos gördülő referencia és az összeadódó kizárás tört idővel számol. |
| M04–M05 | Tárcánként egy adat ciklusonként, mediánszűrés és továbbvitt index. A jogosultságot tulajdonosi aktivitás és kizárás határozza meg. Automatikus kifizetés önmagában nem aktivál. A jogosultság egyenlegfüggetlen. |
| M06 | A jutalék a normál és az aktivitási keret teljes kifutásáig a jogosult tárcáké. Utána 33% a bányászoké és 67% a jogosultaké, növekedési feltétel nélkül. A gyűjtés 30 napos. A következő 30 napban az eltelt idő szerint új blokkokba visszakerülő jutalék az eredeti rendeltetését őrzi. Jogosult hiányában az összeg fennmarad. |
| M07–M09 | Az első aktivitási lépcső előzetes aktivitás nélkül indul. Minden aktivált lépcső 33/67. A második ciklus végétől legalább 10% jutaléknövekedés esetén a következő ciklusra egy lépcső indul. Egyébként a lépcső eltolódik, a normál keret kimerülése után is. |
| M10 | A bányász bevételét a forgatókönyv költségfeltételezésével vetjük össze. Ebből valós fenntarthatóság nem következik. A végleges dinamikus díjképlet továbbra is nyitott. |

A régi BTC-időalap 210 000 blokkos ciklust használ. Az aktivitási szorzó 1,33. A 30 milliós keret, 70/30 felosztás, nyolc lépcső, lefelé kerekített jutalék, a megújuló bányászbevétel beszámítása és a jóváírás pontos módja szimulációs választás. A már kiosztott nyitóegyenlegeket levonjuk a normál tartalékból. A [gyorsított próba](accelerated.json) kétblokkos ciklusokkal és kicsinyített tesztkészlettel vizsgálja a szélső eseteket. Ezzel nem módosulnak a protokoll döntései.

A naplóban a remint az új blokkba visszakerülő jutalék, az activity az új aktivitási kibocsátás. A paid_fees a ténylegesen kifizetett felhasználói összeg jutalékból származó részét mutatja. A season_over a blokk utáni állapot. A szezon utolsó kibocsátó blokkjának jutalékai még a szezonhoz tartoznak.

## Saját mérés

A [scenario.json](scenario.json) másolata a run parancsnak a --scenario kapcsolóval adható át. Az opening elemei a létrehozás időpontját a választott időegységben és az induló egyenleget adják meg. A tárca azonosítója a listaindex. Az első három tárca egyúttal tesztblokk-előállító. Később létrejövő tárca nulla egyenlegről indulhat. Egy payments sor mezői sorrendben az egyedi azonosító, küldő, címzett, összeg egész alapegységben, jutalékkulcs bázispontban. A kedvezmény 25, a normál 50, az önkéntes többlet 50 feletti érték. A clock három másodpercben megadott időminta. A reports tárcaazonosító és pozitív érték párokat vár.

A labor az eredeti előállító-hozzárendelést követi. Egy ablakba 1–3 kérelem fér, mindegyik azonosítójának hárommal vett maradéka a miner mezővel egyezzen. A blokképítés legalább egy sikeres utalást igényel. Az előre megadott forgalom, a soros szakaszok és a stabil útvonalak korlátozzák a mérés érvényességét. Az R2-P9 v1 és a DAG-2 ugyanazt az 536 irányított élt használja. Az R2-P9 v2 az eredeti külön 20 élt is használhatja. Az eltérő kapacitásokból nem adható sebességi rangsor.

## A korábbi 720 kérés reprodukciója

```bash
python ucsn.py historical --out elozo --c5-zip c5.zip
python ucsn.py historical --out teljes-kontroll --execute
```

Az első parancs a [C5 archívum](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49410204493/artifacts/16818514435) pontos SHA-256 lenyomatát, mindhárom tanúsítványláncot és a nettó referenciaeredményt ellenőrzi. Az archívum nélkül helyben készül a B1 és C5, ami hosszú futás. Az --execute a három frissített C6 futást, az összevetést és az I4b2a regressziót is elindítja. A régi terhelés az eredeti díjakat használja. A referenciavizsgálat és a C6 végrehajtás külön eredmény.

A [teljes terv](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) I4–I6 lépéseinél még szükséges a folyamatos párhuzamos terhelés, a teljes eredeti hibamátrix, az összehangolt fizikai kapacitás, a tartós skálázási mérés és a gazdasági profilok szélesebb vizsgálata. Az I7 egyszerűsítés és a későbbi banki kapcsolatok nem indultak el. Ez a prototípus nem üzemeltet valódi pénzügyi szolgáltatást, nyilvános bányászatot vagy több gépből álló teszthálózatot.
