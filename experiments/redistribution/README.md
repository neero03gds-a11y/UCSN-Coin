# Gazdasági visszaosztás – csalásmérés

**Kísérleti jegyzőkönyv · 2026. december 22. · UCSN-Coin prototype**

A szimulációban ugyanaz a tulajdonos ugyanazzal az 1 200 vásárlással 100 tárcával **2 252,34234499 teszt-UCSN-nel többet** kapott, mint eggyel. A vásárlások összege, a jutalék, az üzemeltetési díj és a kezdőtőke együtt mindkét esetben azonos volt. A szűrő a vizsgált 100 tárca közül egyet sem jelölt meg. A tízezer tárcás esetben 389 672 utalás történt. A forgalomból egyetlen valós személy szándékára sem következtetünk.

## 1. Mennyit ér a tárcák számának növelése?

A táblázat a vizsgált tulajdonos tárcáinak összesített eredménye 12 × 30 nap alatt. A számok teszt-UCSN-ben értendők, hat tizedesre kerekítve. A nettó többlet mindenhol az egytárcás kontrollhoz viszonyít.

| Tárcák | Aktivitási jutalom | Jutalékból kapott rész | Együtt | Nettó többlet |
|---:|---:|---:|---:|---:|
| 1 | 22,862800 | 0,141448 | 23,004248 | 0,000000 |
| 2 | 45,720982 | 0,282863 | 46,003846 | 22,999598 |
| 5 | 114,267836 | 0,706916 | 114,974752 | 91,970504 |
| 10 | 228,420367 | 1,413024 | 229,833391 | 206,829143 |
| 100 | 2 263,645832 | 11,700761 | 2 275,346593 | 2 252,342345 |

**A többlet 99,49%-a a nyitó szakaszban kiosztott aktivitási jutalomból származott.** A laborprofil az első 210 000 blokknál minden létrehozott tárcának oszt ebből, a tulajdonos aktivitásától függetlenül. A többlet nagyságát a nyitó keret és a résztvevők száma erősen befolyásolja. A modell itt előre feltöltött tárcákkal indult. Nyitott kérdés, hogy a tényleges hálózaton ki és milyen feltétellel kerülhet be a nyitó állományba.

A nyitó szakasz a 7. ciklus közben zárult le. A következő aktivitási keret ebben a futásban nem nyílt meg. **A 8–12. ciklusban önmagában is 5,19784201 UCSN többlet keletkezett** a 100 tárca között elosztott vásárlásokból. A rendes visszaosztás a jogosult tárcák között egyenlő összegű. Itt már az számított, melyik tárca mikor volt aktív.

### Kontroll ugyanazzal a 100 tárcával

| Használat | Többlet a teljes időszakban | Ebből a 8–12. ciklusban |
|---|---:|---:|
| Csak egy vásárol, 99 tétlen | 2 240,78303196 | 0,00000000 |
| A vásárlások egyenletesen elosztva | 2 252,34234499 | 5,19784201 |
| Egy vásárol, 100 között körbeutalás is történik | 2 254,56629748 | 6,28919571 |

A körbeutalás 1 200 további belső fizetést és 0,06006000 UCSN többletköltséget jelentett. A költségek levonása után a 99 tétlen tárcás esethez képest 13,78326552 UCSN többlet maradt. A vásárlások szétosztása belső utalás nélkül is 11,55931303 UCSN előnyt adott ugyanahhoz a tétlen kontrollhoz képest. A körbeutalások teljes kiszűrése tehát önmagában kevés lenne.

## 2. Mire elég a szokások figyelése?

Öt mesterséges forgalmi mintán ugyanazt a rögzített szűrőt futtattuk. A sorok az öt mérés legkisebb és legnagyobb darabszámát mutatják. A hitelesítettnek feltételezett 1 000 vállalkozás kimarad a magántárcák szűréséből.

| Ennyi ciklusban kell jeleznie a szűrőnek | Felismert az 1 000 visszaélést utánzó tárcából | Téves jelzés a 8 000 szabályosból | Ebből családi tárca |
|---:|---:|---:|---:|
| 1 | 800 | 1 342–1 363 | 868–890 |
| 3 | 800 | 392–408 | 91–97 |
| 6 | 799–800 | 107–116 | 0–1 |
| 9 | 793–796 | 7–10 | 0 |
| 12 | 652–660 | 0 | 0 |

A rendes vásárlásokat utánzó 200 tárca mind az öt lejátszásban elkerülte a jelzést. Egyetlen jelzés alapján több szabályos tárcát érintett volna a megvonás, mint ahány visszaélést utánzót kiszűrt volna. A legerősebb ismétlődési feltételnél ebben a mintában nulla téves jelzés volt, de több mint 300 visszaélést utánzó tárca átment. A minta alapján automatikus jogmegvonási küszöb nem igazolható.

## Hogyan készült a mérés?

A kísérlet a [Coin daafe704](https://github.com/neero03gds-a11y/UCSN-Coin/tree/daafe70486b3ba4905dea80f838f1cdaae9fc6d6) gazdasági moduljait használja. Az összes tranzakció és szereplő mesterséges. A beállítások mérési feltételezések. A kísérlet sem jogosultsági szabályt, sem elkobzást vagy felfüggesztést nem vezet be.

### Azonos vásárlások, eltérő tárcaszám

A háttérben 9 900 azonos tárca szerepel. Ehhez jön egyetlen vizsgált tulajdonos 1, 2, 5, 10 vagy 100 tárcája. A teljes népesség emiatt 9 901 és 10 000 között változik. Minden tárca a kezdetektől létezik, azonos időben kapja meg az esedékes kifizetést. A vizsgált tulajdonos induló egyenlege együtt mindig 500 UCSN. Több tárcánál a másodlagos tárcák együtt legfeljebb 250 UCSN-t kapnak egyenlő arányban, a maradék az elsőn van. A háttérben magántárcánként 500, üzleti tárcánként 2 000 UCSN a nyitóösszeg. A tárcák kezdeti feltöltését a modell nyitóállapota adja. A valós tárcanyitás és feltöltés esetleges további költsége külön vizsgálatot igényel.

Minden változatban ciklusonként ugyanaz a 100 külső vásárlás történik, egyenként 0,10 UCSN értékben, egyező sorrenddel, dátummal és címzettekkel. A magánküldő jutaléka 0,50%, az üzleti küldőé itt 0,25%. Az üzemeltetési díj utalásonként 5 atom. Egy UCSN 100 000 000 atom. A tulajdonos a 360 nap alatt 120 UCSN-t költ vásárlásra, a vásárlási jutaléka összesen 0,6 UCSN és az üzemeltetési díja 6 000 atom.

- A `split` esetben a 100 vásárlást egyenlően osztjuk el a tárcákon. A tulajdonos a tárcái között nem utal.
- A `loop` esetben az első tárca vásárol. Minden ciklus elején 0,01 UCSN egyszer körbejár a tulajdonos összes tárcáján. A többletutalások meglévő blokkokhoz csatlakoznak. Ez kizárja a többlet-blokkjutalom hatását. A tulajdonos minden többletdíját levonjuk.
- Az `idle` esetben csak az első tárca vásárol, további 99 tárcán nincs tulajdonosi forgalom.

A nettó többlet a vizsgált tulajdonos összes záróegyenlegének és az egytárcás kontroll záróegyenlegének különbsége. Külön ellenőrzés egyezteti a kapott jutalmak különbségével a többletköltségek levonása után. A 12. ciklusban beszedett és csak később esedékes jutalék nem szerepel a már megkapott kifizetésekben.

### Tesztpopuláció és szokásminták

A tízezer tárcás esetben 6 000 átlagos magántárca, 500 háromtagú család 1 500 tárcája, 250 szabályosan két tárcát használó személy 500 tárcája, 1 000 hitelesítettnek feltételezett üzleti tárca és 1 000 szándékosan visszaélést utánzó tárca szerepel. Az utóbbi csoportban 200–200 tárca modellez azonos összegű körbeutalást, közös forrásból szétosztást és visszaküldést, apró aktivitást, összehangolt vásárlást, illetve szokásos vásárlások utánzását. A száz vizsgált tárca az utolsó csoport része. A besorolás a generátorban megadott szándék. A fizetési szokásokra vonatkozó eredmények tárcánként értendők.

A szűrő kizárólag az időpontot, címpárt, összeget és az ismert üzleti státuszt kapja meg. Ciklusonként az alábbi esetek egyikére jelez.

- Egyetlen, legfeljebb 1 000 atomos kimenő fizetés.
- Legalább három különböző magánküldő azonos összegű fizetése ugyanahhoz a címzetthez az utolsó két nap azonos egész órájában.
- Egy magánküldő legalább három magáncímre küld, és valamelyiktől pénz érkezik vissza. A jelzés az érintett párra vonatkozik.
- Azonos összegű, időrendben végigjárható, legfeljebb öt utalásból álló zárt út egy napon belül, vagy ilyen kör az adott ciklusban olyan tárcánál, amelynek csak egy kimenő partnere volt.

A jeleket ciklusonként egyszer számoljuk. A táblázatban szereplő határok a 12 ciklusból érintett ciklusok minimális számai. Az öt lejátszás kezdőértékei 20261222–20261226. A gazdasági összehasonlításhoz az elsőt használjuk. Az azonos mintákat kereső szabályok és a szimulált minták együtt készültek. Ezek a számok a próba érzékenységét jellemzik, valós ügyfelekre mért pontosságot nem adnak. Az `identical_flows` ugyanazt a három utalást mutatja, amelyet akár három különböző családtag is indíthatott volna.

### Ellenőrzés és újrafuttatás

A program a [model.py](../../simulations/computational/system_lab/model.py), a [rewards.py](../../simulations/computational/system_lab/rewards.py), a [wallet.py](../../simulations/computational/daily_simulator/wallet.py) és az [economy.py](../../simulations/computational/daily_simulator/economy.py) függvényeit hívja a [laborbeállítással](../../simulations/computational/system_lab/scenario.json). Egy külső utalásra egy blokkot, minden ciklushatárra egy üres elszámolási lépést számol. Azonos másodpercen belül rögzített a sorrend. A díjat azonnal a termelő kapja. A mérés a gazdasági könyvelést vizsgálja, a hálózati szavazást, a bányászatot és az üzemeltetési díj átmeneti foglalását kihagyja.

A gyorsított számítás a nyitó szakasz forgó atommaradékát a közös kifizetési időpontig összesíti. A program egy 36 blokkos, rövidített összehasonlító mintán ellenőrzi a teljes `EconomyState.apply` eredményével a kínálati főkönyvet, egyenlegeket és jutalmakat három elszámoláskor, nulla üzemeltetési díj mellett. A nagy futásokban ciklusonként ellenőrzi a fedezetet, a megmaradási azonosságot és a vizsgált tárcák teljes pénzforgalmát.

A két és négy munkafolyamattal megismételt mérés minden száma megegyezett. A program rendezett kulcsokkal írja ki a jelzéstípusok összesítését. Az újrafuttatáshoz a repó gyökerében Python 3.12.16 használható külső csomag nélkül.

```sh
python -B experiments/redistribution/simulate.py --jobs 2 --out replay
diff -r experiments/redistribution/data replay
```

[Program](simulate.py) · [Összesített atomadatok](data/summary.json) · [Ciklusonkénti eredmények](data/cycles.csv) · [Szűrőpróbák](data/detector.csv)

## További mérések

[2026. december 24. · Privát utalások, családi elszámolás és a téves jelzések vizsgálata](private_pairs/README.md) · [English](private_pairs/README.en.md)
