# SIM-013 napi szimulátor

[8 tizedesjegy](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#ucsn-8) · [180 milliárdos DAG-referencia](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#dag-reference) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

[8 decimal places](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#ucsn-8) · [180 billion DAG reference](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#dag-reference) · [Levies, activity issuance and season boundary](../../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215)

A BTC-adatsor visszajátszása megtartja az eredeti ciklushosszt. A [nyolctizedes DAG-próba](../system_lab/README.md) külön futtatható.

## V0 · R1

Python 3.10+ standard library. Run from this directory. The source manifest is pinned by default. For a replacement with the same schema and genesis convention, pass its SHA-256 through `--manifest-sha256`.

```powershell
python -B -m unittest -v 2>&1 | Tee-Object -FilePath tests.log
python -B simulate.py --data D:/UCSN/data/derived/BTC_daily_merged_v01_2026-12-08 --validate
python -B simulate.py --data D:/UCSN/data/derived/BTC_daily_merged_v01_2026-12-08 --results D:/UCSN/results --run-id SIM013-V0-local --test-report tests.log
```

Retry an interrupted run with the same arguments and `--resume`. SQLite atomically commits each UTC day and its synchronized checkpoint. Run directory IDs are unique. Preserve the manifest, tests log and database for resumption. The checksums file records the completed exports. Coverage and scenario columns describe how to interpret the series. Use one process per run ID.

- `history.py` validates SHA-256, bounds, part sizes, schema, flags and full calendar. Source decimals are parsed exactly. The initial horizon excludes the 198 terminal volume-only days. At the model boundary convert observed volume to 10⁻⁸ units, ties to even.
- `economy.py` runs R1 allocation for M01 and M06–M09. All levies initially belong to eligible users. Only levies collected after both original reserves run out split 33/67. The first activity stage splits 33/67 regardless of prior activity. A1 is debited once from the finite reserve. Subsequent activity stages require a positive levy and at least 10% growth. R2 shares the opening activity allocation equally across existing wallets, including inactive wallets. Under clock_only the first stage spans the mined heights in the opening window. A single immutable daily BTC record drives each world. The 12 default worlds cover 70/30 and 80/20 stock, 33/67 activity stages and a separate levy transition, 25 and 50 bps, and low/base/high volume. Fee is floored on daily aggregate demand. Each closed block cycle gets its exact integer portion of the day’s fee, by block count. A no-block day contributes to the current cycle. The first cycle starts with height 0, and the 30-day calendar starts at UTC midnight on the genesis date. The configurable evenly spaced block clock is synthetic. M06 catch-up uses the last simulated block timestamp of each day, which preserves daily cumulative release and split in R1. Community pools remain pending in R1.
- `simulate.py` preserves observed BTC data alongside synthetic subsidy and supply columns. An inferred height of zero marks the nonspendable BTC genesis. Normal reward uses integer halving and a research residual rule: distribute remaining atoms across the first zero-rate cycle. Under `clock_only`, the theoretical height-zero subsidy enters that residual. `normal_reward` credits height zero for UCSN. `stock_ratio` scales demand by the configured UCSN cap divided by BTC's nominal 21M cap, including genesis. These are simulation conventions.
- R1 circulating balance is the net aggregate allocation. It can become negative in a fixed-demand stress scenario. Individual fulfillment, fees per transfer, wallet eligibility, paid community rewards and maintenance coverage require R2. Outputs with source data stay local.

## Imputation

Observed provider estimates are identical across gap variants before normalization. If the historical count of non-coinbase transactions is zero, a missing volume is a derived zero. Early positive-count gaps use the median BTC amount per transaction over the first 30 overlapping observations. Internal gaps use the median over a ±90-day window. Multiply by daily TxCnt and by configurable factors of ½, 1 or 2. These are sensitivity multipliers. The result uses integer atoms. A causal variant forbids future calibration and stops at unavailable evidence. The default masked-day test evaluates single-day gaps across the observed period. It cannot verify retrospective extrapolation before source coverage.

## Tests and research gates

The V0 tests map to the aggregate P00 M01/M06/M07/M08/M09 fixtures. They cover both fee tiers, opening 33/67 even without prior activity, the inclusive 10% threshold and zero baselines, split and catch-up, halving boundaries, terminal residue, normalized steps, delayed activation, post-normal deferral and post-season allocation, input provenance, clock and SQLite resumption. See [PLAN.md](PLAN.md) for the funded and research stages.
