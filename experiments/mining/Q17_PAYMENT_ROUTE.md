# Q17 · Fizetési várakozás és negyedik út / Payment barriers and a fourth route

2026-12-16 · [Futtató / Runner](q17_payment_route.py) · [Adatok / Results](q17_payment_route.json) · [A fogadói jóváírás referenciaideje](Q17_RETURN_PAYMENTS.md#fogado)

## Mit hasonlítottunk össze?

A 64 csomópontos v2 laborban ugyanazt a 24 páros blokkütemezést, egyidejű fizetést, Q17-mintát és háttérterhelést játszottuk le mind a négy beállítással. Ez összesen 192 végigkönyvelt tesztutalás. A háttérben 85 további utalásbeadás és 296 L2 rendszerüzenet szerepel futásonként. Az elsődleges mérőszám a fogadó első replikájának adatbázisba írt jóváírása. Az S01 tárcaértesítés ki volt kapcsolva a korábbi fizetési kontroll megismétléséhez.

- A v2 szakaszhatárain a kontroll az összes hálózati és csomóponti sor kiürülésére vár. A módosított változat az adott fizetéshez tartozó CPU-feladatokat, üzeneteik kézbesítését és az ezekből indult további munkát követi. A háttér tovább fut. Az eredeti eljárás továbbra is ellenőrzi a sorrend tanúsítványait, a foglalást, a terhelést, a jóváírást és a három replika végső számlaállapotát. A próba az adott fizetés minden elindított szakaszbeli munkáját bevárja, a legkorábbi lehetséges kvórum időpontjára nem optimalizál.
- A negyedik logikai út az összes L2 fizetési egyeztető üzenetet (a háttérben is) a meglévő alaphálózat legrövidebb útján továbbítja. Az üzenetek az alapélek rendszerforgalmi soraiba kerülnek; az eredeti v2 itt USER és BLOCK forgalmat továbbított. A Q17 a saját v2 rendszerkapcsolatain marad, az utalás beadása a USER osztályban. Mindkét logikai rendszerút ugyanazon csomóponti rendszerkvótán osztozik, minden fizikai port, CPU, élkapacitás, valamint a Q17 6,25%-os kerete azonos. Az új út a fizetés összes replikájára egységesen alkalmazott kísérleti beállítás.
- A visszatérési hullámban a 8T-s nehézségszabály mellett 64 T elteltével 10%-ról teljes kapacitásra térnek vissza a bányászok. Egy T továbbra is 240 modellidőrés. A kontroll első jóváírása és végső ellenőrzése mind a 48 bemeneten egyezett az archívummal, csakúgy, mint az egyes multicastok ideje és a Q17-válaszok. A futtató ellenőrzi a teljes háttérkézbesítést és a fizikai limiteket is.

## Eredmények időrésben

| Beállítás | Első jóváírás normál, átlag | Első jóváírás hullám, átlag | Jóváírás hullám, p95 | Végső ellenőrzés hullám, átlag | Teljes blokkterjesztés hullám, p95 | Q17 időben hullám |
|---|---:|---:|---:|---:|---:|---:|
| Jelenlegi v2 | 316,0 | 847,5 | 1078 | 884,6 | 518 | 24/24 |
| Negyedik fizetési út | 362,5 | 953,8 | 1164 | 996,4 | 508 | 24/24 |
| V2, várakozás a fizetés saját forgalmára | 292,8 | 368,3 | 405 | 372,8 | 515 | 24/24 |
| Negyedik út és módosított várakozás | 344,3 | 435,5 | 471 | 438,8 | 515 | 24/24 |

A meglévő v2 útvonalakon, csak a fizetés saját munkáját bevárva az első jóváírás mind a 48 összevetésben gyorsabb volt. A visszatérési hullámban az átlag 847,46-ról 368,29 időrésre csökkent (−56,5%). A módosított várakozás mellett a negyedik út visszatéréskor átlagosan 67,17 időrést adott hozzá. Ugyanekkor a v2 fizetésenkénti várakozással a teljes blokkterjesztés átlaga 193,90-ről 195,24 időrésre változott.

Minden fizetésnél az eredeti összeg és végső egyenleg egyezett. A blokkterjesztési percentilis nevezője az adott eset összes blokkja, a fizetési percentilisé az adott eset 24 fizetése. A futtató a három meglévő osztályt és azok kvótáit használja a negyedik logikai út kiszolgálásához. Az eredmény az itt választott útvonalra, topológiára és forgalomra vonatkozik. A szakaszhatár módosítása és az új út csak ebben a kísérletben aktív. Az éles időskála, a párhuzamos élő fizetések ütemezése és a módosított várakozás helyreállítási viselkedése külön mérendő.

## English

Four policies replayed 24 matched normal and mining-return pairs on the 64-node v2 mesh. The live payment and the three replicas' balance and proof checks were identical in every run. Selective barriers tracked and drained the live payment's outstanding work, allowing unrelated background work to continue. The fourth logical route took shortest base-mesh paths for all L2 payment coordination, retaining v2 system links for Q17 and conserving physical capacities. The table reports mean durable first-credit latency under normal and return conditions, return-wave p95 credit latency, mean final settlement time, p95 full multicast delay and on-time Q17 count. During the surge, average first credit fell from 847.46 to 368.29 slots with selective barriers; it took 435.46 slots when also moving the L2 messages to the fourth route. All 192 transfers settled and all 192 Q17 checks met the deadline. The other route and barrier are experimental variants. No wall-clock mapping was assumed.

Reproduce from the repository root with the v2 lab dependencies and NumPy installed.

```bash
python experiments/mining/q17_payment_route.py
```
