# időközi kiértékelés

**2026. december 15.** · UCSN-Coin · `prototype` · [197cb2cc](https://github.com/neero03gds-a11y/UCSN-Coin/tree/197cb2cccd2717b863a50c42e286138680c95dff)

**Vizsgált változatok** — R2-P9 v1, R2-P9 v2 és DAG-2.

**Módszer** — A közös gazdasági motor, a tranzakciókezelés, a konszenzus, a helyreállítás és a kapcsolódó tesztek statikus kódvizsgálata, valamint a GitHubon tárolt mérési eredmények összevetése. Az értékeléshez külön programot vagy tesztet nem indítottam. A megállapítások a fenti verzióra vonatkoznak. A javaslatok projektgazdai döntésre várnak.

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

### 2.2. A pénzügyi aláírások kötődjenek az adott hálózathoz

A genezishez kötött rendszercím jó alap. A pénzügyi kérelmek aláírásából jelenleg hiányzik a konkrét hálózat és genezis azonosítója. A későbbi önálló hálózatokon minden tranzakcióról egyértelműen meg kell állapítani, hová tartozik.

Az aláírt tartalomban szerepeljen a hálózatazonosító, a genezislenyomat, a protokollverzió, az egyedi tranzakcióazonosító, a választott jutalékkulcs és szükség esetén az érvényességi idő. A három változat összehasonlításához külön gazdasági azonosító tartható meg.

[Rendszercím és genezis](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/system_address.py#L17-L35) · [Kérelem- és döntéshivatkozások](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_canonical.py#L10-L19)

### 2.3. A jelenlegi konszenzus biztonsági határa

A háromból két replikával döntő modell alkalmas a kiesések, megszakítások és újraindítások vizsgálatára. A rosszhiszemű résztvevőkkel szembeni biztonság még nincs igazolva. A szimuláció egy Python-folyamaton belül, nyilvános tesztkulcsokkal és szimmetrikus hitelesítéssel működik.

A következő lépcsőben különálló csomópontfolyamatokat, csomópontonként saját kulcsokat, nyilvános kulcsú aláírás-ellenőrzést és önálló helyi állapotellenőrzést javaslok. A nyílt hálózat előtt formálisan is vizsgálni kell, milyen feltételek mellett maradnak a döntések ellentmondásmentesek, és mikor garantálható a feldolgozás folytatása.

[L2 sorrendi konszenzus](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) · [A labor felépítése](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/network.py#L111-L142)

### 2.4. A 10 blokk/másodperces referencia időkezelése

A gazdasági motor egész másodpercekben számol, és blokkonként szigorúan növekvő időértéket követel. Így egy logikai másodpercen belül legfeljebb egy blokkot tud időbélyegezni. A DAG-referencia másodpercenként tíz kibocsátásra jogosító blokkot feltételez. A készlet- és felezésszámítás ettől még helyes lehet, az ilyen ütemű időbeli működés viszont külön igazolást igényel.

Egész milliszekundumos időkezelést és az azonos időpontra eső események determinisztikus sorrendjét javaslom. Külön próbában ellenőrizném a másodpercenként tíz blokkot a 30 napos ciklushatár átlépésekor is.

[Logikai óra](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/model.py#L32-L40) · [Időegységek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/system_lab/README.md#L87) · [DAG-referencia](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#L19-L30)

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

### 3.2. Kumulatív közösségi elszámolás

A jelenlegi modell blokkonként bejárja a tárcákat, ellenőrzi a jogosultságukat, majd frissíti a követeléseiket. Tízmillió tárcánál, másodpercenként tíz blokkal már egyetlen teljes bejárás blokkonként 100 millió tárcavizsgálatot jelentene másodpercenként.

A korábban felvetett kumulatív modellt vinném tovább. A rendszer tartsa nyilván az egy jogosultra jutó felhalmozott részesedést, az aktuálisan jogosult tárcák számát, tárcánként az utolsó elszámolási állapotot és a megszerzett, de még ki nem fizetett követelést.

Az egyéni elszámolás jogosultságváltozáskor, kifizetéskor vagy tárcaműveletkor történhetne. A lejáratokat időrendben kell feldolgozni. A jelenlegi motor maradjon összehasonlítási alap a jogosultsági határok, a kerekítési maradékok és a megszerzett követelések ellenőrzéséhez.

[Jelenlegi kiosztás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/simulations/computational/daily_simulator/wallet.py#L138-L173) · [A december 9-i elszámolási javaslat](https://github.com/neero03gds-a11y/UCSN-Coin/blob/197cb2cccd2717b863a50c42e286138680c95dff/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#L242-L246)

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

## 5. Javasolt fejlesztési sorrend

| Prioritás | Feladat |
|---:|---|
| 1. | A tranzakciós aláírás teljes gazdasági adattartalma és hálózathoz kötése |
| 2. | Üres és elutasított kötegek, megszakított helyreállítás |
| 3. | Milliszekundumos konszenzusidő |
| 4. | A rendszerállapot frissítése a változásokból |
| 5. | Kumulatív közösségi elszámolás |
| 6. | A közös prototípusmag leválasztása a történeti kísérletekről |
| 7. | Önálló csomópontok és kulcskezelés |
| 8. | Ellenséges hálózati környezet biztonsági vizsgálata |
| 9. | Valós hardveres teljesítmény- és költségmérés |

**Összegzés.** Az UCSN alapjait megtartanám. A gazdasági motor, az igazolható tranzakciós folyamat és a helyreállítási rendszer már jelentős fejlesztési értéket képvisel. A legnagyobb hosszú távú kockázatot a tárcaszámmal és az előzmények hosszával növekvő számítási igényben, valamint a szimuláció és a valódi decentralizált működés közötti különbségben látom. A következő fejlesztéseknél az egyszerűbb állapotkezelésre, az önálló ellenőrizhetőségre és a gazdasági szabályok teljes körű hitelesítésére helyezném a hangsúlyt.

### GitHub-ellenőrzések a vizsgált verzión

Az értékeléskor a [dokumentáció ellenőrzése](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49584523725) sikeresen lezárult, a [három rendszer közös tesztje](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49584523617) még futott. **A 2026. december 15-i rögzítéskor végzett utóellenőrzés szerint a közös teszt is sikeresen befejeződött.**
