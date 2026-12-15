# UCSN-Coin · A három prototípus működése

[Coin ↔ Wallet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [Tárcadöntések](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md) · [Sprintek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.md) · [Nyitott tételek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/QUESTIONS.md)

[Tíz sprint a teszthálózatig](SPRINTS.md) · [Döntési és mérési feladatok](QUESTIONS.md) · [S03 mérések azonos összkerettel](../../experiments/equal_capacity/S03.md) · [S04 bányászati próba](../../experiments/mining/README.md) · [Bányászati rangsor](../../experiments/mining/README.md#rangsor) · [Önálló és egyesített bányászat](../../experiments/mining/DUAL.md)

**[Q14](QUESTIONS.md#q14) · 2026. december 15.** Az R2-P9 v2 az elsődleges fejlesztési jelölt. Mindhárom változatot tovább mérjük. A végleges választás az S07 hardvermérései után következik. [A Cake Wallet bekötése és a Coin összehasonlító próbája](SPRINTS.md#s05)

[English](README.en.md) · [Forráságak és változáskövetés](SOURCES.md) · [Futtatási útmutató](../../simulations/computational/system_lab/README.md) · [Döntéstérkép](../hu/09_AKTUALIS_FORRASOK.md)

**Megtartja-e ugyanazt a pénzügyi eredményt a hálózat, ha megváltozik a blokk felépítése vagy az üzenetek útvonala?** Ezt vizsgáljuk három összeállítással. Mindegyik ugyanazt a tárcakezelést és gazdasági motort használja. A rövid próbában azonos bemenetből kiesés után is azonos tranzakciós sorrend és egyenleg jött ki.

Ez a leírás a [2026. december 15-i állapotot](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d125989a4d322e729c0ecd1526e980746ed57bfd) rögzíti. A program egy Python-folyamatban szimulál hálózatot, nyilvános tesztkulcsokkal. Az alábbi eredmények erre a terhelésre érvényesek.

A közös futtatóban bekapcsolható a tartós foglalási értesítés és a fizetés újraindítás utáni folytatása. [Eredmények és futtatás](../../experiments/hold_notice/INTEGRATED.md).

## Miért tartjuk meg mindhármat?

| Változat | Mit építettünk be? | Milyen kérdéshez kell? |
|---|---|---|
| **R2-P9 v1** · `r2_v1` | Az R2 két közeli térbeli elődöt választ az FCC-rácson, és időbeli előddel is kiegészülhet. A P9 gyorsítja a választást, a teszt külön ellenőrzi az eredmény egyezését. A felhasználói üzenetek, rendszerüzenetek és blokkok 536 irányított élen osztoznak. | Ez a közös útvonalakat használó viszonyítási alap. Mekkora forgalmat és várakozást okoz az együtt szállított üzenetforgalom? |
| **R2-P9 v2** · `r2_v2` | Megmarad az R2 és a P9. A rendszerüzenetek 20 külön irányított élt kapnak, így összesen 556 él van. | A v1-hez képest mennyit változik a várakozás, ha a rendszerüzenetek külön kapacitást kapnak? Megmarad-e a könyvelés eredménye? |
| **DAG-2** · `dag2` | Két elődöt választ az R2 térbeli megkötése nélkül. Ugyanazt az 536 élt használja, mint a v1. | A v1-gyel azonos hálózaton mit változtat a szülőblokkok kiválasztása? |

A v2 és a DAG-2 között egyszerre változik a választó és a kapacitás. A sebességkülönbség okát ez a párosítás önmagában nem mutatja meg. A [korábbi N-SN vizsgálat](../../simulations/computational/block_geometry/T05_integrated_scheduling/THREE_SYSTEM_PARITY.md) másik hármassal dolgozott.

## Egy utalás útja

| Lépés | Mit csinál és miért? | Hol követhető? |
|---|---|---|
| 1. Bemenet és idő | A futtató ugyanazokat a kérelmeket adja mindhárom változatnak. Három aláírt időminta mediánja közös logikai időt ad az időfüggő szabályokhoz. | [Belépési pont](../../ucsn.py) · [Futtató](../../simulations/computational/system_lab/run.py) · [Forgatókönyv](../../simulations/computational/system_lab/scenario.json) |
| 2. Sorrend és fedezet | Az L2 rögzíti a kérelmek sorrendjét. A tárcareplikák ennek alapján foglalnak, terhelnek és jóváírnak. A fedezethiányról is igazolás készül, így ugyanazt a döntést később újra lehet számolni. | [L2](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_l2_batch_agreement.py) · [Tárca](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_wallet_replica.py) · [Bizonyítékok](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_transfer_proofs.py) |
| 3. Blokk és terjesztés | A választó az elfogadott utalásokból blokkot épít. A 64 szimulált fogadó saját helyi előzményei és a kapott bizonyítékok alapján ellenőriz. | [Hálózat](../../simulations/computational/system_lab/network.py) · [Helyi blokkok](../../simulations/computational/block_geometry/T05_integrated_scheduling/h3_i3b3_local_blocks.py) |
| 4. Elszámolás | A replikák az előző állapotból újraszámolják a tranzakciókat, jutalékot, jogosultságot és kibocsátást. Az aláírt állapot összeköti a blokkot az eredményével. | [Modell](../../simulations/computational/system_lab/model.py) · [Gazdasági motor](../../simulations/computational/daily_simulator/economy.py) · [Tárcaszabályok](../../simulations/computational/daily_simulator/wallet.py) |
| 5. Helyreállítás | Háromból két egyező napló elegendő a visszajátszáshoz. Az ellenőrzés újraépíti a blokkokat és az egyenlegeket. A teljesítményszámlálókat külön mérjük. | [SQLite-napló](../../simulations/computational/system_lab/checkpoint.py) · [Visszajátszás](../../simulations/computational/system_lab/verify.py) |

## Mit számol a közös gazdasági motor?

A [main döntéseit](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md) és a [futtató beállításait](../../simulations/computational/system_lab/README.md) külön követjük. Egy kutatási profil kiválasztása mindhárom hálózatra ugyanazokat a gazdasági feltételeket állítja be.

| Terület | Szabály és megvalósítás |
|---|---|
| [M01](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) · terhelés | A fogadó T összeget kap. A küldő terhe T + jutalék + U. A normál kulcs 0,50%, a kedvezményes 0,25%, önkéntes többlet is választható. A vizsgált egydíjas modellben U = 0. |
| [M02–M05](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m02-reference) · jogosultság | A 365 napos gördülő referencia és az összeadódó, időarányos kizárás mellett a modell szűri az indexbejelentéseket. A jogosultság a tulajdonos aktivitásától és a kizárástól függ, egyenlegküszöb nélkül. Automatikus kifizetés önmagában nem aktivál. A tárcák 30 napos kifizetési időpontjai eltolva követik egymást. |
| [M06 és M09](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) · megújuló jutalék | A már kibocsátott összeget 30 napig gyűjtjük, majd a következő 30 napban időarányosan új blokkokba tesszük. Amíg bármelyik készletből maradt, 100% a jogosult felhasználóké. Mindkét keret kifutása után 33% a bányászoké és 67% a jogosultaké. Nincs növekedési küszöb. A ki nem osztható rész megmarad. |
| [M07–M08](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m07-m08) · új kibocsátás | A normál keret felezéssel fogy. Az aktivitási lépcsők növekedési szorzója 1,33. A nyolc lépcső a labor beállítása. Az aktivitási keret minden aktivált lépcsője 33% bányász és 67% közösségi rész. Az első lépcső nulla aktivitással is minden meglévő tárcát bevon. Az első ciklus egyúttal referencia. A második ciklus végétől a közvetlenül előző, azonos hosszú blokkciklushoz képest legalább 10% jutaléknövekedés egyetlen új lépcsőt indít a következő ciklusban, rendes jogosultsággal. Sikertelenségkor a teljes hátralévő sor eltolódik, dupla pótlás nélkül. [Aktuális pontosítás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215) |
| [M10](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m10-coverage) · fedezet | A bányászbevételt a megadott költségfeltevéssel vetjük össze. A tényleges üzemeltetés költsége és a dinamikus díj végleges képlete még nyitott. |

**Példa a szezonhatárra.** A prototípus a beszedés pillanatában rögzíti a megosztást. Az utolsó készletet felszabadító blokk még a szezon része. Ha 4400 atomból 2100 érkezett a szezon után, a bányászati rész 2100 × 33% = 693 atom. A felhasználói keret 3707 atom. Az újrabányászás során a teljes készlet változatlan. [Gyorsított próba](../../simulations/computational/system_lab/accelerated.json) · [Ellenőrzés](../../simulations/computational/system_lab/suite.py)

## Mit igazolt a mérés?

**Négy profil × három változat × két üzemmód = 24 futás.** Futásonként 14 blokk, 28 sikeres utalás és 14 tervezett elutasítás született. Profilon belül azonos volt a bemenet, a sorrend, a blokkonkénti pénzügyi eredmény és a helyreállított egyenleg. Egy hiányzó vagy hibás változat esetén az összevetés hiányos marad.

| Profil | Miért futtatjuk? |
|---|---|
| [dag8](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) | A 180 milliárd UCSN kutatási referencia 126 milliárd normál és 54 milliárd aktivitási kerettel, ciklusonként 1 260 000 000 jogosító blokkal számol. A 10 blokk/másodperc feltevés. Mindhárom változat használja ezt a profilt. |
| `standard` | A 30 millió UCSN és 210 000 blokkos történeti modell reprodukciója. A `run` kapcsoló nélkül ezt választja, a `run --dag8` a nagyobb készletet. Mindkettő [8 tizedesjegyet](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) használ. |
| [threshold](../../simulations/computational/system_lab/threshold.json) | Az 1000 → 1100 pontosan eléri a küszöböt, az 1100 → 1209 egy egységgel alatta marad. Nulla bázis után a prototípus pozitív jutalékot vár. |
| [compressed](../../simulations/computational/system_lab/accelerated.json) | Kétblokkos ciklusokkal elérhető a két keret kifutása és a vegyes gyűjtési időszak. |

A kieséses próbában 12 időrésig szünetel a kezdeti forgalom, majd az 1., 2. és 5. ablakban más-más tárcareplika esik ki. A teszt ellenőrzi a felzárkózást, a kétszer kézbesített igazolások egyszeri elszámolását és egy megszakított SQLite-írás visszagörgetését. A [versengő foglalások tesztje](../../simulations/computational/system_lab/competition.py) külön, a foglalásig vizsgálja a közös fedezetet.

A `dag8` mérésben a normál és a kieséses időrésigény v1-nél 8866 / 9056, v2-nél 4545 / 4653, DAG-2-nél 8866 / 9056 volt. Ezek szimulált időrések. Azonos fizikai kapacitású sebességmérés még szükséges.

[CPU és adatforgalom utalásonként](RESOURCES.md) · [Mérési táblázat](../../simulations/computational/system_lab/evidence/comparison.md) · [Nyers adatok](../../simulations/computational/system_lab/evidence/comparison.json) · [GitHub-futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49460752219) · [Automatikus összevetés](../../.github/workflows/ucsn-system-lab-comparison.yml)

### Megismétlés

A repó gyökeréből Python 3.11 vagy 3.12 alatt, új kimeneti könyvtárral futtatható. Az utolsó parancs a DAG-referencia kieséses naplóit a hibamentes kontrollhoz méri.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-check
python ucsn.py verify ucsn-check/fault/dag8/33 --control ucsn-check/clean/dag8/33
```

## Gyors értesítés és helyreállítás

A [külön foglalási kísérlet](../../experiments/hold_notice/README.md) a fogadónál ellenőrzi az eredeti kérelmet és a két szavazattal igazolt foglalást. A függő utalás már a jóváírás előtt megjeleníthető. A közvetlen kézbesítés mediánja v1 / v2 / DAG-2 sorrendben 5 / 6 / 5 időrés. A 21 futásban az eltárolt igazolás visszaküldése mind a 168 vizsgált hiányt pótolta. Az összeget a rendes jóváírás után lehet elkölteni. A kísérlet külön fut, az alapprogram és a C6 változatlan.

A [nyugtázott közvetlen értesítés és tartalékút](../../experiments/hold_notice/FALLBACK.md) külön próbájában a közös utolsó kapcsolaton szűrt értesítésekből 0/84, a közvetlen út minden élét elkerülve 84/84 jutott célba. A 16 időréses nyugtahatár a tesztben bevált. A nyugta a mentést igazolja. Az [igazolt foglalás és indítás utáni kötelező teljesítés](../../experiments/hold_notice/COMMITMENT.md) elfogadott követelmény. Az automatikus folytatás teljes integrációja még nyitott.

## Hol tart a fejlesztés?

- Az [S02 elszámolási próbáiban](PAYMENT_OVERLAP.md) három aláírt kérés érkezett az előző köteg elszámolása közben. A kísérleti ütemező az igazolt helyi döntések alapján lép tovább. Az alapfuttató továbbra is kiüríti az összes sort a szakaszok között.
- Az [S02 blokkterjesztési próbájában](PUBLICATION_OVERLAP.md) a következő szavazás a blokk helyi ellenőrzése és az aláírt időadatok cseréje után indul. A pénzügyi végrehajtás megvárja az előző naplóbejegyzést.
- Az [S02 újraindítási próbájában](PARTIAL_ORDER.md) a replikák a mentett sorrendi tanúsítványt továbbítva pótolják a hiányzó példányokat a köteg pénzügyi végrehajtása előtt. Ehhez két különböző replikától származó aláírt szavazat és ép tárolók szükségesek.
- Az [S02 félbeszakadt szavazási próbája](UNFINISHED_ORDER.md) a már aláírt kérelmekből folytatja a munkát, ha a teljes köteg mindhárom replikán megvan. A replika megőrzi az aktuális szakaszt és a szavazási előzményeket, új kérésazonosítóval gyűjt friss válaszokat. Az elszámoláshoz továbbra is igazolt sorrend kell.
- Az [S02 befogadási próbája](ADMISSION_RECOVERY.md) a szavazás előtt eltérő függő sorokat vizsgálja. A replikák továbbítják a megmaradt aláírt kérelmeket. A mindenkinél hiányzó eredetit a tesztkliensnek kell újraküldenie.
- Az [S02 hálózati próbája](PARTITION_RECOVERY.md) egy sorrendképző replikát választ le. A másik kettő a teljes köteg sorrendjét igazolhatja. Az elszámolás megvárja a felzárkózást.
- Az [S02.3 próba](PARTITION_SETTLEMENT.md) a sorrendképző és a pénzügyi végpontot együtt választja le. Az elérhető páros a teljes, aláírt köteg alapján már a szakadás alatt elszámolhat. A visszatérő replika a helyi állapotából következő műveletek tanúsítványait ellenőrzi. A blokkot az egyezés után tesszük közzé.
- A [tartós terhelési próba](SUSTAINED.md) 720 fizetési kérés mellett méri a helyi sorokat, a blokkterjesztéssel átfedő szavazást és a felzárkózást. A [mérési naplók](../../experiments/system_address/sustained/summary.json) külön mutatják az érkezés végét és az utolsó könyvelést.
- Az [S02 zárómérése](BOUNDED.md) azonosítónként követi a torlódás miatti halasztást, az újraküldést és a könyvelést. A 12 helyes korlát a kísérletben a replikánként várakozó kérelmekre vonatkozik.
- Az [S03](../../experiments/equal_capacity/S03.md) 1072 közös kerethellyel mérte a három változatot. A v2 forgó korlátozást kapott. A sorokat, a CPU-igényt, a tárolást és a helyreállítást külön mértük. A fizikai költségek még nyitottak.
- **Külön terhelés** a [720 kéréses C6](../../simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md). A korábbi 300 helyett a 165. időrésben áll helyre az 1 → 2 él, így a közös útvonalakon előáll a vizsgált versenyhelyzet. A [futás és az összehasonlító lépés](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) saját eredménye alapján értékelhető. A történeti díjak és a soros végrehajtási szakaszok miatt a rövid próbától elkülönítve kezeljük.
- **A következő hálózati feladatok** az [I4–I7 terv](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md) szerint a folyamatos párhuzamos terhelés, a teljes hibamátrix, azonos erőforrások, tartós skálázási mérés, majd az egyszerűsítés. A rövid próba előre megadott ablakonként 1–3 kérelmet és legalább egy sikeres utalást igényel. Éles pénzforgalmat, többgépes hálózatot és CPU/GPU-bányászt ez a labor nem működtet.
- **Nyitott elszámolási részletek** az atom alatti jutalék és az utolsó felezési maradvány. A [pontossági próba](../../simulations/computational/system_lab/test_precision.py) szerint a normál keret összege pontos, de a 34. ciklusban az átlagos jutalom 1-ről 11 atomra nő.

Új funkciónál frissítsd az érintett sort mindkét nyelven, és rögzítsd a változást a [közös naplóban](SOURCES.md#updates). A három változat eredménye külön is maradjon visszakereshető.
