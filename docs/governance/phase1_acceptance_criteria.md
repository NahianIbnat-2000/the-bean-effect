# Phase 1 acceptance criteria (fixed 2026-12-03, before evaluation)

Each criterion has a test or evidence file. Thresholds marked *(post-pilot)* are set from pilot measurements before Phase 2 evaluation and must not be lowered afterwards.

| # | Criterion | Threshold | Evidence |
|---|---|---|---|
| P1-01 | Policy registry validates against its schema and covers every source used | 100% of sources | `tests/unit/test_decision.py`, CI |
| P1-02 | Unknown source, category or operation is blocked | 3 of 3 cases | `test_unknown_defaults_to_block` |
| P1-03 | Restricted synthetic data past expiry is deleted from Bronze, Silver, Gold, exports, cache, backups, temp files and warehouse rows, and the deletion is verified | 0 residual files/rows | `tests/unit/test_lifecycle.py` |
| P1-04 | Deletion audit log contains no restricted content | 0 occurrences of fixture secret or raw path | `test_audit_log_contains_no_restricted_content` |
| P1-05 | Export guard rejects restricted lineage (direct and indirect), missing lineage, forbidden fields, missing attribution, empty export | 6 of 6 cases | `tests/unit/test_export_guard.py` |
| P1-06 | Real Wikimedia responses ingested to Bronze with provenance (URL, timestamp, checksum, run id, policy version) | ≥ 1 entity × ≥ 10 language editions | `data/pilot/audit_*.jsonl`, Bronze `.meta.json` |
| P1-07 | Earliest available pageview date verified from a real response | Reported date | Pilot daily check |
| P1-08 | Incremental ingestion: second run in the same month makes 0 requests and adds 0 Bronze files | 0 / 0 | `test_incremental.py` + real DAG rerun |
| P1-09 | Staging and dbt rebuild are idempotent | identical row counts and files | `test_staging_rebuild_is_idempotent`, two dbt runs |
| P1-10 | dbt build passes with tests on real pilot data | 0 errors | dbt run log |
| P1-11 | All DAGs parse in Airflow 3.x with 0 import errors and complete via `airflow dags test` | 4 of 4 DAGs | Airflow log |
| P1-12 | Track A has no dependency on Track B | 0 references | `test_track_isolation.py` |
| P1-13 | No restricted data in tracked files | 0 offending files | `scripts/check_repo_for_restricted_data.py` |
| P1-14 | Canonical live-action registry lists the 14 regular episodes with inclusion criteria and provenance | 14 rows | `entity_resolution/registry/` |
| P1-15 | Docker Compose stack starts on Nahian's Windows machine and the Airflow UI is reachable only on 127.0.0.1 | manual check | screenshot / log (Nahian) |
| P1-16 | Wikidata and TVmaze connectors return real responses on Nahian's machine | ≥ 1 successful call each | run log (Nahian) |
| P1-17 | YouTube default-terms probe: batch test at 1/10/25/50/51 IDs recorded | 5 rows | `data/private/youtube_probe/batch-test.json` (Nahian; optional in Phase 1) |
| P1-18 | Pilot language-edition coverage, missing-month rate and 429 rate reported | reported | Phase 1 report |

Phase 2 thresholds *(post-pilot)* to be fixed in the Phase 1 report: entity-resolution precision and recall floors; maximum acceptable missing-month rate per panel; maximum full-refresh runtime.
