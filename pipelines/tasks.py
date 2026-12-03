"""Plain-Python task entry points. Airflow DAGs call these; so can a shell.
Keeping logic out of DAG files lets every step be unit-tested without Airflow."""
from __future__ import annotations

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import yaml

from compliance.export_guard import validate_export, write_attribution
from compliance.lifecycle import enforce_lifecycle
from compliance.lineage import BronzeInput, resolve_bronze_inputs, write_lineage
from compliance.registry import load_registry
from ingestion.wikimedia.connector import WikimediaConnector
from observability.run_log import record_run
from pipelines.wikimedia_incremental import Target, run as run_incremental
from transformations.bronze_to_staging import build_staging

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("BEAN_DATA_ROOT", ROOT / "data"))
WAREHOUSE = Path(os.environ.get("BEAN_WAREHOUSE", DATA / "warehouse" / "bean_effect.duckdb"))


def connect_with_retry(path: Path, read_only: bool = True, attempts: int = 6, delay_s: float = 10.0):
    """Open DuckDB, waiting if another process holds the file lock."""
    import time
    import duckdb
    for i in range(attempts):
        try:
            return duckdb.connect(str(path), read_only=read_only)
        except duckdb.IOException:
            if i == attempts - 1:
                raise
            time.sleep(delay_s)


def _run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def targets_from_seed() -> list[Target]:
    seed = yaml.safe_load((ROOT / "configs" / "corpus_seed.yaml").read_text())["candidates"]
    limit = int(os.environ.get("BEAN_TARGET_LIMIT", "0")) or None
    resolved = canonical_titles()
    # Pageviews are counted per exact title; a redirect title has its own (small)
    # series. Always fetch the canonical article resolved in silver_article_map.
    return [Target("en.wikipedia", resolved.get(c["en_title"], c["en_title"])) for c in seed][:limit]


def canonical_titles() -> dict[str, str]:
    if not WAREHOUSE.exists():
        return {}
    import duckdb
    try:
        con = duckdb.connect(str(WAREHOUSE), read_only=True)
        rows = con.execute("select requested_title, resolved_title from silver.silver_article_map").fetchall()
        con.close()
        return {r: t for r, t in rows if t}
    except duckdb.Error:
        return {}


def task_ingest_pageviews(run_id: str | None = None) -> dict:
    return run_incremental(DATA, load_registry(), WikimediaConnector(), targets_from_seed(), run_id=run_id or _run_id())


def task_build_staging(run_id: str | None = None) -> dict:
    with record_run(DATA, "transform_dag", "bronze_to_staging", run_id) as rec:
        counts = build_staging(DATA, load_registry(), run_id or _run_id())
        rec["records_out"] = sum(counts.values())
    return counts


def task_dbt(command: str = "build", run_id: str | None = None) -> None:
    with record_run(DATA, "transform_dag", f"dbt_{command}", run_id):
        env = {**os.environ, "BEAN_DATA_ROOT": str(DATA.resolve()), "BEAN_WAREHOUSE": str(WAREHOUSE.resolve())}
        WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["dbt", command, "--project-dir", str(ROOT / "dbt"), "--profiles-dir", str(ROOT / "dbt")],
                       check=True, env=env)


def task_lifecycle(run_id: str | None = None, dry_run: bool = False):
    with record_run(DATA, "compliance_lifecycle_dag", "enforce_lifecycle", run_id) as rec:
        rep = enforce_lifecycle(DATA, load_registry(), DATA / "ops" / "deletion_audit.jsonl",
                                warehouse=WAREHOUSE, dry_run=dry_run)
        rec["records_out"] = rep.partitions
        if not rep.verified:
            raise RuntimeError(f"deletion verification failed: {rep.failures}")
    return rep


def task_export_attention(run_id: str | None = None) -> dict:
    """Export the Gold coverage table as JSON for the website, then validate."""
    import duckdb
    rid = run_id or _run_id()
    reg = load_registry()
    with record_run(DATA, "website_export_dag", "export_attention", rid) as rec:
        import re
        exp = DATA / "exports" / re.sub(r"[^A-Za-z0-9_.-]", "_", rid)  # Windows-safe folder name
        exp.mkdir(parents=True, exist_ok=True)
        con = connect_with_retry(WAREHOUSE, read_only=True)
        rows = con.execute("select project, article, months_observed, first_obs, last_obs, total_views, "
                           "coverage_share from gold.gold_attention_coverage order by total_views desc").fetchall()
        parts = [r[0] for r in con.execute("select distinct _bronze_partition from silver.silver_pageviews_monthly").fetchall()]
        con.close()
        out = exp / "attention_coverage.json"
        import json
        out.write_text(json.dumps([dict(zip(["project", "article", "months_observed", "first_obs", "last_obs",
                                             "total_views", "coverage_share"], map(str, r))) for r in rows], indent=1))
        write_lineage(DATA, out, rid, [BronzeInput("wikimedia_pageviews", "pageviews", p) for p in parts])
        write_attribution(exp, reg, {("wikimedia_pageviews", "pageviews")})
        res = validate_export(DATA, exp, reg)
        rec["records_out"] = len(rows)
        if not res.ok:
            raise RuntimeError(f"export rejected: {res.violations}")
    return {"export_dir": str(exp), "rows": len(rows), "files_checked": res.files_checked}
