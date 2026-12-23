# Privát utalások és családi elszámolás

**ECO-R005 · 2026. december 24. · Szintetikus kísérlet** · [English](README.en.md) · [Coin S08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/266fc2d9cba542213c01c5152f2f97104295b445/docs/prototype/SPRINTS.md#eco-r005-pairs) · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/aa396d26b1ab822b89e339df90f4907658d402f4/docs/hu/05_SPRINTEK.md#eco-r005-pairs)

A vizsgált mintákban a fizetési irány, időzítés és összeghasonlóság együtt többet mondott a puszta darabszámnál. **A szándék azonban azonos főkönyvi adatokból nem állapítható meg.** Ezer szabályos költségmegosztásnak volt egy-egy azonos, mesterséges forgalomként címkézett párja a félretett tesztben. Minden vizsgált beállítás páronként egyező választ adott.

Nincs valós ügyféladat, hálózati futás, jogosultsági döntés vagy elfogadott riasztási küszöb. A címek típusa és a teljesítés státusza mesterséges bemenet. Egy megfigyelés egy teljes éves eseménysor. Egy találat nem azonos egy csaló személlyel. A modell nem számol visszaosztást, nettó nyereséget vagy személyazonosságot.

## Három cél ugyanazon a félretett mintán

Minden oszlop egy külön választási célt követ. Az első kettő a felismerést maximalizálta úgy, hogy a hangolási mintán minden szabályos csoportban legfeljebb 1%, illetve 5% lehessen a téves jelzés. A harmadik egyenlő súllyal értékelte a szabályos és a mesterséges esetek helyes besorolási arányát. A határok kísérleti értékek. A tesztben a csoportonkénti korlát már nem garantált.

| Jelzett éves minták | 1%-os cél | 5%-os cél | Kiegyensúlyozott |
|---|---:|---:|---:|
| Családi támogatás, 1 000 | 0 | 0 | 0 |
| Közös számlák rendezése, 1 000 | 0 | 1 | 160 |
| Költségmegosztás, 1 000 | 17 | 55 | 322 |
| Megelőlegezett kiadás visszafizetése, 1 000 | 0 | 19 | 329 |
| Három rokon egymás közti elszámolása, 1 000 | 4 | 21 | 179 |
| **Téves jelzés / 5 000** | **21 (0,42%)** | **96 (1,92%)** | **990 (19,80%)** |
| Mesterséges oda-vissza utalás, 1 000 | 224 | 397 | 775 |
| Háromtárcás kör, 1 000 | 437 | 545 | 807 |
| Késleltetett visszautalás, 1 000 | 0 | 179 | 731 |
| Költségmegosztással azonos forgalom, 1 000 | 17 | 55 | 322 |
| **Felismert / 4 000** | **678 (16,95%)** | **1 176 (29,40%)** | **2 635 (65,88%)** |
| **Kihagyott / 4 000** | **3 322** | **2 824** | **1 365** |

A kiegyensúlyozott pontosság a csak gyakoriságot használó, hangoláskor kiválasztott szabálynál 49,97%, a kiválasztott időalapú 24 órás változatnál 63,61%, a véletlen erdőnél 73,04% volt. A szigorú cél mellett a ténylegesen mért 17/1 000 téves költségmegosztási jelzés már túllépte az 1%-ot. Az eredmény erősen függ a generátortól. A stresszpróbában a két oldal időzítési és összegeloszlását közelítettük. A kiegyensúlyozott pontosság 62,62%-ra esett.

A 4 000 mesterséges minta szándékosan nagy arány. Szemléltetésül, ha a gyakoriságuk csak 1% volna, és a szigorú változat itt mért találati és hibaaránya változatlan maradna, a jelzések mintegy 29%-a tartozna a keresett osztályhoz. Ez feltételes számítás, valós gyakoriságot nem mértünk.

## Külön családi próba

A kiválasztott szabályokat újabb hangolás nélkül három külön mintára alkalmaztuk. Mindhárom beállítás ugyanazt adta.

| Szabályos háztartásmodell | Jelzett / 1 000 |
|---|---:|
| Az egyik fél kezeli a közös kasszát és szükség szerint utal a másiknak | 0 |
| Felváltva fizetnek, a másik fél 1–7 nap múlva rendezi a rá eső részt | 0 |
| Két külön kötelezettség miatt havonta háromszor, 5–180 percen belül pontosan azonos összeget utalnak egymásnak | 1 000 |

Mindegyikben szerepel szülői zsebpénz és nagyszülői támogatás is. A munkabér, a rezsi és a bolti fizetés szervezeti végponttal nem változtatta meg a privát mutatókat. A harmadik eset szándékosan szélsőséges ellenpélda. Nem állítjuk, hogy a családok körében gyakori.

## Mit mértünk?

1. **Alappróba.** Hét forgatókönyv egyenként 1 000 mintával. Mindegyikben 360 nap, 96 elszámolt tétel és 96 000 000 atom bruttó forgalom, ebből 24 közös háttérutalás. A bolti kontrollban csak a háttér privát. A hibás és duplikált bemenetek a terhelésen felüli próbák. A tételazonosító egyszer számít. Azonos azonosítóhoz tartozó ellentétes végleges adatok hibát adnak. Az irányonkénti darabszám, összeg, tételazonosító és az első szigorúan későbbi ellenirányú teljesítésig eltelt percek az [első mintákban](data/examples.json) ellenőrizhetők. A hiányzó folytatás értéke null. A hatórás ablakban legalább 12 oda-vissza pár 953 mesterséges és 760 szabályos költségmegosztási esetet jelzett, a háromtárcás körökből egyet sem. A háromszereplős vizsgálat hozzáadásával 446 kör vált láthatóvá. [Alappróba](data/grid.csv)
2. **Új minták a hangoláshoz.** Kilenc forgatókönyvvel 9 000 tanító, 7 200 hangolási, 9 000 teszt- és 4 500 stresszminta készült. A csoportok véletlenmagjai elkülönülnek. Egy csoport közös háttérforgalma és az azonos eseménysorú ikerpár egy felosztásban marad. A 96 utalásból 72 a vizsgált minta része. A címkék a generátorból jönnek. A gyors teljesítés valószínűségét és az összegek hasonlóságát a program a RANGES feltételezései szerint változtatja, nem megfigyelt családi statisztikák szerint. A késleltetett csoportban ritkább a gyors válasz. A kontrollok tartalmaznak gyors és hasonló összegű rendezést is.
3. **Mintaillesztés.** A → B → A és A → B → C → A útvonalakon lépésenként az első szigorúan későbbi teljesítést vesszük. A teljes időtartamra 1, 6, 24, 96 és 168 órát, a legnagyobb és legkisebb összeg eltérésére a legnagyobb összeg 5, 20 és 100 százalékát próbáljuk. A zárási idő szerint elsőként befejezett, fel nem használt tételekből álló utakat számoljuk az adott címcsoporton és beállításon belül. Ennek maximuma és az irányonkénti gyakoriság maximuma együtt 31 bemenet. Az eljárás mohó, egyes átfedő útvonalakat kihagyhat. A pénz eredetét nem követi.
4. **Kiválasztás.** Gyakoriság, öt időablakos szabály, két döntési fa és egy 80 fás véletlen erdő versenyzett. A szűrő nem kap nevet, szándékot vagy mintasorszámot. A hangolási eredmény alapján rögzítettük a modellt és a vágási pontokat a teszt megnyitása előtt. A három célhoz ugyanaz a modell nyert különböző határokkal. A pontszám nem hitelesített csalási valószínűség. [Beállítások](data/selection.json) · [Összes mérés](data/evaluation.csv) · [Családi kontroll](data/household.csv)

## Megismétlés

A repó ezen alkönyvtárából CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0 és scikit-learn 1.8.0 mellett két futás fájljai bájtra megegyeztek. A scores.csv minden alapminta pontszámát helyben állítja elő.

```sh
python -B simulate.py replay
python -B optimize.py replay
python -B household.py replay
for f in data/*; do cmp "$f" "replay/$(basename "$f")" || exit 1; done
```

A modell kizárólag kísérleti összevetésre szolgál. A tesztek alapján a minta legfeljebb felülvizsgálati jelzésként értékelhető. Az első negatív voksra vonatkozó sprintkövetelmény változatlan. A megfigyelt minta önmagában nem igazolja a visszaélést.
