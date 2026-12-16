# Q15 · Mennyi előzményből mérjük a bányászati ágak aktivitását?

2026-12-16 · [Előző háromalgoritmusos próba](Q15_MULTI.md) · [Futtató](q15_windows.py) · [Mérési adatok](q15_windows.csv) · [Független ismétlés](q15_windows_holdout.csv)

A BTC-AuxPoW, GPU-s KAWPOW és CPU-s RandomX ágak a korábbi kísérlet ellenőrző modelljében szerepelnek. Egy ág az adott elfogadott blokk előtt akkor számít aktívnak a súlyok újraszámításánál, ha az előző W blokk valamelyikét ő nyerte. Munkát akkor is adhat be, ha kimaradt az ablakból. Az ág saját nehézségét a saját következő találata frissíti. A vizsgálat szimuláció, a forrásadatok feltételezett effektív találati ráták.

## Mérési feltételek

- Alappróbánként 4 mag × 192 független pálya, mindegyiken 512 blokk pool nélkül, 512 belépő BTC-poollal, 512 a kiesése után. A 9× és 27× BTC-kapacitást a változatlan helyi referencia-kapacitáshoz viszonyítjuk. A véletlen mintavétel miatt a CPU- és GPU-s tüköresetek eredményei enyhén különbözhetnek; a szabály ugyanaz.
- A négy elsődleges eset helyi GPU:CPU megoszlása 60:40, 90:10, 99:1 és 1:99, a pool 9× kapacitású. További próbák: 27× pool az 1%-os CPU-ág mellett, illetve a BTC-pool érkezésekor a CPU vagy a GPU kapacitása 0,4-ről 0,004 egységre esik, a másik ág 0,6 marad. A gyengébb ág ezután is folyamatosan dolgozik.
- Helyreállást akkor erősítünk meg, amikor három egymást követő, nem átfedő nyolcblokkos csoport mindegyikében a pályák összesített átlagos blokköze 0,9–1,1 T közé esik. Az első ilyen 24 blokk végének magasságát és az odáig eltelt átlagos időt mérjük. Ez hálózati átlagra vonatkozó, visszatekintő mérőszám. Egyetlen futásban nagyobbak az ingadozások, és a későbbi visszaesést ez a feltétel megengedi.
- Téves inaktivitás a ténylegesen működő gyenge ág kimaradása az aktivitási ablakból. A százalék nevezője a megfigyelt blokkok és a pályák szorzata. A rangsorolás feltétele az első 128 blokkban legfeljebb 5%, az utolsó 256 blokkban legfeljebb 1% téves inaktivitás, és az utolsó 256 blokk gyengeági részesedése a célérték körüli ±1 százalékponton belül. A cél három aktív ágnál egyharmad, kettőnél egyketted. A feltételeket mind a négy elsődleges eset mindkét átmenetében ellenőriztük.
- A megfelelők között a legrosszabb helyreállási blokkszám, majd a legrosszabb eltelt idő a rangsor alapja. Ezek a küszöbök mérési döntések. A második magsorozat (602–605) megismétli mind a hét esetet. A 36, 40 és 44 blokkos köztes méret az első tíz ablak lefutása után került a vizsgálatba; a rangsorolási kritériumok azonosak.

## Eredmények

Az alábbiak a négy elsődleges eset maximumai oszloponként. A kimaradási mutatók a két átmenet első 128 blokkjára vonatkoznak. A „>512” jelölés azt jelenti, hogy valamelyik esetben a szakasz végéig sem volt megerősített helyreállás.

| Ablak | Belépés (blokk) | Kiesés (blokk) | Belépés (T) | Kiesés (T) | Téves inaktivitás (%) | Ismétlés (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | >512 | 24 | — | 23,4 | 39,65 | 40,05 |
| 8 | 360 | 48 | 281,5 | 55,7 | 21,39 | 22,56 |
| 12 | 136 | 72 | 85,7 | 84,4 | 13,82 | 14,51 |
| 16 | 128 | 72 | 81,8 | 86,9 | 10,11 | 10,42 |
| 24 | 120 | 80 | 75,6 | 99,0 | 7,01 | 6,71 |
| 32 | 120 | 80 | 74,9 | 102,7 | 5,41 | 5,15 |
| 36 | 120 | 88 | 75,0 | 112,9 | 5,15 | 4,66 |
| 40 | 120 | 88 | 75,0 | 114,7 | 4,82 | 4,48 |
| 44 | 120 | 96 | 75,0 | 124,9 | 4,57 | 4,04 |
| 48 | 120 | 96 | 75,0 | 126,9 | 4,34 | 3,79 |
| 64 | 120 | 120 | 75,0 | 159,2 | 3,14 | 3,28 |
| 96 | 120 | 160 | 75,0 | 215,4 | 2,33 | 2,39 |
| 128 | 120 | 176 | 76,0 | 247,0 | 1,58 | 1,81 |

**Jelölt.** A 9× alappróbákban a 40 blokkos ablak volt a leggyorsabb, amely mindkét magsorozatban megfelelt. A 36 blokkos az első sorozatban éppen átlépte az 5%-os határt. A 27× pool és az 1%-os CPU együttes esete mellett a 40, 44 és 48 blokkos ablak első 128 blokkjában a gyenge ág rendre 5,39%, 5,02% és 4,83% téves inaktivitást mutatott (független ismétlés: 4,73%, 4,50%, 4,20%). A 48 blokkos ablak a legrövidebb vizsgált méret, amely mindkét magsorozatban a határon belül maradt a 9× és 27× esetekben. A 64-es további védelmet adott, de lassabban reagált a kiesésre. A 48-as jelölt választása az erősebb pool esetét is figyelembe veszi; nem univerzális optimum. A 44 és 48 közötti különbség kicsi az ismétlések szóródásához képest.

**Gyenge ág.** A 48-as ablak, 9× pool és állandó 99:1 vagy 1:99 helyi megoszlás mellett az első 128 blokkban a gyenge CPU/GPU körülbelül 23%-ot, az utolsó 256 blokkban 33% körüli arányt ért el. Az első magsorozatban kiesés után az utolsó 256 blokkban a két tüköreset 49,96% és 50,05% gyengeági részesedést ért el. Az elsődleges esetekben a gyorsaság és az inaktivitás a blokkidő és az ág láthatóságának külön mérőszámai.

**Hirtelen teljesítményvesztés.** Ha a helyi ág 100-szor gyengébb lesz pontosan a BTC-pool belépésekor, a 48-as ablak az első 128 blokk mintegy felében inaktívnak tekinti, pedig végig dolgozik. Az 512 online blokk alatt a pályák 8,3–11,1%-ában egyszer sem nyert a meggyengült CPU vagy GPU (két magsorozat és két tüköreset). Az utolsó 256 blokkban az aránya csak 13,1–13,6%. Az ablak hosszabbítása nem ad új jelet az első saját találat előtt; a célérték addig a korábbi teljesítményhez igazodik. Következő külön vizsgálat lehet az igazolt részmunka Q17-ben már vizsgált jelzésének felhasználása. Ezt a lehetséges megoldást itt nem teszteltük.

**Méltányosság.** Az algoritmusonkénti harmadolás választott részvételi cél. Minden csomópont azonos nyilvános szabállyal ellenőrizheti, egy ágon belül azonos feltételű igazolt munka azonos súlyú maradhat. Az algoritmusok között ezzel eltérhet az egységnyi energia vagy beruházás hozama. Az ág részesedése nem azonos a háztartásokéval; egy pool több ágon is részt vehet. A Q19 poolon belüli díjazás és a blokk létrehozásának esélye külön döntés. A protokollparaméterek még nyitottak.

## Reprodukció

Az előző 64-es kontroll teljes JSON-kimenete byte-ra egyezett az eredetivel. Az alappróba 64-es ablakának első nyolc és utolsó 256 blokkos időátlaga és gyengeági záró részesedése mindkét átmenetben egyezett a korábban közzétett kontrollal. Python 3 és NumPy 2.3.5, az experiments/mining könyvtárból:

```sh
python q15_windows.py > /tmp/ucsn-q15-windows.csv
python q15_windows.py --holdout > /tmp/ucsn-q15-windows-holdout.csv
cmp q15_windows.csv /tmp/ucsn-q15-windows.csv
cmp q15_windows_holdout.csv /tmp/ucsn-q15-windows-holdout.csv
```

## English

Thirteen trailing-block windows, seven capacity scenarios and two independent sets of 768 paths were simulated. The 40-block window was the fastest common qualifying candidate for a 9× pool. At 27×, 48 was the shortest tested window keeping the early false-inactive share below the illustrative 5% threshold on both seed sets. It confirmed recovery after pool exit within 96 blocks in the primary cases, versus up to 120 for the 64-block window. Equal per-algorithm block shares are a policy choice. They preserve participation of different algorithms but do not imply equal energy returns or independent ownership. A simultaneous hundredfold collapse in a local lane's capacity still left roughly one in ten paths without a win for that lane throughout the 512-block online phase. No production parameter or hardware performance was established.

<a id="v2"></a>
## A 48 blokkos szabály a v2-ben

A `q15-active48-v2-lab-v1` v2-profilban minden ág külön célértéket kap. A blokkot az eredeti feladat célértékével ellenőrizzük. A véglegesítéskor csak a nyertes ág célértéke változik. A számításhoz a megelőző 48 véglegesített bányászott blokkban képviselt különböző ágak számát használjuk. Az üres lezárás nem lépteti az ablakot. Az egy lezárásba kerülő bányászott blokkok a hitelesített sorrendben számítanak. A 48 blokkon át kimaradó ág az utolsó saját célértékével térhet vissza.

A laborban a célzott hálózati blokköz T = 1 s. A kezdő célérték mindhárom ágon 2²⁴⁸ − 1. Az ág első találata rögzíti a kezdőidőt. Minden későbbi találatnál a saját előző találat óta eltelt mediánidőt elosztjuk az aktív ágak számával. Az így kapott időből legfeljebb 8T-t veszünk figyelembe, majd levonunk 1T-t. Az ág az időeltéréseket hatod-ezredmásodpercekben összegzi. A szorzó a Q17 szabályát követi, 8T felezési idővel és 1/256 oktávra lefelé kerekített kitevővel. A blokkellenőrzés és a napló újraszámolása egész számokkal történik. A mérésben a következő találat valószínűsége mindig a ténylegesen kiszámolt új célértéktől függ.

**Poolbelépés és -kiesés.** Esetenként 768 független pálya, pályánként háromszor 512 blokk. A változatlan helyi kapacitás megoszlása az alapesetben GPU 60%, CPU 40%. A BTC-pool működés közben a két helyi ág együttes induló effektív kapacitásának kilencszeresét adja hozzá. A kontrollban ugyanazokat a véletlen számokat és egy közös célértéket használtunk. A százalékok az adott szakasz bányászott blokkjainak megoszlását mutatják. [Futtató](q15_active48_capacity.py) · [Blokkszámok és átlagok](q15_active48_capacity.json)

| Szakasz | Átlagos blokköz (T) | BTC-AuxPoW | GPU / KAWPOW | CPU / RandomX |
|---|---:|---:|---:|---:|
| Belépés előtt, utolsó 256 blokk | 1,000 | 0% | 50,03% | 49,97% |
| Belépés után, első 8 | 0,120 | 88,04% | 5,40% | 6,56% |
| Pool működik, utolsó 256 | 1,003 | 33,32% | 33,33% | 33,35% |
| Kiesés után, első 8 | 1,505 | 0% | 50,13% | 49,87% |
| Kiesés után, utolsó 256 | 1,003 | 0% | 50,05% | 49,95% |

A blokkidő visszaállását belépés után a 120., kiesés után a 96. blokknál erősítette meg a három egymást követő nyolcblokkos csoport ±10%-os feltétele (75,0 és 126,8 T eltelt idő). A közös célértékű kontrollnál ez 72 és 48 blokk volt, de az első BTC nélküli blokkra átlagosan 10,05 T-t kellett várni. Az ágankénti szabállyal ugyanez 1,51 T. A kontrollban a pool működése alatt a záró megoszlás BTC 89,96%, GPU 6,04%, CPU 4,00%.

Az 1%-os helyi induló kapacitású CPU-ág a pool működése alatt az utolsó 256 blokk 33,02%-át, kiesése után 49,96%-át adta. Az 1%-os GPU-ág tükörpróbájában 33,23% és 50,05% adódott. A gyenge ág felzárkózása időbe telt. A pool belépése előtti 512 blokk utolsó felében az 1%-os CPU 39,43%-nál, az 1%-os GPU 39,44%-nál járt. Ezek feltételezett effektív találati rátákkal mért algoritmusonkénti blokkarányok. A részt vevő háztartások számát, energiaigényét és bevételét a modellből nem lehet meghatározni.

A folyamatos és az újraindított v2-próba ugyanazt az 55 bányászott blokkot és egy üres lezárást dolgozza fel. A próba minden blokknál ellenőrzi a három replika és a két naplóból felépített csomópont egyezését, az ágak célértékeit és a blokkonként egyszer járó 50 UCSN alapjutalmat. Mindhárom ágon külön ellenőrzi a változás után talált bizonyítékot a korábbi kezdő célértékkel is. A rögzített sorrendben 49 BTC-, 3 KAWPOW- és 3 RandomX-blokk összesen 2750 UCSN alapjutalmat eredményezett. Az 56. lezárás azonosítója `2c8914662382006f456af2fec1eed4ef733bf494e2651aae7f39093cc98cfb54`.

A Bitcoin Core regtest négy egymást követő BTC-szülőblokkot fogadott el három különböző UCSN-célérték mellett. A három replika naplója és egyenlege egyezett. A Bitcoin Core leállítása után a helyreállított csomópont a beágyazott bizonyítékokból ugyanezt az eredményt számolta ki.

**Reprodukció.** A repó gyökeréből a `python -B -m experiments.mining.q15_active48_capacity` parancs a fenti mérések JSON-adatait állítja elő. A v2-próbához a [natív ellenőrzőkönyvtárak](Q15_MULTI.md) szükségesek. Az `experiments/mining` mappából a `python -B -m unittest -v test_q15_active48` futtatja a határeseteket, a folyamatos bányászatot, a visszatérés előtti folyamat-újraindítást és a két naplóból végzett független helyreállítást. [V2-szabály](q15_active48.py) · [Integrációs próba](test_q15_active48.py)

### English · v2

The opt-in v2 profile binds three independent targets and a trailing 48-mined-block activity window into genesis. Empty checkpoints do not advance it. The next valid block on a returning lane uses its original target. The test compares continuous execution against a cold restart and a fresh two-journal rebuild, checking every target against an independent decimal oracle. The paired capacity experiment uses the same integer transition as the node. With a 9× BTC pool, the first eight blocks averaged 0.120 T on entry and 1.505 T on exit. Settled online block shares were BTC 33.32%, GPU 33.33%, CPU 33.35%. After exit GPU and CPU reached 50.05% and 49.95%. Block time satisfied the three-bin recovery condition at 120 and 96 blocks respectively. This experiment models effective capacity; it does not measure mining devices.
