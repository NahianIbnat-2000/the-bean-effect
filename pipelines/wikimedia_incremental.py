"""Incremental monthly pageview ingestion with checkpoints.

For each (project, article) target, fetch only months after the last month
already in Bronze (per the checkpoint), up to the last COMPLETE month. A run
with nothing new makes no requests. Re-running the same day is a no-op
because Bronze writes are idempotent and the checkpoint only advances on 200.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterable

from compliance.decision import enforce
from compliance.registry import Registry
from ingestion.common.bronze import quarantine_bronze, read_bronze_pair, safe_key, write_bronze
from ingestion.wikimedia.connector import PAGEVIEWS_FIRST_DAY, WikimediaConnector, parse_pageviews
from observability.run_log import record_run

CHECKPOINT = Path("ops") / "checkpoints" / "wikimedia_pageviews.json"


@dataclass(frozen=True)
class Target:
    project: str
    article: str


def last_complete_month(today: date) -> date:
    y, m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    return date(y, m, 1)


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), 1 if d.month == 12 else d.month + 1, 1)


def _month_end(d: date) -> date:
    n = _next_month(d)
    return date.fromordinal(n.toordinal() - 1)


def load_checkpoint(data_root: Path) -> dict:
    p = data_root / CHECKPOINT
    return json.loads(p.read_text()) if p.exists() else {}


def save_checkpoint(data_root: Path, cp: dict) -> None:
    p = data_root / CHECKPOINT
    p.parent.mkdir(parents=True, exist_ok=True)
    import os, uuid
    tmp = p.with_name(f"{p.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(json.dumps(cp, indent=2, sort_keys=True))
    from ingestion.common.bronze import _replace_with_retry
    _replace_with_retry(tmp, p)


def _covered_until(meta: dict) -> date:
    """Last month a stored response COVERED, read from its request URL (.../monthly/START/END).

    Phase 3 finding (A2, 2026-12-06): a series with no views in its latest months was
    marked up to date by ingestion, but reconciliation compared the checkpoint with the
    last month that HAD views, judged the checkpoint stale, and refetched it every run.
    Coverage, not the last non-empty month, is what Bronze proves."""
    try:
        end = meta["request_url"].rstrip("/").split("/")[-1]
        return date(int(end[:4]), int(end[4:6]), 1)
    except (KeyError, ValueError, IndexError):
        return date.min


def _bronze_series(data_root: Path) -> dict:
    """{project|article: last month with data} for every monthly series in Bronze."""
    out: dict = {}
    for meta_path in list((data_root / "bronze" / "wikimedia_pageviews" / "pageviews").rglob("*.meta.json")):
        try:
            meta, body = read_bronze_pair(meta_path)
            if meta.get("http_status") != 200:
                continue
            rows = parse_pageviews(body)
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            quarantine_bronze(data_root, meta_path, f"{type(exc).__name__}: {exc}")
            continue
        if not rows or rows[0].granularity != "monthly":
            continue
        k = f"{rows[0].project}|{rows[0].article.replace('_', ' ')}"
        last = max(max(r.period_start for r in rows), _covered_until(meta)).isoformat()
        if last > out.get(k, ("", ""))[0]:
            out[k] = (last, meta["extract_date"])
    return out


def reconcile_checkpoint(data_root: Path, cp: dict) -> tuple[dict, list[str]]:
    """Drop checkpoint entries that claim data Bronze does not hold.

    Phase 1 incident (2026-12-03): a checkpoint copied from another machine
    marked 3 series as up to date, so ingestion skipped them. Bronze is the
    source of truth; the checkpoint is only a cache of it."""
    bronze = _bronze_series(data_root)
    dropped = []
    for k, v in list(cp.items()):
        if v.get("last_status") != 200:
            continue
        have = bronze.get(k)
        if have is None or have[0] < v.get("last_month", ""):
            dropped.append(k)
            del cp[k]
    return cp, dropped


def rebuild_checkpoint_from_bronze(data_root: Path) -> dict:
    """Recover the checkpoint from Bronze if the checkpoint file is lost or
    corrupt: the last month with data per (project, article) becomes the
    high-water mark. Bronze is the source of truth; the checkpoint is a cache."""
    cp: dict = {}
    for meta_path in list((data_root / "bronze" / "wikimedia_pageviews" / "pageviews").rglob("*.meta.json")):
        try:
            meta, body = read_bronze_pair(meta_path)
            if meta.get("http_status") != 200:
                continue
            rows = parse_pageviews(body)
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            quarantine_bronze(data_root, meta_path, f"{type(exc).__name__}: {exc}")
            continue
        if not rows or rows[0].granularity != "monthly":
            continue
        k = f"{rows[0].project}|{rows[0].article.replace('_', ' ')}"
        last = max(r.period_start for r in rows).isoformat()
        if last > cp.get(k, {}).get("last_month", ""):
            cp[k] = {"last_month": last, "last_status": 200, "checked_at": meta["extract_date"],
                     "recovered_from_bronze": True}
    save_checkpoint(data_root, cp)
    return cp


def run(data_root: Path, registry: Registry, connector: WikimediaConnector,
        targets: Iterable[Target], today: date | None = None, run_id: str = "manual") -> dict:
    enforce(registry, "wikimedia_pageviews", "pageviews", "ingest")
    enforce(registry, "wikimedia_pageviews", "pageviews", "retain")
    today = today or datetime.now(timezone.utc).date()
    end_month = last_complete_month(today)
    cp, dropped = reconcile_checkpoint(data_root, load_checkpoint(data_root))
    if dropped:
        save_checkpoint(data_root, cp)
    stats = {"checkpoint_entries_dropped": len(dropped), "targets": 0, "requests": 0, "skipped_up_to_date": 0, "rows": 0, "failed": 0, "not_found": 0, "fetched": []}
    pol = registry.category("wikimedia_pageviews", "pageviews")
    targets = list(targets)
    with record_run(data_root, "wikimedia_ingestion_dag", "fetch_pageviews_incremental", run_id) as rec:
        rec["records_in"] = len(targets)
        for t in targets:
            stats["targets"] += 1
            k = f"{t.project}|{t.article}"
            last = cp.get(k, {}).get("last_month")
            start = _next_month(date.fromisoformat(last)) if last else PAGEVIEWS_FIRST_DAY
            if start > end_month:
                stats["skipped_up_to_date"] += 1
                continue
            res = connector.fetch_pageviews(t.project, t.article, start, _month_end(end_month), "monthly")
            stats["requests"] += 1
            rec["http_requests"] += len(res.records)
            rec["http_retries"] += max(0, len(res.records) - 1)
            if res.status == 404:
                # No pageviews recorded for this title in the range (the API answers 404).
                # Checked through end_month; next month only the new month is asked for.
                # Phase 3 finding (A2): without last_month, 404 titles were refetched in full every run.
                stats["not_found"] += 1
                stats["fetched"].append(k)
                cp[k] = {"last_month": end_month.isoformat(), "last_status": 404, "checked_at": today.isoformat()}
                save_checkpoint(data_root, cp)
                continue
            if not res.ok:
                stats["failed"] += 1
                rec["records_rejected"] += 1
                continue
            key = safe_key(t.project, t.article, "monthly", start.isoformat(), end_month.isoformat())
            stats["fetched"].append(k)
            write_bronze(data_root, "wikimedia_pageviews", "pageviews", key, res.body, res.url, res.status,
                         run_id, pol.policy_version, extra={"data_category": "pageviews"})
            rows = parse_pageviews(res.body)
            stats["rows"] += len(rows)
            # advance to the last month the API covered, even if trailing months had no views
            cp[k] = {"last_month": end_month.isoformat(), "last_status": 200,
                     "checked_at": today.isoformat(), "rows_last_fetch": len(rows)}
            save_checkpoint(data_root, cp)
        rec["records_out"] = stats["rows"]
        save_checkpoint(data_root, cp)  # progress kept, so a retry resumes
        if stats["failed"]:
            # Partial success must not look like success (Phase 2 review, 2026-12-05).
            raise RuntimeError(f"{stats['failed']} of {stats['targets']} targets failed after retries; "
                               f"{stats['requests'] - stats['failed']} succeeded and are saved. Retry resumes.")
    return stats
