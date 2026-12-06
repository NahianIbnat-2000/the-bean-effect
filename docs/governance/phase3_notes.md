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
