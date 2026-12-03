# THE BEAN EFFECT: Project Specification v2

**Comedy without borders. Data beyond words.**
**Theme:** Organised Chaos: British Retro Meets Modern Data Engineering
**Version:** 2.0 (2026-12-03). Supersedes v1 (`PROJECT_SPEC_v1_original.md`), which is kept unchanged for the record.
**Change source:** Phase 0 feasibility report (`docs/reports/phase0_feasibility_report.pdf`) and the Phase 0 review instructions (`PHASE0_REVIEW_INSTRUCTIONS.md`).

---

## 1. What changed from v1

| Area | v1 | v2 | Why |
|---|---|---|---|
| Core data | YouTube-centred | Open data first (Track A); YouTube conditional (Track B) | YouTube default terms block retention > 30 days, derived metrics and cross-owner combination |
| Object storage | MinIO | Local filesystem | Volumes are MB to low GB (ADR-0002) |
| API backend | Always-on FastAPI | None; static exports | GitHub Pages is static (ADR-0003) |
| Governance | Documentation | Compliance Engine with default deny (ADR-0007) | Controls must be enforced in code |
| Primary research question | Non-verbal comedy and comment-language diversity | OD-RQ1 (Wikipedia multilingual attention) now; original RQs kept with statuses | Original RQs need permissions |
| New section | n/a | The Rulebook: Even Chaos Has Rules | Compliance Observatory |
| Website | 12 sections | 9 initial, 5 conditional | No empty sections |

Unchanged: name, tagline, theme, palette, typography, primary emphasis on data engineering, medallion architecture, Airflow, DuckDB, dbt, Parquet, Python/SQL/Polars, GitHub Actions, local-first, honesty principles (no fabricated data, findings, benchmarks or operational metrics).

## 2. Objectives

Build a production-oriented, local-first data platform that ingests, governs, models and publishes open entertainment data, demonstrated on Mr. Bean and a documented comparison corpus. Data engineering is the primary discipline. Research and NLP demonstrate the value of the infrastructure.

## 3. Tracks

See `docs/architecture/two_track_architecture.md`.

- **Track A: Open Data Engineering Platform (mandatory).** Wikimedia Analytics, Wikidata, TVmaze, Wikipedia REST metadata, IMDb (internal only). Must be complete and useful at the end of Phase 4 with no dependency on Track B.
- **Track B: Extended Audience Research (conditional).** YouTube engagement history, comment NLP, sentiment, linguistic diversity, cross-channel comparison, Bean Index, classic-versus-animated comparison, prediction, Google Trends. Runs only when `configs/approvals.yaml` records written evidence of the relevant permission.

## 4. Research framework

Canonical registry: `research/hypothesis_registry.yaml`. Original RQ1 to RQ8 and H1 to H5 are kept with statuses, reasons, dependencies and alternatives. Open-data questions OD-RQ1 to OD-RQ5 are new and are answered with Wikimedia data only. A Wikimedia result is never presented as a test of a YouTube hypothesis.

## 5. Architecture

Sources → Ingestion (policy-checked) → Bronze (raw + provenance, partitioned by extraction date) → Silver (dbt, typed, resolved) → Gold (star schema) → Export guard → GitHub Pages.

Stack: Python 3.12, Polars, DuckDB, dbt-duckdb, Parquet, Apache Airflow (Docker Compose, LocalExecutor, PostgreSQL), pytest, GitHub Actions. Decisions: ADR-0001 to ADR-0008.

## 6. Compliance Engine (new signature feature)

- Machine-readable registry: `configs/policy_registry.yaml` (per source and data category: licence, policy URL, policy version, last verified, permission status, permitted operations, retention, refresh, publication, redistribution, attribution, approval dependencies, deletion procedure).
- Decision layer: `compliance.decision.evaluate` returns allow, allow_until, block, require_permission or require_review. Unknown → block.
- Lifecycle: `compliance_lifecycle_dag` checks expiry, deletes expired data across Bronze, Silver, Gold, exports, caches and temp files using lineage manifests, and writes a content-free deletion audit trail.
- Export guard: refuses any website export whose lineage includes a category without `public_export: allow`, any restricted field, or any missing attribution.
- Tested with synthetic fixtures only.
- Presented as technical controls based on reviewed policies, not legal certification.

## 7. Website (initial)

1. Homepage: Serious Data. Silly Business.
2. The Bean Universe: entity catalogue.
3. Bean Without Borders: open-data multilingual attention.
4. Behind the Bean: architecture (includes **The Rulebook: Even Chaos Has Rules**).
5. Mission Control: actual pipeline execution reports.
6. The Bean Archive: data catalogue and schema explorer.
7. The Rulebook (also linked from navigation).
8. Engineering Benchmark Lab.
9. Research Hub.

Conditional (not built until permitted): Lost in Translation, The Comedy Lab, Classic vs Cartoon, The Bean Index, predictive models. A short research roadmap explains them instead of empty pages.

## 8. Roadmap

Phase 1 Open Data Foundation; Phase 2 Production Pipelines; Phase 3 Governance and Reliability; Phase 4 Open Data Research and Website (project complete here); Phase 5 Conditional YouTube Integration; Phase 6 Extended Research. Phase 1 acceptance criteria: `docs/governance/phase1_acceptance_criteria.md`. Quantitative thresholds for later phases are set after the pilot and before final evaluation, and are never lowered retrospectively.

## 9. Non-negotiables

Real data over artificial volume. No fabricated statistics, findings, citations, benchmarks or execution results. Unknown permissions block. No restricted data in the public repository or website. No franchise assets; an unofficial-project disclaimer on every page.
