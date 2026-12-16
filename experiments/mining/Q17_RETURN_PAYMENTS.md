# Q17 · Fizetések a bányászok visszatérésekor / Payments after miners return

2026-12-16 · [English](#english) · [Futtató / Runner](q17_return_payments.py) · [Futásonkénti adatok / Paired traces](q17_return_payments.json) · [8T-s bányászati modell](Q17_HASH_RETURN.md) · [Korábbi fizetési mérés](Q17_MULTIPOOL.md)

## A jóváírás ideje

A 64 csomópontos v2 laborban a bányászok visszatérésekor indított tesztutalás átlagosan 566,54 időréssel később jutott el az ellenőrzött jóváírásig, mint ugyanaz az utalás folyamatos bányászat mellett. Mind a 24 párban lassult a könyvelés. Mind a 48 utalás teljesült. A Q17 egyetlen, gyanúra indított kérésének válasza mindkét esetben 24/24 alkalommal a határidőn belül megérkezett.

| Mérőszám | Folyamatos teljes kapacitás | Visszatérés 64 T után |
|---|---:|---:|
| Terjesztett blokkok száma 8 T alatt, átlag | 7,33 | 28,25 |
| Indítástól az ellenőrzött jóváírásig, átlagos időrés | 318,04 | 884,58 |
| Ugyanez, 95. percentilis | 369 | 1080 |
| Teljes blokkterjesztés a 64 csomóponton, 95. percentilis, időrés | 96 | 518 |
| A legkésőbbi Q17-válasz, időrés | 108 | 105 |

A páronkénti többletidő mediánja 652,5, 95. percentilise 783, maximuma 929 időrés. A blokkterjesztési percentilis nevezője az adott eset összes blokkja, a fizetési percentilisé az adott eset 24 fizetése.

## Mit futtattunk?

- Mindkét ágban a 8T-s blokkfüggő szabály fut. A kontroll 72 T-n keresztül teljes kapacitáson termel. A másik ág a 0–64 T közötti időben 10%-on, utána 100%-on termel. Mindkettőből a [64 T, 72 T) közötti blokkérkezéseket játsszuk le. A három korábbi véletlenmag (402–404) első nyolc pályáját vettük, párosított munkamintákkal. A visszatérési ág 24 blokkszáma egyezett az eredeti szimulátor azonos pályáival.
- Az időskála a meglévő szomszédfigyelési modellből származik, 1 T = 240 szimulált időrés. Mindegyik multicast az adott blokk érkezési időrésében indul. Az azonos időrésbe eső blokkokat is egyenként terjesztjük. A modell egy ellenőrzött blokk kereteit használja azonos méretű terhelésként, ugyanarról a gyökérről. Ez terjesztési mérés, versengő láncágak és változó blokkméret nélkül.
- Páronként azonos a 48 időrésnyi bemelegítés és a rövid fizetési háttérterhelés. A bemelegítésben csak fizetési forgalom van. Az indítás utáni 120. időrés végéig a bemelegítéssel együtt 85 aláírt utalásbeadás és 296 háttér-L2-üzenet keletkezik. A blokkok terjesztését a teljes 8 T-s megfigyelési ablakban követjük. Egy poolhoz egy ellenőrzés indul a külön v2 rendszerútvonalon. A kölcsönözhető Q17 CPU-keret 6,25%.
- Az indításkor egy további, 100 000 atomos fizetés teljes foglalási, terhelési és jóváírási folyamatát futtatjuk. A végpont a három replika egyező könyvelésének, a végső egyenlegeknek és a jóváírási bizonyítéknak az ellenőrzése. A labor hálózati sorainak kiürülését a protokoll több szakaszhatáron megvárja. A késéshez ez a várakozás is hozzájárulhat. Az eredményből önmagában nem következik ugyanekkora késés az első címzettoldali értesítésre vagy éles hálózaton.

<a id="fogado"></a>

## Mikor könyvelt a fogadó?

Ugyanezen a 24 futáspáron az 566,54 időrésnyi átlagos többletből 531,42 időrés (93,8%) már az első fogadóoldali jóváírásig jelentkezett. Az első jóváírástól a végső ellenőrzésig átlagosan további 35,13 időréssel nőtt a várakozás. Mind a 24 párban később könyvelt az első fogadóoldali replika. Az alábbi értékek az utalás indításától számított időrések átlagai.

| Esemény | Normál | Visszatérés | Párosított többlet |
|---|---:|---:|---:|
| A tranzakciós sorrend egyeztetési szakaszának vége | 223,58 | 677,88 | +454,29 |
| Első tartós foglalás a küldőnél | 245,83 | 700,75 | +454,92 |
| Első tartós terhelés a küldőnél | 284,46 | 785,63 | +501,17 |
| Első tartós jóváírás a fogadónál | 316,04 | 847,46 | +531,42 |
| Mindhárom replikán megvan a jóváírás | 317,04 | 850,50 | +533,46 |
| Végső ellenőrzés kész | 318,04 | 884,58 | +566,54 |

A mérőprogram a sikeres SQLite-mentés után rögzítette a szimulációs időt, a jóváírásnál visszaolvasta a fogadó egyenlegét, és ellenőrizte az adott tranzakcióhoz tartozó igazolást. Az első jóváírás a fogadó tárca három másolata közül a legkorábbi. A konkrét replika kiválasztása esetén a három párosított átlagos többlet 531,42 és 533,46 időrés közé esett. A tárcaalkalmazás értesítésének kézbesítése külön mérendő. A sorrend egyeztetésének ideje tartalmazza a labor szakaszhatárain a sorok kiürítését is. A mérés ebből a két költségből csak az együttes időt adja meg.

Mind a 48 visszajátszás egyezett az archivált blokkmenetrenddel, multicast-időkkel, Q17-válaszidővel, Q17-státusszal és végső könyvelési idővel. [Mérőprogram](q17_receiver_credit.py) · [Minden replika időbélyege és az összesítés](q17_receiver_credit.json)

## English

In 24 matched v2 lab pairs, certified settlement of the payment started at the return of mining capacity took 884.58 slots on average versus 318.04 with uninterrupted mining. Every pair was slower, with a mean additional 566.54 slots (paired p95 783, maximum 929). All 48 payments settled. A single Q17 response met the 120-slot deadline in every run with the shared 6.25% CPU reservation. P95 completion of a 64-node block multicast rose from 96 to 518 slots.

Both cases replay the same age window of the 8T block-only model, from 64 T through 72 T. Return traces restore full capacity after 64 T at 10%; controls keep full capacity throughout. The first eight paths of each of the three archived ensembles are sampled without selection. One T equals 240 lab slots. The common finite 85-submission/296-message background includes a 48-slot warm-up. Multicasts use a single verified block as an equal-size payload and a common source. Settlement includes lab stage barriers that drain pending traffic. The experiment does not estimate wall-clock latency or fork rates.

Run from the repository root with the v2 lab dependencies and NumPy installed.

```bash
python experiments/mining/q17_return_payments.py
```

### Receiver credit timestamps

Across all 24 matched pairs, the first durable destination credit was delayed by 531.42 slots on average (316.04 to 847.46). That accounts for 93.8% of the mean end-to-end delay increase. The mean interval from first credit to final verification rose from 2.00 to 37.13 slots, a further 35.13 slots. All three replicas had persisted the credit by 317.04 and 850.50 slots on average. The ordering stage, including its queue-drain barriers, already accounted for 454.29 slots of additional elapsed time. All 48 replays matched the archived network and settlement measurements. The receiver timestamp records the persisted balance and certified credit on a destination replica. App notification delivery is outside this lab.

Reproduce with `python experiments/mining/q17_receiver_credit.py`. [Runner](q17_receiver_credit.py) · [Per-replica observations and summaries](q17_receiver_credit.json)
