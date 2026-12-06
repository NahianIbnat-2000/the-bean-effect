"""Airflow DAGs for The Bean Effect (Track A + compliance).

All logic lives in pipelines/tasks.py. DAGs only wire dependencies, schedules
and retries. Every task that opens the warehouse, for writing OR reading, shares the
`duckdb_writer` pool (size 1): DuckDB allows one writer at a time and a
read-only connection cannot open while a writer holds the file (ADR-0005).
Successful ingestion triggers transform, which triggers export.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from airflow.providers.standard.operators.trigger_dagrun import TriggerDagRunOperator
from airflow.sdk import dag, task

DEFAULTS = {"owner": "bean_effect", "retries": 3, "retry_delay": timedelta(minutes=10),
            "retry_exponential_backoff": True, "max_retry_delay": timedelta(hours=2)}


@dag(dag_id="wikimedia_ingestion_dag", schedule="0 6 3 * *", start_date=datetime(2026, 12, 1),
     catchup=False, max_active_runs=1, default_args=DEFAULTS, tags=["track_a", "ingestion"])
def wikimedia_ingestion():
    @task
    def ingest(**ctx):
        from pipelines.tasks import task_ingest_pageviews
        return task_ingest_pageviews(ctx["run_id"])
    @task
    def edition_totals(**ctx):
        from pipelines.tasks import task_ingest_edition_totals
        return task_ingest_edition_totals(ctx["run_id"])
    # chain: ingestion -> transform -> export, so no step is triggered by hand
    ingest() >> edition_totals() >> TriggerDagRunOperator(task_id="trigger_transform",
                                                          trigger_dag_id="transform_dag",
                                                          conf={"from_ingestion": True})


@dag(dag_id="transform_dag", schedule=None, start_date=datetime(2026, 12, 1), catchup=False, max_active_runs=1,
     default_args=DEFAULTS, tags=["track_a", "transform"])
def transform():
    @task(pool="duckdb_writer")
    def staging(**ctx):
        from pipelines.tasks import task_build_staging
        return task_build_staging(ctx["run_id"])

    @task(pool="duckdb_writer", retries=1, retry_delay=timedelta(minutes=1))
    def dbt_build(**ctx):
        from pipelines.tasks import task_dbt
        task_dbt("build", ctx["run_id"])
    @task(pool="duckdb_writer", retries=0)
    def data_quality(**ctx):
        from pipelines.tasks import task_data_quality
        conf = (ctx.get("dag_run").conf or {}) if ctx.get("dag_run") else {}
        return task_data_quality(ctx["run_id"], strict=bool(conf.get("from_ingestion")))
    staging() >> dbt_build() >> data_quality() >> TriggerDagRunOperator(task_id="trigger_export",
                                                                        trigger_dag_id="website_export_dag")


@dag(dag_id="compliance_lifecycle_dag", schedule="0 2 * * *", start_date=datetime(2026, 12, 1),
     catchup=False, max_active_runs=1, default_args={**DEFAULTS, "retries": 1}, tags=["compliance"])
def compliance_lifecycle():
    @task(pool="duckdb_writer")
    def enforce(**ctx):
        from pipelines.tasks import task_lifecycle
        rep = task_lifecycle(ctx["run_id"])
        return {"partitions": rep.partitions, "verified": rep.verified}
    enforce()


@dag(dag_id="website_export_dag", schedule=None, start_date=datetime(2026, 12, 1), catchup=False, max_active_runs=1,
     default_args={**DEFAULTS, "retries": 2, "retry_delay": timedelta(minutes=1)},
     tags=["track_a", "publish"])
def website_export():
    # In the warehouse pool: DuckDB refuses even a read-only open while dbt writes
    # (Phase 1 incident, 2026-12-03 20:00:54). The pool makes export queue instead.
    @task(pool="duckdb_writer")
    def export(**ctx):
        from pipelines.tasks import task_export_attention
        return task_export_attention(ctx["run_id"])
    export()


wikimedia_ingestion()
transform()
compliance_lifecycle()
website_export()
