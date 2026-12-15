# UCSN-Coin · Azonos összkapacitás / Equal aggregate capacity

**[S03 · Tartós mérés és telítés](S03.md)** · **[S03 · Sustained and saturation results](S03.md#english)**

Az alábbi 56 rövid futás és a C6 történeti kontroll. Az S02 folyamatos terhelését az új jelentés vizsgálja. The following 56 runs and C6 remain historical controls. The new report covers concurrent S02 traffic.

2026-12-15 · [S03](../../docs/prototype/SPRINTS.md#s03) · [Q11–Q14](../../docs/prototype/QUESTIONS.md#q11) · [English](#english) · [short.json](short.json) · [C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747)

**Kérdés.** Megmarad-e a v2 előnye, ha a húsz külön irányított kapcsolat kapacitását ugyanabból a keretből kell biztosítani? A rövid próbákban és a 720 kéréses C6 mérésben is megmaradt. Az előny mértéke függ attól, hogy melyik kapcsolatra mennyi kapacitás jut.

## 56 rövid futás

Az [eredeti futtató](../../simulations/computational/system_lab/run.py) és a [közös gazdasági teszt](../../simulations/computational/system_lab/suite.py) változatlan. A DAG8, a korábbi standard, a küszöb- és a gyorsított kifutási profil tiszta, illetve hibás körülmények között 4 × 2 × 3 = 24 alapfutást ad. Ehhez jön v2-nél 24 eltérő induló helyzet és 8 állandó kiosztás. Ezek determinisztikus érzékenységi próbák. A hibás sorban a teszt az első 12 időrésben szünetelteti a küldést, és három fordulóban hiányzik egy résztvevő.

Mind a négy profilban ugyanazok az alábbi idők adódtak. A forgalom és a CPU oszlopa a hibamentes DAG8-profilé, a v2-nél az első forgó kiosztásé. Rendszerenként és futásonként 42 kérelemből 28 teljesült, 14 elutasítással zárult, és 14 blokk készült.

| Rendszer / Variant | Tiszta / Clean | Hibás / Fault | Továbbított bájt / Hop bytes | CPU (msu) |
|---|---:|---:|---:|---:|
| R2-P9 v1 | 8 866 | 9 056 | 54 252 064 | 326 581 600 |
| R2-P9 v2 | 4 566 | 4 669 | 28 708 156 | 190 501 600 |
| DAG-2 | 8 866 | 9 056 | 54 167 896 | 326 579 360 |

A hibamentes v2 a v1-hez képest 48,5%-kal kevesebb időrést, 47,1%-kal kevesebb továbbított bájtot és 41,7%-kal kevesebb modellezett CPU-munkát igényelt. A [korábbi v2](../../simulations/computational/system_lab/evidence/comparison.json) 4 545 időréséhez képest a forgó korlát 21 időréssel növelte a futást. A négy forgó kezdőhelyzettel a v2 4 559–4 566, hiba mellett 4 663–4 673 időrésig futott. Az állandó kiosztással 4 617 és 4 749 volt az eredmény. A profilon belüli sorrend, egyenleg, gazdasági végállapot és a korábbi kontroll eredménye egyezett.

## Mit tettünk azonossá?

- 64 csomópont. Csomópontonként és elemi időrésenként 4 küldés, 4 fogadás és 8 000 msu CPU-keret. A rövid modellben egy adatkeret mérete legfeljebb 1 000 bájt. A portok együttes küldési plafonja 256 keret. A linkkeret a lehetőségek összege, nem a ténylegesen átvihető csomagok száma.
- A v1 és a DAG-2 536 irányított kapcsolatán kétszer 536, azaz 1 072 kerethely van. A v2 megtartja az 556 kapcsolatot. A [korlátozó](budget.py) időrésenként előre kijelöl 40 kapcsolatot, amelyek kettő helyett egy csomagot küldhetnek. A többi 516 kapcsolaton kettő marad. A választás független a várólistától. A kihasználatlan keret nem vihető tovább.
- Forgó kiosztásban minden irány 139 normál időrés alatt pontosan 268 kerethelyet kap. Az induló eltolások 0, 139, 278 és 417. Az állandó kiosztású próbában a húsz közvetlen link és a rendezett alaphálózat húsz egyenletesen kiválasztott linkje végig egy-egy keretet kap. A tényleges küldést korlátozzuk. A telítési próba egy és két keret engedélyezését külön ellenőrzi.
- Eltér a kapcsolatok elrendezése. A v2 a rendszerüzeneteket közvetlen szakaszokon küldi, a másik kettő a közös hálózaton juttatja el őket. A többlépéses forgalomban minden továbbítás számít. Azonos összkeret mellett is eltérhet a legrövidebb út, a torlódás és a fizikai kiépítés költsége.

## 720 kérelem · C6

A [korábbi C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) v1 és DAG-2 kontrollja változatlan. A [módosított v2](c6_budget.py) ugyanazt a B1 bemenetet és C5 tanúsítványokat használja. A közös hálózat 1 → 2 irányának kiesése alatt az első 165 × 12 elemi időrésben 42 helyet vonunk le a v2-ből, így az elérhető összkeret 1 070, utána 1 072. A kieső útvonal és az útjavítás terhe különbözik. A nyers v2-nyilvántartás 1 112 helyet jelez, az érvényesített keret a `budget_slots` és `budget_fault_slots` alapján ellenőrizhető. A C6 időegysége 12 elemi időrést fog össze, ezért a rövid próbák számaival nem adható össze.

Az [új futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747) és a három változat közös ellenőrzése sikerült. [Adatok és sorrend](c6.json) · [Ellenőrzés](verify_c6.py)

| Változat / Variant | C6 idő / Ticks | Összes bájt / Total | Protokoll / Protocol | Blokk / Block | Kérelem / User | CPU (msu) |
|---|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | 205 955 | 2 482 530 009 | 2 152 680 228 | 328 877 703 | 972 078 | 31 648 773 600 |
| R2-P9 v2 | 94 241 | 761 053 083 | 427 882 950 | 332 198 055 | 972 078 | 9 937 771 600 |
| DAG-2 | 205 955 | 2 481 659 601 | 2 152 680 228 | 328 007 295 | 972 078 | 31 648 669 760 |
| Korábbi v2 / Original v2 | 94 102 | 762 065 769 | 428 900 676 | 332 193 015 | 972 078 | 9 950 081 600 |

Rendszerenként 720 kérelem, 649 teljesítés, 71 elutasítás, 649 blokk és 2 018 tárcaműveleti hely. A sorrend, a tanúsítványhivatkozások, a pénzügyi összegek és a végállapot egyeznek. A korlátozott kapcsolatokon 66 800 keret ment át. A v1-hez képest a v2 54,24%-kal kevesebb szimulációs időt, 69,34%-kal kevesebb továbbított bájtot és 68,60%-kal kevesebb modellezett CPU-munkát használt. A korábbi v2-höz képest 139 időegységgel, 0,15%-kal nőtt a szimulációs idő. A forgalmi előnyt a protokollüzenetek adják. A kérésforgalom egyezik, a v2 blokkforgalma nagyobb.

A táblázat utolsó sora a korábbi, nagyobb sávkeretű kontroll. A [kivonat](c6.json) csak az összevetéshez szükséges mezőket és a közös sorrendet őrzi. Az ellenőrző mindkét összevetést megismétli, a nyers tanúsítványokat és tárcanaplókat a teljes munkafolyamat ellenőrzi.

## Korlátok

A mérés a sorrendképzést követő végrehajtást, illetve a rövid prototípust vizsgálja. A teljes, egyidejű terhelés az S02–S03 feladata. A 720-as teszt terhelését és gazdasági modelljét külön kezeljük a DAG8-sorozattól. Ebből nem következik valós TPS, villanyszámla, bányászati sebesség, díjszint vagy azonos hardverköltség. Valódi gépeken az S06–S07 mér.

<a id="english"></a>
## English

The short simulations retain the v2 advantage when its 20 additional directed links draw from the common capacity. The table reports simulated slots for all four profiles, with clean DAG8 hop bytes and CPU work. Each main row processes 42 requests, 28 successes, 14 rejections and 14 blocks. Across four profiles and two fault settings we ran 24 primary trials, 24 additional v2 rotation offsets and 8 static v2 allocations. All matched the original economic outcomes within each profile. The short fault scenario pauses sends for the first 12 slots and omits one participant in three rounds.

All 64 nodes have four TX, four RX and 8,000 CPU units per native slot. The short model frames carry up to 1,000 bytes. Ports cap aggregate sends at 256. The link budget of 1,072 is a sum of opportunities. V1 and DAG-2 use 536 directed edges at two frames each. V2 keeps 556 but 40 predetermined edges get one frame each per slot. Each edge gets 268 opportunities per 139 normal slots. Initial offsets 0, 139, 278 and 417 yield 4,559–4,566 clean and 4,663–4,673 fault slots. Permanently limiting all 20 direct links and 20 evenly spaced base links to one frame yields 4,617 and 4,749. Compared with v1, primary clean v2 uses 48.5% fewer slots, 47.1% fewer hop bytes and 41.7% less simulated CPU work. Its unrestricted baseline took 4,545 slots.

C6 reuses the unchanged v1 and DAG-2 results and reruns v2 with the same B1 inputs and C5 certificates. For the first 165 × 12 native slots v2 loses 42 opportunities to match the total of 1,070 during the control outage on 1 → 2. Afterwards it loses 40 for 1,072. The physical registry still lists 1,112. Inspect `budget_slots` and `budget_fault_slots` for the enforced service limit. C6 uses twelve native slots per tick and follows ordering. Geometry and repair work differ. S02–S03 cover continuous concurrency and S06–S07 cover real hardware. These tests establish no real-world TPS, energy bill, mining rate or transaction price.

C6 passed the three-way check. Each variant completed 720 requests with 649 successes, 71 rejections, 649 blocks and 2,018 wallet slots. Request order, certificate references, accounting totals and final state agree. Relative to v1, matched v2 used 54.24% fewer ticks, 69.34% fewer hop bytes and 68.60% less simulated CPU work. Its tick change from unrestricted v2 was 0.15%. Protocol traffic accounts for the byte savings. User traffic matches and v2 block traffic is higher. The final row is the original v2 control. The compact evidence stores comparison fields and the common order. Verification repeats both comparisons. Replaying full certificates and wallet logs requires the upstream artifacts.

## Futtatás / Reproduction

Python 3.12.16 (rövid / short), 3.11 (C6) · NetworkX 3.4.2 · a tároló gyökeréből, új könyvtárral / from the repository root with a new output directory

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/equal_capacity/budget.py
python -B experiments/equal_capacity/verify_c6.py
python -B experiments/equal_capacity/compare.py trial-equal
python -B experiments/equal_capacity/compare.py trial-equal --audit-only
```

A [C6 munkafolyamat](../../.github/workflows/ucsn-equal-capacity.yml) a B1, C5 és C6 rögzített futásainak állományaira támaszkodik. A letöltési idő lejártával az eredeti állományokat archívumból kell visszaállítani vagy újra előállítani és ellenőrizni. / The [C6 workflow](../../.github/workflows/ucsn-equal-capacity.yml) depends on pinned B1, C5 and C6 artifacts. After expiry restore or regenerate them and verify the inputs.
