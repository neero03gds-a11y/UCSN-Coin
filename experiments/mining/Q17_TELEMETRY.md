# Q17 · Bányászati kapacitásjelzés / Mining capacity signals

2026-12-15 · [English and reproduction](#english) · [Futtató](q17_telemetry.py) · [Eredmények magonként](q17_telemetry.json) · [Korábbi kapacitásmodell](DUAL.md) · [Genezis-rendszercím](../../docs/prototype/GENESIS_SYSTEM_ADDRESS.md)

## Kísérlet

A kérdés az, felismeri-e egy node a külső 90% kiesését az első új blokk előtt, és elkülöníthető-e az ettől megfigyelésben hasonló üzenetkésés. T a célblokköz. Az összehasonlítás önálló sztochasztikus modell. Egy-egy párosított forgatókönyvet 60 000 alkalommal futtattunk (402, 403, 404 mag, magonként 20 000). A külső pool aránya a korábbi Q17 modellből származik.

Egy teljes T alatt átlagosan 4 helyi és 36 külső, azonos súlyú részmunka érkezik. Ezek külön minták a teljes blokkoktól. A rögzített, fél T hosszú, nem átfedő ablakokban legfeljebb 5 beérkezés vált ki jelzést. Egy futás 5 ablakot figyel. A változás vagy ablakhatáron történik, vagy egyenletesen választott időpontban az első ablakon belül. A két megfigyelő azonos ablakokat használ. A normál működés és a kiesés Poisson-mintáit a késési forgatókönyvvel párosítjuk.

| Eset | Poolközlés | A megfigyelőhöz érkező munka | B megfigyelőhöz érkező munka |
|---|---|---|---|
| Tervezett kiesés | A közlés feltételezetten −0,5 T-kor eljut mindkét félhez, hatálya 0 T | 0 T-től csak helyi | Ugyanaz |
| Váratlan kiesés | Nincs | 0 T-től csak helyi | Ugyanaz |
| Hálózati késés | Nincs | A [0, 1 T) időben keletkezett külső minták együtt, 1 T-kor érkeznek | A minták folyamatosan megérkeznek |
| Normál kontroll | Nincs | Mindkét forrás folyamatos | Ugyanaz |

## Eredmények

Az alábbiak a három azonos méretű futás összesített arányai, véletlen eseményfázissal.

| Eset | A jelez fél T-ig | A jelez 1 T-ig | A és B ugyanabban az ablakban jelez 1 T-ig |
|---|---:|---:|---:|
| Tervezett vagy váratlan kiesés, csak a részmunkákból | 22,04% | 98,73% | 98,73% |
| Egyetlen megfigyelőt érintő késés, működő bányászok | 22,04% | 98,73% | 0,02% |
| Normál kontroll | 0,015% | 0,02% | 0,02% |

Jelzés az első új blokk előtt a valódi kieséses futások 93,76%-ában érkezett az öt megfigyelt ablakon belül. A jelzett esetekben a medián késés magonként 0,639–0,642 T volt. Ablakhatárra eső kieséskor 98,35% jelzett fél T-ig, összhangban az egy teljes kieséses ablakra számolt 98,34%-kal. Normál kontrollnál véletlen fázisban 300 000 ablakból 29 adott jelzést (0,0097%). A különböző határidőkre és az ablakonként közölt arányok nevezője eltér.

A B megfigyelő ugyanazokat a generált mintákat látja más útvonalon. Ez mutatja meg az egyoldalú késést. A mindkettőt érintő azonos késés ugyanazt a látszólagos hiányt hozná létre az első T alatt. A modell nem vizsgál teljes hálózati topológiát. Előzetes közlés esetén a −0,5 T az ismert forgatókönyv bemenete. A közlés továbbítását, blokkba kerülését és az aláírás idejét külön kell mérni.

**Forgalom.** Az S04 eredményeiből egy önálló mintához 115, egy AuxPoW-mintához 583 bájtot rendeltünk (a két próba blokkjának JSON-méretnövekménye). Normál működésben 21,43–21,46 kB/T jött ki megfigyelt kapcsolatonként véletlen fázissal, a kiesést követő első teljes ablakban 0,46 kB/T. Késéskor a felszabaduló torlódást tartalmazó egyetlen fél T-s ablak átlaga 26,44–26,50 kB. Ezek becslések egy továbbításra. A hálózati keretezés, aláírt poolközlés, duplikációk, tárhely és a továbbítási útvonalak száma külön költség.

**Blokköz.** Külön blokkmodellben a kapacitás közvetlenül egy elfogadott blokk után változik. Azonos exponenciális munkamintákkal hasonlítottunk össze fix nehézséget és két, csak az elfogadott blokkok idejét használó ASERT-jellegű szabályt. A csak telemetriát érintő késésnél a blokkfolyamat a normál kontrolléval egyezik.

| 90% kiesés | Első blokköz átlaga | 2–8. blokköz átlaga | 33–64. blokköz átlaga |
|---|---:|---:|---:|
| Fix nehézség | 10,00 T | 10,01 T | 9,99 T |
| 8 T felezési idő | 10,00 T | 2,97 T | 1,01 T |
| 32 T felezési idő | 10,00 T | 5,97 T | 1,47 T |

Az első blokköz 95. percentilise mindhárom esetben 29,97 T. A részmunkák ritkulása korán megfigyelhető. A blokkonkénti igazítás először a következő elfogadott blokk után léphet életbe. A felezési idők kutatási beállítások, valós számú relatív célértékkel, kerekítés és protokollkorlátok nélkül.

**Javaslat az UCSN-hez.** A genezis-rendszercímhez tartozó lekérdezésben az elfogadott blokkhoz kötött aláírt poolközlés mellett külön mezőben jelenhet meg az adott node mintaszáma, ablaka és utolsó észlelése. A tesztben azonosítatlan okú mintahiány akkor is keletkezett, amikor a külső bányászok folyamatosan dolgoztak. A közvetlen helyi jelzés ezért megfigyelésre alkalmas. Konszenzusbemenethez közös, visszajátszható bizonyíték kell. Következő integrációs próba: valódi kódolású, UCSN-feladathoz kötött részmunkák, eltérő útvonalak és közös késés, majd újraindítás utáni állapotellenőrzés. A kutatási futtató különálló; az éles blokkelfogadás és a prototípus üzenettípusai nem változtak.

<a id="english"></a>

## English and reproduction

From the repository root, run `python experiments/mining/q17_telemetry.py` with NumPy installed. The [JSON](q17_telemetry.json) records interpreter and NumPy versions, seeds and per-seed observations. The same environment produced byte-identical JSON on the second run. Each specified rule uses the same block work draws. A stable link, a 90% external exit (announced half a target interval in advance or unannounced), and a one-interval delay on one receiver's external path share the underlying work streams where applicable. Backlogged samples are conserved and delivered at time 1. The assumed notice is advisory and does not change mining.

With random event phase, 98.73% of exit trials signalled by one target interval. A one-sided delay produced exactly the same rate at that receiver. Requiring simultaneous low counts in the other, unaffected receiver brought the delay case to 0.02%. The observers have synchronized windows and correlated samples. Shared delivery failures are indistinguishable from an exit until new evidence arrives. One-receiver loss detection preceded the first full block in 93.76% of exit trials within the observation horizon. The aligned, half-interval result was 98.35%, versus 22.04% for random phase. Proxy payload traffic was about 21.45 decimal kB per link per target interval before loss. Proof verification, wire-level messages, relay fanout and genesis-address persistence need integration measurements.

In the block model, after height h at elapsed time t (in target intervals), the relative target is 2 raised to (t − h)/H. This idealized, floating-point ASERT analogue uses the accepted tip and anchor. It is not consensus code. After loss the mean first gap was 10.00 intervals under all three rules. Mean gaps 33–64 were 9.99 with fixed difficulty, 1.01 with H = 8, and 1.47 with H = 32. The experiment selects no production constants. A local warning can be displayed as provisional observation alongside the confirmed system-address state. Local receipt time should not decide block validity.

[ASERT reference](https://documentation.cash/protocol/blockchain/proof-of-work/difficulty-adjustment-algorithm.html) · [P2Pool shares](https://www.getmonero.org/resources/moneropedia/p2pool.html) · [Braiins effective hashrate](https://academy.braiins.com/braiins-pool/hashrate-specification)
