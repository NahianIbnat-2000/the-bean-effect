# ADR-0003: No always-on FastAPI backend

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
GitHub Pages serves static files only. Every planned public view can be precomputed.

## Decision
The website reads versioned JSON/Parquet exports produced by `website_export_dag`. FastAPI is not deployed. If a future feature needs on-demand queries, an ADR must justify it.

## Consequences
No server to secure or pay for. Interactive features are limited to what can run in the browser (DuckDB-WASM is an option to evaluate in Phase 4).
