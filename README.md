# UCSN-Coin

[Coin ↔ Wallet · Magyar](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/hu/10_WALLET_KAPCSOLAT.md) · [English](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [UCSN-Wallet](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/main) · [Sprintek](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/SPRINTS.md) · [Nyitott kérdések](https://github.com/neero03gds-a11y/UCSN-Coin/blob/prototype/docs/prototype/QUESTIONS.md)

**`prototype` · R2-P9 v1 · R2-P9 v2 · DAG-2**

[Bányászható Coin és egységes Wallet – indítás, verziók, mérés](docs/prototype/S05_MINING_WALLET.md)

[Tíz sprint](docs/prototype/SPRINTS.md) · [Nyitott kérdések](docs/prototype/QUESTIONS.md) · [Azonos összkapacitás / Equal capacity](experiments/equal_capacity/README.md) · [Ten sprints](docs/prototype/SPRINTS.en.md) · [Open questions](docs/prototype/QUESTIONS.en.md)

[A három prototípus működése](docs/prototype/README.md) · [How the prototypes work](docs/prototype/README.en.md) · [Forráságak és változásnapló / Sources and changes](docs/prototype/SOURCES.md)

A három rendszer közös fejlesztési és összehasonlítási ága. A teljes tesztcsomag mindhárom változaton ugyanazokat a gazdasági forgatókönyveket futtatja.

This branch keeps all three prototypes together and runs the same economic scenarios on each system.

[8 tizedesjegy](decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

[8 decimal places](decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

## Futtatható kutatási rendszer / Runnable research system

[Magyar útmutató](simulations/computational/system_lab/README.md) · [English guide](simulations/computational/system_lab/README.en.md) · [R2-P9 v1 · R2-P9 v2 · DAG-2](simulations/computational/system_lab/evidence/comparison.md)

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python ucsn.py suite --out ucsn-run
python ucsn.py verify ucsn-run/fault/dag8/33 --control ucsn-run/clean/dag8/33
```

## Magyar

[Az UCSN hálózat és a kutatási rendszer funkciói](docs/prototype/FUNKCIOK.md)

Autonóm, decentralizált digitális fizetőeszköz és segélyezési hálózat kutatási projektje. A projekt dokumentációt, kutatási kódot és kísérleti szimulációkat tartalmaz; éles fizetési hálózat még nem működik.

[Magyar dokumentáció](docs/hu/README.md) · [Döntési napló](docs/hu/08_DONTESI_NAPLO.md)

## English

Research project for an autonomous, decentralized digital currency and humanitarian aid network. Contains documentation, research code and experimental simulations; no production payment network is operational.

[English documentation](docs/en/README.md) · [Decision log](docs/en/08_DECISION_LOG.md)

Hungarian is the primary working language; English mirrors the approved Hungarian documentation. Proposals remain separate from approved decisions. Project-owned code and associated documentation are licensed under MIT.

## Kutatási folyamat / Research workflow

[Kutatás / Research](research/README.md) · [Szimulációk / Simulations](simulations/README.md) · [Döntések / Decisions](decisions/README.md)

Az első tanulmánnyal való összefésülés minden gondolatmenet kötelező része. / Reconciliation with the first study is mandatory for each research record.

## Matematikai és gazdasági koncepció / Mathematical and economic concept

M01–M10, v0.1 – 2026-12-07. Szimuláció előtti kutatási alap / Pre-simulation research baseline.

[Magyar tanulmány](research/hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) · [English study](research/en/2026-12-07_mathematical_economic_concept.md) · [Interaktív kalkulátorok / Interactive calculators (offline HTML)](research/tools/2026-12-07_M01-M10_calculators.html)

## Licenc / License

[MIT](LICENSE) (SPDX: MIT). Az UCSN-Coin saját forráskódja és kapcsolódó dokumentációja, beleértve az R2-P9, DAG-2 és N-SN kutatási változatokat, szabadon használható, módosítható és továbbterjeszthető, kereskedelmi célra is, a licenc- és szerzői jogi értesítés megőrzésével. Külső komponensek saját licencfeltételei változatlanok; a licenc nem terjed ki a repón kívüli művekre vagy harmadik fél olyan anyagaira, amelyekre a projektnek nincs licencadási joga. A kutatási kód garancia nélkül érhető el, nem éles pénzügyi szolgáltatás. A külső függőségek pontos licenceit a verziórögzítésnél ellenőrizni kell.

Project-owned source and associated documentation, including R2-P9, DAG-2 and N-SN, may be freely used, modified, redistributed and used commercially subject to the MIT notice requirements. Third-party components retain their own licenses; this does not license works outside the repository or third-party materials the project has no right to license. Research software is provided without warranty and is not a production financial service. Verify dependency licenses for pinned releases.
