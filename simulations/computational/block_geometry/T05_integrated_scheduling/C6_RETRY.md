# C6 · 720 kéréses ismételt összehasonlítás

2026-12-15 · A [korábbi futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49424813633) az R2-P9 v1 azonos élre eső SYSTEM versenyhelyzetének hiányánál megállt. A 300 időréses kiesés végén a forgalmak elkerülték egymást. A két további változatot a mátrix leállította.

## A teszt feltételei

A közös hálózaton az 1 → 2 irányú él helyreállítását az 50., 90., 125., 165., 205. és 255. időrésben próbáltuk ki az R2-P9 v1 eredeti kéréseivel. A 165. időrésnél mindkét közös hálózati változaton ténylegesen sorra került azonos élre váró protokollüzenet és SYSTEM besorolású kérelem. Ez célzott lefedettségi próba. Az időzítés eltér a korábbi 300-as kísérlettől. A C3 alapmérés változatlan.

| Változat | Helyi bemeneti ellenőrzés időrése | Beérkezett példányok | Közös élen versengő választások |
|---|---:|---:|---:|
| R2-P9 v1 | 402 | 2172 | 50 |
| R2-P9 v2 | 402 | 2172 | 0 |
| DAG-2 v1 | 402 | 2172 | 50 |

A 2172 beérkezés 720 eredeti kérelem három példányát, hat ismétlést és hat érvénytelen próbát tartalmaz. A táblázat a bemeneti szakaszt méri. A teljes eredményhez szükséges az összes tárca és blokk ellenőrzése, a három változat összevetése és az I4b2a regresszió.

Az R2-P9 v2 külön útvonalakon működik. A C6 a C3 és C5 által használt, sorrendet nyilvántartó FIFO-t kapcsolja be ezen az útvonalon is. A közös hálózatokon kötelező a pozitív versenyszám, a v2 esetén nulla az elvárt érték. Az utolsó beérkezés után a mérés rögtön ellenőrzi ezt, majd a futás végén újból. A közös él üres pillanatképeihez a futtató nem foglal felesleges várólistákat.

A mátrix három független feladatot indíthat. Egyik hibája sem állítja le a többit. Az összehasonlítás csak három sikeres végrehajtás után indulhat. A B1 jegyzék, a C5 tanúsítványok, a kérelmek tartalma, sorrendje és indítási ideje, az erőforráskorlátok, valamint a pénzügyi ellenőrzések változatlanok. A v2 húsz további irányított élt használ. A futás nem azonos összkapacitású rendszerek sebességi rangsora.
