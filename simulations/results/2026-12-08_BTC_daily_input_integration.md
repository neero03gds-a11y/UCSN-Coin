# BTC daily input integration / Napi BTC bemeneti adatok egyesítése
2026-12-08 · SIM-013 · Data acquisition evidence / adatbeszerzési eredmény, not a validated simulation.

## Sources / Források
- Coin Metrics Community Data: https://github.com/coinmetrics/data/blob/master/csv/btc.csv — source blob 5e50f336d268e1f3a38e9885b5aaef36de529700, CC BY-NC 4.0, local 6351 dated rows 2009-01-03–2026-05-24; last filled network day 2026-05-23.
- Blockchain.com Estimated Transaction Value: https://www.blockchain.com/explorer/charts/estimated-transaction-volume — Codi retrieved 2026-12-08, 5924 daily BTC values 2010-08-28–2026-12-07; source CSV SHA-256 a0dc9508fd643c6287a9e5274b06fbf31da287e3683fb00820e3f9192945ea53. Estimated transfer value excludes BTC returned as change according to provider; not exact observed economic payments. Terms for further redistribution are not established here.

## Joined local input / Egyesített helyi bemenet
Dataset ID: BTC_daily_merged_v01_2026-12-08.
Location: derived/BTC_daily_merged_v01_2026-12-08 (Windows D:\UCSN\data\derived\BTC_daily_merged_v01_2026-12-08).
Manifest SHA-256: fa156acbad6aa88283c554668c52a9d3469845df64b05270c06b0b97526c5732.
29 CSV parts, 708656 bytes excluding manifest and verification reports. Original source files unchanged. No source data committed to public Git.
Full UTC calendar join, preserving source decimal strings and blanks; no imputation, value normalization, or genesis adjustment. Columns: time, BlkCnt, IssTotNtv, SplyCur, AdrBalCnt, AdrActCnt, TxCnt, TxTfrCnt, FeeTotNtv, estimated_transaction_volume_btc, network_status, volume_status. The two status fields distinguish observed, partial/missing network data, before-coverage and source-gap volume.
All source part hashes checked during join; every output part read back, schema/status/date continuity and counts checked, and output SHA-256 matches the write result. Full part inventory in local manifest.

| Coverage / Lefedettség | Days / Napok |
|---|---:|
| Full daily calendar 2009-01-03–2026-12-07 | 6548 |
| Both network and estimated volume | 5726 |
| Network only (includes 6 partial initial days) | 624 |
| Volume only | 198 |
| Neither | 0 |
| Volume missing before first coverage | 602 |
| Volume internal gaps | 22 |
| Network-only days with TxCnt=0 | 258 |
| Network-only days with TxCnt>0 | 366 |

Internal volume gaps: 2011-08-13 through 2011-08-26 inclusive; 2021-12-11, 2021-12-21, 2021-12-24, 2023-07-14, 2023-11-14, 2024-06-30, 2024-11-18, 2025-06-24. Six initial network rows lack IssTotNtv; source genesis convention must be reconciled separately.

## Next / Következő lépés
Obtain alternative documented early/gap volume series and post-2026-05-23 network metrics; compare common-day definitions/values before combining. A zero TxCnt may support derived zero economic volume only after checking metric semantics; do not silently replace missing data. 366 positive-TxCnt missing-volume days require source coverage or explicitly labelled scenario estimates. Until then, daily input is suitable for developing the aggregate simulator and partial observed-data tests, not an unqualified complete historical replay. Daily address counts are proxies, not individual wallets; individual flows/eligibility and within-day events require model assumptions. BTC-to-UCSN volume normalization, economic clock/block-cycle allocation and missing-data policy remain explicit research decisions. Prior raw-collection plan and source data untouched; no simulation or deletion initiated.

HU: Az egyesített idősor nem teljes történeti főkönyv és nem új gazdasági konszenzus. A napi aggregált szimulációs irányt külön kell egyeztetni a SIM-013 teljes eseményszintű kontrolltervével; a megőrzött nyers BTC-minta továbbra is használható ellenőrzésre.
