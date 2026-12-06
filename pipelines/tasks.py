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
        except duckdb.IOException as exc:
            if i == attempts - 1:
                raise RuntimeError(f"warehouse {path.name} still locked by another process after "
                                   f"{attempts} attempts ({attempts * delay_s:.0f} s): {exc}") from exc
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


def targets_from_corpus() -> list[Target]:
    """Corpus panel targets (research/corpus/panel_targets.csv) plus the seed list."""
    import csv
    p = ROOT / "research" / "corpus" / "panel_targets.csv"
    if not p.exists():
        return []
    return [Target(r["project"], r["article"]) for r in csv.DictReader(p.open(encoding="utf-8"))]


def targets_from_redirects() -> list[Target]:
    """Included redirect titles (former titles and alternative names), see research/redirects.py."""
    import csv
    p = ROOT / "research" / "corpus" / "redirect_targets.csv"
    if not p.exists():
        return []
    return [Target(r["project"], r["redirect"]) for r in csv.DictReader(p.open(encoding="utf-8"))
            if r["included"] == "True"]


def targets_from_moves() -> list[Target]:
    """Verified former titles from the move log, see research/title_moves.py."""
    import csv
    p = ROOT / "research" / "corpus" / "title_moves.csv"
    if not p.exists():
        return []
    return [Target(r["project"], r["old"]) for r in csv.DictReader(p.open(encoding="utf-8"))
            if r["status"] in ("date_bounded", "override_excluded_redirect")]


def all_targets() -> list[Target]:
    seen, out = set(), []
    for t in targets_from_seed() + targets_from_corpus() + targets_from_redirects() + targets_from_moves():
        k = (t.project, t.article.replace("_", " "))
        if k not in seen:
            seen.add(k)
            out.append(t)
    return out


def task_ingest_pageviews(run_id: str | None = None) -> dict:
    from ingestion.common.http import PoliteClient
    # 3 s between requests: ~500 targets take about half an hour on a first run, then one request per target per month
    conn = WikimediaConnector(PoliteClient(min_interval_s=float(os.environ.get("BEAN_WIKIMEDIA_INTERVAL_S", "3")),
                                           base_backoff_s=60, max_attempts=6))
    return run_incremental(DATA, load_registry(), conn, all_targets(), run_id=run_id or _run_id())


def task_ingest_edition_totals(run_id: str | None = None) -> dict:
    """Platform baseline: monthly total user pageviews of every panel edition (one request each).
    Refetched in full each run (about 80 small requests); silver keeps the latest extraction."""
    import csv
    from datetime import date
    from ingestion.common.bronze import safe_key, write_bronze
    from ingestion.common.http import PoliteClient
    from ingestion.wikimedia.connector import PAGEVIEWS_FIRST_DAY, aggregate_url
    from pipelines.wikimedia_incremental import last_complete_month
    from compliance.decision import enforce
    reg = load_registry()
    enforce(reg, "wikimedia_pageviews", "aggregate", "ingest")
    pol = reg.category("wikimedia_pageviews", "aggregate").policy_version
    p = ROOT / "research" / "corpus" / "panel_targets.csv"
    projects = sorted({r["project"] for r in csv.DictReader(p.open(encoding="utf-8"))}) if p.exists() else []
    rid = run_id or _run_id()
    client = PoliteClient(min_interval_s=float(os.environ.get("BEAN_WIKIMEDIA_INTERVAL_S", "3")),
                          base_backoff_s=60, max_attempts=6)
    end = last_complete_month(datetime.now(timezone.utc).date())
    end = date(end.year, end.month, 28)
    stats = {"editions": len(projects), "ok": 0, "failed": []}
    with record_run(DATA, "wikimedia_ingestion_dag", "fetch_edition_totals", rid) as rec:
        rec["records_in"] = len(projects)
        for proj in projects:
            res = client.get(aggregate_url(proj, PAGEVIEWS_FIRST_DAY, end))
            if not res.ok:
                stats["failed"].append(proj)
                continue
            write_bronze(DATA, "wikimedia_pageviews", "aggregate", safe_key(proj), res.body, res.url[:200],
                         res.status, rid, pol, extra={"data_category": "aggregate"})
            stats["ok"] += 1
        rec["records_out"] = stats["ok"]
        if stats["failed"]:
            raise RuntimeError(f"{len(stats['failed'])} editions failed: {stats['failed'][:10]}; retry refetches all")
    return stats


def task_build_staging(run_id: str | None = None) -> dict:
    with record_run(DATA, "transform_dag", "bronze_to_staging", run_id) as rec:
        counts = build_staging(DATA, load_registry(), run_id or _run_id())
        rec["records_out"] = sum(counts.values())
    return counts


def task_data_quality(run_id: str | None = None, strict: bool = False) -> dict:
    """Freshness, completeness and volume flags after dbt (Phase 3, C2-C4).
    strict=True (a run triggered by ingestion) fails the task when data are stale;
    a manual transform only records the result, because mid-month before the
    scheduled ingestion the newest month is legitimately missing."""
    from datetime import date
    from quality.data_quality import run_checks, write_result
    rid = run_id or _run_id()
    with record_run(DATA, "transform_dag", "data_quality", rid) as rec:
        con = connect_with_retry(WAREHOUSE, read_only=True)
        try:
            res = run_checks(con, datetime.now(timezone.utc).date())
        finally:
            con.close()
        write_result(DATA, {**res, "strict": strict}, rid)
        rec["records_out"] = res.get("volume_flags", {}).get("total", 0)
        if strict and res["status"] != "pass":
            raise RuntimeError(f"data not fresh: pageviews latest {res['freshness_pageviews']['latest']}, "
                               f"edition totals latest {res['freshness_edition_totals']['latest']}, "
                               f"expected {res['freshness_pageviews']['expected']}")
    return res


def task_dbt(command: str = "build", run_id: str | None = None) -> None:
    with record_run(DATA, "transform_dag", f"dbt_{command}", run_id):
        env = {**os.environ, "BEAN_DATA_ROOT": str(DATA.resolve()), "BEAN_WAREHOUSE": str(WAREHOUSE.resolve()),
               "BEAN_REPO_ROOT": str(ROOT.resolve())}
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


def _relink_lineage(folder: Path) -> None:
    """After a folder rename, point each lineage manifest's `artefact` at the new path."""
    import json
    from compliance.lineage import SUFFIX
    for lp in folder.rglob(f"*{SUFFIX}"):
        doc = json.loads(lp.read_text())
        doc["artefact"] = lp.with_name(lp.name[: -len(SUFFIX)]).resolve().relative_to(DATA.resolve()).as_posix()
        lp.write_text(json.dumps(doc, indent=2, sort_keys=True))


def task_export_attention(run_id: str | None = None) -> dict:
    """Export the Gold coverage table as JSON for the website, then validate.

    Atomic (Phase 3, B4): the export is written to a hidden temporary folder and
    only renamed to its final name after the export guard passes. A rejected or
    interrupted export never appears under its final name; a rejected one is kept
    under exports/_rejected/ for inspection."""
    import json
    import re
    import shutil
    rid = run_id or _run_id()
    reg = load_registry()
    with record_run(DATA, "website_export_dag", "export_attention", rid) as rec:
        name = re.sub(r"[^A-Za-z0-9_.-]", "_", rid)  # Windows-safe folder name
        exp = DATA / "exports" / name
        tmp = DATA / "exports" / f".tmp_{name}"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        try:
            con = connect_with_retry(WAREHOUSE, read_only=True)
            try:
                rows = con.execute("select project, article, months_observed, first_obs, last_obs, total_views, "
                                   "coverage_share from gold.gold_attention_coverage order by total_views desc").fetchall()
                parts = [r[0] for r in con.execute(
                    "select distinct _bronze_partition from silver.silver_pageviews_monthly").fetchall()]
            finally:
                con.close()
            out = tmp / "attention_coverage.json"
            out.write_text(json.dumps([dict(zip(["project", "article", "months_observed", "first_obs", "last_obs",
                                                 "total_views", "coverage_share"], map(str, r))) for r in rows], indent=1))
            write_lineage(DATA, out, rid, [BronzeInput("wikimedia_pageviews", "pageviews", p) for p in parts])
            write_attribution(tmp, reg, {("wikimedia_pageviews", "pageviews")})
            res = validate_export(DATA, tmp, reg)
            rec["records_out"] = len(rows)
            if not res.ok:
                rej = DATA / "exports" / "_rejected" / name
                rej.parent.mkdir(parents=True, exist_ok=True)
                shutil.rmtree(rej, ignore_errors=True)
                tmp.replace(rej)
                raise RuntimeError(f"export rejected: {res.violations}")
            shutil.rmtree(exp, ignore_errors=True)
            tmp.replace(exp)
            _relink_lineage(exp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return {"export_dir": str(exp), "rows": len(rows), "files_checked": res.files_checked}
