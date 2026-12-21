# ECO-R004 / Q69 · Elkülönített, közös jutalékú fizetési kísérlet
# Separate shared-levy payment experiment

**2026-12-21 · S05:** A fix 0,5%-os, 50/50-es megbízás a külön bekapcsolható [S05 teszthálózati profilban](../../docs/prototype/S05_NODE.md) is elérhető. The [S05 node and CLI](../../docs/prototype/S05_NODE.en.md) now support dual approval, gross outgoing and net incoming reference flow. The notes below describe the historical isolated experiment.

**Státusz: PROPOSED / RESEARCH ONLY.** Nem része az S05 node-nak, a főkönyvi konszenzusnak vagy a Cake Walletnek. Az M01 elfogadott szabály változatlan. Az [ECO-R004 felvetés](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/hu/2026-12-05_kozos_jutalek.md) és [Q68–Q69](../../docs/prototype/QUESTIONS.md#q68) külön döntést igényel.

**Status: research only.** Not part of S05, consensus or Cake Wallet. Approved M01 is unchanged; Q68 remains a decision.

**Elfogadott részlet / Accepted detail · 2026-12-17:** [A fogadói vállalt rész levonható a beérkező összegből](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-recipient-deduction); nem kell hozzá külön előzetes fedezet. [Recipient's agreed share may be deducted from the incoming transfer](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-recipient-deduction); prior separate recipient funding is not required. The existing lab already exercises this funding method.

**Elfogadott arány / Accepted split · 2026-12-17:** [Rögzített 50/50](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#eco-r004-fixed-half): a közösségi jutalék fele a küldőé, fele a fogadóé; nem választható arány. [Fixed 50/50](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-fixed-half): sender and recipient each bear half; no configurable split. The v2 disposable lab rejects all other shares before posting; its signature domain is distinct from v1. The generalized arithmetic grid and M01 100% sender share survive as arithmetic controls only. Odd residual atom handling, gross/net basis, U payer, rate/eligibility effects and distributed integration remain open.

## Mért hipotézis / Hypothesis under test

- T bruttó összeg, J = lefelé kerekített T × r; a normál vagy emelt r 50–10000 bázispont. Kedvezményes 25 bázispont és M02–M05 következmények nincsenek implementálva.
- A végrehajtható arány fix 50/50; a kísérleti kerekítés egyelőre lefelé kerekíti a küldő felét, a páratlan maradék atomot a fogadóra terheli (ez még nem elfogadott szabály). A fogadó része a kapott T-ből kerül levonásra, ezért a küldő T + küldői rész + U összeget, a fogadó T − fogadói rész összeget könyvel. A puffer J-t kap, U külön tétel.
- Mindkét tulajdonos ugyanazon hálózathoz, felekhez, összeghez, kulcshoz, arányhoz, U-hoz, egyszeri nonce-hoz és lejárathoz kötött szándékot ír alá, külön szerepcímkével. A SQLite tranzakció egyetlen atomi művelet a terhelés, jóváírás, puffer, U és nyugta számára. A korábban lezárt azonos megbízás lejárat után is ugyanazt a nyugtát adja.
- Nem végleges bruttó/nettó-, díjviselési-, kerekítési- vagy lejárati szabály. A SQLite előjeles 64 bites tartomány a labor korlátja, nem a pénznem készletkorlátja.

English: T is gross, J = floor(T × r); rates 50–10000 basis points only. Executable share is fixed at 50/50. In the unapproved rounding hypothesis the sender's half is floored and the recipient bears the residual atom, deducted from its gross credit. Sender pays U. Both owners sign the same domain-bound intent with role-specific signatures. Single SQLite transaction commits both balances, the levy pool, operating fees and receipt. No M02–M05 changes or discounted rate; the tested approach, rounding, expiry and gross/net choices are hypotheses, not decisions. SQLite signed-64-bit storage is a lab limit. Distributed finality, cancellation, holds, wallet UI, and recovery across peers remain open.

| Teszt / Test | Várt hipotézis / Expected hypothesis |
|---|---|
| 10,000 atoms, 50 bps, 50/50, U=5 | Sender debit 10030; receiver credit 9975; pool 50; U 5 |
| Same with 100% sender share | M01 arithmetic control: debit 10055; credit 10000; pool 50; U 5 |
| 126 arithmetic configurations (comparison only) | No lost atom, exact conservation |
| Seven alternative signed shares | Reject without any posting; fixed 50/50 still succeeds |
| Missing/wrong approvals, expiry, insufficient funds | No partial state |
| Eight concurrent repeats; two funded competitors | Exactly one posting for a repeated intent; only one competing debit can fit |
| Process termination at five persistence boundaries | Four pre-commit rollbacks and one post-commit lost-response recovery |

## Reproduction

From this directory, Python 3.12:

```sh
python -m pip install cryptography==50.0.0
python -B -m unittest -v test_shared_levy
```

Historical v1 local first run: seven tests passed (including 126 arithmetic cases, five separate subprocess interruptions and eight concurrent repeated submissions). The tests use generated disposable keys and value-less atom balances. [CI](../../.github/workflows/q69-shared-levy.yml).

[GitHub Actions 50092819789](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092819789): Linux, macOS és Windows mindegyikén hét teszt sikerült / seven tests passed on each OS.

**v2 fixed split:** local Linux run: eight tests passed, including seven rejected alternative shares with unchanged state. M01 unchanged; this is not network integration. CI for v2 is tracked separately.
