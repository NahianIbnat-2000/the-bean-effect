# Reliability report

Generated 2026-12-06T14:31:58 UTC by `scripts/reliability_report.py` from 155 run records in `data/ops/runs.jsonl`. Every number below is computed from those records; none is typed by hand.

## Pipeline tasks

| DAG | Task | Runs | Success | Failed | Interrupted | Never closed | Success rate | Median s | p90 s | Max s | HTTP requests | Retry rate | Errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| compliance_lifecycle_dag | enforce_lifecycle | 13 | 13 | 0 | 0 | 0 | 100.0% | 1.95 | 19.26 | 29.67 | 0 | – | – |
| transform_dag | bronze_to_staging | 39 | 39 | 0 | 0 | 0 | 100.0% | 7.03 | 26.03 | 43.95 | 0 | – | – |
| transform_dag | data_quality | 2 | 2 | 0 | 0 | 0 | 100.0% | 0.4 | 0.53 | 0.53 | 0 | – | – |
| transform_dag | dbt_build | 31 | 30 | 1 | 0 | 0 | 96.8% | 10.39 | 13.53 | 16.27 | 0 | – | CalledProcessError (1) |
| website_export_dag | export_attention | 38 | 37 | 1 | 0 | 0 | 97.4% | 0.22 | 0.3 | 0.49 | 0 | – | IOException (1) |
| wikimedia_ingestion_dag | fetch_edition_totals | 3 | 3 | 0 | 0 | 0 | 100.0% | 310.63 | 352.69 | 352.69 | 0 | – | – |
| wikimedia_ingestion_dag | fetch_pageviews_incremental | 19 | 18 | 1 | 0 | 0 | 94.7% | 3.56 | 51.15 | 2430.93 | 1052 | 0.2% | FileNotFoundError (1) |

Failed and interrupted runs are kept in the record: they are the history of incidents found and fixed (see `docs/governance/phase3_notes.md`). *Never closed* counts records written before 2026-12-06, when a killed run could not yet record itself as interrupted.

## Data quality

- Data-quality runs recorded: 2 (0 not passing).
- Latest (2026-12-06): freshness of pageviews **pass** (latest month 2026-11-01), edition totals **pass**.
- Completeness of 2026-11-01: 496 of 496 active series-edition pairs.
- Volume flags (month-on-month change above ×3): 295 in total, 2 in the latest month.
- Bronze files quarantined as corrupt: 0.

## Benchmarks

From `docs/benchmarks/phase3_benchmark_2026-12-06.json`.

- Machine: Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.41, 8 CPUs, 3.7 GB visible; Python 3.12.16, DuckDB 2.0.1, Core:. Bronze: 3424 files, 31.8 MB.
- Full rebuild (Bronze → staging → dbt build with all tests): median **34.12 s** (range 33.17–40.87, n = 5); staging 24.12 s, dbt 9.81 s.
- Incremental run with nothing new: median **20.87 s** (range 19.62–22.37).
- A1 idempotency, as pre-registered (bit-identical tables): **fail**. Tables differing in the last bits of floating-point values: gold.gold_cell_measures, gold.gold_concentration_yearly, gold.gold_persistence. Value by value, with floating-point columns within 1e-9 relative: **pass** (largest relative difference 5.0e-15).
- A2 incremental no-op: **pass**.
