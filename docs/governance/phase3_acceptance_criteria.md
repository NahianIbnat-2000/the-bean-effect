# Phase 3 acceptance criteria: Governance and Reliability

Written 2026-12-06, **before** any Phase 3 measurement. Per the specification (section 8), thresholds are set before evaluation and are never lowered afterwards. A criterion that fails is reported as failed, with the reason; it is not redefined.

Where no defensible numeric target exists (speed), the criterion is reproducibility, not a number: no benchmark target is invented.

## A. Idempotency and incremental processing
| ID | Criterion | Pass condition |
|---|---|---|
| A1 | Rebuild idempotency | Building staging + dbt twice from the same Bronze gives identical content hashes for every Silver and Gold table (100%). |
| A2 | Incremental no-op | A second ingestion run in the same month makes **0** per-article pageview requests for targets already up to date. |
| A3 | No duplicates after reruns | Every Silver/Gold grain test passes after three consecutive runs of the full chain. |

## B. Failure recovery (fault injection, on synthetic or copied data)
| ID | Fault | Pass condition |
|---|---|---|
| B1 | Ingestion killed mid-run | Rerun completes; no duplicate and no missing (project, article, month) rows compared with an uninterrupted run. |
| B2 | HTTP 429/5xx on 30% of requests | Run completes through retries; all targets saved; retries recorded in the run log. |
| B3 | Corrupted or truncated Bronze file | Staging quarantines the file (moved aside, logged with reason) and processes the rest; the run does not crash. |
| B4 | Warehouse locked by another process | Export waits and succeeds within its retry budget, or fails loudly with the lock named; never writes a partial export. |
| B5 | Failed target in ingestion | Task ends red with the count of failed targets; successful targets are kept; a retry fetches only the failed ones. |

## C. Data quality
| ID | Check | Pass condition |
|---|---|---|
| C1 | dbt tests | All grain (uniqueness), not-null, accepted-range and referential tests pass. |
| C2 | Freshness | After a scheduled run, the latest month in Silver pageviews equals the last complete calendar month. |
| C3 | Completeness | Reported, not thresholded: share of panel article-editions with a row for the latest month, among those with views in the previous 12 months. |
| C4 | Volume anomalies | Flagged, not failing: any edition-series month whose views change by more than a factor of 3 against the previous month, with at least 1,000 views in either month. Flags are stored in a data-quality table with the run id. |
| C5 | Results reproducibility | `scripts/phase2_measures.py` cross-check passes (relative difference < 1e-9). |

## D. Governance
| ID | Criterion | Pass condition |
|---|---|---|
| D1 | Export guard | Rejects 100% of synthetic prohibited exports (blocked category, restricted field, missing attribution). |
| D2 | Lifecycle | Expired synthetic fixtures are deleted from every layer, verified, with a content-free audit record. |
| D3 | Repository | `scripts/check_repo_for_restricted_data.py` passes in CI on every push. |

## E. Monitoring and reporting
| ID | Criterion | Pass condition |
|---|---|---|
| E1 | Run records | Every DAG task writes a record: status, duration, HTTP requests, retries, rows in and out, error class. |
| E2 | Reliability report | Generated from run records only: success rate, retry rate, duration distribution per task, data-quality flags. No hand-typed number. |
| E3 | Benchmarks | Full rebuild (staging + dbt) and incremental run timed 5 times each on the same machine; median and range reported with machine specification; script and raw timings committed. |
