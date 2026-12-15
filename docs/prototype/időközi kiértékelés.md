# időközi kiértékelés

**2026. december 15.** · UCSN-Coin · `prototype` · [197cb2cc](https://github.com/neero03gds-a11y/UCSN-Coin/tree/197cb2cccd2717b863a50c42e286138680c95dff)

**Vizsgált változatok** — R2-P9 v1, R2-P9 v2 és DAG-2.

**Módszer** — A közös gazdasági motor, a tranzakciókezelés, a konszenzus, a helyreállítás és a kapcsolódó tesztek statikus kódvizsgálata, valamint a GitHubon tárolt mérési eredmények összevetése. Az értékeléshez külön programot vagy tesztet nem indítottam. A megállapítások a fenti verzióra vonatkoznak. A javaslatok projektgazdai döntésre várnak.

> **Fejlesztési napló · 2026. december 15.** Codi megállapításai a fent hivatkozott változatra vonatkoznak. A kiemelt jegyzetek és az 5. rész állapotoszlopa későbbi kiegészítések. Az [első ellenőrzés](https://github.com/neero03gds-a11y/UCSN-Coin/tree/c4902a8a0835cf3a70e216dec4c35dae30e7e376) után az [S02.1 javításait](SPRINTS.md#s02-1) a 2.1., 2.2. és 2.5. pontnál jelöltem. A 2.4. és a 3.1–3.3. pont az [S02.2](SPRINTS.md#s02-2) eredményeit is tartalmazza. A 2.3. pont az [S02.3](SPRINTS.md#s02-3) felzárkózási próbájával és az [S02.4](SPRINTS.md#s02-4) tartós terhelésével bővült. A többi megjegyzés az első ellenőrzés állapotát rögzíti.

## 1. Szakmai összértékelés

Az UCSN ígéretes kutatási prototípus. Különösen értékes, hogy a gazdasági modell és a hálózati architektúra külön vizsgálható. **A közös gazdasági motort és mindhárom változatot megtartanám. Az R2-P9 v2-t választanám a további fejlesztés fő jelöltjének.**

| Terület | Szakmai értékelés |
|---|---:|
| Gazdasági modell implementációja | 8/10 |
| Pénzügyi elszámolás következetessége | 8/10 |
| Hibatűrés és helyreállítás | 8/10 |
| Tesztelési módszertan | 8/10 |
| Kód egyszerűsége, karbantarthatósága | 6/10 |
| Skálázhatóság jelenlegi megvalósítása | 5/10 |
| Felkészültség nyílt, ellenséges hálózatra | 3/10 |

A pontszámok szakmai becslések. Az utolsó két érték a jelenlegi fejlesztési fázist is tükrözi.

### Megőrzendő erősségek

- A pénzügyi számítások egész alapegységekkel dolgoznak. A rendszer ellenőrzi a forgalomban lévő, függőben lévő, újra elosztható és tartalékban maradó készlet összegét.
- A foglalás, a terhelés és a jóváírás külön igazolható. Helyreállításkor a rendszer újraszámolja a pénzügyi eseményeket.
- Az SQLite-naplózás tranzakciós. A tesztek megszakított írást is vizsgálnak.
- A három architektúra ugyanazokat a gazdasági forgatókönyveket kapja. Az eredmények egyezése segít kimutatni a hálózati eltérések hatását. A közös motor esetleges hibáihoz külön, előre kiszámított elvárt eredmények is szükségesek.

A [27 hálózatszakadási eset](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/experiments/system_address/partition_recovery.json) tárolt eredményeiben azonos volt a pénzügyi végállapot és a tranzakciós sorrend. Minden esetben nyolc különálló jóváírás és négy elutasítás szerepelt. A [vizsgált hibamodellben](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/docs/prototype/PARTITION_RECOVERY.md) a pénzügyi elszámolás a kapcsolat helyreállása után folytatódott. A tartós adatvesztés és a szakadás alatti elszámolás nyitott kérdés.

> **Most ellenőriztem · Összehasonlítás.** A mentett 27 eredménysorban egyetlen sorrendlenyomat, gazdasági állapot és egyenleglista szerepel. A nyolc jóváírás azonosítói is egyeznek. A most lefuttatott 21 meglévő tesztből 11 a helyreállítást, 4 a rendszercímet és a közzétételt, 6 a gazdasági tárcaszabályokat vizsgálta. Mind sikerült. A következő jegyzetekben szereplő külön határesetek ezen felül értendők.

## 2. Működési és biztonsági javaslatok

### 2.1. A választott jutalékkulcs is kerüljön az aláírt kérelembe

**Ezt javítanám elsőként.** A kérelem tartalmazza a kiszámított jutalék összegét. A választott kulcsot a gazdasági motor külön, a forgatókönyvből olvassa ki. Az egész atomra lefelé kerekített jutalékból a választás nem mindig állapítható meg.

| 100 atom átutalása | Normál | Kedvezményes |
|---|---:|---:|
| Jutalékkulcs | 0,50% | 0,25% |
| Lekönyvelt jutalék | 0 atom | 0 atom |
| A művelethez kapcsolódó jogosultsági kizárás | Nincs | Van |

Azonos összegű terhelés eltérő gazdasági következménnyel járhat. A küldő a választott díjkulcsot is írja alá. Minden replika önállóan számolja újra a jutalékot és ellenőrizze a jogosultsági következményt. A fenti két esetet érdemes külön regressziós tesztben rögzíteni.

[Tranzakciók összeállítása és elszámolása](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/model.py#L86-L136) · [Aláírt mezők](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/block_geometry/T05_integrated_scheduling/h3_transfer_proofs.py#L10-L39) · [Tárcaszabály](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/daily_simulator/wallet.py#L92-L111)

> **S02.1 · Javítva és tesztelve.** A korábbi kódban az azonos küldővel, címzettel és azonosítóval indított 100 atomos utalás 25 és 50 bázisponttal azonos aláírt kérelmet adott, eltérő jogosultsággal. Az [aláírás](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_transfer_proofs.py) most a választott kulcsot is tartalmazza. Minden replika ellenőrzi a díjat. Az [elszámolás](../../simulations/computational/system_lab/model.py) ugyanabból az ellenőrzött kérelemből veszi a kulcsot.
>
> A [100 atomos regressziós próbában](../../simulations/computational/system_lab/test_s021.py) mindhárom prototípuson nulla maradt a jutalék, az egyenlegek egyeztek. A kérelemazonosító, a sorrendlenyomat és a jogosultság eltért. A kedvezményes küldő a példában egy napra kiesett a rendes visszaosztásból, a normál kulcsot választó jogosult maradt. A módosított kulcsú kérelmet és a hibásan megadott díjat az ellenőrzés elutasította.

### 2.2. A pénzügyi aláírások kötődjenek az adott hálózathoz

A genezishez kötött rendszercím jó alap. A pénzügyi kérelmek aláírásából jelenleg hiányzik a konkrét hálózat és genezis azonosítója. A későbbi önálló hálózatokon minden tranzakcióról egyértelműen meg kell állapítani, hová tartozik.

Az aláírt tartalomban szerepeljen a hálózatazonosító, a genezislenyomat, a protokollverzió, az egyedi tranzakcióazonosító, a választott jutalékkulcs és szükség esetén az érvényességi idő. A három változat összehasonlításához külön gazdasági azonosító tartható meg.

[Rendszercím és genezis](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/system_address.py#L17-L35) · [Kérelem- és döntéshivatkozások](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_canonical.py#L10-L19)

> **S02.1 · A hálózati kötés elkészült a laborban.** Az azonos tesztkulcs és kérelem korábban mindhárom hálózaton azonos aláírást adott. A közös futtató és a [helyreállítás](../../simulations/computational/system_lab/checkpoint.py) a [genezishez kötött hálózati adatokat](GENESIS_SYSTEM_ADDRESS.md) használja. Az aláírás a hálózatot, a verziót, a változatot és a genezislenyomatot is lefedi. A három aláírás különbözik, a gazdasági azonosító azonos feltételek mellett közös. A másik két változat elutasította az idegen foglalási, terhelési és jóváírási igazolásokat. Az érvényességi idő és az éles kulcskezelés nyitott. [Q20](QUESTIONS.md#q20) · [Q21](QUESTIONS.md#q21)

### 2.3. A jelenlegi konszenzus biztonsági határa

A háromból két replikával döntő modell alkalmas a kiesések, megszakítások és újraindítások vizsgálatára. A rosszhiszemű résztvevőkkel szembeni biztonság még nincs igazolva. A szimuláció egy Python-folyamaton belül, nyilvános tesztkulcsokkal és szimmetrikus hitelesítéssel működik.

A következő lépcsőben különálló csomópontfolyamatokat, csomópontonként saját kulcsokat, nyilvános kulcsú aláírás-ellenőrzést és önálló helyi állapotellenőrzést javaslok. A nyílt hálózat előtt formálisan is vizsgálni kell, milyen feltételek mellett maradnak a döntések ellentmondásmentesek, és mikor garantálható a feldolgozás folytatása.

[L2 sorrendi konszenzus](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) · [A labor felépítése](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/network.py#L111-L142)

> **Korábban fejlesztve és tesztelve · [Q10](QUESTIONS.md#q10) és [Q22](QUESTIONS.md#q22).** A [félbeszakadt szavazás](UNFINISHED_ORDER.md), a [részleges befogadás](ADMISSION_RECOVERY.md) és a [leválasztott replika felzárkóztatása](PARTITION_RECOVERY.md) közös helyreállítási útvonalat használ. A 27 korábbi szakadásból 15 esetben a páros már visszatérés előtt igazolta a sorrendet. A másik 12-ben egy eredeti kérelem hiányzott. A negyedik köteg elszámolása minden esetben megvárta a felzárkózást. Most mind a 11 célzott [befogadási](../../experiments/system_address/test_admission_recovery.py) és [helyreállítási](../../experiments/system_address/test_partition_recovery.py) tesztet újrafuttattam. Külön folyamatokban futó önálló csomópontok, saját kulcsok és az eltérő hibamodell igazolása még hátravan.

> **S02.3 · [Elszámolás a szakadás alatt](PARTITION_SETTLEMENT.md).** A két elérhető replika ugyanazt a helyi pénzügyi végrehajtást használja, mint a kontroll. A visszatérő tag új szavazás nélkül, ellenőrzött tanúsítványokból folytatja. Az új aláírásokkal megismételt 27 esetből 15-ben a páros még a szakadás alatt elszámolt. A többi 12-ben várt a hiányzó eredetire. A 105 ismételt kézbesítés nem módosította a tárcákat. Kilenc leállás után is egyezett a végállapot. A blokk közzététele a visszatérés után történt. Ez a mérés a meglévő kiesési modellre vonatkozik. A 7–9. javaslat külön feladat marad.

> **S02.4 · [Tartós terhelés és kiesés](SUSTAINED.md).** A szakaszos és a párhuzamos próbában, illetve a kiesésekkel terhelt változatban is ugyanaz a 480 fizetés teljesült, és ugyanaz a 240 kérelem kapott elutasítást. A három külön szakadás után a lemaradó replikák egyenként hét tanúsított műveletet vettek át. A kilenc futás közös laboratóriumi feltételei mellett a 7–9. javaslat változatlanul nyitott.

> **[S02 zárómérés](BOUNDED.md) · [d6cea666](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d6cea666935370eb5569d47e13b8bc72c05e317d).** A replikák egyenként legfeljebb 12 függő kérelmet fogadtak. A torlódás miatt elhalasztott példányokat a kliens az eredeti aláírással küldte újra. Hat futásban külön ellenőriztük a töredék lejáratát, a tárolási nyugta elvesztését és a könyvelés utáni ismétlést. A kieséses futásokban a felzárkózás után is mind a 720 azonosító pénzügyi eredménye egyezett a kontrollal. A küldőoldali tárolás nőhet. A több kötegen át tartó elszigetelés és a tartós adatvesztés további vizsgálatot igényel.

> **[S04 · A konszenzus határa](../../experiments/mining/README.md) · 2026. december 15.** A három replika naplójából utólag ellenőriztük a munkabizonyítékot. A feladatot a hálózati leíró és az aláírt blokk lenyomatához kötöttük. Mind a 36 egyező eset sikerült, a 132 eltérő feladathoz adott bizonyítékot elutasítottuk. A mérés egyetlen folyamatban történt. A különálló node-ok, saját kulcsok és az elfogadás előtti ellenőrzés továbbra is nyitottak.

> **[S04 · Kétféle bizonyíték](../../experiments/mining/DUAL.md) · 2026. december 15.** A külön bekapcsolható laborban már a blokk mentése előtt ellenőriz mind a 64 szimulált végpont. A helyreállítás a hibás munkát hat esetben akkor is elutasította, ha a naplót a tesztkulcsokkal újrahitelesítettük. A szimulált szülőadatok és az egyfolyamatos végrehajtás nem igazolják a nyílt hálózati konszenzust. A több előállítótól eltérő sorrendben érkező jelöltek kezelése a Q18 feladata.

### 2.4. A 10 blokk/másodperces referencia időkezelése

A gazdasági motor egész másodpercekben számol, és blokkonként szigorúan növekvő időértéket követel. Így egy logikai másodpercen belül legfeljebb egy blokkot tud időbélyegezni. A DAG-referencia másodpercenként tíz kibocsátásra jogosító blokkot feltételez. A készlet- és felezésszámítás ettől még helyes lehet, az ilyen ütemű időbeli működés viszont külön igazolást igényel.

Egész milliszekundumos időkezelést és az azonos időpontra eső események determinisztikus sorrendjét javaslom. Külön próbában ellenőrizném a másodpercenként tíz blokkot a 30 napos ciklushatár átlépésekor is.

[Logikai óra](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/model.py#L32-L40) · [Időegységek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/README.md#L87) · [DAG-referencia](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#L19-L30)

> **S02.2 · Megvalósítva és tesztelve · [Q41](QUESTIONS.md#q41).** A [milliszekundumos óra](../../simulations/computational/system_lab/model.py) a három minta mediánját használja. Azonos milliszekundumnál a tanúsított kötegsorszám, azon belül a hitelesített tranzakciós sorrend dönt. A [30 napos határpróba](../../simulations/computational/system_lab/millisecond_probe.py) mindhárom változaton tíz blokkot dolgozott fel 100 ms-os lépésekkel. Egy külön futásban azonos időpontú plusz köteggel is pontosan egyszer zárult a ciklus. A másodperces kontroll megmaradt. A fizikai áteresztőképesség mérése hátravan.

### 2.5. Üres és teljesen elutasított tranzakciós kötegek

A labor elfogad kizárólag profiladatot tartalmazó blokkot. A megszakadt szavazás helyreállításakor a `validate_unfinished_order` ugyanakkor legalább egy pénzügyi kérelmet követel. Ilyen megszakítás után a profilblokk feldolgozása elakadhat. A publikálás akkor is leáll, ha valamennyi utalást elutasították és rendszerüzenet sincs. Ezeket a kód alapján azonosított határeseteket külön futtatással kell ellenőrizni.

| Teszteset | Javasolt elvárt működés |
|---|---|
| Üres pénzügyi köteg | Szabályozott továbbhaladás |
| Minden utalás elutasítva | Az elutasítások igazolható lezárása |
| Csak rendszerüzenet | Önálló feldolgozás és helyreállítás |
| Megszakítás szavazás közben | Ismételhető folytatás, kettős könyvelés nélkül |

Az üres vagy kizárólag adatot tartalmazó blokk kibocsátási jogosultságát külön gazdasági döntéshez kötném.

[Helyreállítás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/hold_notices.py#L324-L337) · [Publikálás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/network.py#L330-L341) · [Profilblokk tesztje](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/test_system_address.py#L96-L111)

> **Javítás előtti mérés · [Q06](QUESTIONS.md#q06), [Q10](QUESTIONS.md#q10), [Q33](QUESTIONS.md#q33).** Az értesítéses futtatóban a [tesztforgatókönyv](../../simulations/computational/system_lab/scenario.json) első blokkjával az alábbiakat kaptam mindhárom prototípuson.
>
> - Csak profilüzenettel a blokk elkészült, a labor 50 UCSN normál blokkjutalmat számolt el. Az első helyi szavazási kör mentése után megszakított futást ugyanabból az állapotból újraindítva a feldolgozás az `unexpected unfinished financial window` hibával megállt.
> - Teljesen üres köteggel és egyetlen fedezethiány miatt elutasított utalással, rendszerüzenet nélkül a publikálás mindkét esetben megállt.
> - Ugyanez az elutasított utalás egy profilüzenettel együtt rendesen lezárult, és a megszakítás után is helyreállt.
>
> **S02.1 · A helyreállítás és a lezárás javítva.** Az [első mentett szavazási kör megszakítása](../../simulations/computational/system_lab/test_s021.py) után mind a 12 esetben egyezett a sorrend, a pénzügyi eredmény és a végállapot a megszakítás nélküli futással. A két rendszerüzenet nélküli esetben a napló lezárja a kört, blokk és jutalom nélkül. A hiányzó elutasítási bizonyítékkal a visszajátszás megállt. A névjegyes blokk korábbi 50 UCSN jutalma a labor kontrollértéke. Az adatblokkok kibocsátási jogosultsága továbbra is nyitott. [Mérési jegyzőkönyv](S02_1.md)

## 3. Egyszerűsítés és teljesítmény

### 3.1. A rendszerállapot frissítése csak a változásokból

A `verify_graph_data()` minden új, rendszerüzenetet tartalmazó blokknál visszaolvassa a korábbi blokkokat és újraépíti az állapotot. Ha minden blokkban van rendszerüzenet, az előzménybejárások száma négyzetesen nő. Az alábbi számok az algoritmusból következnek, blokkonként egy ellenőrzéssel számolva.

| Blokkok száma | Korábbi blokkok összesített bejárása csomópontonként |
|---:|---:|
| 100 | 4 950 |
| 1 000 | 499 500 |
| 10 000 | 49 995 000 |
| 100 000 | 4 999 950 000 |

Minden csomópont őrizze meg az utolsó hitelesített rendszerállapotot és a hozzá tartozó blokkazonosítót. Normál működésben csak a változásokat dolgozza fel, az állapotot a blokk elfogadásával együtt rögzítse. A teljes visszajátszás maradjon elérhető helyreállításhoz és audithoz.

[A rendszeradatok ellenőrzése](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/system_address.py#L81-L96)

> **S02.2 · Megvalósítva és tesztelve · [Q62](QUESTIONS.md#q62).** A [helyi index](../../simulations/computational/system_lab/system_index.py) az elfogadott blokk azonosítóját és lenyomatát, a módosított adatfolyamokat és a közzétevők bájtszámlálóit egy tranzakcióban menti. A [100 frissítéses próba](../../simulations/computational/system_lab/index_probe.py) mindhárom változaton 4 950 korábbi blokklekérést mért a kontrollnál és nullát az új üzenetellenőrzésnél. Az állapot egyezett. Írási hiba, ismételt beérkezés, hiányzó előzmény, újranyitás és hibás számláló is szerepelt a tesztekben. A teljes állapot lenyomatának számítása továbbra is függ az aktuális bejegyzések számától.

### 3.2. Kumulatív közösségi elszámolás

A jelenlegi modell blokkonként bejárja a tárcákat, ellenőrzi a jogosultságukat, majd frissíti a követeléseiket. Tízmillió tárcánál, másodpercenként tíz blokkal már egyetlen teljes bejárás blokkonként 100 millió tárcavizsgálatot jelentene másodpercenként.

A korábban felvetett kumulatív modellt vinném tovább. A rendszer tartsa nyilván az egy jogosultra jutó felhalmozott részesedést, az aktuálisan jogosult tárcák számát, tárcánként az utolsó elszámolási állapotot és a megszerzett, de még ki nem fizetett követelést.

Az egyéni elszámolás jogosultságváltozáskor, kifizetéskor vagy tárcaműveletkor történhetne. A lejáratokat időrendben kell feldolgozni. A jelenlegi motor maradjon összehasonlítási alap a jogosultsági határok, a kerekítési maradékok és a megszerzett követelések ellenőrzéséhez.

[Jelenlegi kiosztás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/daily_simulator/wallet.py#L138-L173) · [A december 9-i elszámolási javaslat](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#L242-L246)

> **S02.2 · Kumulatív változat bekötve · [Q43](QUESTIONS.md#q43) és [Q44](QUESTIONS.md#q44).** Az [elosztó](../../simulations/computational/system_lab/rewards.py) külön számlálja az aktivitási és a jutalékrészt, kezeli a tárcák jogosultsági határait és a megszerzett követelést. A napló visszajátszása a korábbi kiosztót használja. A [100 körös kontroll](../../simulations/computational/system_lab/reward_probe.py) 100, 1 000 és 10 000 tárcánál azonos követeléseket és 3, illetve 7 atom maradékot adott. Tízezer állandó jogosultnál egymillió bejárás helyett tízezer kezdeti jogosultságvizsgálat kellett az elosztóban. A teljes ellenőrzés és a kifizetések vizsgálata továbbra is bejárja a tárcákat. Tízmillió tárcát nem mértünk.

### 3.3. A program szerkezetének egyszerűsítése

A futtató korábbi kísérleteket importál, és több helyen `unittest.mock.patch` segítségével cserél globális változókat. Ez megnehezíti annak követését, hogy egy futás melyik konfigurációt és állapotot használja. A függőségeket fokozatosan közvetlenül adnám át a moduloknak.

```text
UCSN
├── Gazdasági motor
├── Tranzakciós motor
├── Konszenzus
├── Hálózati szállítás
├── Blokképítés
│   ├── R2-P9
│   └── DAG-2
├── Tartós tárolás
├── Helyreállítás
└── Szimuláció és tesztelés
```

A v1 és a v2 továbbra is ugyanazt az R2-P9 blokképítőt használhatná, külön hálózati konfigurációval. A történeti kísérleteket érintetlen referenciaanyagként megtartanám.

[A futtató függőségei](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/network.py#L111-L142)

> **S02.2 · A közös futtató leválasztva · [S09](SPRINTS.md#s09).** A [futásonkénti állapot és elszámolás](../../simulations/computational/system_lab/execution.py) saját tárcalistát, kulcsokat, kérelmeket és köteghatárt kap. A közös végrehajtás és helyreállítás nem cserél globális beállításokat a `patch` segítségével. Tiszta Python-folyamatban a betöltött történeti `run_*` modulok száma 20-ról nullára csökkent. Két egyidejű példány eltérő tárcaszámát, korlátait és kérelmeit külön ellenőriztem. A közös H3 és blokképítő modulokat továbbra is használjuk. Az önálló node az S05 feladata.

## 4. A három változat összehasonlítása

Az azonos összkapacitással végzett, 720 kérelmes C6 mérésben az R2-P9 v2 mutatta a legkedvezőbb eredményeket.

| Mutató | R2-P9 v1 | R2-P9 v2 | DAG-2 |
|---|---:|---:|---:|
| Szimulációs időegység | 205 955 | **94 241** | 205 955 |
| Továbbított adatmennyiség | 2,483 GB | **0,761 GB** | 2,482 GB |
| Modellezett CPU-munka, milliárd msu | 31,65 | **9,94** | 31,65 |
| Sikeres utalás | 649 | 649 | 649 |
| Elutasítás | 71 | 71 | 71 |
| Pénzügyi végállapot | Azonos | Azonos | Azonos |

A v2 a v1-hez képest **54,24%-kal kevesebb szimulációs időt, 69,34%-kal kevesebb továbbított adatot és 68,60%-kal kevesebb modellezett CPU-munkát** igényelt.

A mérésben a rendszerüzenetek útvonalának szervezése adta a legjelentősebb előnyt. Az azonos összkapacitás mellett a kapcsolatok elrendezése eltér. A C6 a sorrendképzést követő végrehajtást vizsgálta. A valós hardveren elérhető teljesítmény, energiafogyasztás és tranzakciósebesség külön mérésre vár.

Mindhárom változatot megtartanám. Az R2-P9 v2 lenne a fejlesztés fő jelöltje, a v1 és a DAG-2 az összehasonlítási alap.

[C6 mérési adatok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/experiments/equal_capacity/c6.json) · [Módszertan és korlátok](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/experiments/equal_capacity/README.md#L28-L47)

> **Az adatok ellenőrizve · [S03](SPRINTS.md#s03) és [Q14](QUESTIONS.md#q14).** Lefuttattam a [C6 összesítő ellenőrzését](../../experiments/equal_capacity/verify_c6.py), és a nyers számlálókból újraszámoltam a három százalékos eltérést. Mindhárom érték egyezik. A v2 protokollforgalma a v1-hez képest 80,12%-kal kisebb, a blokkforgalma 1,01%-kal nagyobb volt. A teljes C6 szimulációt most nem ismételtem meg. Az alapértelmezett architektúra kiválasztása nyitott, mindhárom prototípus megmaradt.

> **[S03 · Új mérés](../../experiments/equal_capacity/S03.md) · [399b4711](https://github.com/neero03gds-a11y/UCSN-Coin/tree/399b47111bb9bdcd014dcc034938d1d33b20f0fd).** A v2 húsz külön iránya a közös 1072 kerethelyből kapott kapacitást. A 720 kérelmes párhuzamos terhelésben a v2 a v1-hez képest 45,30%-kal kevesebb időrést használt, további kiesésekkel 45,41%-kal kevesebbet. A hat hosszú futásban minden azonosító pénzügyi eredménye egyezett. A C6 más terhelést és ütemezést használt. A mostani mérés támogatja a v2 további vizsgálatát. A tényleges hardverköltség és a Q14 döntés nyitott.

> **[Q14 · Döntés a mérés után](QUESTIONS.md#q14) · 2026. december 15.** Az összehasonlítás alapján a projektgazda az R2-P9 v2-t fogadta el elsődleges fejlesztési jelöltnek. A v1, a v2 és a DAG-2 fejlesztése és mérése folytatódik. Az alapértelmezett változatról az S07 hardvermérései után döntünk. A [tárcapróba pénzügyi eredménye](../../simulations/computational/system_lab/test_wallet_baseline.py) mindhárom változaton egyezett normál és hibaszimulációs beállítással is.

## 5. Javasolt fejlesztési sorrend

| Prioritás | Feladat | Ellenőrzött állapot · 2026. december 15. |
|---:|---|---|
| 1. | A tranzakciós aláírás teljes gazdasági adattartalma és hálózathoz kötése | S02.1 · A kulcs és a hálózati kötés tesztelve mindhárom változaton. Az érvényességi idő nyitott. |
| 2. | Üres és elutasított kötegek, megszakított helyreállítás | S02.1 · 12 sikeres helyreállítás. A kibocsátási jogosultság külön döntés maradt (Q33). |
| 3. | Milliszekundumos konszenzusidő | S02.2 · Mindhárom változaton ellenőrizve, azonos időbélyeggel is. Fizikai sebességmérés hátravan. |
| 4. | A rendszerállapot frissítése a változásokból | S02.2 · Tartós frissítés és visszagörgetés tesztelve. Az üzenetellenőrzésnél 4 950 helyett 0 előzményolvasás. |
| 5. | Kumulatív közösségi elszámolás | S02.2 · Kumulatív elosztás a közös futtatóban, független visszajátszás és kontroll 10 000 tárcáig. |
| 6. | A közös prototípusmag leválasztása a történeti kísérletekről | S02.2 · A közös futtató és helyreállítás a történeti futtatóprogramok nélkül működik. A teljes optimalizálás S09-ben marad. |
| 7. | Önálló csomópontok és kulcskezelés | A genezis és a csatlakozás laborban ellenőrzött. Az önálló folyamatok és a kulcskezelés nyitottak. |
| 8. | Ellenséges hálózati környezet biztonsági vizsgálata | A kiesési modell próbái elkészültek. A nyílt hálózat biztonságát ezek nem igazolják. |
| 9. | Valós hardveres teljesítmény- és költségmérés | A C6 szimulációs adatait ellenőriztem. A fizikai mérés az [S06](SPRINTS.md#s06) és az [S07](SPRINTS.md#s07) feladata. |

**Összegzés.** Az UCSN alapjait megtartanám. A gazdasági motor, az igazolható tranzakciós folyamat és a helyreállítási rendszer már jelentős fejlesztési értéket képvisel. A legnagyobb hosszú távú kockázatot a tárcaszámmal és az előzmények hosszával növekvő számítási igényben, valamint a szimuláció és a valódi decentralizált működés közötti különbségben látom. A következő fejlesztéseknél az egyszerűbb állapotkezelésre, az önálló ellenőrizhetőségre és a gazdasági szabályok teljes körű hitelesítésére helyezném a hangsúlyt.

### GitHub-ellenőrzések a vizsgált verzión

Az értékeléskor a [dokumentáció ellenőrzése](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49584523725) sikeresen lezárult, a [három rendszer közös tesztje](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49584523617) még futott. **A 2026. december 15-i rögzítéskor végzett utóellenőrzés szerint a közös teszt is sikeresen befejeződött.**

> **Utóellenőrzés.** Mindkét hivatkozott GitHub-futás sikeres a `197cb2cc` verzión. Codi kilenc javaslata a saját ajánlott sorrendjében maradt. A [sprintnapló](SPRINTS.md#s02) a ténylegesen ellenőrzött eredményeket követi.
