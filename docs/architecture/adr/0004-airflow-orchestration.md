# ADR-0004: Apache Airflow for orchestration

- **Status:** Accepted
- **Date:** 2026-12-03
- **Deciders:** Nahian Ibnat

## Context
Orchestration needs dependencies, retries, backfills and run metadata. Airflow is the tool most data engineering employers ask for.

## Decision
Airflow 3.x in Docker Compose with LocalExecutor and one PostgreSQL instance shared by Airflow metadata and project run tables. The Airflow UI binds to 127.0.0.1 only.

## Consequences
Heavier than cron. Airflow does not run natively on Windows, so Docker Desktop + WSL 2 is mandatory. Pipeline logic lives in plain Python modules so it can be tested without Airflow.
