# UCSN-Coin • integrált kutatási prototípus

Ez az ág egy ismételhető helyi futásban kapcsolja össze az L2 sorrendi konszenzust, a tárcareplikákat, az eredeti blokkválasztókat és a SIM-013 gazdasági számításait. A hálózatot egy Python-folyamat szimulálja. A tesztkulcsok nyilvánosak, a tesztegyenlegeknek nincs pénzértékük. A program nem kapcsolódik külső hálózathoz.

[English](README.en.md) · [Mért eredmények](evidence/summary.json) · [Források és döntések](../../../docs/hu/09_AKTUALIS_FORRASOK.md) · [Integrációs terv](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)

## Indítás

A repó gyökeréből, Python 3.11 vagy 3.12 alatt, új kimeneti könyvtárral futtasd. A tesztekhez maradjanak bekapcsolva a Python ellenőrzései. Windows alatt a python helyett a py parancs is használható.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-meres
```

A suite először négy tesztcsomagot futtat. Utána mindhárom hálózaton lefuttatja az alapesetet és a [10%-os határérték vizsgálatát](threshold.json) kieséssel és anélkül, végül a rövidített kibocsátási próbát is. Újranyitja a tartós naplókat, visszajátssza a döntéseket, ellenőrzi a kifizetéseket és a teljes készletet. Csak az összes ellenőrzés után írja ki a summary.json összesítést. Az egyes lépések külön is használhatók.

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
| M06 | Az első 30 nap jutaléka 33/67 arányban oszlik meg. Később legalább 10% jutaléknövekedéskor szintén 33% a bányászoké és 67% a közösségé. A küszöb alatt 100% a bányászoké. A következő ciklusban időarányos felszabadítás, szünet után felzárkózás. Az induló közösségi részeket a jóváíráskor létező összes tárca kapja. A maradék alapegységeket forrásonként körben osztjuk. A későbbi részekhez rendes jogosultság kell. A megszerzett részeket a létrehozástól számított 30 napos esedékesség elérésekor az első rendelkezésre álló blokkban írjuk jóvá. |
| M07–M09 | Az első aktivitási lépcső nulla forgalomnál is indul 33/67 arányban. A második ciklus végén az elsővel összevetett legalább 10% jutaléknövekedés a harmadik ciklusra aktiválja a következő lépcsőt. Minden sikeres ciklus aktivitási keretére a 33/67 arány érvényes. A normál jutalom kifutása után siker esetén a következő két lépcső együttes összegét vagy az utolsó lépcsőt osztjuk fel. Sikertelenség esetén ekkor egy lépcső a bányászoké. |
| M10 | A bányász bevételét a forgatókönyv költségfeltételezésével vetjük össze. Ebből valós fenntarthatóság nem következik. A végleges dinamikus díjképlet továbbra is nyitott. |

A normál 210 000 blokkos ciklus és az 1,33-as szorzó a kutatási alap. A 30 milliós keret, 70/30 felosztás, nyolc lépcső, 10⁻⁸ egység, lefelé kerekített jutalék, a megújuló bányászbevétel beszámítása és a jóváírás pontos módja szimulációs választás. A már kiosztott nyitóegyenlegeket levonjuk a normál tartalékból. A [gyorsított próba](accelerated.json) kétblokkos ciklusokkal és kicsinyített tesztkészlettel vizsgálja a szélső eseteket. Ezzel nem módosulnak a protokoll döntései.

## Saját mérés

A [scenario.json](scenario.json) másolata a run parancsnak a --scenario kapcsolóval adható át. Az opening elemei a létrehozás másodpercét és az induló egyenleget adják meg. A tárca azonosítója a listaindex. Az első három tárca egyúttal tesztblokk-előállító. Később létrejövő tárca nulla egyenlegről indulhat. Egy payments sor mezői sorrendben az egyedi azonosító, küldő, címzett, összeg egész alapegységben, jutalékkulcs bázispontban. A kedvezmény 25, a normál 50, az önkéntes többlet 50 feletti érték. A clock három másodpercben megadott időminta. A reports tárcaazonosító és pozitív érték párokat vár.

A labor az eredeti előállító-hozzárendelést követi. Egy ablakba 1–3 kérelem fér, mindegyik azonosítójának hárommal vett maradéka a miner mezővel egyezzen. A blokképítés legalább egy sikeres utalást igényel. Az előre megadott forgalom, a soros szakaszok és a stabil útvonalak korlátozzák a mérés érvényességét. Az R2-P9 v1 és a DAG-2 ugyanazt az 536 irányított élt használja. Az R2-P9 v2 az eredeti külön 20 élt is használhatja. Az eltérő kapacitásokból nem adható sebességi rangsor.

## A korábbi 720 kérés reprodukciója

```bash
python ucsn.py historical --out elozo --c5-zip c5.zip
python ucsn.py historical --out teljes-kontroll --execute
```

Az első parancs a [C5 archívum](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49410204493/artifacts/16818514435) pontos SHA-256 lenyomatát, mindhárom tanúsítványláncot és a nettó referenciaeredményt ellenőrzi. Az archívum nélkül helyben készül a B1 és C5, ami hosszú futás. Az --execute az eredeti három C6 futást, az összevetést és az I4b2a regressziót is elindítja. A régi terhelés az eredeti díjakat használja. A referenciavizsgálat és a C6 végrehajtás külön eredmény.

A [teljes terv](../block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) I4–I6 lépéseinél még szükséges a folyamatos párhuzamos terhelés, a teljes eredeti hibamátrix, az összehangolt fizikai kapacitás, a tartós skálázási mérés és a gazdasági profilok szélesebb vizsgálata. Az I7 egyszerűsítés és a későbbi banki kapcsolatok nem indultak el. Ez a prototípus nem üzemeltet valódi pénzügyi szolgáltatást, nyilvános bányászatot vagy több gépből álló teszthálózatot.
