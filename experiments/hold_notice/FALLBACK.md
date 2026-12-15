# Gyors foglalási értesítés tartalékúttal · Hold notice failover

2026-12-15 · [Első kísérlet / Initial experiment](README.md) · [Kód / Code](fallback.py) · [Összevetés / Audit](compare_fallback.py) · [Eredmények / Results](fallback.json)

**Javaslat.** Az igazolt foglalás először közvetlenül érkezzen. A fogadó csak az ellenőrzés és tartós mentés után küldjön nyugtát. Ha ez elmarad, a küldő egyszer próbálkozzon újra olyan útvonalon, amely a közvetlen út egyetlen fizikai kapcsolatát sem használja. Az eredmény kísérleti. Az azóta elfogadott [kötelező teljesítés](COMMITMENT.md) az igazolt foglaláshoz és indításhoz kötődik.

**Proposal.** Deliver the certified reservation directly. Acknowledge only after verification and durable storage. If no valid acknowledgement arrives, retry once on a path sharing no physical link with the primary. This is an experiment. The subsequent [mandatory settlement decision](COMMITMENT.md#english) applies after certified hold and launch.

## Milyen különbséget jelentett? · What changed?

- Az eredeti átjárós útvonal mind az öt vizsgált címzettnél a közvetlen úttal közös utolsó kapcsolatot használt. Az ezen a kapcsolaton át érkező értesítések eldobásakor a régi megoldással **0/84**, a külön útvonallal **84/84** értesítés jutott célba. A külön útvonal is tartalmazhat közös csomópontot.
- A normál kézbesítés mediánja 5 / 6 / 5 időrés, a közvetlen üzenet elvesztésekor 38 / 32 / 38 időrés volt, v1 / v2 / DAG-2 sorrendben. A 16 időréses határnál nem volt felesleges újraküldés. Hat időrésnél mind a 84 sikeres utalásnál szükségtelenül elindult a tartaléküzenet.
- A foglalási igazolás a fogadó számára függő tétel. A nyugta a tárolást igazolja. Ha mindkét értesítés elveszett, a nyugta hiányát mind a 84 alkalommal jelezte a kísérlet. A rendes jóváírás ettől függetlenül befejeződött.
- A normál replikák 84/84 alkalommal előbb pótolták a hiányt, mint ahogy a fogadótól a bizonyíték visszaérkezett. Az újbóli alkalmazás változatlanul hagyta a tárcát. Amikor a lemaradt replikától a többi replika foglalási tanúsítványait is elzártuk, a fogadó újranyitott naplójából **84/84** foglalást sikerült helyreállítani.
- Mind a 36 futásban azonos volt a pénzügyi eredmény, a tranzakciós sorrend és a helyreállított egyenleg. Egy átutalás sem íródott jóvá kétszer.

The original relay shared the last link with the direct route for all five destinations. Filtering notices on that link yielded **0/84** deliveries on the original relay and **84/84** after excluding all primary links. Nodes may still overlap. Median delivery was 5 / 6 / 5 ticks normally and 38 / 32 / 38 after primary loss for v1 / v2 / DAG-2. A 16-tick timeout avoided speculative retries here. Six ticks triggered 84 unnecessary retries. Both-path loss left 84 notices explicitly unconfirmed while credit completed. A peer repaired the missing state first in 84 cases. When peer hold certificates were also withheld, the recipient's reopened journal repaired all 84 gaps. All 36 trials matched in order, financial outcomes and restored balances without duplicate credit.

### 5 UCSN · R2-P9 v2

Az első ablakban az 5 UCSN-es utalásra mért időpontok szimulált időrésekben. A `bypass` esetben a fogadó a jóváírás előtt 33 időréssel már tárolta az igazolást. A normál jóváíráshoz képest az értesítés gyorsabb, de a teljes elszámolási idő növekedhet.

Simulated ticks from the start of the first settlement window. The `bypass` recipient stored the notice 33 ticks before credit. Earlier visibility can come with additional settlement time.

| Eset / Case | Foglalás / HOLD | Ismétlés / Retry | Mentés / Stored | Nyugta / ACK | Pótlás / Repair | CREDIT | Blokk / Block |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 112 | – | – | – | – | 172 | 255 |
| healthy | 117 | – | 123 | 127 | – | 185 | 268 |
| bypass | 118 | 134 | 151 | 155 | – | 184 | 267 |
| isolated | 116 | 132 | 149 | 157 | 155 | 187 | 282 |

## Kísérleti beállítások · Setup

A [korábbi próba](README.md) változatlan 5 UCSN-es bemenete, 402-es véletlenmag, 64 blokkfogadó és három tárcareplika. Minden változaton ugyanaz a 12 eset fut. Esetenként 14 blokk, 28 sikeres utalás és 14 tervezett elutasítás. A C6 önálló mérés. A fogadó címét és az eredeti kérelmet a foglalás ellenőrzésekor kötjük össze. A nyugta HMAC-hitelesítése a címzettet, a köteggyökeret és a foglalás azonosítóját is ellenőrzi a labor tesztkulcsaival. A jogosultsági és elszámolási szabályok változatlanok.

Same 5 UCSN workload as the [initial trial](README.md), seed 402, 64 block peers, three wallet replicas. Twelve cases per variant with 14 blocks, 28 accepted and 14 expected rejections each. C6 is separate. The notice verifies the signed request and intended recipient. A test-key HMAC binds the acknowledgement to the recipient, batch root and hold decision. The experiment leaves eligibility and settlement rules unchanged.

| Eset / Case | Feltétel / Condition |
|---|---|
| off | Értesítés nélküli kontroll / No notice |
| direct | Korábbi közvetlen értesítés nyugta nélkül / Direct only, no ACK |
| healthy | Közvetlen kézbesítés nyugtával, 16 időréses várakozás / Direct with ACK, timeout 16 |
| short | Hibamentes hálózat, 6 időréses határ / Healthy transport, timeout 6 |
| drop | Közvetlen üzenet elvész / Primary notice lost |
| late | Az első példány 40 időréssel késik / First copy delayed by 40 ticks |
| ack_loss | Az első nyugta elvész / First ACK lost |
| both | Mindkét értesítés elvész / Both notices lost |
| shared | A közös utolsó kapcsolaton érkező értesítések kiesnek / Notices using the original shared last link fail |
| bypass | Ugyanez a kiesés, új útvonalon / Same filter with link-disjoint fallback |
| repair | Elvész az első értesítés és a 2. replika foglalási B válaszai, a társjavítás elérhető / Primary and replica 2 HOLD B replies lost, peer recovery available |
| isolated | Ezenfelül a társak foglalási tanúsítványai sem jutnak el a 2. replikához / Also withhold peer HOLD certificates from replica 2 |

Az időzítő a foglalástól indul. A második próbálkozás után még 44 időrés jut nyugtára. A küldő csak a nyugtából értesül a sikeres tárolásról. Az azonos igazolás ismételt kézbesítésekor a fogadó az adatbázis azonos rekordját ellenőrzi és újra nyugtáz. A SYSTEM szakasz a 0 → 10 → 21 → 1 átjátszási rendet követi, utána USER útvonal ér a tárcához. Az új változat az elsődleges út összes élét mindkét irányban kizárja a tartalékútról és annak nyugtaútjáról. Az R2-P9 v2 a külön rendszerkapcsolatokat használja. A v1 és a DAG-2 a meglévő közös hálózaton kerüli meg ezeket az éleket.

The timer starts at HOLD with another 44 ticks after the retry. Only a verified ACK confirms storage to the sender. Duplicate packets are checked against the durable record and acknowledged again. The relay follows SYSTEM stages 0 → 10 → 21 → 1 and a USER path to the wallet. The new fallback and its return ACK exclude both directions of all primary links. V2 uses dedicated system links. V1 and DAG-2 route around the excluded links on their existing mesh.

## Ráfordítás · Resource costs

A Δ B és Δ CPU az adott rendszer értesítés nélküli futásához képest mutatja az összes élen továbbított bájtok és a modellezett CPU-munka változását. A normál nyugtázás külön többlete a korábbi `direct` változathoz viszonyítva sikeres utalásonként átlagosan 1488 / 1470 / 1506 bájt v1 / v2 / DAG-2 sorrendben. A mentés ideje a HOLD óta eltelt idő mediánja. Az előny az értesítés nélküli kontroll jóváírása és az igazolás mentése közötti párosított különbség mediánja, azonos ablakkezdethez mérve. A Ticks oszlop a teljes futás időréseinek száma. A tizedesjel pont.

Δ B and Δ CPU are changes in total link bytes and modelled CPU work versus the variant's `off` trial. Compared with `direct`, the normal ACK adds an average 1488 / 1470 / 1506 bytes per accepted transfer for v1 / v2 / DAG-2. Delay is the median ticks from HOLD to durable storage. Lead is the median paired difference between control credit and receipt relative to the same window start. Ticks covers the entire run.

### R2-P9 v1

| Eset / Case | Tárolt / Stored | Újraküldés / Retry | Másolat / Duplicate | Idő / Delay | Előny / Lead | Δ B | Δ CPU | Ticks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| off | 0 | 0 | 0 | – | – | 0.00% | 0.00% | 8866 |
| direct | 28 | 0 | 0 | 5 | 126.5 | 0.46% | 0.61% | 8984 |
| healthy | 28 | 0 | 0 | 5 | 125 | 0.54% | 0.83% | 9102 |
| short | 28 | 28 | 28 | 5 | 116 | 2.20% | 2.85% | 9576 |
| drop | 28 | 28 | 0 | 38 | 93.5 | 2.12% | 2.60% | 9039 |
| late | 28 | 28 | 28 | 38 | 93.5 | 2.20% | 2.85% | 9052 |
| ack_loss | 28 | 28 | 28 | 5 | 125 | 2.20% | 2.82% | 9197 |
| both | 0 | 28 | 0 | – | – | 2.04% | 2.35% | 9038 |
| shared | 0 | 28 | 0 | – | – | 1.99% | 2.31% | 8996 |
| bypass | 28 | 28 | 0 | 38 | 93.5 | 2.12% | 2.60% | 9039 |
| repair | 28 | 28 | 0 | 37 | 92.5 | -2.37% | -2.32% | 9467 |
| isolated | 28 | 28 | 0 | 37 | 92.5 | -1.75% | -1.65% | 9472 |

### R2-P9 v2

| Eset / Case | Tárolt / Stored | Újraküldés / Retry | Másolat / Duplicate | Idő / Delay | Előny / Lead | Δ B | Δ CPU | Ticks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| off | 0 | 0 | 0 | – | – | 0.00% | 0.00% | 4545 |
| direct | 28 | 0 | 0 | 6 | 52 | 0.88% | 1.05% | 4652 |
| healthy | 28 | 0 | 0 | 6 | 50.5 | 1.02% | 1.42% | 4770 |
| short | 28 | 28 | 28 | 6 | 44.5 | 2.78% | 3.71% | 5087 |
| drop | 28 | 28 | 0 | 32 | 25.5 | 2.64% | 3.29% | 4730 |
| late | 28 | 28 | 28 | 32 | 25.5 | 2.78% | 3.71% | 4739 |
| ack_loss | 28 | 28 | 28 | 6 | 49 | 2.78% | 3.65% | 4841 |
| both | 0 | 28 | 0 | – | – | 2.48% | 2.85% | 4730 |
| shared | 0 | 28 | 0 | – | – | 2.40% | 2.78% | 4722 |
| bypass | 28 | 28 | 0 | 32 | 25.5 | 2.64% | 3.29% | 4730 |
| repair | 28 | 28 | 0 | 29 | 28.5 | -0.40% | -0.88% | 4925 |
| isolated | 28 | 28 | 0 | 29.5 | 28.5 | 0.51% | 0.30% | 4939 |

### DAG-2

| Eset / Case | Tárolt / Stored | Újraküldés / Retry | Másolat / Duplicate | Idő / Delay | Előny / Lead | Δ B | Δ CPU | Ticks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| off | 0 | 0 | 0 | – | – | 0.00% | 0.00% | 8866 |
| direct | 28 | 0 | 0 | 5 | 126.5 | 0.46% | 0.61% | 8984 |
| healthy | 28 | 0 | 0 | 5 | 125 | 0.54% | 0.83% | 9102 |
| short | 28 | 28 | 28 | 5 | 116 | 2.20% | 2.85% | 9576 |
| drop | 28 | 28 | 0 | 38 | 93.5 | 2.12% | 2.60% | 9039 |
| late | 28 | 28 | 28 | 38 | 93.5 | 2.20% | 2.85% | 9052 |
| ack_loss | 28 | 28 | 28 | 5 | 125 | 2.20% | 2.82% | 9197 |
| both | 0 | 28 | 0 | – | – | 2.04% | 2.35% | 9038 |
| shared | 0 | 28 | 0 | – | – | 2.00% | 2.31% | 8996 |
| bypass | 28 | 28 | 0 | 38 | 93.5 | 2.12% | 2.60% | 9039 |
| repair | 28 | 28 | 0 | 37 | 92.5 | -2.37% | -2.32% | 9467 |
| isolated | 28 | 28 | 0 | 37 | 92.5 | -1.76% | -1.65% | 9472 |

## Korlátok · Limits

- Az értesítés és a nyugta elvesztését a fogadási határon modellezzük, a megtett út teljes költségével. A `shared` és `bypass` eset ugyanazt az utolsó kapcsolatot szűri kizárólag az értesítéseknél. A konszenzus forgalma továbbra is áthaladhat. Közös csomópont, teljes hálózati szakadás, hibás tárca vagy tartósan kieső címzett további vizsgálatot igényel.
- A `repair` és `isolated` sorokban a lemaradás megváltoztatja a replikák üzenetváltását. Egyes szavazási körök kimaradnak, ezért a negatív változásból nem vezethető le általános megtakarítás. A teszt indítja a bizonyíték visszaküldését. A valódi hibafelismerés és a hiányzó igazolás lekérése még nyitott.
- Egyetlen topológiát és rögzített terhelést vizsgáltunk. A 16 időrés kísérleti érték. Az időzítő a labor előrehaladó óráját használja, a nyugta küldése előtt nincs mesterséges várakozás. A CPU-költség a csomagkezelést és a beárazott műveleteket tartalmazza. Az útvonal-keresés, a kriptográfia és a tartós írás valódi hardverköltsége külön mérendő.

Loss is injected at the receive boundary after charging the traversed path. The shared-link filter affects notices only. Consensus traffic can still pass. Common-node failures and full partitions remain open. Lag changes the voting traffic in the repair cases. Some rounds are skipped, so negative deltas do not establish savings. The harness triggers proof return. Real failure detection and proof requests remain open. The 16-tick threshold is experimental on one topology. Timers use the advancing simulator clock. CPU counters cover transport and model jobs. Real cryptography, route calculation, storage and energy costs remain unmeasured.

## Futtatás · Reproduction

Python 3.12 · NetworkX 3.4.2 · új kimeneti mappa / fresh output directory

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/hold_notice/compare_fallback.py fallback-results
python -B experiments/hold_notice/compare_fallback.py fallback-results --audit-only
```

A `fallback-results/fallback.json` a teljes összevetést, az egyes `row.json` fájlok a tranzakciónkénti eseményeket tartalmazzák. / See the generated summary and per-trial event files for all timings.
