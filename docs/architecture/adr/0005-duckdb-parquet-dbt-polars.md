# ADR-0005: DuckDB + Parquet + dbt + Polars

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
An embedded analytical engine fits a single-machine, single-writer workload.

## Decision
Bronze stores raw JSON payloads with provenance sidecars. Silver and Gold are Parquet files built by dbt-duckdb models. Polars is used inside Python steps where SQL is awkward (parsing, entity resolution).

## Consequences
DuckDB allows one writer at a time, so DAGs that write the warehouse are serialised with an Airflow pool of size 1.
