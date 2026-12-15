# UCSN Coin – Matematikai és gazdasági koncepciótanulmány

**2026-12-15** · [M06 és M08 módosítása](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) · Mindkét első ciklusban 33% a bányászoké, 67% a közösségé, előzetes aktivitás nélkül is. A későbbi aktiváláshoz legalább 10% jutaléknövekedés kell.

**Verzió:** 0.1 · **Dátum:** 2026. december 7. · **Azonosító:** M01–M10  
**Státusz:** elfogadott elvek szintézise, szimuláció előtti kutatási alap; nem INTEGRATED.  
[English](../en/2026-12-07_mathematical_economic_concept.md) · [Interaktív kalkulátorok (HTML)](../tools/2026-12-07_M01-M10_calculators.html)

## 1. Bevezetés és a tanulmány célja

Az UCSN Coin matematikai és gazdasági koncepciójának célja olyan decentralizált közösségi gazdaság létrehozása, amely véges pénzkészlet mellett is képes folyamatos gazdasági körforgást, közösségi értékelosztást és hosszú távú hálózati önfenntartást biztosítani. A rendszer nem a vagyon felhalmozásának korlátozására, hanem az aktív gazdasági részvétel ösztönzésére épül. A tulajdon feletti szabad rendelkezés, a gazdasági szereplők egyenlősége, az önkéntesség és a közösségi felelősségvállalás a matematikai szabályozásban is közvetlenül érvényesítendő filozófiai alapelvek.

A koncepció meghatározó sajátossága, hogy a véges eredeti pénzkészlet kibocsátásának befejezése nem jelenti szükségszerűen a bányászat gazdasági szerepének megszűnését. A tranzakciók során keletkező jutalékok újrabányászható készletté alakításával olyan folyamatos gazdasági körforgás jöhet létre, amely az eredeti pénzkészlet teljes kitermelése után is gazdasági alapot biztosíthat a hálózat fenntartásához és a közösségi értékelosztáshoz.

A tanulmány az eddigi elfogadott elveket egységes rendszerbe foglalja. Az elfogadott gazdasági mechanizmusokat, a preferált szimulációs kiindulóértékeket és a nyitott technológiai alternatívákat elkülöníti. A cél előre megismerhető, ellenőrizhető szabályok szerint, központi gazdasági beavatkozás nélkül működő modell; a fenntarthatóságot még nem igazoltuk.

### 1.1. A matematikai kutatás felépítése

| Kutatási azonosító | Terület |
| --- | --- |
| M01 | Tranzakciók és jutalékelszámolás |
| M02 | Gördülő referenciaforgalom |
| M03 | Időarányos jogosultsági kizárás |
| M04 | Közösségi létfenntartási index |
| M05 | Aktivitásalapú jogosultság |
| M06 | Megújuló bányászható jutalékkészlet |
| M07 | Normál bányászati kibocsátás |
| M08 | Kollektív aktivitási kibocsátás |
| M09 | Kibocsátási ciklusátmenetek |
| M10 | Gazdasági önfenntartás |

### 1.2. A gazdasági rendszer alapvető szerkezete

```mermaid
flowchart TD
    S["Véges eredeti készlet: preferált 30 M UCSN"] --> B["Normál bányászat: 21 M"]
    S --> A["Aktivitási kibocsátás: 9 M"]
    B --> V["Gazdasági körforgás"]
    A --> V
    V --> J["Jutalékgyűjtés"]
    J --> R["Megújuló bányászható készlet"]
    R --> M["Bányászati bevétel"]
    R --> C["Közösségi részesedés, feltételes"]
    M --> V
    C --> V
```

## 2. M01 – Tranzakciók és jutalékelszámolás

Valamennyi gazdasági szereplő azonos feltételek mellett vehet részt, függetlenül attól, hogy magánszemély, vállalat, segélyszervezet vagy állam. A küldő tranzakciónként szabadon választhat normál, kedvezményes vagy önkéntesen megemelt jutalékot. A kedvezményes jutalék időarányos közösségi jogosultságkizárással jár, az önkéntesen megemelt jutalék viszont nem biztosít többletjogosultságot. Az adományozás önmagában nem keletkeztet külön kedvezményt; nincs szerepkörhöz kötött díjválasztás, kötelező fizetési kérelem, előírt minimum tranzakciós összeg vagy nemzetközi felár.

| Jutalék típusa | Állandó modell kiindulóértéke |
|---|---:|
| Kedvezményes | 0,25% |
| Normál | 0,50% |
| Önkéntesen emelt | 0,50% felett |

### 2.1. Matematikai meghatározás

Legyen $T$ a címzettnek szánt összeg, $r$ az alkalmazott jutalékszorzó, $J$ a jutalék és $K$ a küldő teljes pénzügyi terhelése. A jutalékot a címzettnek szánt összeg alapján határozzuk meg, de a küldő fizeti, így a fogadó pontosan $T$ összeget kap.

$$
J=Tr,\qquad K=T+J=T(1+r)
$$

| Küldött összeg | Jutalékkulcs | Jutalék | Teljes terhelés |
| --- | --- | --- | --- |
| 10 000 | 0,25% | 25 | 10 025 |
| 10 000 | 0,5% | 50 | 10 050 |
| 10 000 | 1% | 100 | 10 100 |
| 10 000 | 2% | 200 | 10 200 |

Az értékek UCSN-ben értendők; a táblázat külön üzemeltetési díj nélkül számol.

### 2.2. Egységes jutalékmodell

A megújuló bányászható készlet lehetővé teheti a külön üzemeltetési tranzakciós díj megszüntetését. Az új modellirányban egyetlen jutalék szolgálná a hálózat gazdasági fenntartását és a közösségi értékelosztást. A korábbi elfogadott M01 képlet:

$$
K=T(1+r)+U
$$

Az $U$ külön dinamikus üzemeltetési díj elhagyása elfogadott vizsgálati irány, nem igazolt fenntarthatósági eredmény. A szimulációkban állandó és dinamikus jutalékkulccsal egyaránt számolni kell. A protokoll közösségi visszaosztásai díjmentesek. A küldő és a fogadó által közösen vállalt jutalék külön, mindkét fél hozzájárulását megkövetelő elméleti alternatíva ([ECO-R004](2026-12-05_kozos_jutalek.md)), amely nem része az elfogadott M01 szabálynak.

## 3. M02 – Gördülő referenciaforgalom

A gördülő referenciaforgalom célja, hogy a kedvezményes jutalék választásának következménye az adott szereplő saját gazdasági forgalmához igazodjon, ne egy mindenkire azonos összeghez. Azonos relatív gazdasági terhelés azonos következménnyel járhat, függetlenül a tranzakció abszolút értékétől.

### 3.1. Referenciaidőszak

A referenciaidőszak maximális hossza 365 nap. Új tárcánál az első jóváírástól számított tényleges időszak alkalmazandó, az első nap értéke 1. A 365 nap elérését követően gördülő időablak működik. Ha a beérkező és a kimenő referenciaforgalom egyaránt kifutott az ablakból, az első új gazdasági tranzakció új referenciaidőszakot indít.

$$
1\le N\le365
$$

```mermaid
flowchart LR
    A["Régebbi forgalom"] --> B["Kifut a 365 napos ablakból"]
    C["Aktuális referenciaablak"] --> D["Következő időpont"]
    E["Új tranzakciók"] --> D
    D --> F["Frissített, gördülő referencia"]
```

### 3.2. Referenciaforgalom meghatározása

Elsődleges a beérkező gazdasági forgalom, ennek hiányában a kimenő forgalom, az aktuális utalást is beleértve. A két forgalom nem összeadandó. Amint új beérkező referenciaforgalom jelenik meg, ismét az válik elsődlegessé; a referencia változása nem törli a korábbi kizárási időt.

$$
F_{\mathrm{be}}=\sum_i T_i,\qquad F_{\mathrm{ki}}=\sum_j T_j
$$

$$
F=\begin{cases}
F_{\mathrm{be}},&F_{\mathrm{be}}>0\\
F_{\mathrm{ki}},&F_{\mathrm{be}}=0
\end{cases}
$$

| Jóváírás | Beérkező referencia része |
|---|---|
| Gazdasági tranzakció, beérkező adomány | Igen |
| Normál bányászati jutalom | Igen |
| Hálózatfenntartási munkajövedelem | Igen |
| Közösségi jutalék visszaosztása | Nem |
| Kollektív aktivitási közösségi jutalom | Nem |

A kimenő referenciaforgalomba kizárólag a címzetteknek szánt tranzakciós összegek számítanak bele, a jutalék és az esetleges külön üzemeltetési díj nem. A közösségi jövedelem növelheti a tárca egyenlegét, de nem a beérkező referenciaforgalmat. A megújuló jutalék bányászati hányadának munkajövedelemként történő besorolása összhangban áll a korábbi elvekkel, de külön megerősítendő az új modell véglegesítésekor.

## 4. M03 – Időarányos jogosultsági kizárás

A kedvezményes jutalék választásakor a küldő közösségi részesedési jogosultsága meghatározott időre szünetel. A kizárás időtartama a kedvezményesen végrehajtott utalás és az alkalmazandó referenciaforgalom arányából, valamint a tényleges referenciaidőszakból következik.

$$
D=\frac{T_k}{F}N
$$

Itt $D$ a kizárás időtartama napokban, $T_k$ a kedvezményesen átutalt összeg, $F$ az M02 referenciaforgalom, $N$ pedig a referenciaidőszak napjainak száma.

| Referenciaforgalom (UCSN) | Időszak (nap) | Kedvezményes utalás (UCSN) | Kizárás (nap) |
| --- | --- | --- | --- |
| 100 000 | 365 | 1 000 | 3,65 |
| 100 000 | 365 | 10 000 | 36,5 |
| 100 000 | 365 | 50 000 | 182,5 |
| 1 000 | 30 | 500 | 15 |

Ha például a kedvezményes utalás a 365 napos referenciaforgalom 10%-a, a kizárás 36,5 nap. Új referenciaidőszak első kimenő tranzakciójánál, ha $F=T_k$ és $N=1$, a kizárás egy nap. A rendszer nem kerekíti a kizárást egész napokra; a pontos időfelbontás technológiai részlet.

Újabb kedvezményes tranzakció esetén az új kizárási idő hozzáadódik a még fennmaradó kizáráshoz:

$$
D_{\mathrm{teljes}}=D_{\mathrm{maradék}}+D_{\mathrm{új}}
$$

A letelt idő nem számítandó fel ismét, a korábban megszerzett közösségi jutalom nem vonható vissza, és a tulajdonosi rendelkezés nem korlátozható. [Interaktív kizárási kalkulátor](../tools/2026-12-07_M01-M10_calculators.html#exclusion).

## 5. M04 – Közösségi létfenntartási index

A létfenntartási index célja az UCSN vásárlóerejének közösségi vizsgálata kötelező külső árfolyamforrás nélkül. Referenciája egy ember egynapi alapvető élelmezésének UCSN-ben kifejezett költsége. A felhasználók önkéntesen, díjmentesen, 30 napos ciklusonként egy alkalommal közölhetik saját értéküket, és minden adatközlés egyenlő súlyú. A külső gazdasági információk önkéntes felhasználása nem kizárt.

### 5.1. Matematikai feldolgozás

Az adatközlések listája $X=(x_1,\ldots,x_n)$; az ismétlődő értékeket is külön adatként számoljuk. A rendszer meghatározza a mediánt, majd megtartja a medián körüli ±50%-os tartományba eső értékeket. A következő ciklus referenciaértéke a megmaradó adatközlések számtani átlaga.

$$
M=\operatorname{median}(X),\qquad X'=(x_i:0.5M\le x_i\le1.5M)
$$

$$
L=\frac{\sum_{x_i\in X'}x_i}{|X'|}
$$

| Napi élelmezés (UCSN) | Adatközlők száma | Figyelembe vehető |
| --- | --- | --- |
| 1 | 2 | Nem |
| 2 | 3 | Nem |
| 5 | 5 | Igen |
| 9 | 60 | Igen |
| 10 | 8 | Igen |
| 30 | 3 | Nem |
| 300 | 1 | Nem |

```mermaid
xychart-beta
    title "Közösségi adatközlések száma"
    x-axis [1, 2, 5, 9, 10, 30, 300]
    y-axis "Adatközlők" 0 --> 60
    bar [2, 3, 5, 60, 8, 3, 1]
```

A példában 82 adatközlés mediánja 9 UCSN, így az elfogadott tartomány 4,5–13,5 UCSN. A szűrés előtti átlag $1043/82\approx12.72$ UCSN; a szűrés után 73 adat marad.

$$
L=\frac{5\cdot5+60\cdot9+8\cdot10}{73}=\frac{645}{73}\approx8.8356
$$

### 5.2. Folytonosság

Már egyetlen érvényes adatközlés elegendő, és az adatközlők számát a referencia mellett nyilvánosan meg kell jeleníteni. Új adat hiányában az utolsó érvényes referencia marad hatályban, az induláskor nincs mesterséges referenciaérték. A létfenntartási index önálló gazdasági és vásárlóerő-mutató, nem jogosultsági küszöb. A szűrés után üres lista szélső matematikai esetének kezelése nyitott; lehetséges megoldás az utolsó érvényes referencia megtartása.

## 6. M05 – Aktivitásalapú jogosultság

A közösségi részesedés nem függ a vagyoni helyzettől. A korábban vizsgált minimális egyenlegfeltételt elvetettük, így a gazdasági aktivitás és a kedvezményes jutalékból származó kizárás az egyéni jogosultság két meghatározó feltétele. Legyen $a_i(t)$ az utolsó tulajdonosi gazdasági aktivitás óta eltelt idő, $d_i(t)$ a fennmaradó kizárási idő és $E_i(t)$ a jogosultsági állapot.

$$
E_i(t)=\begin{cases}
1,&a_i(t)<30\text{ nap},\ d_i(t)=0\\
0,&\text{egyébként}
\end{cases}
$$

| Aktivitás | Kizárás | Egyenleg | Jogosultság |
|---|---|---:|---|
| Aktív | Nincs | 10 | Igen |
| Aktív | Nincs | 100 000 | Igen |
| Inaktív | Nincs | 10 | Nem |
| Inaktív | Nincs | 100 000 | Nem |
| Aktív | Fennáll | Bármennyi | Nem |

A 30 napos folyamatos inaktivitás a jogosultság szünetelését eredményezi; újabb tulajdonosi aktivitás helyreállítja azt, ha nincs fennmaradó kizárási idő. Automatikus közösségi jóváírás önmagában nem tulajdonosi aktivitás. Nincs tartási díj, tárcakapacitás-korlát vagy minimális egyenlegkövetelmény, és a jogosultságszünet nem jelent vagyonelvonást. Az aktivitás pontos eseménydefiníciója és az induló jogosultsági állapot technológiai konkretizálást igényel.

## 7. M06 – Megújuló bányászható jutalékkészlet

A tranzakciók során összegyűjtött jutalékokat a rendszer visszahelyezi a bányászható készletbe, ahonnan újabb blokktermeléssel ismét a gazdasági szereplőkhöz juthatnak. Ez nem új eredeti pénzkibocsátás, hanem korábban kibocsátott UCSN átmeneti elkülönítése és visszaforgatása. A megújuló készlet nem feleződik, mivel rendeltetése a gazdasági körforgás és a hálózat fenntartása.

### 7.1. Gazdasági ciklus és kollektív aktiválás

A megújuló jutalékkészlet egységes, hálózati szintű 30 napos ciklusokban működik. Az adott ciklusban összegyűjtött jutalék kizárólag a következő ciklus során válik időarányosan újrabányászhatóvá, miközben az új jutalékok külön gyűlnek.

$$
J_n=\sum_{i=1}^{m_n}T_i r_i
$$

```mermaid
flowchart LR
    J1["1. ciklus: J1 gyűjtése"] --> R1["2. ciklus: J1 újrabányászása"]
    J2["2. ciklus: J2 gyűjtése"] --> R2["3. ciklus: J2 újrabányászása"]
    J3["3. ciklus: J3 gyűjtése"] --> R3["4. ciklus: J3 újrabányászása"]
```

Az első 30 napban összegyűlt jutalékot 33/67 arányban osztjuk fel. Később legalább 10% jutaléknövekedés kell. Ha ez elmarad, a teljes összeg a bányászoké, és nincs továbbvihető közösségi hányad. A szimulációban nulla után pozitív összeg kell.

$$
G_n=\begin{cases}
1,&n\ge2,\ J_n>0,\ 10J_n\ge11J_{n-1}\\
0,&\text{egyébként}
\end{cases}
$$

### 7.2. Elosztási arányok

| Feltétel / modell | Bányászok | Jogosult felhasználók |
|---|---:|---:|
| Növekedés, A változat (kiinduló) | 50% | 50% |
| Növekedés, B változat (alternatíva) | 33% | 67% |
| Első ciklus | 33% | 67% |
| Későbbi ciklus küszöb alatt | 100% | 0% |

A későbbi sikeres ciklusok végleges aránya szimulációs döntés. Legyen $p$ a bányászati hányad sikeres ciklusnál, $B_n$ és $C_n$ pedig az adott begyűjtési ciklushoz rendelt bányászati és közösségi készlet.

$$
p\in\{0.50,0.33\},\quad
B_n=\begin{cases}0.33J_n,&n=1\\pJ_n,&n\ge2,\ G_n=1\\J_n,&n\ge2,\ G_n=0\end{cases}
$$

$$
C_n=J_n-B_n,\qquad B_n+C_n=J_n
$$

### 7.3. Időarányos felszabadítás és blokktermelési szünet

A felszabadítható készlet felső határát az eltelt idő, nem a létrehozott blokkok száma határozza meg. A tényleges újrabányászás érvényes blokk létrehozásához kötött. Ha $D=30$ nap és $t$ a felszabadítási ciklus kezdete óta eltelt idő, akkor:

$$
F_n(t)=J_n\frac{t}{D},\quad 0\le t\le D
$$

```mermaid
xychart-beta
    title "30 000 UCSN felszabadítható készlet"
    x-axis [0, 5, 10, 15, 20, 25, 30]
    y-axis "UCSN" 0 --> 30000
    line [0, 5000, 10000, 15000, 20000, 25000, 30000]
```

A blokktermelés átmeneti lassulásakor vagy megszakadásakor az időarányosan felszabadítható, de még ki nem bányászott érték felhalmozódik. A következő érvényes blokknál teljes egészében hozzáférhető, akár ciklushatáron túl is, miközben minden eredeti ciklus elosztási aránya változatlan marad. Az adott ciklusból korábban újrabányászott összeg $Q_n$, az új blokk időpontja $t_b$; a hozzáférhető összeg a még nem újrabányászott tételek összege. A képletben a ciklusonkénti eltelt idő a 0 és 30 nap közötti tartományra korlátozott.

$$
R_b=\sum_n\max(0,F_n(t_b)-Q_n)
$$

```mermaid
xychart-beta
    title "Felhalmozódás blokktermelési szünetben"
    x-axis [0, 5, 10, 15, 20, 25, 30]
    y-axis "UCSN" 0 --> 30000
    line [0, 5000, 10000, 15000, 20000, 25000, 30000]
    line [0, 5000, 10000, 10000, 10000, 25000, 30000]
```

Az első görbe a felszabadítható, a második a ténylegesen újrabányászott kumulatív készletet szemlélteti. A konszenzusidő, kerekítés és atomi egység technikai szabályai nyitottak.

### 7.4. Blokkonkénti jutalom és gazdasági körforgás

Szemléltetésként 10 perces átlagos blokkidő esetén egy 30 napos ciklusban 4320 blokk keletkezne. Ez nem végleges technológiai paraméter. Folyamatos blokktermelés és teljes újrabányászás mellett az átlagos jutalom:

$$
N_b=\frac{30\cdot24\cdot60}{10}=4320,\qquad \overline{R_b}=\frac{J_n}{4320}
$$

| Összegyűlt jutalék (UCSN) | Átlagos teljes blokkjutalom (UCSN) |
| --- | --- |
| 1 000 | 0,2315 |
| 10 000 | 2,3148 |
| 100 000 | 23,1481 |
| 1 000 000 | 231,4815 |

Az alábbi szemléltető folyamat az 50–50%-os változattal számol, folyamatos blokktermelést és teljes felszabadítást feltételezve. A begyűjtési ciklus értékelése a következő ciklusban újrabányászott készletre érvényes.

| Ciklus | Begyűjtött | Újrabányászott | Bányászok | Közösség |
| --- | --- | --- | --- | --- |
| 1 | 1 000 | 0 | 0 | 0 |
| 2 | 1 200 | 1 000 | 330 | 670 |
| 3 | 900 | 1 200 | 600 | 600 |
| 4 | 1 100 | 900 | 900 | 0 |
| 5 | 1 300 | 1 100 | 550 | 550 |
| 6 | 1 500 | 1 300 | 650 | 650 |
| 7 | 1 400 | 1 500 | 750 | 750 |
| 8 | 1 600 | 1 400 | 1 400 | 0 |

```mermaid
xychart-beta
    title "Megújuló jutalék elosztása"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "UCSN" 0 --> 1500
    bar [0, 330, 600, 900, 550, 650, 750, 1400]
    bar [0, 670, 600, 0, 550, 650, 750, 0]
```

Az első oszlopsor a bányászati, a második a közösségi részesedés.

### 7.5. Közösségi részesedés

Az induló közösségi részeket a prototípus minden már létező tárcára egyenlően osztja, előzetes gazdasági aktivitás nélkül is. A későbbi forrásokra a rendes jogosultság érvényes. Gazdasági cél, hogy a blokkhoz rendelt közösségi jutalom valamennyi jogosult számára a bányászati jutalommal egyidejűleg keletkezzen. Az egyenlő részesedés a jogosultsági állapottól és az adott időpontban jogosultak számától függ, nem a vagyontól vagy forgalomtól. Ha $C_b$ a blokk közösségi hányada és $N_b>0$ a jogosultak száma:

$$
R_b^{\mathrm{egyéni}}=\frac{C_b}{N_b},\qquad
R_i=\sum_{b:N_b>0}E_i(b)\frac{C_b}{N_b}
$$

| Közösségi blokkjutalom | Jogosultak száma | Egyéni részesedés |
| --- | --- | --- |
| 10 UCSN | 100 | 0,1 UCSN |
| 10 UCSN | 1 000 | 0,01 UCSN |
| 10 UCSN | 10 000 | 0,001 UCSN |
| 10 UCSN | 100 000 | 0,0001 UCSN |
| 10 UCSN | 1 000 000 | 0,00001 UCSN |

A képlet a gazdasági jogosultságszerzés szemléltető matematikai modellje, nem végleges jóváírási algoritmus. A nulla jogosulttal rendelkező időszakok és a megszakítás alatt felhalmozódó közösségi részesedések pontos időbeli hozzárendelése nyitott.

### 7.6. Oszthatósági puffer

A legkisebb elszámolható pénzegység miatt előfordulhat, hogy a közösségi hányad nem osztható szét egyenlően. Lehetséges megoldás egy oszthatósági puffer, amely a maradványt megőrzi. Az atomi egységekben számolt lehetséges képlet ($N>0$):

$$
q=\left\lfloor\frac{C+P}{N}\right\rfloor,\qquad P_{\mathrm{új}}=C+P-qN
$$

A $C$ új közösségi jutalom, $P$ korábbi puffer, $N$ jogosultak száma és $q$ az egy főre jutó egész egységek száma. A képlet nem írja elő, hogyan rendeljük a korábbi maradványt a változó jogosulti körhöz; ez és a nulla jogosult esete külön kutatási feladat.

### 7.7. Közösségi jóváírás technológiai alternatívái

A felhasználók egyidejű jóváírása nagy létszámnál jelentős hálózati terhelést eredményezhet, ezért a jogosultságszerzés és a tényleges tárcaelszámolás elkülöníthető. Három változat vizsgálandó, amelyeknek ugyanazt az egyenlő és időarányos gazdasági részesedést kell megőrizniük.

```mermaid
flowchart TD
    A["A: tárcánként eltolt 30 napos kifizetés"] --> PA["Puffer és egyéni esedékesség"]
    PA --> WA["Eltérő időpontú jóváírások"]
    B["B: közvetlen blokkonkénti jóváírás"] --> WB["Minden jogosult egyszerre"]
    C["C: kumulatív elszámolás"] --> I["Közös elszámolási mutató"]
    I --> WC["Összevont / igénybevételkori elszámolás"]
```

Az A változat a tárca létrehozásától számított eltolt 30 napos kifizetés, közösségi pufferrel és időarányos elszámolással. A B változat közvetlen egyidejű jóváírás minden blokkban, oszthatósági pufferrel. A C változat egyidejű jogosultságszerzés, közös kumulatív mutatóval és összevont, késleltetett vagy igénybevételkori elszámolással, külön blokkonkénti tárcatranzakciók nélkül. A választást hálózati terhelés, tárhely, számítási költség, skálázhatóság, jogosultságváltozás, tényleges rendelkezésre állás és konszenzusszintű ellenőrizhetőség alapján kell meghozni. Addig az eltolt kifizetési megoldás kiinduló modellként megmarad.

## 8. M07 – Normál bányászati kibocsátás

Az eredeti pénzkészlet két külön kibocsátási mechanizmus között oszlik meg. A preferált kiinduló modell 30 millió UCSN, 70–30%-os aránnyal: 21 millió normál bányászati és 9 millió kollektív aktivitási készlet. A 80–20%-os modell (24 és 6 millió) szintén vizsgálandó; a végleges készletparamétereket nem határozzuk meg a szimulációk előtt.

| Készlet | Preferált mennyiség | Arány |
|---|---:|---:|
| Normál bányászat | 21 000 000 | 70% |
| Kollektív aktivitás | 9 000 000 | 30% |
| Összesen | 30 000 000 | 100% |

### 8.1. Felezési mechanizmus

A normál készletnél egyelőre megmarad a 210 000 blokkonkénti felezés, amely kizárólag a normál eredeti készletre vonatkozik. A kollektív aktivitási készlet növekvő lépcsőket követ, a megújuló jutalékkészlet pedig nem feleződik.

$$
H=210000,\qquad B_k=B_0(0.5)^k,\quad k=0,1,\ldots
$$

$$
S_B=HB_0\sum_{k=0}^{\infty}(0.5)^k=2HB_0
$$

$$
B_0=\frac{21000000}{420000}=50
$$

| Ciklus | Blokkjutalom | Cikluskibocsátás | Kumulált kibocsátás |
| --- | --- | --- | --- |
| 1 | 50 | 10 500 000 | 10 500 000 |
| 2 | 25 | 5 250 000 | 15 750 000 |
| 3 | 12,5 | 2 625 000 | 18 375 000 |
| 4 | 6,25 | 1 312 500 | 19 687 500 |
| 5 | 3,125 | 656 250 | 20 343 750 |
| 6 | 1,5625 | 328 125 | 20 671 875 |
| 7 | 0,7813 | 164 062,5 | 20 835 937,5 |
| 8 | 0,3906 | 82 031,25 | 20 917 968,75 |

```mermaid
xychart-beta
    title "Normál bányászati blokkjutalom"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "UCSN" 0 --> 50
    line [50, 25, 12.5, 6.25, 3.125, 1.5625, 0.78125, 0.390625]
```

```mermaid
xychart-beta
    title "A normál készlet kumulált kitermelése"
    x-axis [0, 1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Százalék" 0 --> 100
    line [0, 50, 75, 87.5, 93.75, 96.875, 98.4375, 99.21875, 99.609375]
```

Nyolc ciklus után a normál készlet elméletileg 99,609375%-ban kerül kibocsátásra. A mértani sor matematikailag határértékhez tart; a tényleges kifutási pontot a legkisebb pénzegység és a kerekítési szabály határozza meg. A kerekítési maradvány kezelését és a ténylegesen kibocsátható készletet még konkretizálni kell.

## 9. M08 – Kollektív aktivitási kibocsátás

A kollektív aktivitási készlet az eredeti véges pénzmennyiség része. Célja, hogy a normál bányászati jutalom csökkenésével párhuzamosan növekvő, feltételes közösségi kibocsátás váljon elérhetővé. Az előre meghatározott kibocsátási sorrend tényleges időzítése a gazdasági teljesítménytől függ.

### 9.1. Fordított irányú kibocsátás

A normál jutalom 0,5-ös szorzóval csökken, az egymást követő aktivitási lépcsők az elfogadott kiinduló 1,33-as szorzóval nőnek. Ez nem időalapú automatikus növekedés: a sikertelen ciklusok nem növelik a soron következő lépcső értékét. A mértani sort a teljes véges aktivitási kerethez kell normalizálni.

$$
A_k=A_0(1.33)^k
$$

$$
S_A=\sum_{k=0}^{m-1}A_0(1.33)^k=A_0\frac{1.33^m-1}{0.33}
$$

$$
A_0=S_A\frac{0.33}{1.33^m-1}
$$

A nyolc lépcső kizárólag szimulációs feltételezés. Kilencmilliós aktivitási keret és nyolc lépcső mellett a következő eredmény adódik:

| Aktivitási lépcső | Kibocsátási keret (UCSN) | Átlagos kibocsátás blokkonként (UCSN) |
| --- | --- | --- |
| 1 | 337 857,587 | 1,6088 |
| 2 | 449 350,591 | 2,1398 |
| 3 | 597 636,286 | 2,8459 |
| 4 | 794 856,26 | 3,785 |
| 5 | 1 057 158,825 | 5,0341 |
| 6 | 1 406 021,238 | 6,6953 |
| 7 | 1 870 008,246 | 8,9048 |
| 8 | 2 487 110,968 | 11,8434 |

A kerekítés nélküli teljes keret pontosan 9 millió UCSN.

```mermaid
xychart-beta
    title "Normál és aktivitási kibocsátás lépcsőnként"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Millió UCSN" 0 --> 11
    bar [10.5, 5.25, 2.625, 1.3125, 0.65625, 0.32813, 0.16406, 0.08203]
    bar [0.33786, 0.44935, 0.59764, 0.79486, 1.05716, 1.40602, 1.87001, 2.48711]
```

Az első oszlopsor a normál, a második az aktivitási kibocsátási lépcső. Az ábra lépcsőszám szerinti összevetés, nem naptári idő; nem jeleníti meg a referenciaidőszakot és az eltolódásokat. [Interaktív készletarány- és lépcsőkalkulátor](../tools/2026-12-07_M01-M10_calculators.html#issuance).

### 9.2. Kollektív aktiválás és folyamatos kibocsátás

Az első 210 000 blokkos ciklusban a véges keret első lépcsője azonnal indul, blokkonként arányosan. A bányászati hányad 33%, a közösségi 67%, nulla forgalomnál is. Az első ciklus jutaléka egyúttal a második ciklus viszonyítási alapja. A második ciklustól legalább 10%-os növekedés aktiválja a következő még fel nem használt lépcsőt a következő ciklusra.

$$
j\ge2,\ W_j>0,\ 10W_j\ge11W_{j-1},\qquad a_b=\frac{A_k}{210000}
$$

A $W_j$ a lezárt blokkszámciklus teljes jutaléka. Az induló lépcső utáni feltételes aktivitási kibocsátás minden egyénileg jogosult szereplő közös jutalma, beleértve a jogosult bányászokat is. Az eredeti aktivitási készlet 210 000 blokkos értékelési ciklusa elkülönül a megújuló jutalékkészlet 30 napos gazdasági ciklusától. A jogosultak közötti tényleges elszámolás az M06 közösségi követelményeivel hangolandó össze.

## 10. M09 – Kibocsátási ciklusátmenetek

### 10.1. Sikertelen ciklus és eltolódás

Ha a kollektív feltétel nem teljesül, a következő aktivitási lépcső nem aktiválódik, és a teljes hátralévő kibocsátási sorrend eltolódik egy ciklussal. A készlet nem vész el, de nem történik összevont, kétciklusnyi aktiválás. A következő sikeres ciklus kizárólag a soron következő, még fel nem használt lépcsőt aktiválja.

| Blokkszámciklus | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Normál bányászat | B1 | B2 | B3 | B4 | B5 | B6 | B7 | B8 |
| Folyamatos siker | A1 | – | A2 | A3 | A4 | A5 | A6 | A7 |
| Két elmaradt aktiválás | A1 | – | A2 | – | A3 | A4 | – | A5 |

A táblázat A1 jelölése a képletben $A_0$. Az első lépcső után $k_1=1$. A második ciklusban zajlik az első összehasonlítás. A normál kibocsátás alatt a következő lépcsőt így választjuk ki.

$$
g_j=\begin{cases}1,&j\ge2,\ W_j>0,\ 10W_j\ge11W_{j-1}\\0,&\text{egyébként}\end{cases},
\qquad k_{j+1}=\min(m,k_j+g_j)
$$

### 10.2. Normál blokkjutalom kifutása

A normál blokkjutalom megszűnése nem jelenti a blokktermelés végét. Amennyiben több fel nem használt aktivitási lépcső áll rendelkezésre, a következő lépcső kizárólagos bányászati jutalomként, feltétel nélkül használható fel. Ha a kollektív feltétel is teljesül, az ezt követő lépcső valamennyi jogosult, a jogosult bányászokat is beleértve, közös jutalma lesz. A két keret ugyanazon véges készlet különböző lépcsőiből származik, mindkettő 210 000 blokk alatt bocsátandó ki, kettős elszámolás nélkül.

| Fennmaradó lépcsők | Kollektív feltétel | Bányászati kibocsátás | Közösségi kibocsátás |
|---|---|---|---|
| A6, A7, A8 | Nem teljesül | A6 | – |
| A6, A7, A8 | Teljesül | A6 | A7 |
| A7, A8 | Nem teljesül | A7 | – |
| A7, A8 | Teljesül | A7 | A8 |
| A8 | Nem teljesül | A8 | – |
| A8 | Teljesül | – | A8, minden jogosultnak |

Ha csak egyetlen lépcső maradt, sikeres kollektív feltételkor a közösségi kibocsátás élvez elsőbbséget, sikertelenségkor a bányászok kapják. Ez a korábbi elfogadott szabály változatlan; a megújuló jutalékkészlet bevezetése után a gazdasági hatását is szimulálni kell. A normál kifutási pont és ciklushatárok technikai illesztése még nyitott.

### 10.3. Teljes eredeti készlet kifutása

A normál és aktivitási készlet teljes kifutásával megszűnik az új eredeti pénzegységek kibocsátása, de a gazdasági forgalomból származó jutalékok továbbra is megújuló bányászható készletet képeznek. A bányászat ekkor korábban kibocsátott értéket forgat vissza a gazdaságba, fenntarthatósága pedig a tényleges forgalomtól és jutalékmennyiségtől függ.

```mermaid
flowchart LR
    A["Indulás: normál + feltételes aktivitás + megújuló jutalék"] --> B["Normál készlet kifutása"]
    B --> C["Fennmaradó aktivitási lépcsők + megújuló jutalék"]
    C --> D["Teljes eredeti készlet kifutása"]
    D --> E["Kizárólag megújuló jutalékkörforgás"]
```

## 11. M10 – Gazdasági önfenntartás

A hálózat gazdasági önfenntartása a tényleges gazdasági forgalom, az alkalmazott jutalékkulcs, a bányászati részesedés és a hálózat működési költsége közötti egyensúlytól függ. A megújuló készlet közvetlen kapcsolatot teremt a gazdasági aktivitás és a fenntartásért járó ellenérték között, azonban önmagában nem igazolja a hálózat fenntarthatóságát.

### 11.1. Forgalom és jutalék

$$
V_n=\sum_i T_i,\qquad r_{\mathrm{eff}}=\frac{\sum_i T_i r_i}{\sum_i T_i}
$$

$$
J_n=V_nr_{\mathrm{eff}}
$$

Az átlagos jutalékkulcs forgalommal súlyozott, pozitív forgalom esetén értelmezett. Nulla forgalom esetén $J_n=0$. A teljes eredeti készlet kifutása után sikeres kollektív ciklus esetén a következő ciklushoz rendelt bevétel:

$$
B_{n+1}=V_nr_{\mathrm{eff}}p,\qquad C_{n+1}=V_nr_{\mathrm{eff}}(1-p)
$$

Sikertelen ciklusban:

$$
B_{n+1}=V_nr_{\mathrm{eff}},\qquad C_{n+1}=0
$$

A tényleges bevétel csak az érvényes blokktermeléssel történő újrabányászás során keletkezik. A képletek a megújuló készlet bevételi hányadait jelölik, nem a bányászok esetleges külön közösségi jogosultsági bevételét.

### 11.2. A két elosztási arány összevetése

A táblázat 0,5%-os átlagos jutalékkulccsal, sikeres kollektív feltétellel és teljes újrabányászással számol.

| 30 napos forgalom | Teljes jutalék | Bányászok 50% | Bányászok 33% |
| --- | --- | --- | --- |
| 100 000 | 500 | 250 | 165 |
| 1 000 000 | 5 000 | 2 500 | 1 650 |
| 10 000 000 | 50 000 | 25 000 | 16 500 |
| 100 000 000 | 500 000 | 250 000 | 165 000 |

50 000 UCSN jutaléknál az 50–50%-os modell 25 000 UCSN-t ad mindkét csoportnak, a 33–67%-os pedig 16 500 UCSN-t a bányászoknak és 33 500 UCSN-t a közösségnek. Az utóbbi esetben a bányászati hányad 34%-kal csökken, a közösségi hányad 34%-kal nő az első modellhez képest.

```mermaid
xychart-beta
    title "50 000 UCSN elosztásának összevetése"
    x-axis [50-50, 33-67]
    y-axis "UCSN" 0 --> 35000
    bar [25000, 16500]
    bar [25000, 33500]
```

Az első oszlopsor a bányászok, a második a közösség.

### 11.3. Fenntarthatósági feltétel

Legyen $C_H$ egy 30 napos időszak fenntartási költsége a választott külső értékmérőben, $P_{\mathrm{UCSN}}$ egy UCSN értéke ugyanebben a mértékegységben, $B$ pedig a ténylegesen megszerzett bányászati bevétel UCSN-ben. A szükséges gazdasági feltétel:

$$
BP_{\mathrm{UCSN}}\ge C_H
$$

Teljes eredeti készletkifutás után, pozitív jutalékkulcs, pozitív UCSN-érték és teljes újrabányászás mellett a szükséges előző ciklusbeli forgalom:

$$
V_{\min}=\frac{C_H}{r_{\mathrm{eff}}p_{\mathrm{eff}}P_{\mathrm{UCSN}}}
$$

A $p_{\mathrm{eff}}$ az első ciklusnál 0,33, későbbi sikeres ciklusnál 0,50 vagy 0,33, egyébként 1. Ez szükséges, de nem elégséges feltétel a hálózat megfelelő technológiai biztonságához és decentralizáltságához. A működési költség, érték és forgalom nem tekinthető igazolt előrejelzésnek. A kalkulátor szemléltető alapértékei: 10 millió UCSN forgalom, 0,5%-os kulcs, 10 000 jogosult, feltételezett 100 Ft/UCSN és 2 millió Ft költség. [Interaktív fenntarthatósági kalkulátor](../tools/2026-12-07_M01-M10_calculators.html#sustainability).

### 11.4. Állandó és dinamikus jutalékkulcs

Az állandó kulcs kiszámíthatóságot biztosít, a dinamikus kulcs alkalmazkodhat a gazdasági feltételekhez. A dinamikus szabály képlete, bemenetei, korlátai, változási sebessége és a kedvezményes kulcshoz való viszonya még nyitott. Fontos, hogy a dinamikus kulcs emelése önmagában is növelheti a jutalékmennyiséget változatlan forgalom mellett. A szimulációban a forgalom- és a díjváltozás hatását külön kell mérni, az elfogadott aktiválási szabályt egyelőre nem módosítva.

| Modell | Jutalékkulcs | Bányászok növekedéskor | Közösség növekedéskor |
|---|---|---:|---:|
| A1 | Állandó | 50% | 50% |
| A2 | Állandó | 33% | 67% |
| B1 | Dinamikus | 50% | 50% |
| B2 | Dinamikus | 33% | 67% |

A négy modellt azonos gazdasági pályák mellett kell összehasonlítani. A végleges kulcs és elosztási arány csak a szimulációk után választandó ki.

## 12. A teljes pénzkészlet matematikai egyensúlya

A megújuló bányászható készlet nem növelheti a teljes eredeti készlet felső határát. A pénzmennyiség egymást kizáró állapotok között mozoghat, és ezek összege megmarad.

| Jelölés | Készletállapot |
|---|---|
| $S_B(t)$ | Még ki nem bányászott normál készlet |
| $S_A(t)$ | Még ki nem bocsátott aktivitási készlet |
| $S_F(t)$ | Gazdasági szereplők tulajdonában lévő készlet |
| $S_R(t)$ | Begyűjtött, fel nem szabadított vagy újrabányászható jutalék |
| $S_P(t)$ | Közösségi elszámolásra váró készlet |

$$
S_{\max}=S_B(t)+S_A(t)+S_F(t)+S_R(t)+S_P(t)
$$

A preferált modellben $S_{\max}=30000000$ UCSN. A még fel nem szabadított és a már felszabadítható, de ki nem bányászott jutalékot az $S_R$ készleten belül is elkülönítve kell nyilvántartani. A már megszerzett közösségi követelés és az azt fedező készlet nem számolható kétszer. Az esetleges normál kibocsátási kerekítési maradvány kezelését a készletmegmaradással összhangban kell meghatározni.

```mermaid
flowchart TD
    B["Normál készlet"] --> F["Gazdasági szereplők készlete"]
    A["Aktivitási készlet"] --> P["Közösségi elszámolás"]
    A -->|"Kifutás utáni bányászati lépcső"| F
    F -->|"Jutalék"| R["Megújuló készlet"]
    R -->|"Bányászati hányad"| F
    R -->|"Közösségi hányad"| P
    P -->|"Jóváírás"| F
```

## 13. Gazdasági szimulációk kutatási követelményei

A vizsgálat célja nem egy előre kiválasztott modell igazolása, hanem a változatok gazdasági következményeinek feltárása. A szimulációknak ki kell terjedniük az indulásra, eltérő növekedési szakaszokra, stagnálásra, visszaesésre, a normál készlet kifutására fennmaradó aktivitási lépcsőkkel és a teljes eredeti készlet kifutása utáni működésre. A vizsgálat a rendeltetésszerű gazdasági működésre összpontosít.

| Vizsgálati terület | Változatok |
|---|---|
| Eredeti készletarány | 70–30%, 80–20% |
| Aktivitási kibocsátás | 1,33-as szorzó, eltérő lépcsőszámok |
| Gazdasági fejlődés | Lassú, egyenletes, gyors növekedés |
| Gazdasági visszaesés | Átmeneti, tartós, stagnáló pályák |
| Jutalékkulcs | Állandó és dinamikus |
| Megújuló jutalék | 50–50%, 33–67% |
| Felhasználók | Eltérő létszám és jogosultsági arány |
| Kedvezményes tranzakciók | Eltérő forgalmi részarányok |
| Bányászat | Kibocsátás alatt és kifutás után |
| Pénzügyi körforgás | Forgási sebesség, eloszlás, elérhető készlet |

```mermaid
xychart-beta
    title "Szemléltető gazdasági fejlődési pályák"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Forgalmi index" 0 --> 650
    line [100, 130, 169, 220, 286, 371, 483, 627]
    line [100, 110, 120, 130, 140, 150, 160, 170]
    line [100, 100, 100, 100, 100, 100, 100, 100]
    line [100, 95, 90, 85, 75, 70, 65, 60]
```

A görbék sorrendje: gyors növekedés, egyenletes növekedés, stagnálás és visszaesés. Ezek hipotetikus indexpályák, nem előrejelzések. Az eredményekben mérendő a bányászati bevétel, az egyéni és teljes közösségi részesedés, a pénz forgási sebessége, a megújuló és a forgalomban lévő készlet, az aktivitási készlet eltolódása és kifutása, a vásárlóerő és a fenntartási fedezeti arány. Az egységes jutalékmodell fenntarthatósága és a külön díj elhagyásának lehetősége külön értékelendő.

## 14. Technológiai követelmények

A technológiai kiválasztás a gazdasági és matematikai követelményekből következik, nem fordítva. A megoldásnak pontos, determinisztikus, konszenzusszinten ellenőrizhető pénzügyi elszámolást, egységes időmérést, gördülő referenciaforgalmat, jogosultsági és kizárási állapotok követését, valamint a három jutalomforrás elkülönítését kell biztosítania. A nagy jogosulti létszám mellett is meg kell őriznie a skálázhatóságot, az erőforrás-hatékonyságot, a véges készletkorlátot és az autonóm működést.

| Terület | Követelmény |
|---|---|
| Elszámolás és oszthatóság | Determinisztikus pontosság, maradványok megőrzése |
| Tárca és jogosultság | Egyéni állapotok, tört napok, gördülő 365 nap |
| Konszenzusidő | Egységes 30 napos és blokkszámciklusok kezelése |
| Közösségi jóváírás | Három alternatíva összehasonlítása |
| Készletek | Elkülönített ciklusnyilvántartás, készletmegmaradás |
| Blokktermelés | Több jutalomforrás párhuzamos kezelése |
| Autonómia és skálázás | Központi gazdasági beavatkozás nélküli működés |

A végleges technológiai megoldás kiválasztása a gazdasági szimulációkat és a modell korrekcióját követően történik. A helyben futtatható kalkulátorok szemléltető kutatási segédeszközök, nem protokollimplementációk.

## 15. Állapot, nyitott kérdések és filozófiai összefésülés

| Terület | Állapot |
|---|---|
| M01 | Elfogadott tranzakciós alapelvek; egységes/dinamikus díj vizsgálandó |
| M02 | Elfogadott referencia; új bányászati bevétel pontos besorolása megerősítendő |
| M03 | Elfogadott időarányos képlet; technikai időfelbontás nyitott |
| M04 | Elfogadott alapmodell; üres szűrési eredmény kezelése nyitott |
| M05 | Elfogadott aktivitási jogosultság; eseménydefiníció nyitott |
| M06 | Elfogadott megújuló mechanizmus; végleges arány, kerekítés, elszámolás nyitott |
| M07 | Elfogadott felezés és kiinduló ciklushossz; végleges készletparaméterek nyitottak |
| M08 | Elfogadott aktiválás, eltolás, 1,33-as szorzó; lépcsőszám vizsgálandó |
| M09 | Elfogadott alapátmenetek; pontos határesetek vizsgálandók |
| M10 | Gazdasági validáció előtt |

A további kutatás nem a már elfogadott szabályok ismételt meghatározására, hanem a gazdasági hatások mérésére és a nyitott paraméterek lezárására irányul. A munkafolyamat: filozófiai koncepció → gazdasági koncepció → matematikai koncepció → gazdasági szimulációk → korrekció és véglegesítés → egységes tanulmány → technológiai követelmények → technológiai kutatás és kiválasztás → kompatibilitás → prototípus.

### 15.1. Tételes összefésülés az első tanulmánnyal

Az alábbi összevetés a [filozófiai koncepciótanulmányhoz](../../docs/hu/01_FILOZOFIA.md) kapcsolja a matematikai modell elveit. Ez a kutatási tanulmány nem módosítja automatikusan a filozófiai vagy az egyéb kanonikus dokumentációt.

| Első tanulmány fejezete | Művelet | Indoklás |
|---|---|---|
| 1–3, 11, 25–27 | Megőrzés | Szuverenitás, szabadság, tulajdonosi rendelkezés, egyenlőség, tulajdonosi automatizálás |
| 4–7, 8 | Kiegészítés | Egyenlő súlyú, nyilvános részvételi adat; független közösségi értékmérő |
| 9 | Megőrzés és kiegészítés | Véges eredeti készlet, pénzmennyiség megmaradása, újrabányászás |
| 10, 12–14, 18 | Módosítási irány | Egységes jutalékból finanszírozott bányászat és közösségi körforgás; fenntarthatóság még vizsgálandó |
| 13 | Megőrzés | Önkéntes többletjutalék nem ad előjogot |
| 15–17 | Kiegészítés | Időarányos, aktivitásalapú, vagyonfüggetlen és díjmentes közösségi elszámolás |
| 19–22, 31–36 | Megőrzés | Önkéntes közvetlen segélyezés, hitelesítés, azonos gazdasági feltételek; nincs külön szerepköri kiváltság |
| 23 | Kiegészítés | Két külön ciklusú kollektív aktiválás és eltolási szabály |
| 24, 28–30 | Egyeztetendő megvalósítás | Autonómia, decentralizáció, egyszerűség, nyílt kutatás; technológiai kiválasztás nyitott |

## 16. Összegzés

Az UCSN Coin matematikai és gazdasági koncepciója egy véges pénzkészletű, de folyamatosan megújuló decentralizált közösségi gazdaság elméleti alapját határozza meg. Három egymást kiegészítő mechanizmusra épül: a csökkenő normál bányászati kibocsátásra, a kollektív fejlődéshez kötött növekvő aktivitási kibocsátásra és a tranzakciós jutalékok újrabányászására. A három mechanizmus együtt lehetőséget teremthet arra, hogy a hálózat a kezdeti kibocsátási időszak után is fenntartható maradjon.

A megújuló készlet közvetlenül összekapcsolja a gazdasági forgalmat a hálózatfenntartással és a közösségi értékelosztással. A pénzmennyiség véges marad, miközben a korábban kibocsátott értékek visszakerülhetnek a bányászható készletbe, majd újabb blokktermeléssel a gazdasági szereplőkhöz. A közösségi részesedés alapja nem a vagyon birtoklása, hanem a tényleges gazdasági részvétel; az egyéni jogosultságot az aktivitás és a kedvezményes döntések következményei szabályozzák.

A következő szakasz a gazdasági szimuláció, amely a készletarányok, lépcsőszámok, jutalékkulcsok, elosztási arányok és fenntarthatósági feltételek összehasonlítására irányul. A technológiai kutatás ezt követően olyan infrastruktúrát kereshet, amely az elfogadott matematikai szabályokat hatékonyan és autonóm módon képes végrehajtani.

**A rendszer célja nem a pénzmennyiség folyamatos növelése, hanem a meglévő érték folyamatos gazdasági körforgása, a közösségi részesedés és a hálózat önfenntartása.**

---

### Projekt és forrásdokumentáció

- [UCSN Coin – GitHub](https://github.com/neero03gds-a11y/UCSN-Coin)
- [Magyar döntési napló, rögzített forrásállapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/59e96fcfcc6a060181ca00ad74f3875066bced6c/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md)
- [Angol döntési napló, rögzített forrásállapot](https://github.com/neero03gds-a11y/UCSN-Coin/blob/59e96fcfcc6a060181ca00ad74f3875066bced6c/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md)
- [Interaktív kalkulátorok](../tools/2026-12-07_M01-M10_calculators.html): a HTML-fájlt helyben megnyitva használhatók, hálózati kapcsolat nélkül.

A tanulmány a 2026. december 7-i beszélgetésben kidolgozott változat GitHubra adaptált szerkesztése. A képletek, táblázatok és ábrák szemléltető levezetések; a szimulációs feltételezések nem új konszenzusok. A chat interaktív elemeit Mermaid-ábrák és külön HTML-kalkulátorok helyettesítik. A korábbi döntési napló és az alapdokumentáció változatlan.
