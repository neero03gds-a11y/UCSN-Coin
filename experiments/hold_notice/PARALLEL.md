# S01 · Azonnali foglalás és párhuzamos indítás / Immediate hold and concurrent launch

2026-12-15 · [Sprint](../../docs/prototype/SPRINTS.md#s01) · [Q01](../../docs/prototype/QUESTIONS.md#q01) · [Q03](../../docs/prototype/QUESTIONS.md#q03) · [Wallet W04.5](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w04-5) · [Kód / Code](parallel.py) · [Adatok / Data](parallel.json) · [Korábbi mérés / Earlier test](FALLBACK.md)

**Elfogadott sorrend.** A fizető által jóváhagyott, érvényes fizetés első pénzügyi lépése az azonnali fedezetfoglalás. A normál M01 esetben az összeg, a jutalék és az esetleges U együtt kerül ki az elkölthető egyenlegből. Az igazolt foglalás ugyanabban az eseményben indítja a tranzakció adatainak elküldését és az elszámolást. A fogadó nyugtája a kézbesítéshez tartozik. A fizetés nem vár rá. Sikertelen foglalásról nem küldhető sikeres foglalási jelzés. A fizetési kérelem önmagában nem foglal.

A fogadó a tranzakció azonosítóját, az összeget, a címzettet és a foglalási bizonyítékot összetartozóként ellenőrzi. Az előjelzés függő tétel. A nyugta elmaradása önmagában sem törlést, sem új fizetést, sem felszabadítást nem indokol. Az ismétlés ugyanarra a fizetésre vonatkozik. Az azóta elfogadott [kötelező teljesítés](COMMITMENT.md) az igazolt foglaláshoz és indításhoz kötődik.

## Mit igazolt a kísérlet?

A [közös futtató](../../simulations/computational/system_lab/network.py) körönként kiüríti az üzenetsort. A külön próba minden helyi replikán a saját igazolt foglalásából azonnal ütemezi a terhelést. A mérés az értesítést indító replikán történik. A befogadás és sorrendképzés ideje megelőzi a mért eseményt. Az azonnali indítás nem jelent nulla hálózati késést.

Három változat × hét eset. Futásonként 42 kérés, 28 sikeres, 14 elutasított. A kikapcsolt kontroll mellett hat aktív eset szerepel. A 504 igazolt foglalás mindegyikénél ugyanabban az időrésben került sorba az értesítés és a terhelés. A terhelési kör 408 esetben még abban, 96 esetben a következő időrésben elindult. Mind a 420 kézbesítésnél megelőzte az üzenet beérkezését. Mindkét értesítés elvesztésekor 84/84 fizetés nyugta nélkül is teljesült. A pénzügyi eredmény, sorrend és helyreállított végállapot egyezett a kontrollal. Az elutasított tételekhez nem tartozott sikeres foglalási értesítés.

| Változat / Variant | Normál kézbesítés / Normal | Első üzenet elveszett / First lost, 16 → 21 | Felesleges ismétlés / Unnecessary retry, 16 → 21 |
|---|---:|---:|---:|
| R2-P9 v1 | 7 | 35 → 43 | 0 → 0 |
| R2-P9 v2 | 8 | 30 → 32 | 9 → 0 |
| DAG-2 | 7 | 35 → 43 | 0 → 0 |

A kézbesítési adatok mediánok a foglalástól számított szimulációs időrésekben. Az ismétlések száma 28 sikeres fizetésre vonatkozik. A két időhatár kísérleti érték. Az előző kísérlet eltérő ütemezéssel futott. A modellben nyilvános tesztkulcsok, közös folyamat és a rövid DAG8-terhelés szerepel, az első utalás 5 UCSN. A minta nem igazolja a teljes S01 vagy S02 lezárását, a valós véglegességet vagy a fizikai késleltetést.

## English

The first financial action for an authorized valid transfer is to reserve the full debit immediately. For M01 this covers the amount, levy and any U. A request alone reserves nothing. On certified hold, enqueue transaction details and start settlement independently of delivery or ACK. A rejected hold cannot generate a successful notice. Check the transaction reference, amount, recipient and proof together. The recipient sees a pending payment. A missing ACK alone cannot cancel, repeat or release the payment. Retries reuse its identity. The subsequent [mandatory settlement decision](COMMITMENT.md#english) applies after certified hold and launch.

The isolated test schedules debit from each replica's own certified hold before the common runner drains its queues. It observes timing at the notifying replica after admission and ordering. Each of 21 trials has 28 successes and 14 rejections. Six active cases per variant give 504 holds with notice and debit queued in the same slot. Debit started in that slot 408 times and the next slot 96 times, before all 420 delivered notices. All 84 double-loss payments completed without an ACK. Order, balances and restored state matched controls. Table values are median simulated delivery slots and unnecessary retry counts per 28 successes. Neither timeout is final. Single process, public lab keys and short DAG8 workload, including a 5 UCSN transfer. Full integration, live finality and physical latency remain unverified.

## Futtatás / Reproduction

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/hold_notice/parallel.py s01-parallel
python -B experiments/hold_notice/parallel.py s01-parallel --audit-only
```

`off` = eredeti kontroll / original control. `healthy`, `drop`, `ack_loss`, `both` = normál, első értesítés elveszett, első nyugta elveszett, mindkét út elveszett / normal, primary lost, first ACK lost, both notices lost. `healthy21`, `drop21` = 21 időréses ismétlési határ a 16 helyett / 21-slot retry threshold instead of 16.
