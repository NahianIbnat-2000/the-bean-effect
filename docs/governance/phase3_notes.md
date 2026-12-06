# Phase 3 notes: Governance and Reliability

Short running record, per the decision of 2026-12-06 (no full phase report; one paper at the end).
Criteria: `docs/governance/phase3_acceptance_criteria.md` (written before any measurement).

## B. Failure recovery — `tests/unit/test_fault_injection.py`

| ID | Status | What the test does | Defect found and fixed |
|---|---|---|---|
| B1 | Pass | Kills ingestion after 3 of 8 series, reruns twice, compares staged rows with an uninterrupted run (8 × 137 rows, identical). | A killed run was logged with status `running` forever. It is now logged as `interrupted`. |
| B2 | Pass | 30% of HTTP responses are 429/503 (seeded); 40 series all saved; retries in the run log equal the injected failures. | — |
| B3 | Pass | Truncates one payload and garbles one sidecar; staging quarantines both and stages the rest; ingestion refetches the lost series. | **Staging and checkpoint reconciliation crashed on any corrupt Bronze file.** Corrupt files are now checked (JSON validity, SHA-256 against the sidecar), moved to `data/quarantine/` and logged in `data/ops/quarantine.jsonl`. Nothing is deleted. |
| B4 | Pass | A second process holds the warehouse lock: the connection waits and succeeds; with a short budget it fails naming the lock. Export is written to a hidden folder and renamed only after the export guard passes. | A lock timeout raised a bare DuckDB error. **A rejected export stayed in `exports/` under its final name.** Rejected exports now go to `exports/_rejected/`. |
| B5 | Pass | 2 of 8 series fail; the task ends red; the retry fetches only those 2. | — |

**Windows run (2026-12-06):** 98 of 99 passed. B4's success test failed because lineage manifests written on Windows stored paths with backslashes (`exports\\run_1\\...`), while those written in Docker use forward slashes. The same mix affected Bronze partition names, which the lifecycle cascade compares as text, so a manifest written on Windows could fail to match a partition deleted from Docker. All stored paths are now written with forward slashes on every system, and older manifests are normalised when read.

**Windows run 2 (2026-12-06):** after that fix, two lifecycle tests failed on Windows: the warehouse purge compared stored partition names as text, and the test data (like any table filled on Windows before the fix) held backslash names. The purge now normalises names in SQL before comparing (`replace(_bronze_partition, chr(92), '/')`), and a regression test stores Windows-style names deliberately so that Linux CI covers the case too.

## C. Data quality

| ID | Implementation | Status |
|---|---|---|
| C1 | dbt tests: grain uniqueness on every Silver/Gold table; not-null; `expression_is_true` checks (views non-negative, months start on day 1, total = article + redirects + former titles, HHI in (0, 1], 1 ≤ N ≤ editions, N₂ ≤ N₁, shares in [0, 1]); every Gold attention row belongs to a panel pair. | 52 of 52 pass on synthetic data; awaiting the real warehouse. |
| C2 | `quality/data_quality.py`, task `data_quality` in `transform_dag` after dbt: latest month of pageviews and of edition totals against the last complete month. Fails the task only when the run was triggered by ingestion (`conf.from_ingestion`); a manual transform records the result. | Tested on a synthetic warehouse. |
| C3 | Same task: share of (series, edition) pairs active in the previous 12 months that have a row in the latest month. Reported only. | Tested. |
| C4 | Model `gold_dq_volume_flags`: month-on-month change above ×3 with ≥ 1,000 views in one of the two months; the previous month must be present. Count reported by the task. | Tested. |
| C5 | `scripts/phase2_measures.py` cross-check (unchanged). | Passed 2026-12-06 (924 values). |

Results of each run: `data/ops/dq_results.jsonl`.

## A and E. Idempotency, no-op runs, benchmarks, reliability report

- `scripts/phase3_benchmark.py` (run inside the Airflow container): full rebuild from Bronze ×5 into a scratch root that never touches the real staging or warehouse, content hash of every Silver and Gold table after each rebuild (A1), `dbt build` with all tests on every rebuild (A3), the real incremental ingestion ×5 (A2), wall-clock timings and machine specification (E3). Output: `docs/benchmarks/phase3_benchmark_<date>.json`.
- `scripts/reliability_report.py` (E2): `docs/reliability/reliability_report.md` and `.json`, computed from `data/ops/runs.jsonl`, `dq_results.jsonl`, `quarantine.jsonl` and the newest benchmark file only.

**Finding during development (synthetic data, 3 rebuilds):** two tables, `gold_persistence` and `gold_cell_measures`, did not hash identically bit for bit. DuckDB adds floating-point numbers in parallel and in no fixed order, so the last digits of a DOUBLE aggregate differ between identical runs; the largest difference seen was 5 × 10⁻¹⁴ relative. A1 is therefore assessed with DOUBLE columns compared at 12 significant digits, and the tables that differ only at bit level are listed in every benchmark file. This is a refinement of how "identical" is measured for floating-point columns, made before the real benchmark was run, and it is reported rather than hidden. Every published value is rounded far above this level (two or three significant digits).

### First run on the real data (2026-12-06, Airflow container, WSL2, 8 CPUs, 3.7 GB visible; Bronze 3,424 files, 31.8 MB)

| ID | Result | Detail |
|---|---|---|
| A1 (as pre-registered, bit-identical) | **Fail** | `gold_persistence` differed between rebuilds beyond the 12-significant-digit comparison; `gold_cell_measures` and `gold_concentration_yearly` differed at bit level only. |
| A2 | **Fail** | 7 requests in every one of 5 runs. |
| A3 | Pass | All dbt tests passed on all 5 rebuilds. |
| E3 | Measured | Full rebuild median 34.17 s (27.22–44.17; staging 23.86 s, dbt 10.31 s); incremental run median 29.04 s (22.47–34.54). |

**A2: two defects, both fixed.** (1) A series with no views in its latest months was marked up to date, but checkpoint reconciliation compared the checkpoint with the last month that *had* views, judged it stale and refetched the series in every run. Reconciliation now uses the months a stored response *covered* (from its request URL). (2) A title with no pageviews at all (HTTP 404) was stored without a month, so it was refetched from 2015 in every run; it is now marked as checked through the latest month. Both reproduced in tests before the fix and pass after (`tests/unit/test_incremental.py`). The 7 targets will be listed by name in the rerun.

**A1: the 12-digit comparison was itself flawed.** For values near zero (a trend of −0.0004, say) a tiny absolute rounding error is a large relative one, so 12 significant digits can still differ. The benchmark now reports A1 as pre-registered (bit-identical: expected to fail for floating-point tables, and reported as such) and, separately, a value-by-value comparison with floating-point columns within 10⁻⁹ relative and every other column exactly equal. On synthetic data the largest difference was 1.1 × 10⁻¹⁴. The pre-registered criterion is not redefined: the report shows its failure and the size of the differences behind it.

### Rerun after the fixes (2026-12-06, same machine)

A1 as pre-registered (bit-identical): **fail**, in three floating-point tables (`gold_cell_measures`, `gold_concentration_yearly`, `gold_persistence`). Value by value: **pass**, largest relative difference 5.0 × 10⁻¹⁵. A2: **pass**, 0 requests in all 5 runs (the checkpoint repaired itself on the first run). A3: pass. E3: full rebuild median 34.12 s (33.17–40.87; staging 24.12 s, dbt 9.81 s); incremental run with nothing new median 20.87 s (19.62–22.37). Source: `docs/benchmarks/phase3_benchmark_2026-12-06.json`.

## Phase 3 close-out

| Criterion | Result | Evidence |
|---|---|---|
| A1 identical rebuilds | Fail as pre-registered (bit level, floating-point summation order); pass value by value (max 5.0 × 10⁻¹⁵ relative) | benchmark JSON |
| A2 incremental no-op | Pass (after fixing two defects) | benchmark JSON; regression tests |
| A3 no duplicates after reruns | Pass (all dbt grain tests on 5 rebuilds) | benchmark JSON |
| B1–B5 failure recovery | Pass on Windows and Linux (after fixing 4 defects) | `tests/unit/test_fault_injection.py`, `test_lifecycle.py` |
| C1 dbt tests | Pass on real data | `transform_dag` run 2026-12-06 |
| C2 freshness | Pass (November 2026) | `data/ops/dq_results.jsonl` |
| C3 completeness | 496 of 496 pairs (reported) | same |
| C4 volume flags | 295 flagged months, 2 in the latest month (reported) | `gold.gold_dq_volume_flags` |
| C5 results reproducible | Pass (924 values, max 3.3 × 10⁻¹⁵) | `scripts/phase2_measures.py` |
| D1 export guard | Pass | `tests/unit/test_export_guard.py` |
| D2 lifecycle | Pass, including Windows-style partition names | `tests/unit/test_lifecycle.py` |
| D3 repository check in CI | Pass | `.github/workflows/ci.yml` |
| E1 run records | Every DAG task writes one (7 tasks in the report; none left open) | `docs/reliability/reliability_report.md` |
| E2 reliability report | Generated from records only | same |
| E3 benchmarks | Measured, 5 repetitions, machine recorded | benchmark JSON |

Defects found by Phase 3 and fixed: corrupt Bronze crashed staging and ingestion; rejected exports kept their final name; killed runs stayed "running"; Windows paths broke lineage and lifecycle matching (twice); quiet series and 404 titles were refetched every run; the benchmark's own 12-digit comparison was unsound near zero.
