# Q17 · Újraindulás teljes bányászleállás után / Restart after a complete mining pause

2026-12-16 · [Korábbi kapacitáspróba](Q17_HASH_RETURN.md) · [Futtató](q17_restart.py) · [Eredmények magonként](q17_restart.json)

## Teljes kiesés és visszatérés

A modell egy egyensúlyi blokk után leállítja a teljes bányászatot. A leállás hossza 0, 64 vagy 256 célblokköz (T). A visszatéréskor a korábbi teljesítmény 100%-a vagy 10%-a áll rendelkezésre. A 8T és 32T felezési idejű, blokkalapú szabályt összehasonlítottuk egy kísérleti változattal, amely az eltelt időből elfogadott blokkonként legfeljebb 8 T-t számít be. A szimulációs óra a teljes időt méri. A felezési idő és az egy blokknál beszámított idő plafonja külön paraméter.

| A visszatérés utáni első 8 T-ben termelt blokkok átlaga, teljes kapacitással | 8T felezés, teljes idő | 8T felezés, 8T plafon | 32T felezés, teljes idő | 32T felezés, 8T plafon |
|---|---:|---:|---:|---:|
| Folyamatos működés | 7,57 | 7,57 | 7,86 | 7,86 |
| 64 T leállás | 62,77 | 11,37 | 24,06 | 8,92 |
| 256 T leállás | 254,63 | 11,37 | 174,04 | 8,92 |

Az első blokkig a visszatéréstől átlagosan 1,005 T telt el teljes kapacitással, illetve 10,048 T 10%-os kapacitással. A két eset 95. percentilise 3,004 és 30,042 T. A szünet alatt egyetlen elfogadott blokk sem módosította a célt. Az eltérés a következő blokk célértékének számításánál jelentkezett. A teljes magassági elmaradást beszámító modell több száz blokknyi elmaradást rövid idő alatt próbál behozni. A plafon mellett sokkal kisebb a hullám, bár teljes kapacitásnál még mindig meghaladja a folyamatos kontrollt.

**A plafon költsége.** Hirtelen 100%-ról 10%-ra eső és ezen a szinten maradó kapacitásnál, teljes leállás nélkül, a 8T-s szabály az első 64 T-ben átlagosan 36,65 blokkot termelt, plafonnal 28,08-at. Tehát az újraindulási hullám mérsékléséért tartós kapacitásvesztéskor lassabb könnyítéssel fizetünk. A 8T-s plafon mérési változat. Az éles cél, a plafon és az időbélyeg elfogadásának szabálya nyitott.

## Reprodukció és hatókör

Beállításonként 60 000 pálya futott, három véletlenmaggal (402–404, egyenként 20 000 pálya). A párosítás blokkmagasságonként azonos exponenciális munkamintákat használ. A következő relatív célérték 2^(E/H), ahol E a beszámított idő és az elfogadott blokkok számának különbsége, H a felezési idő T-ben. Minden blokknál E értéke a beszámított blokközzel nő, majd eggyel csökken. A folyamatos, korlátozatlan kontroll első blokkjának és 8T-s blokkszámának átlaga és 95. percentilise egyezett az archivált eredményekkel.

Egy külön, rögzített időbélyegsoron az első visszatérő blokk előtti és utáni magasságon a blokkelőzményekből újraszámoltuk a célértéket. Mindkét modell és felezési idő pontosan ugyanazokat a célokat adta, mint a folyamatos követés. Ez a matematikai modell visszajátszása. Egy folyamat újraindítása, a tartós csomóponti állapot és az egész számú konszenzuscél külön integrációs feladat. A blokktermelés valós értékű célt és azonnali blokkelfogadást feltételez. A blokkszámok terhelési forgatókönyvek, nem egy fizikai hálózat mért áteresztőképessége.

## English

After a 256-target-interval (T) total mining pause and full-capacity return, the unbounded 8T and 32T block-only rules generated means of 254.63 and 174.04 blocks in the first 8 T. Capping the elapsed time credited to each accepted block at 8 T reduced those means to 11.37 and 8.92. All rules used the same pre-pause target for the first returning block. At a sustained drop to 10% capacity without a complete pause, the 8T rule generated 36.65 blocks over 64 T without the cap and 28.08 with it. The tradeoff remains open. This paired idealized simulation does not select production parameters or exercise a live node restart.

Run from the repository root with Python and NumPy: `python experiments/mining/q17_restart.py`.
